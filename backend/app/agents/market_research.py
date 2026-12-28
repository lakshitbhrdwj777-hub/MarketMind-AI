"""Agent 1: Market Research Agent."""
from __future__ import annotations

from typing import Any, Dict

from app.agents.base import BaseAgent


class MarketResearchAgent(BaseAgent):
    agent_name = "market_research_agent"
    role_description = "Analyzes product categories, summarizes product/brand landscape, and highlights evidence-backed trends."
    system_instruction = (
        "Act as the Market Research Agent. Summarize the category landscape, brand presence, "
        "price distribution, and demo/data-source warnings using ONLY the supplied JSON metrics. "
        "Return JSON with keys: summary (str), category_highlights (list[str]), "
        "trends (list[str]), data_warnings (list[str])."
    )

    def has_sufficient_data(self, context: Dict[str, Any]) -> bool:
        return bool(context.get("category_distribution") or context.get("pricing_summary", {}).get("total_products", 0) > 0)

    def build_fallback_output(self, context: Dict[str, Any]) -> Dict[str, Any]:
        cats = context.get("category_distribution", [])
        pricing = context.get("pricing_summary", {})
        demo_count = context.get("demo_product_count", 0)
        total = pricing.get("total_products", 0)

        highlights = [
            f"{c['category_name']}: {c['product_count']} product(s) across {c['brand_count']} brand(s)"
            + (f", avg price ${c['average_price']:.2f}" if c.get("average_price") is not None else ", pricing missing")
            for c in cats
        ]
        trends = []
        if cats:
            largest = cats[0]
            trends.append(
                f"Largest tracked segment is '{largest['category_name']}' with {largest['product_count']} product(s)."
            )
        if pricing.get("average_price") is not None:
            trends.append(
                f"Overall tracked mean price is ${pricing['average_price']:.2f} "
                f"(range ${pricing.get('min_price', 0):.2f} – ${pricing.get('max_price', 0):.2f})."
            )
        warnings = []
        if demo_count > 0:
            warnings.append(f"{demo_count} of {total} product(s) are flagged as demonstration data (is_demo=True).")
        if pricing.get("missing_price_count", 0) > 0:
            warnings.append(f"{pricing['missing_price_count']} product(s) lack price observations.")

        return {
            "summary": (
                f"Market snapshot covers {total} product(s) across {len(cats)} category(ies)."
                + (f" Average price is ${pricing['average_price']:.2f}." if pricing.get("average_price") is not None else "")
            ),
            "category_highlights": highlights,
            "trends": trends,
            "data_warnings": warnings,
        }
