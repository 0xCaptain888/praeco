"""
Praeco Agent — Query Planner
Breaks down user queries into search plans with budget allocation.
"""
import logging
from dataclasses import dataclass, field
from typing import List

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class SearchPlan:
    query: str
    search_keywords: List[str]
    max_sources: int = 5
    budget_per_source: float = 0.002
    total_budget: float = 0.01
    query_type: str = "factual"   # factual | analytical | creative


class QueryPlanner:
    """
    Analyzes user queries and creates a structured search + budget plan.
    
    Agent Decision: Budget allocation strategy based on query complexity.
    """

    def __init__(self):
        self.default_budget = settings.DEFAULT_QUERY_BUDGET

    def plan(self, query: str, budget: float = None) -> SearchPlan:
        """
        Create a search plan for a given query.
        
        Autonomously decides:
        - How many sources to fetch (1-5)
        - Budget per source
        - Search keywords to use
        - Query type classification
        """
        if budget is None:
            budget = self.default_budget

        # Classify query type
        query_type = self._classify_query(query)

        # Determine optimal source count
        max_sources = self._decide_source_count(query, query_type)

        # Generate search keywords
        keywords = self._extract_keywords(query)

        # Allocate budget
        budget_per_source = budget / max_sources

        plan = SearchPlan(
            query=query,
            search_keywords=keywords,
            max_sources=max_sources,
            budget_per_source=budget_per_source,
            total_budget=budget,
            query_type=query_type,
        )

        logger.info(
            f"Query plan created: type={query_type}, "
            f"sources={max_sources}, budget_per_source=${budget_per_source:.4f}"
        )

        return plan

    def _classify_query(self, query: str) -> str:
        """Classify query to optimize search strategy."""
        query_lower = query.lower()

        # Factual queries need authoritative sources
        factual_signals = [
            "what is", "who is", "when did", "how many",
            "define", "explain", "what are"
        ]

        # Analytical queries benefit from multiple perspectives
        analytical_signals = [
            "why", "how does", "compare", "difference", "pros and cons",
            "best way", "should i", "analyze", "evaluate"
        ]

        for signal in analytical_signals:
            if signal in query_lower:
                return "analytical"

        for signal in factual_signals:
            if signal in query_lower:
                return "factual"

        return "general"

    def _decide_source_count(self, query: str, query_type: str) -> int:
        """
        Agent Decision: How many sources are worth fetching?
        
        Simple queries → 2-3 sources (save budget)
        Complex queries → 4-5 sources (need multiple perspectives)
        """
        word_count = len(query.split())

        if query_type == "analytical" or word_count > 15:
            return 5
        elif query_type == "factual" or word_count < 8:
            return 2
        else:
            return 3

    def _extract_keywords(self, query: str) -> List[str]:
        """
        Extract search keywords from query.
        Returns primary keyword + 1-2 alternatives.
        """
        # Primary: use query as-is
        keywords = [query]

        # Add a more specific variant
        if len(query.split()) > 5:
            # Use first 5 words as a focused search
            short = " ".join(query.split()[:5])
            keywords.append(short)

        return keywords
