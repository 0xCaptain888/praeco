"""
Praeco Source Registry
Manages known content sources with x402 pricing and creator wallet mappings.
"""
import logging
from typing import List, Optional
from urllib.parse import urlparse

from app.agent.source_evaluator import RawSource
from app.config import settings

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
# Pre-seeded sources (RSSHub feeds + popular creator platforms)
# These are the "supply side" sources that have x402 pricing.
# ─────────────────────────────────────────────────────────────

SEED_SOURCES = [
    {
        "url": "https://feeds.rsshub.app/hackernews/best",
        "domain": "news.ycombinator.com",
        "title": "Hacker News Best",
        "description": "Best posts from Hacker News",
        "creator_wallet": "0x742d35Cc6634C0532925a3b8D4C9C5e5A8f8b36a",  # Placeholder
        "price_usd": 0.001,
        "feed_type": "rsshub",
    },
    {
        "url": "https://feeds.rsshub.app/medium/tag/artificial-intelligence",
        "domain": "medium.com",
        "title": "Medium — Artificial Intelligence",
        "description": "Latest AI articles from Medium",
        "creator_wallet": "0x8f2b6e3C4D5e6f7a8b9c0d1e2f3a4b5c6d7e8f9",  # Placeholder
        "price_usd": 0.001,
        "feed_type": "rsshub",
    },
    {
        "url": "https://feeds.rsshub.app/medium/tag/blockchain",
        "domain": "medium.com",
        "title": "Medium — Blockchain",
        "description": "Latest blockchain articles from Medium",
        "creator_wallet": "0x9a3c5e7F8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3",  # Placeholder
        "price_usd": 0.001,
        "feed_type": "rsshub",
    },
    {
        "url": "https://feeds.rsshub.app/rsshub/description",
        "domain": "rsshub.app",
        "title": "RSSHub Updates",
        "description": "RSSHub project updates",
        "creator_wallet": "0x1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b",  # Placeholder
        "price_usd": 0.0005,
        "feed_type": "rsshub",
    },
    {
        "url": "https://hnrss.org/best",
        "domain": "news.ycombinator.com",
        "title": "HN Best Stories",
        "description": "Hacker News best stories RSS",
        "creator_wallet": "0x2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c",  # Placeholder
        "price_usd": 0.001,
        "feed_type": "rsshub",
    },
    {
        "url": "https://blog.andrewchen.com/feed/",
        "domain": "andrewchen.com",
        "title": "Andrew Chen's Blog",
        "description": "Essays on growth, metrics, and consumer tech",
        "creator_wallet": "0x3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d",  # Placeholder
        "price_usd": 0.002,
        "feed_type": "custom",
    },
    {
        "url": "https://stratechery.com/feed/",
        "domain": "stratechery.com",
        "title": "Stratechery by Ben Thompson",
        "description": "Daily analysis of tech and media",
        "creator_wallet": "0x4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e",  # Placeholder
        "price_usd": 0.003,
        "feed_type": "custom",
    },
    {
        "url": "https://www.lesswrong.com/feed.xml",
        "domain": "lesswrong.com",
        "title": "LessWrong",
        "description": "Rationality and AI alignment community",
        "creator_wallet": "0x5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f",  # Placeholder
        "price_usd": 0.001,
        "feed_type": "custom",
    },
]


class SourceRegistry:
    """
    In-memory + DB registry of known content sources with pricing.
    
    On startup, seeded with RSSHub feeds and popular creator blogs.
    New sources can be registered via API.
    """

    def __init__(self):
        # In-memory cache: url → source info
        self._sources: dict = {}
        self._domain_map: dict = {}  # domain → default price/wallet
        self._seed()

    def _seed(self):
        """Populate registry with initial sources."""
        for source in SEED_SOURCES:
            self._sources[source["url"]] = source
            # Also index by domain for fuzzy matching
            domain = source["domain"]
            if domain not in self._domain_map:
                self._domain_map[domain] = source

        logger.info(f"Source registry seeded with {len(self._sources)} sources")

    async def search(self, query: str) -> List[RawSource]:
        """
        Return registry sources that might be relevant to a query.
        Simple keyword matching for MVP.
        """
        query_lower = query.lower()
        relevant = []

        for url, info in self._sources.items():
            # Check if query terms appear in source metadata
            source_text = f"{info.get('title', '')} {info.get('description', '')}".lower()
            
            # Simple relevance: any word overlap
            query_words = set(query_lower.split())
            source_words = set(source_text.split())
            
            if query_words & source_words or len(query_words) == 0:
                relevant.append(RawSource(
                    url=url,
                    title=info.get("title", url),
                    snippet=info.get("description", ""),
                    domain=info.get("domain", urlparse(url).netloc),
                    price_usd=info.get("price_usd", settings.DEFAULT_CITATION_FEE),
                ))

        # Return max 5 registry sources
        return relevant[:5]

    async def get_price(self, url: str) -> Optional[float]:
        """Get citation price for a URL."""
        # Exact URL match
        if url in self._sources:
            return self._sources[url].get("price_usd")

        # Domain match
        domain = urlparse(url).netloc
        if domain in self._domain_map:
            return self._domain_map[domain].get("price_usd")

        return None

    async def get_creator_wallet(self, url: str) -> Optional[str]:
        """Get creator wallet for a URL."""
        if url in self._sources:
            return self._sources[url].get("creator_wallet")

        domain = urlparse(url).netloc
        if domain in self._domain_map:
            return self._domain_map[domain].get("creator_wallet")

        return None

    def register(
        self,
        url: str,
        creator_wallet: str,
        price_usd: float = None,
        title: str = "",
        description: str = "",
        feed_type: str = "custom",
    ) -> dict:
        """Register a new source."""
        price = price_usd or settings.DEFAULT_CITATION_FEE
        domain = urlparse(url).netloc

        source = {
            "url": url,
            "domain": domain,
            "title": title or domain,
            "description": description,
            "creator_wallet": creator_wallet,
            "price_usd": price,
            "feed_type": feed_type,
        }

        self._sources[url] = source
        if domain not in self._domain_map:
            self._domain_map[domain] = source

        logger.info(f"Registered source: {url} → {creator_wallet[:10]}... @ ${price:.4f}")
        return source

    def get_all(self) -> List[dict]:
        """Return all registered sources."""
        return list(self._sources.values())

    def count(self) -> int:
        return len(self._sources)


# Singleton instance
_registry_instance: Optional[SourceRegistry] = None


def get_registry() -> SourceRegistry:
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = SourceRegistry()
    return _registry_instance
