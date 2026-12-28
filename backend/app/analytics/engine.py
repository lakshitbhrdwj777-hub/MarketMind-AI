"""Deterministic Pandas + NumPy analytical engine.

All numerical metrics used by dashboards, reports, and AI agents are computed
here—never delegated to an LLM. Every function gracefully handles empty datasets,
NaN/missing values, and single-record edge cases.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd


def _safe_float(val: Any) -> Optional[float]:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    try:
        f = float(val)
        return None if np.isnan(f) or np.isinf(f) else round(f, 2)
    except (TypeError, ValueError):
        return None


def _normalize_token(text: str) -> str:
    return " ".join(str(text).strip().lower().split())


def compute_pricing_summary(products: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate deterministic pricing statistics using Pandas and NumPy."""
    if not products:
        return {
            "total_products": 0,
            "priced_products": 0,
            "missing_price_count": 0,
            "average_price": None,
            "median_price": None,
            "min_price": None,
            "max_price": None,
            "std_dev": None,
            "price_range": None,
            "lowest_product": None,
            "highest_product": None,
        }

    df = pd.DataFrame(list(products))
    if "latest_price" not in df.columns:
        df["latest_price"] = np.nan

    df["price_num"] = pd.to_numeric(df["latest_price"], errors="coerce")
    valid = df[df["price_num"].notna() & (df["price_num"] > 0)].copy()

    total = int(len(df))
    priced = int(len(valid))
    missing = total - priced

    if priced == 0:
        return {
            "total_products": total,
            "priced_products": 0,
            "missing_price_count": missing,
            "average_price": None,
            "median_price": None,
            "min_price": None,
            "max_price": None,
            "std_dev": None,
            "price_range": None,
            "lowest_product": None,
            "highest_product": None,
        }

    prices = valid["price_num"].to_numpy(dtype=float)
    avg_p = float(np.mean(prices))
    med_p = float(np.median(prices))
    min_p = float(np.min(prices))
    max_p = float(np.max(prices))
    std_p = float(np.std(prices, ddof=0)) if priced > 1 else 0.0

    min_row = valid.loc[valid["price_num"].idxmin()]
    max_row = valid.loc[valid["price_num"].idxmax()]

    return {
        "total_products": total,
        "priced_products": priced,
        "missing_price_count": missing,
        "average_price": round(avg_p, 2),
        "median_price": round(med_p, 2),
        "min_price": round(min_p, 2),
        "max_price": round(max_p, 2),
        "std_dev": round(std_p, 2),
        "price_range": round(max_p - min_p, 2),
        "lowest_product": {
            "id": int(min_row["id"]) if "id" in min_row and pd.notna(min_row["id"]) else None,
            "name": str(min_row.get("name", "")),
            "brand": str(min_row.get("brand_name", "")),
            "price": round(min_p, 2),
        },
        "highest_product": {
            "id": int(max_row["id"]) if "id" in max_row and pd.notna(max_row["id"]) else None,
            "name": str(max_row.get("name", "")),
            "brand": str(max_row.get("brand_name", "")),
            "price": round(max_p, 2),
        },
    }


