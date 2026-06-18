"""
Praeco Agent — Answer Generator
Generates answers from paid content with proper citation attribution.
"""

import logging
from dataclasses import dataclass, field
from typing import List, Optional

import anthropic
from openai import OpenAI

from app.config import settings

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
class PaidContent:
    url: str
    title: str
    content: str
    amount_paid_usd: float
    tx_hash: Optional[str]
    creator_wallet: str


@dataclass
class Citation:
    index: int
    source_url: str
    source_title: str
    amount_paid_usd: float
    tx_hash: Optional[str]
    creator_wallet: str
    arc_explorer_url: Optional[str] = None


@dataclass
class Answer:
    text: str
    citations: List[Citation]
    total_paid_usd: float
    query: str
    sources_evaluated: int = 0
    sources_paid: int = 0


class AnswerGenerator:
    """
    Generates comprehensive answers from paid content,
    with inline citations and payment attribution.
    """

    def __init__(self):
        self.llm_provider, self.client = _get_llm_client()

    async def generate(
        self,
        query: str,
        paid_contents: List[PaidContent],
        free_snippets: List[dict] = None,
    ) -> Answer:
        """
        Generate an answer using paid content as primary sources.
        Free snippets used as supplementary context.
        """
        if not paid_contents and not free_snippets:
            return self._no_content_answer(query)

        # Build context from paid sources
        paid_context = self._build_paid_context(paid_contents)

        # Add free snippets if available
        free_context = ""
        if free_snippets:
            free_context = "\n\nAdditional context (unpaid):\n"
            for i, snippet in enumerate(free_snippets[:3]):
                free_context += f"\n[Supplementary {i + 1}] {snippet.get('title', '')}\n{snippet.get('snippet', '')[:300]}\n"

        # Generate answer with LLM
        answer_text = await self._call_llm(
            query, paid_context, free_context, paid_contents
        )

        # Build citation list
        citations = [
            Citation(
                index=i + 1,
                source_url=pc.url,
                source_title=pc.title,
                amount_paid_usd=pc.amount_paid_usd,
                tx_hash=pc.tx_hash,
                creator_wallet=pc.creator_wallet,
                arc_explorer_url=self._arc_explorer_url(pc.tx_hash),
            )
            for i, pc in enumerate(paid_contents)
        ]

        total_paid = sum(pc.amount_paid_usd for pc in paid_contents)

        return Answer(
            text=answer_text,
            citations=citations,
            total_paid_usd=total_paid,
            query=query,
            sources_paid=len(paid_contents),
        )

    def _build_paid_context(self, paid_contents: List[PaidContent]) -> str:
        """Format paid content for LLM context."""
        context_parts = []
        for i, pc in enumerate(paid_contents):
            context_parts.append(
                f"[Source {i + 1}: {pc.title}]\n"
                f"URL: {pc.url}\n"
                f"Content:\n{pc.content[:3000]}\n"
            )
        return "\n\n---\n\n".join(context_parts)

    async def _call_llm(
        self,
        query: str,
        paid_context: str,
        free_context: str,
        paid_contents: List[PaidContent],
    ) -> str:
        """Call LLM to generate the final answer."""

        # If no LLM configured, return a demo answer
        if self.llm_provider is None:
            return self._demo_answer(query, paid_contents)

        source_list = "\n".join(
            [f"- [Source {i + 1}]: {pc.url}" for i, pc in enumerate(paid_contents)]
        )

        prompt = f"""You are Praeco, an AI that generates answers while properly crediting paid content sources.

User Question: {query}

PAID SOURCES (you must cite these in your answer with [Source N] notation):
{paid_context}
{free_context}

Instructions:
1. Write a comprehensive, accurate answer to the question
2. For every key claim, cite the source using [Source N] notation
3. Be factual and informative
4. Keep the answer focused (300-500 words)
5. End with "Sources used:" followed by the list

Available sources for citation:
{source_list}

Answer:"""

        try:
            if self.llm_provider == "anthropic":
                message = self.client.messages.create(
                    model=settings.LLM_MODEL,
                    max_tokens=1000,
                    messages=[{"role": "user", "content": prompt}],
                )
                return message.content[0].text
            else:  # deepseek (OpenAI-compatible)
                response = self.client.chat.completions.create(
                    model="deepseek-chat",
                    max_tokens=1000,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.choices[0].message.content

        except Exception as e:
            logger.error(f"LLM answer generation failed: {e}")
            return self._demo_answer(query, paid_contents)

        source_list = "\n".join(
            [f"- [Source {i + 1}]: {pc.url}" for i, pc in enumerate(paid_contents)]
        )

        prompt = f"""You are Praeco, an AI that generates answers while properly crediting paid content sources.

User Question: {query}

PAID SOURCES (you must cite these in your answer with [Source N] notation):
{paid_context}
{free_context}

Instructions:
1. Write a comprehensive, accurate answer to the question
2. For every key claim, cite the source using [Source N] notation
3. Be factual and informative
4. Keep the answer focused (300-500 words)
5. End with "Sources used:" followed by the list

Available sources for citation:
{source_list}

Answer:"""

        try:
            message = self.client.messages.create(
                model=settings.LLM_MODEL,
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}],
            )
            return message.content[0].text

        except Exception as e:
            logger.error(f"LLM answer generation failed: {e}")
            return self._demo_answer(query, paid_contents)

    def _demo_answer(self, query: str, paid_contents: List[PaidContent]) -> str:
        """Fallback demo answer when LLM is not configured."""
        sources = "\n".join(
            [f"  [{i + 1}] {pc.title} ({pc.url})" for i, pc in enumerate(paid_contents)]
        )

        return f"""**Demo Answer** (configure DEEPSEEK_API_KEY or ANTHROPIC_API_KEY for real answers)

This is a demonstration of Praeco's citation economy. For your query "{query}", 
the agent evaluated multiple sources and paid for the most relevant ones.

Real answers are generated by the configured LLM (DeepSeek V4 or Claude claude-sonnet-4-6), synthesizing content from paid sources 
with proper citations. Each citation triggers a micropayment to the original creator.

Paid sources used for this query:
{sources if sources else "  (No paid sources available in demo mode)"}

---
*Configure DEEPSEEK_API_KEY or ANTHROPIC_API_KEY in .env to enable full AI answer generation.*"""

    def _no_content_answer(self, query: str) -> Answer:
        """Return graceful answer when no content was found."""
        return Answer(
            text=(
                f"I wasn't able to find relevant paid sources for your query: '{query}'. "
                "Please try a different question, or check that the source registry has "
                "content matching your topic."
            ),
            citations=[],
            total_paid_usd=0.0,
            query=query,
        )

    @staticmethod
    def _arc_explorer_url(tx_hash: Optional[str]) -> Optional[str]:
        """Generate Arc block explorer URL for a transaction."""
        if not tx_hash:
            return None
        return f"https://explorer.arc.network/tx/{tx_hash}"
