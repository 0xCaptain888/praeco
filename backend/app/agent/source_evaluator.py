"""
Praeco Agent — Source Evaluator
The core autonomous decision-making module.
Decides WHICH sources are worth paying for, and HOW MUCH.
"""

import logging
import hashlib
from dataclasses import dataclass
from typing import List, Optional, Dict
from datetime import datetime, timedelta

import anthropic
from openai import OpenAI

from app.config import settings
from app.agent.query_planner import SearchPlan

logger = logging.getLogger(__name__)


def _get_llm_client():
    """Return (provider, client) tuple based on available API keys."""
    if settings.DEEPSEEK_API_KEY and not settings.DEEPSEEK_API_KEY.startswith("your-"):
        client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
        )
        return "deepseek", client
    if settings.ANTHROPIC_API_KEY and not settings.ANTHROPIC_API_KEY.startswith(
        "sk-ant-your"
    ):
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        return "anthropic", client
    return None, None


@dataclass
class RawSource:
    """A candidate source before evaluation."""

    url: str
    title: str
    snippet: str  # Free preview text
    domain: str
    price_usd: float = 0.001  # From x402 header or registry


@dataclass
class EvaluatedSource:
    """A source after Agent evaluation."""

    source: RawSource
    relevance_score: float  # 0.0 - 1.0
    value_estimate: float  # Estimated USD value to this query
    decision: str  # 'pay' | 'skip' | 'cache'
    reasoning: str  # Human-readable explanation
    from_cache: bool = False
    cached_content: Optional[str] = None


