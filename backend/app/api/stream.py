"""
Praeco API — Stream Endpoint
GET /api/query/{id}/stream — real-time Agent decision feed (SSE)
"""
import json
import asyncio
import logging
from datetime import datetime
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.database import get_db, Query, Payment, AgentDecision
from app.agent.query_planner import QueryPlanner
from app.agent.source_evaluator import SourceEvaluator
from app.agent.answer_generator import AnswerGenerator
from app.payment.circle_client import CircleGatewayClient
from app.sources.web_search import WebSearchClient
from app.sources.registry import get_registry
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


def sse_event(event_type: str, data: dict) -> str:
    """Format a Server-Sent Event."""
    payload = json.dumps({"type": event_type, **data})
    return f"data: {payload}\n\n"


@router.get("/query/{query_id}/stream")
async def stream_query(query_id: str, db: AsyncSession = Depends(get_db)):
    """
    Real-time stream of Agent decisions for a query.
    
    Events:
    - started: Query processing began
    - searching: Web search started
    - source_found: A candidate source was found
    - evaluating: Agent is evaluating a source
    - decision: Agent made a pay/skip/cache decision
    - paying: Payment is being executed
    - payment_confirmed: Payment successful
    - answer_chunk: Part of the answer text
    - done: Query complete
    - error: Something went wrong
    """
    async def generate():
        try:
            yield sse_event("started", {
                "query_id": query_id,
                "timestamp": datetime.utcnow().isoformat(),
            })

            # Look up query
            result = await db.execute(
                select(Query).where(Query.id == query_id)
            )
            db_query = result.scalar_one_or_none()

            if not db_query:
                yield sse_event("error", {"message": f"Query {query_id} not found"})
                return

            query_text = db_query.query_text
            budget = db_query.budget_usd

            yield sse_event("searching", {
                "query": query_text,
                "budget": budget,
                "message": f"Searching for sources on: {query_text[:50]}...",
            })
            await asyncio.sleep(0.2)

            # Planning
            planner = QueryPlanner()
            plan = planner.plan(query_text, budget)

            yield sse_event("plan", {
                "max_sources": plan.max_sources,
                "budget_per_source": plan.budget_per_source,
                "query_type": plan.query_type,
                "message": f"Plan: search {plan.max_sources} sources, ${plan.budget_per_source:.4f} each",
            })
            await asyncio.sleep(0.3)

            # Search
            registry = get_registry()
            search_client = WebSearchClient(registry)
            candidate_sources = await search_client.search(query_text, plan.max_sources * 2)

            for source in candidate_sources[:plan.max_sources]:
                yield sse_event("source_found", {
                    "url": source.url,
                    "title": source.title,
                    "domain": source.domain,
                    "price_usd": source.price_usd,
                    "snippet": source.snippet[:150],
                })
                await asyncio.sleep(0.1)

            await asyncio.sleep(0.3)

            # Evaluate sources
            evaluator = SourceEvaluator()
            evaluated = await evaluator.evaluate(
                candidate_sources[:plan.max_sources * 2],
                query_text,
                plan,
            )

            for ev in evaluated:
                yield sse_event("decision", {
                    "url": ev.source.url,
                    "domain": ev.source.domain,
                    "decision": ev.decision,
                    "relevance_score": ev.relevance_score,
                    "price_usd": ev.source.price_usd,
                    "reasoning": ev.reasoning,
                })
                await asyncio.sleep(0.15)

            # Pay for sources
            circle = CircleGatewayClient()
            paid_contents = []

            for ev in evaluated:
                if ev.decision == "pay":
                    yield sse_event("paying", {
                        "url": ev.source.url,
                        "amount_usd": ev.source.price_usd,
                        "message": f"Paying ${ev.source.price_usd:.4f} for {ev.source.domain}...",
                    })
                    await asyncio.sleep(0.4)  # Simulate payment time

                    creator_wallet = await registry.get_creator_wallet(ev.source.url) or settings.AGENT_WALLET_ADDRESS
                    paid = await circle.pay_and_fetch(
                        url=ev.source.url,
                        expected_price_usd=ev.source.price_usd,
                        creator_wallet=creator_wallet,
                    )

                    if paid:
                        paid_contents.append(paid)
                        yield sse_event("payment_confirmed", {
                            "url": ev.source.url,
                            "amount_usd": paid.amount_paid_usd,
                            "tx_hash": paid.tx_hash,
                            "creator_wallet": paid.creator_wallet,
                            "arc_explorer_url": f"https://explorer.arc.network/tx/{paid.tx_hash}" if paid.tx_hash else None,
                            "message": f"✅ Paid ${paid.amount_paid_usd:.4f} → {paid.creator_wallet[:10]}...",
                        })
                        await asyncio.sleep(0.2)

                elif ev.decision == "cache":
                    yield sse_event("cache_hit", {
                        "url": ev.source.url,
                        "message": f"Using cached content for {ev.source.domain} (no charge)",
                    })

            # Generate answer
            yield sse_event("generating", {
                "paid_sources": len(paid_contents),
                "message": f"Generating answer from {len(paid_contents)} paid sources...",
            })
            await asyncio.sleep(0.5)

            answer_gen = AnswerGenerator()
            answer = await answer_gen.generate(
                query=query_text,
                paid_contents=paid_contents,
            )

            # Stream answer in chunks
            words = answer.text.split()
            chunk_size = 8
            for i in range(0, len(words), chunk_size):
                chunk = " ".join(words[i:i+chunk_size])
                yield sse_event("answer_chunk", {"text": chunk + " "})
                await asyncio.sleep(0.05)

            # Final summary
            yield sse_event("done", {
                "query_id": query_id,
                "total_paid_usd": answer.total_paid_usd,
                "sources_paid": answer.sources_paid,
                "citation_count": len(answer.citations),
                "citations": [
                    {
                        "index": c.index,
                        "url": c.source_url,
                        "amount": c.amount_paid_usd,
                        "tx_hash": c.tx_hash,
                    }
                    for c in answer.citations
                ],
                "message": f"Done. Paid ${answer.total_paid_usd:.4f} to {answer.sources_paid} creators.",
            })

        except Exception as e:
            logger.error(f"Stream error for {query_id}: {e}", exc_info=True)
            yield sse_event("error", {"message": str(e)})

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
