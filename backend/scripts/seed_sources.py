#!/usr/bin/env python3
"""
Praeco Setup — Source Registry Seeder
Populates the registry with initial RSSHub feeds and creator sources.

Run: python scripts/seed_sources.py
"""
import asyncio
import sys
import os
import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

# Pre-defined creator wallet mappings
# In production, these would be the actual creator wallets
# For hackathon demo, use placeholder addresses

SEED_SOURCES = [
    {
        "url": "https://hnrss.org/best",
        "title": "Hacker News Best",
        "description": "Best posts from Hacker News - technology, startups, science",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_1", "0x742d35Cc6634C0532925a3b8D4C9C5e5A8f8b36a"),
        "price_usd": 0.001,
        "feed_type": "rsshub",
    },
    {
        "url": "https://feeds.rsshub.app/hackernews/best",
        "title": "Hacker News via RSSHub",
        "description": "HN Best stories served via RSSHub",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_1", "0x742d35Cc6634C0532925a3b8D4C9C5e5A8f8b36a"),
        "price_usd": 0.001,
        "feed_type": "rsshub",
    },
    {
        "url": "https://rss.beehiiv.com/feeds/example-newsletter.xml",
        "title": "Example Beehiiv Newsletter",
        "description": "Independent creator newsletter on tech and AI",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_2", "0x8f2b6e3C4D5e6f7a8b9c0d1e2f3a4b5c6d7e8f9"),
        "price_usd": 0.002,
        "feed_type": "ghost",
    },
    {
        "url": "https://blog.pragmaticengineer.com/rss",
        "title": "The Pragmatic Engineer",
        "description": "Deep dives into tech and engineering",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_2", "0x8f2b6e3C4D5e6f7a8b9c0d1e2f3a4b5c6d7e8f9"),
        "price_usd": 0.003,
        "feed_type": "ghost",
    },
    {
        "url": "https://www.lesswrong.com/feed.xml",
        "title": "LessWrong",
        "description": "AI alignment, rationality, and epistemics",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_3", "0x9a3c5e7F8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3"),
        "price_usd": 0.001,
        "feed_type": "custom",
    },
    {
        "url": "https://simonwillison.net/atom/everything/",
        "title": "Simon Willison's Weblog",
        "description": "Django creator - AI, Python, web development",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_3", "0x9a3c5e7F8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3"),
        "price_usd": 0.002,
        "feed_type": "custom",
    },
    {
        "url": "https://feeds.rsshub.app/medium/tag/artificial-intelligence",
        "title": "Medium — AI",
        "description": "Latest AI articles on Medium",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_4", "0x1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b"),
        "price_usd": 0.001,
        "feed_type": "rsshub",
    },
    {
        "url": "https://feeds.rsshub.app/medium/tag/web3",
        "title": "Medium — Web3",
        "description": "Latest Web3 articles on Medium",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_4", "0x1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b"),
        "price_usd": 0.001,
        "feed_type": "rsshub",
    },
    {
        "url": "https://feeds.rsshub.app/medium/tag/startup",
        "title": "Medium — Startups",
        "description": "Startup and entrepreneurship articles on Medium",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_5", "0x2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c"),
        "price_usd": 0.001,
        "feed_type": "rsshub",
    },
    {
        "url": "https://feeds.feedburner.com/paulgraham/articles",
        "title": "Paul Graham Essays",
        "description": "Essays on startups, technology, and life",
        "creator_wallet": os.getenv("DEMO_CREATOR_WALLET_5", "0x2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c"),
        "price_usd": 0.002,
        "feed_type": "custom",
    },
]


async def verify_feed(url: str) -> bool:
    """Check if a feed URL is accessible."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url, follow_redirects=True)
            return resp.status_code == 200
    except Exception:
        return False


async def seed_sources():
    """Seed the source registry via API."""
    
    api_base = os.getenv("API_BASE", "http://localhost:8000")
    
    print("🌱 Praeco Source Registry Seeder")
    print("=" * 50)
    print(f"   API: {api_base}")
    print(f"   Sources to seed: {len(SEED_SOURCES)}")
    print()

    # Check if API is running
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{api_base}/health")
            if resp.status_code != 200:
                print(f"❌ API not reachable at {api_base}")
                print("   Start the backend first: uvicorn app.main:app --reload")
                return
    except Exception:
        print(f"⚠️  API not running at {api_base}")
        print("   Seeding registry in standalone mode...")
        print("   Sources will be loaded from registry.py on startup.")
        print()
        _print_summary()
        return

    success_count = 0
    fail_count = 0

    for source in SEED_SOURCES:
        url = source["url"]
        print(f"📡 Registering: {source['title']}")
        print(f"   URL: {url}")
        
        # Check feed accessibility
        is_accessible = await verify_feed(url)
        status_icon = "✅" if is_accessible else "⚠️"
        print(f"   Feed status: {status_icon} {'accessible' if is_accessible else 'not accessible (registering anyway)'}")

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{api_base}/api/sources",
                    json={
                        "url": url,
                        "creator_wallet": source["creator_wallet"],
                        "price_usd": source["price_usd"],
                        "title": source["title"],
                        "description": source["description"],
                        "feed_type": source["feed_type"],
                    }
                )

                if resp.status_code in (200, 201):
                    print(f"   💰 Price: ${source['price_usd']:.4f}/citation")
                    print(f"   👛 Wallet: {source['creator_wallet'][:12]}...")
                    print(f"   ✅ Registered!")
                    success_count += 1
                else:
                    print(f"   ❌ Failed: {resp.status_code} {resp.text[:100]}")
                    fail_count += 1

        except Exception as e:
            print(f"   ❌ Error: {e}")
            fail_count += 1

        print()

    print("=" * 50)
    print(f"✅ Registered: {success_count}/{len(SEED_SOURCES)} sources")
    if fail_count:
        print(f"⚠️  Failed: {fail_count} sources")
    
    _print_summary()


def _print_summary():
    print()
    print("📊 Registered Sources Summary:")
    for s in SEED_SOURCES:
        print(f"   • {s['title']:<35} ${s['price_usd']:.4f}/citation")
    print()
    print("🚀 Ready! Users can now query Praeco and creators will earn.")
    print("   Next: uvicorn app.main:app --reload")


if __name__ == "__main__":
    asyncio.run(seed_sources())