def compute_price_positioning(
    products: Sequence[Dict[str, Any]],
    threshold_pct: float = 5.0,
) -> List[Dict[str, Any]]:
    """Compare each product's price against its category average price."""
    if not products:
        return []

    df = pd.DataFrame(list(products))
    if "category_name" not in df.columns:
        df["category_name"] = "Uncategorized"
    if "latest_price" not in df.columns:
        df["latest_price"] = np.nan

    df["price_num"] = pd.to_numeric(df["latest_price"], errors="coerce")
    df.loc[df["price_num"] <= 0, "price_num"] = np.nan

    cat_means = df.groupby("category_name")["price_num"].transform("mean")
    df["cat_avg"] = cat_means

    results: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        price = _safe_float(row.get("price_num"))
        cat_avg = _safe_float(row.get("cat_avg"))
        if price is None or cat_avg is None or cat_avg == 0:
            position = "missing_price"
            delta = None
            pct_diff = None
            opportunity = "Add verified price observations to evaluate positioning."
        else:
            delta = round(price - cat_avg, 2)
            pct_diff = round(((price - cat_avg) / cat_avg) * 100.0, 2)
            if pct_diff < -threshold_pct:
                position = "below_market"
                opportunity = (
                    f"Priced {abs(pct_diff):.1f}% below category average; verify margin headroom or value positioning."
                )
            elif pct_diff > threshold_pct:
                position = "above_market"
                opportunity = (
                    f"Priced {pct_diff:.1f}% above category average; requires clear feature differentiation to defend premium."
                )
            else:
                position = "at_market"
                opportunity = "Aligned with category average pricing."

        results.append(
            {
                "product_id": int(row["id"]) if "id" in row and pd.notna(row["id"]) else None,
                "name": str(row.get("name", "")),
                "brand_name": str(row.get("brand_name", "")),
                "category_name": str(row.get("category_name", "Uncategorized")),
                "price": price,
                "category_average": cat_avg,
                "delta_from_avg": delta,
                "pct_from_avg": pct_diff,
                "position": position,
                "opportunity_note": opportunity,
                "is_demo": bool(row.get("is_demo", False)),
            }
        )
    return results


