"""Agent 3: Pricing Intelligence Agent."""
from __future__ import annotations

from typing import Any, Dict

from app.agents.base import BaseAgent


class PricingIntelligenceAgent(BaseAgent):
    agent_name = "pricing_intelligence_agent"
    role_description = "Interprets calculated price statistics, positioning deltas, and historical price movements."
    system_instruction = (
        "Act as the Pricing Intelligence Agent. Explain price averages, outliers, historical "
        "movements, and positioning opportunities strictly from the provided Pandas/NumPy metrics. "
        "Do NOT perform new arithmetic or invent prices. "
        "Return JSON with keys: summary (str), pricing_observations (list[str]), "
        "opportunities (list[str]), data_warnings (list[str])."
    )

    def has_sufficient_data(self, context: Dict[str, Any]) -> bool:
        return context.get("pricing_summary", {}).get("priced_products", 0) > 0

    def build_fallback_output(self, context: Dict[str, Any]) -> Dict[str, Any]:
        ps = context.get("pricing_summary", {})
        pos = context.get("price_positioning", [])
        hist = context.get("historical_prices", {})

        below = [p for p in pos if p.get("position") == "below_market"]
        above = [p for p in pos if p.get("position") == "above_market"]
        falling = [p for p in hist.get("products", []) if p.get("trend") == "falling"]
        rising = [p for p in hist.get("products", []) if p.get("trend") == "rising"]

        obs = [
            f"Mean price: ${ps['average_price']:.2f} | Median: ${ps['median_price']:.2f} | "
            f"Min: ${ps['min_price']:.2f} | Max: ${ps['max_price']:.2f}.",
            f"Positioning: {len(below)} below-market, {len(above)} above-market product(s).",
            f"Historical trends: {len(falling)} falling, {len(rising)} rising across {hist.get('total_observations', 0)} observation(s).",
        ]
        opps = [
            f"{p['name']}: priced {abs(p['pct_from_avg']):.1f}% below category average (${p['price']:.2f} vs ${p['category_average']:.2f})."
            for p in below[:4]
        ] + [
            f"{p['name']}: priced {p['pct_from_avg']:.1f}% above category average — validate differentiation."
            for p in above[:4]
        ]

        warnings = []
        if ps.get("missing_price_count", 0) > 0:
            warnings.append(f"{ps['missing_price_count']} product(s) excluded due to missing price data.")
        if context.get("demo_product_count", 0) > 0:
            warnings.append("Includes demonstration price observations.")

        return {
            "summary": (
                f"Analyzed {ps['priced_products']} priced product(s) with average price ${ps['average_price']:.2f} "
                f"and spread of ${ps['price_range']:.2f}."
            ),
            "pricing_observations": obs,
            "opportunities": opps or ["No significant price positioning outliers detected in current dataset."],
            "data_warnings": warnings,
        }
