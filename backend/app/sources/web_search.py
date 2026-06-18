"""
Praeco Web Search
Fetches candidate sources using Serper API (Google Search).
"""
import logging
from typing import List
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.agent.source_evaluator import RawSource
from app.sources.registry import SourceRegistry

logger = logging.getLogger(__name__)


class WebSearchClient:
    """
    Searches the web for candidate sources.
    Combines Serper API results with known x402-priced sources from registry.
    """

    SERPER_URL = "https://google.serper.dev/search"

    def __init__(self, registry: SourceRegistry = None):
        self.api_key = settings.SERPER_API_KEY
        self.registry = registry or SourceRegistry()
        self._demo_mode = not (self.api_key and not self.api_key.startswith("your-"))

        if self._demo_mode:
            logger.warning("Serper API key not configured — using demo search results")

    async def search(self, query: str, max_results: int = 10) -> List[RawSource]:
        """
        Search for sources relevant to the query.
        
        Priority order:
        1. Registered x402 sources (from our registry)
        2. Google search results (via Serper)
        """
        sources = []

        # 1. Check registry for matching sources
        registry_sources = await self.registry.search(query)
        sources.extend(registry_sources)
        logger.info(f"Found {len(registry_sources)} registry sources for '{query}'")

        # 2. Web search for additional sources
        if self._demo_mode:
            web_sources = self._demo_search_results(query)
        else:
            web_sources = await self._serper_search(query, max_results)

        sources.extend(web_sources)

        # Deduplicate by URL
        seen_urls = set()
        unique_sources = []
        for s in sources:
            if s.url not in seen_urls:
                seen_urls.add(s.url)
                unique_sources.append(s)

        return unique_sources[:max_results]

    async def _serper_search(self, query: str, max_results: int) -> List[RawSource]:
        """Fetch results from Serper API."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    self.SERPER_URL,
                    headers={
                        "X-API-KEY": self.api_key,
                        "Content-Type": "application/json",
                    },
                    json={"q": query, "num": max_results},
                )

                if resp.status_code != 200:
                    logger.error(f"Serper API error: {resp.status_code}")
                    return self._demo_search_results(query)

                data = resp.json()
                sources = []

                for result in data.get("organic", [])[:max_results]:
                    url = result.get("link", "")
                    if not url:
                        continue

                    # Check if this URL is in our registry (has a known price)
                    price = await self.registry.get_price(url) or settings.DEFAULT_CITATION_FEE
                    creator_wallet = await self.registry.get_creator_wallet(url) or settings.AGENT_WALLET_ADDRESS

                    sources.append(RawSource(
                        url=url,
                        title=result.get("title", ""),
                        snippet=result.get("snippet", ""),
                        domain=urlparse(url).netloc,
                        price_usd=price,
                    ))

                return sources

        except Exception as e:
            logger.error(f"Serper search failed: {e}")
            return self._demo_search_results(query)

    def _demo_search_results(self, query: str) -> List[RawSource]:
        """
        Demo search results for when Serper is not configured.
        Returns realistic-looking sources from our registry.
        """
        return [
            RawSource(
                url="https://feeds.rsshub.app/hackernews/best",
                title=f"Hacker News: Discussions on {query}",
                snippet=f"The HN community discusses {query} with insights from engineers and researchers...",
                domain="news.ycombinator.com",
                price_usd=0.001,
            ),
            RawSource(
                url="https://blog.example-creator.com/article-about-ai",
                title=f"Deep Dive: {query}",
                snippet=f"An in-depth analysis of {query}, covering the key concepts and practical applications...",
                domain="blog.example-creator.com",
                price_usd=0.002,
            ),
            RawSource(
                url="https://newsletter.independent-writer.com/issue-42",
                title=f"Weekly Roundup: {query} and Related Topics",
                snippet=f"This week's newsletter covers {query} and explores several related developments...",
                domain="newsletter.independent-writer.com",
                price_usd=0.0015,
            ),
            RawSource(
                url="https://feeds.rsshub.app/medium/tag/ai",
                title=f"Medium: Latest on {query}",
                snippet=f"Curated Medium articles about {query} from top writers in the field...",
                domain="medium.com",
                price_usd=0.001,
            ),
            RawSource(
                url="https://arxiv.org/abs/example-paper",
                title=f"Research Paper: {query} — A Survey",
                snippet=f"We present a comprehensive survey of {query}, reviewing 150+ papers and identifying key trends...",
                domain="arxiv.org",
                price_usd=0.0005,
            ),
        ]