def compute_category_distribution(
    products: Sequence[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Aggregate product count, brand count, pricing, and rating stats per category."""
    if not products:
        return []

    df = pd.DataFrame(list(products))
    if "category_name" not in df.columns:
        df["category_name"] = "Uncategorized"
    if "brand_name" not in df.columns:
        df["brand_name"] = "Unknown"
    df["price_num"] = pd.to_numeric(df.get("latest_price", np.nan), errors="coerce")
    df.loc[df["price_num"] <= 0, "price_num"] = np.nan
    df["rating_num"] = pd.to_numeric(df.get("avg_rating", np.nan), errors="coerce")

    out: List[Dict[str, Any]] = []
    for cat_name, grp in df.groupby("category_name", sort=True):
        valid_prices = grp["price_num"].dropna()
        valid_ratings = grp["rating_num"].dropna()
        out.append(
            {
                "category_name": str(cat_name),
                "category_id": int(grp["category_id"].iloc[0])
                if "category_id" in grp.columns and pd.notna(grp["category_id"].iloc[0])
                else None,
                "product_count": int(len(grp)),
                "brand_count": int(grp["brand_name"].nunique()),
                "average_price": _safe_float(valid_prices.mean()) if len(valid_prices) else None,
                "min_price": _safe_float(valid_prices.min()) if len(valid_prices) else None,
                "max_price": _safe_float(valid_prices.max()) if len(valid_prices) else None,
                "average_rating": _safe_float(valid_ratings.mean()) if len(valid_ratings) else None,
            }
        )
    return sorted(out, key=lambda x: x["product_count"], reverse=True)


def compute_historical_price_analysis(
    observations: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Analyse historical price observations without collapsing past prices."""
    if not observations:
        return {"products": [], "timeline": [], "total_observations": 0}

    df = pd.DataFrame(list(observations))
    df["price_num"] = pd.to_numeric(df.get("price", np.nan), errors="coerce")
    df = df[df["price_num"].notna() & (df["price_num"] > 0)].copy()
    if df.empty:
        return {"products": [], "timeline": [], "total_observations": 0}

    df["obs_dt"] = pd.to_datetime(df["observed_at"], utc=True, errors="coerce")
    df = df[df["obs_dt"].notna()].sort_values("obs_dt")
    df["date_str"] = df["obs_dt"].dt.strftime("%Y-%m-%d")

    per_product: List[Dict[str, Any]] = []
    for prod_id, grp in df.groupby("product_id", sort=True):
        grp = grp.sort_values("obs_dt")
        first_price = float(grp["price_num"].iloc[0])
        latest_price = float(grp["price_num"].iloc[-1])
        change_abs = round(latest_price - first_price, 2)
        change_pct = round(((latest_price - first_price) / first_price) * 100.0, 2) if first_price else 0.0
        obs_count = int(len(grp))

        if obs_count < 2:
            trend = "insufficient_data"
        elif change_pct > 2.0:
            trend = "rising"
        elif change_pct < -2.0:
            trend = "falling"
        else:
            trend = "stable"

        per_product.append(
            {
                "product_id": int(prod_id),
                "product_name": str(grp["product_name"].iloc[0]) if "product_name" in grp.columns else f"Product #{prod_id}",
                "brand_name": str(grp["brand_name"].iloc[0]) if "brand_name" in grp.columns else "",
                "observations": obs_count,
                "first_price": round(first_price, 2),
                "latest_price": round(latest_price, 2),
                "min_price": round(float(grp["price_num"].min()), 2),
                "max_price": round(float(grp["price_num"].max()), 2),
                "volatility_std": round(float(grp["price_num"].std(ddof=0)), 2) if obs_count > 1 else 0.0,
                "change_abs": change_abs,
                "change_pct": change_pct,
                "trend": trend,
            }
        )

    timeline_df = df.groupby("date_str", sort=True)["price_num"].agg(["mean", "min", "max", "count"]).reset_index()
    timeline = [
        {
            "date": str(row["date_str"]),
            "average_price": round(float(row["mean"]), 2),
            "min_price": round(float(row["min"]), 2),
            "max_price": round(float(row["max"]), 2),
            "observation_count": int(row["count"]),
        }
        for _, row in timeline_df.iterrows()
    ]

    return {
        "products": per_product,
        "timeline": timeline,
        "total_observations": int(len(df)),
    }


def _is_feature_present(value: Any) -> bool:
    if value is None:
        return False
    s = str(value).strip().lower()
    return s not in ("", "no", "false", "0", "none", "n/a", "missing", "absent")


def compute_feature_comparison_matrix(
    products: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Build a feature coverage matrix across competing products."""
    if not products:
        return {"features": [], "products": [], "coverage": []}

    feature_display: Dict[str, str] = {}
    product_features: Dict[int, Dict[str, Any]] = {}

    for p in products:
        pid = int(p["id"])
        product_features[pid] = {}
        for attr in p.get("attributes", []):
            if not attr.get("is_feature", True):
                continue
            raw_key = str(attr.get("attr_key", "")).strip()
            if not raw_key:
                continue
            norm = _normalize_token(raw_key)
            feature_display.setdefault(norm, raw_key)
            val = attr.get("attr_value")
            unit = attr.get("unit")
            present = _is_feature_present(val)
            display_val = f"{val} {unit}".strip() if unit and present else str(val)
            product_features[pid][norm] = {"present": present, "value": display_val}

    sorted_keys = sorted(feature_display.keys())
    total_products = len(products)

    coverage: List[Dict[str, Any]] = []
    for norm in sorted_keys:
        present_count = sum(
            1 for p in products if product_features[int(p["id"])].get(norm, {}).get("present", False)
        )
        cov_pct = round((present_count / total_products) * 100.0, 1) if total_products else 0.0
        coverage.append(
            {
                "feature_key": norm,
                "feature_name": feature_display[norm],
                "products_with_feature": present_count,
                "total_products": total_products,
                "coverage_pct": cov_pct,
            }
        )

    matrix_products = [
        {
            "id": int(p["id"]),
            "name": str(p.get("name", "")),
            "brand_name": str(p.get("brand_name", "")),
            "category_name": str(p.get("category_name", "")),
            "latest_price": _safe_float(p.get("latest_price")),
            "features": {
                norm: product_features[int(p["id"])].get(norm, {"present": False, "value": "—"})
                for norm in sorted_keys
            },
        }
        for p in products
    ]

    return {
        "features": [{"key": k, "label": feature_display[k]} for k in sorted_keys],
        "products": matrix_products,
        "coverage": coverage,
    }


def compute_competitor_comparison(
    products: Sequence[Dict[str, Any]],
    brand_ids: Optional[Sequence[int]] = None,
) -> List[Dict[str, Any]]:
    """Aggregate brand/competitor metrics and derive deterministic strengths/weaknesses."""
    if not products:
        return []

    filtered = list(products)
    if brand_ids:
        brand_set = {int(b) for b in brand_ids}
        filtered = [p for p in filtered if int(p.get("brand_id", -1)) in brand_set]
    if not filtered:
        return []

    all_prices = [
        float(p["latest_price"])
        for p in filtered
        if _safe_float(p.get("latest_price")) is not None and float(p["latest_price"]) > 0
    ]
    market_avg_price = float(np.mean(all_prices)) if all_prices else None
    all_ratings = [
        float(p["avg_rating"])
        for p in filtered
        if _safe_float(p.get("avg_rating")) is not None
    ]
    market_avg_rating = float(np.mean(all_ratings)) if all_ratings else None

    df = pd.DataFrame(filtered)
    df["price_num"] = pd.to_numeric(df.get("latest_price", np.nan), errors="coerce")
    df.loc[df["price_num"] <= 0, "price_num"] = np.nan
    df["rating_num"] = pd.to_numeric(df.get("avg_rating", np.nan), errors="coerce")
    df["feat_count"] = [
        sum(1 for a in (p.get("attributes") or []) if a.get("is_feature", True) and _is_feature_present(a.get("attr_value")))
        for p in filtered
    ]
    avg_feat_market = float(df["feat_count"].mean()) if len(df) else 0.0

    results: List[Dict[str, Any]] = []
    for brand_name, grp in df.groupby("brand_name", sort=True):
        valid_p = grp["price_num"].dropna()
        valid_r = grp["rating_num"].dropna()
        avg_p = _safe_float(valid_p.mean()) if len(valid_p) else None
        avg_r = _safe_float(valid_r.mean()) if len(valid_r) else None
        avg_f = round(float(grp["feat_count"].mean()), 2)

        value_score = None
        if avg_p and avg_r and market_avg_price:
            price_ratio = market_avg_price / avg_p
            value_score = round(min(100.0, (avg_r / 5.0) * 60.0 + min(price_ratio, 1.5) * 26.67), 1)

        strengths: List[str] = []
        weaknesses: List[str] = []
        if avg_p is not None and market_avg_price is not None:
            if avg_p < market_avg_price * 0.95:
                strengths.append(f"Competitive pricing below peer average (${avg_p:.2f} vs ${market_avg_price:.2f}).")
            elif avg_p > market_avg_price * 1.1:
                weaknesses.append(f"Higher average price than peers (${avg_p:.2f} vs ${market_avg_price:.2f}).")
        if avg_r is not None and market_avg_rating is not None:
            if avg_r >= market_avg_rating + 0.2:
                strengths.append(f"Above-average customer rating ({avg_r:.2f}/5 vs {market_avg_rating:.2f}/5).")
            elif avg_r <= market_avg_rating - 0.2:
                weaknesses.append(f"Lower customer rating than peers ({avg_r:.2f}/5 vs {market_avg_rating:.2f}/5).")
        if avg_f >= avg_feat_market + 0.5:
            strengths.append(f"Broader listed feature set ({avg_f:.1f} vs {avg_feat_market:.1f} avg features).")
        elif avg_f < avg_feat_market - 0.5:
            weaknesses.append(f"Fewer listed features than peers ({avg_f:.1f} vs {avg_feat_market:.1f} avg features).")

        results.append(
            {
                "brand_id": int(grp["brand_id"].iloc[0]) if "brand_id" in grp.columns else None,
                "brand_name": str(brand_name),
                "product_count": int(len(grp)),
                "categories": sorted({str(c) for c in grp["category_name"].dropna().unique()})
                if "category_name" in grp.columns
                else [],
                "average_price": avg_p,
                "min_price": _safe_float(valid_p.min()) if len(valid_p) else None,
                "max_price": _safe_float(valid_p.max()) if len(valid_p) else None,
                "average_rating": avg_r,
                "avg_feature_count": avg_f,
                "total_reviews": int(sum(int(p.get("review_count", 0)) for p in filtered if p.get("brand_name") == brand_name)),
                "value_score": value_score,
                "strengths": strengths or ["Insufficient comparative delta to highlight standout strength."],
                "weaknesses": weaknesses or ["No statistically notable weakness in current dataset."],
            }
        )
    return sorted(results, key=lambda x: (x["value_score"] or 0), reverse=True)


def compute_review_feedback_frequency(
    reviews: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Count requested features, reported issues, and sentiment distribution."""
    if not reviews:
        return {
            "total_reviews": 0,
            "average_rating": None,
            "sentiment_counts": {"positive": 0, "neutral": 0, "negative": 0},
            "requested_features": [],
            "reported_issues": [],
        }

    req_counter: Counter[str] = Counter()
    req_display: Dict[str, str] = {}
    issue_counter: Counter[str] = Counter()
    issue_display: Dict[str, str] = {}
    sentiment_counts: Counter[str] = Counter()
    ratings: List[float] = []

    for r in reviews:
        rating = _safe_float(r.get("rating"))
        if rating is not None:
            ratings.append(rating)
        sent = str(r.get("sentiment", "neutral")).lower()
        if sent in ("positive", "neutral", "negative"):
            sentiment_counts[sent] += 1
        for feat in r.get("requested_features") or []:
            norm = _normalize_token(feat)
            if norm:
                req_display.setdefault(norm, str(feat).strip())
                req_counter[norm] += 1
        for issue in r.get("reported_issues") or []:
            norm = _normalize_token(issue)
            if norm:
                issue_display.setdefault(norm, str(issue).strip())
                issue_counter[norm] += 1

    return {
        "total_reviews": len(reviews),
        "average_rating": round(float(np.mean(ratings)), 2) if ratings else None,
        "sentiment_counts": {
            "positive": int(sentiment_counts.get("positive", 0)),
            "neutral": int(sentiment_counts.get("neutral", 0)),
            "negative": int(sentiment_counts.get("negative", 0)),
        },
        "requested_features": [
            {"feature": req_display[k], "key": k, "count": int(v)}
            for k, v in req_counter.most_common()
        ],
        "reported_issues": [
            {"issue": issue_display[k], "key": k, "count": int(v)}
            for k, v in issue_counter.most_common()
        ],
    }


def detect_product_gaps(
    products: Sequence[Dict[str, Any]],
    reviews: Sequence[Dict[str, Any]],
    min_request_count: int = 2,
    max_coverage_pct: float = 50.0,
) -> List[Dict[str, Any]]:
    """Evidence-based product gap discovery.

    Does NOT automatically treat every single complaint as a business opportunity.
    Evaluates:
      1. Demand signal (how frequently customers request the feature across reviews).
      2. Competitor coverage (what % of analyzed products already offer it).
      3. Supporting review count & distinct products affected.
      4. Sample sufficiency.
    """
    if not products and not reviews:
        return []

    total_products = len(products)
    total_reviews = len(reviews)

    # Build normalized feature coverage lookup from product attributes
    feature_coverage: Dict[str, int] = Counter()
    feature_labels: Dict[str, str] = {}
    for p in products:
        seen_for_product = set()
        for attr in p.get("attributes", []):
            if not attr.get("is_feature", True):
                continue
            raw_key = str(attr.get("attr_key", "")).strip()
            norm = _normalize_token(raw_key)
            if norm and _is_feature_present(attr.get("attr_value")) and norm not in seen_for_product:
                seen_for_product.add(norm)
                feature_coverage[norm] += 1
                feature_labels.setdefault(norm, raw_key)

    # Aggregate review requests
    req_counts: Counter[str] = Counter()
    req_products: Dict[str, set] = {}
    req_neg_counts: Counter[str] = Counter()
    req_labels: Dict[str, str] = {}

    for r in reviews:
        pid = r.get("product_id")
        is_neg_or_neu = str(r.get("sentiment", "neutral")).lower() in ("negative", "neutral")
        for feat in r.get("requested_features") or []:
            norm = _normalize_token(feat)
            if not norm:
                continue
            req_labels.setdefault(norm, str(feat).strip())
            req_counts[norm] += 1
            req_products.setdefault(norm, set())
            if pid is not None:
                req_products[norm].add(pid)
            if is_neg_or_neu:
                req_neg_counts[norm] += 1

    # Candidate keys: anything requested in reviews OR offered by only a minority of competitors
    all_keys = set(req_counts.keys()) | set(feature_coverage.keys())
    gaps: List[Dict[str, Any]] = []

    for norm in sorted(all_keys):
        requests = int(req_counts.get(norm, 0))
        offered_by = int(feature_coverage.get(norm, 0))
        cov_pct = round((offered_by / total_products) * 100.0, 1) if total_products > 0 else 0.0
        affected_products = len(req_products.get(norm, set()))
        label = req_labels.get(norm) or feature_labels.get(norm) or norm

        # Evidence-weighted score (0-100)
        freq_score = min(requests / max(min_request_count * 2.5, 1.0), 1.0) * 45.0
        gap_score = max(0.0, (100.0 - cov_pct) / 100.0) * 35.0
        breadth_score = min(affected_products / max(min(total_products, 3), 1), 1.0) * 20.0
        evidence_score = round(freq_score + gap_score + breadth_score, 1)

        if requests == 0:
            if total_products >= 2 and cov_pct <= max_coverage_pct and offered_by > 0:
                classification = "feature_differentiator"
                recommendation = (
                    f"Only {offered_by}/{total_products} products ({cov_pct:.1f}%) list '{label}', "
                    "but no customer reviews explicitly requested it yet. Collect more feedback before prioritizing."
                )
            else:
                continue
        elif cov_pct > max_coverage_pct:
            classification = "monitor_only"
            recommendation = (
                f"'{label}' is requested ({requests}x) but already offered by {cov_pct:.1f}% of tracked products; "
                "focus on quality/implementation instead of treating it as a missing feature."
            )
        elif requests < min_request_count:
            classification = "insufficient_evidence"
            recommendation = (
                f"Only {requests} review mention(s) of '{label}'. Too sparse to treat as a validated gap; continue monitoring."
            )
        elif evidence_score >= 65.0:
            classification = "high_opportunity"
            recommendation = (
                f"Strong gap signal: {requests} customer request(s) across {affected_products} product(s), "
                f"while only {offered_by}/{total_products} ({cov_pct:.1f}%) competitors offer '{label}'."
            )
        else:
            classification = "moderate_opportunity"
            recommendation = (
                f"Moderate gap signal: {requests} customer request(s) and {cov_pct:.1f}% competitor coverage for '{label}'."
            )

        missing_count = max(total_products - offered_by, 0)
        gaps.append(
            {
                "feature_key": norm,
                "feature_name": label,
                "customer_request_count": requests,
                "affected_product_count": affected_products,
                "products_offering_feature": offered_by,
                "products_missing_feature": missing_count,
                "total_products_analyzed": total_products,
                "total_reviews_analyzed": total_reviews,
                "competitor_coverage_pct": cov_pct,
                "evidence_score": evidence_score,
                "classification": classification,
                "negative_or_neutral_mentions": int(req_neg_counts.get(norm, 0)),
                "evidence_summary": recommendation,
            }
        )

    order = {
        "high_opportunity": 0,
        "moderate_opportunity": 1,
        "feature_differentiator": 2,
        "monitor_only": 3,
        "insufficient_evidence": 4,
    }
    return sorted(gaps, key=lambda g: (order.get(g["classification"], 9), -g["evidence_score"]))
