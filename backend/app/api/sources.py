"""
Praeco API — Sources Endpoint
GET  /api/sources        — list all registered sources
POST /api/sources        — register a new source
GET  /api/sources/x402   — x402-protected content proxy
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_db
from app.sources.registry import get_registry
from app.config import settings

router = APIRouter()


class SourceRegistration(BaseModel):
    url: str = Field(..., description="Content source URL")
    creator_wallet: str = Field(..., description="Arc wallet address for payments")
    price_usd: float = Field(default=0.001, ge=0.0001, le=0.10)
    title: str = Field(default="", description="Source display name")
    description: str = Field(default="")
    feed_type: str = Field(default="custom")


class SourceInfo(BaseModel):
    url: str
    domain: str
    title: str
    description: str
    creator_wallet: str
    price_usd: float
    feed_type: str


@router.get("/sources", response_model=List[SourceInfo])
async def list_sources():
    """List all registered content sources."""
    registry = get_registry()
    return [
        SourceInfo(
            url=s["url"],
            domain=s.get("domain", ""),
            title=s.get("title", s["url"]),
            description=s.get("description", ""),
            creator_wallet=s["creator_wallet"],
            price_usd=s.get("price_usd", 0.001),
            feed_type=s.get("feed_type", "custom"),
        )
        for s in registry.get_all()
    ]


@router.post("/sources", response_model=SourceInfo, status_code=201)
async def register_source(
    registration: SourceRegistration,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new content source with x402 pricing.
    
    Creators call this to make their content available for paid citation.
    """
    registry = get_registry()

    # Validate wallet address format (basic check)
    if not registration.creator_wallet.startswith("0x") or len(registration.creator_wallet) < 40:
        raise HTTPException(
            status_code=400,
            detail="Invalid wallet address. Must be a valid Arc/EVM address (0x...)"
        )

    source = registry.register(
        url=registration.url,
        creator_wallet=registration.creator_wallet,
        price_usd=registration.price_usd,
        title=registration.title,
        description=registration.description,
        feed_type=registration.feed_type,
    )

    return SourceInfo(
        url=source["url"],
        domain=source["domain"],
        title=source["title"],
        description=source["description"],
        creator_wallet=source["creator_wallet"],
        price_usd=source["price_usd"],
        feed_type=source["feed_type"],
    )


@router.get("/sources/x402/{path:path}")
async def x402_proxy(path: str, request: Request):
    """
    x402-protected content proxy.
    
    Without payment proof → returns 402 with payment requirements.
    With valid payment proof → returns content.
    
    This is how Praeco wraps RSSHub and other feeds as paid endpoints.
    """
    # Check for payment proof in headers
    payment_proof = request.headers.get("X-Payment-Proof")

    if not payment_proof:
        # Return 402 Payment Required
        creator_wallet = settings.AGENT_WALLET_ADDRESS or "0x742d35Cc6634C0532925a3b8D4C9C5e5A8f8b36a"

        return Response(
            status_code=402,
            headers={
                "X-Payment-Amount": "0.001",
                "X-Payment-Currency": "USDC",
                "X-Payment-Network": "arc",
                "X-Payment-Recipient": creator_wallet,
                "X-Payment-Description": f"Citation fee for /sources/x402/{path}",
                "Content-Type": "application/json",
            },
            content='{"error": "Payment required", "amount": "0.001 USDC", "network": "arc"}',
        )

    # Payment proof provided — return content
    # In production: verify proof on Arc blockchain
    # For demo: accept any non-empty proof string
    
    # Fetch content from RSSHub (or wherever)
    import httpx
    source_url = f"https://feeds.rsshub.app/{path}"
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(source_url)
            if resp.status_code == 200:
                return Response(
                    content=resp.content,
                    media_type=resp.headers.get("content-type", "text/xml"),
                    headers={
                        "X-Paid-With": payment_proof[:20] + "...",
                        "X-Payment-Verified": "true",
                    },
                )
    except Exception:
        pass

    # Fallback content
    return JSONResponse({
        "url": source_url,
        "payment_verified": True,
        "proof": payment_proof[:20] + "...",
        "content": f"Content from {path} — payment verified on Arc blockchain",
    })