class SourceEvaluator:
    """
    Core Agent decision module.

    Makes 3 autonomous decisions per source:
    1. How relevant is this source to the query? (0-1 score)
    2. Is it worth paying for at this price?
    3. Is there a valid cache entry?
    """

    def __init__(self):
        self.llm_provider, self.client = _get_llm_client()
        self._cache: Dict[str, dict] = {}  # Simple in-memory cache
        self._cache_ttl = timedelta(hours=24)

    async def evaluate(
        self,
        sources: List[RawSource],
        query: str,
        plan: SearchPlan,
    ) -> List[EvaluatedSource]:
        """
        Evaluate all candidate sources and decide which to pay for.

        Returns sources sorted by relevance (highest first).
        """
        evaluated = []
        budget_remaining = plan.total_budget

        for source in sources:
            # Decision 1: Check cache first
            cached = self._get_cache(source.url, query)
            if cached:
                evaluated.append(
                    EvaluatedSource(
                        source=source,
                        relevance_score=cached["relevance_score"],
                        value_estimate=0.0,
                        decision="cache",
                        reasoning=f"Using cached content (24h TTL). Last fetched: {cached['fetched_at']}",
                        from_cache=True,
                        cached_content=cached["content"],
                    )
                )
                logger.info(f"Cache HIT for {source.url}")
                continue

            # Decision 2: LLM relevance evaluation
            relevance = await self._evaluate_relevance(source, query)

            # Decision 3: Pay/skip decision
            value_estimate = relevance * plan.budget_per_source
            should_pay = (
                relevance >= 0.5  # Sufficiently relevant
                and source.price_usd <= plan.budget_per_source  # Within budget slot
                and source.price_usd
                <= value_estimate * 2.0  # Price ≤ 2× value estimate
                and budget_remaining >= source.price_usd  # Still have budget
            )

            if should_pay:
                decision = "pay"
                reasoning = (
                    f"Relevance {relevance:.2f} ≥ 0.5 threshold. "
                    f"Price ${source.price_usd:.4f} ≤ budget slot ${plan.budget_per_source:.4f}. "
                    f"Value estimate ${value_estimate:.4f}. Paying."
                )
                budget_remaining -= source.price_usd
            else:
                decision = "skip"
                reasons = []
                if relevance < 0.5:
                    reasons.append(f"relevance {relevance:.2f} < 0.5")
                if source.price_usd > plan.budget_per_source:
                    reasons.append(
                        f"price ${source.price_usd:.4f} > budget ${plan.budget_per_source:.4f}"
                    )
                if budget_remaining < source.price_usd:
                    reasons.append(
                        f"budget exhausted (${budget_remaining:.4f} remaining)"
                    )
                reasoning = "Skipping: " + "; ".join(reasons) + "."

            evaluated.append(
                EvaluatedSource(
                    source=source,
                    relevance_score=relevance,
                    value_estimate=value_estimate,
                    decision=decision,
                    reasoning=reasoning,
                )
            )

            logger.info(
                f"Decision for {source.domain}: {decision.upper()} "
                f"(relevance={relevance:.2f}, price=${source.price_usd:.4f})"
            )

        # Sort: pay > cache > skip, then by relevance
        evaluated.sort(
            key=lambda x: (
                0 if x.decision == "pay" else (1 if x.decision == "cache" else 2),
                -x.relevance_score,
            )
        )

        return evaluated

    async def _evaluate_relevance(self, source: RawSource, query: str) -> float:
        """
        Use LLM to score relevance of a source snippet to the query.
        Returns float 0.0 - 1.0.
        """
        # If no LLM configured, use heuristic scoring
        if self.llm_provider is None:
            return self._heuristic_relevance(source, query)

        try:
            prompt = f"""Rate how relevant this source is for answering the query.

Query: {query}

Source Title: {source.title}
Source Domain: {source.domain}
Source Snippet: {source.snippet[:500]}

Return ONLY a decimal number between 0.0 and 1.0.
- 1.0 = Perfectly answers the query
- 0.7 = Highly relevant, contains key information
- 0.5 = Somewhat relevant, partial information
- 0.3 = Marginally relevant, tangential
- 0.0 = Not relevant

Score:"""

            if self.llm_provider == "anthropic":
                message = self.client.messages.create(
                    model=settings.LLM_MODEL,
                    max_tokens=10,
                    messages=[{"role": "user", "content": prompt}],
                )
                score_text = message.content[0].text.strip()
            else:  # deepseek (OpenAI-compatible)
                response = self.client.chat.completions.create(
                    model="deepseek-chat",
                    max_tokens=10,
                    messages=[{"role": "user", "content": prompt}],
                )
                score_text = response.choices[0].message.content.strip()

            score = float(score_text)
            return max(0.0, min(1.0, score))

        except Exception as e:
            logger.warning(f"LLM evaluation failed for {source.url}: {e}")
            return self._heuristic_relevance(source, query)

        try:
            prompt = f"""Rate how relevant this source is for answering the query.

Query: {query}

Source Title: {source.title}
Source Domain: {source.domain}
Source Snippet: {source.snippet[:500]}

Return ONLY a decimal number between 0.0 and 1.0.
- 1.0 = Perfectly answers the query
- 0.7 = Highly relevant, contains key information
- 0.5 = Somewhat relevant, partial information
- 0.3 = Marginally relevant, tangential
- 0.0 = Not relevant

Score:"""

            message = self.client.messages.create(
                model=settings.LLM_MODEL,
                max_tokens=10,
                messages=[{"role": "user", "content": prompt}],
            )

            score_text = message.content[0].text.strip()
            score = float(score_text)
            return max(0.0, min(1.0, score))

        except Exception as e:
            logger.warning(f"LLM evaluation failed for {source.url}: {e}")
            return self._heuristic_relevance(source, query)

    def _heuristic_relevance(self, source: RawSource, query: str) -> float:
        """
        Fallback: keyword overlap scoring.
        Used when LLM is not available.
        """
        query_words = set(query.lower().split())
        source_text = f"{source.title} {source.snippet}".lower()
        source_words = set(source_text.split())

        if not query_words:
            return 0.3

        overlap = len(query_words & source_words)
        score = min(1.0, overlap / len(query_words) * 1.5)
        return round(score, 2)

    def set_cache(self, url: str, query: str, content: str, relevance: float):
        """Cache fetched content to avoid re-paying for same source."""
        cache_key = self._cache_key(url, query)
        self._cache[cache_key] = {
            "content": content,
            "relevance_score": relevance,
            "fetched_at": datetime.utcnow().isoformat(),
        }

    def _get_cache(self, url: str, query: str) -> Optional[dict]:
        """Check if we have a valid cached response."""
        cache_key = self._cache_key(url, query)
        entry = self._cache.get(cache_key)
        if not entry:
            return None

        # Check TTL
        fetched_at = datetime.fromisoformat(entry["fetched_at"])
        if datetime.utcnow() - fetched_at > self._cache_ttl:
            del self._cache[cache_key]
            return None

        return entry

    @staticmethod
    def _cache_key(url: str, query: str) -> str:
        key_str = f"{url}:{query[:50]}"
        return hashlib.md5(key_str.encode()).hexdigest()
