import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_WEIGHTS: Dict[str, float] = {
    "cost": 0.25,
    "delivery": 0.25,
    "quality": 0.25,
    "lead_time": 0.15,
    "compliance": 0.10,
}


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def score_vendor(
    row: Dict[str, Any],
    max_price: float = 250.0,
    weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    w = weights or DEFAULT_WEIGHTS

    unit_price = _to_float(row.get("unit_price"), max_price)
    otd = _to_float(row.get("on_time_delivery_pct"), 0.0)
    defect_rate = _to_float(row.get("defect_rate_pct"), 100.0)
    lead_time_days = _to_float(row.get("lead_time_days"), 90.0)
    iso_certified = _to_bool(row.get("iso_certified"))
    financial_ok = _to_bool(row.get("financial_health_ok"))
    single_source = _to_bool(row.get("single_source"))

    cost_score = max(0.0, min(100.0, (1.0 - (unit_price / max(max_price, 1.0))) * 100.0))
    delivery_score = max(0.0, min(100.0, otd))
    quality_score = max(0.0, min(100.0, 100.0 - defect_rate * 10.0))
    lead_time_score = max(0.0, min(100.0, (1.0 - min(lead_time_days, 120.0) / 120.0) * 100.0))

    compliance_score = 100.0
    risk_flags: List[str] = []

    if not iso_certified:
        compliance_score -= 30.0
        risk_flags.append("MISSING_ISO_CERTIFICATION")
    if otd < 85.0:
        compliance_score -= 10.0
        risk_flags.append("LOW_ON_TIME_DELIVERY")
    if defect_rate > 3.0:
        compliance_score -= 15.0
        risk_flags.append("HIGH_DEFECT_RATE")
    if not financial_ok:
        compliance_score -= 20.0
        risk_flags.append("FINANCIAL_HEALTH_REVIEW")
    if single_source and lead_time_days >= 60.0:
        compliance_score -= 15.0
        risk_flags.append("LONG_LEAD_TIME_SINGLE_SOURCE_RISK")

    compliance_score = max(0.0, min(100.0, compliance_score))

    total_score = (
        cost_score * w.get("cost", 0.0)
        + delivery_score * w.get("delivery", 0.0)
        + quality_score * w.get("quality", 0.0)
        + lead_time_score * w.get("lead_time", 0.0)
        + compliance_score * w.get("compliance", 0.0)
    )

    if total_score >= 80.0 and not risk_flags:
        recommendation = "Approved / Primary"
    elif total_score >= 65.0:
        recommendation = "Conditional / Dual-Source"
    else:
        recommendation = "Hold / Audit Required"

    return {
        "vendor_id": str(row.get("vendor_id", "")),
        "vendor_name": str(row.get("vendor_name", "")),
        "category": str(row.get("category", "")),
        "total_score": round(total_score, 2),
        "recommendation": recommendation,
        "risk_flags": risk_flags,
        "breakdown": {
            "cost_score": round(cost_score, 2),
            "delivery_score": round(delivery_score, 2),
            "quality_score": round(quality_score, 2),
            "lead_time_score": round(lead_time_score, 2),
            "compliance_score": round(compliance_score, 2),
        },
    }


def score_csv(csv_path: Path) -> List[Dict[str, Any]]:
    with csv_path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    results = [score_vendor(r) for r in rows]
    results.sort(key=lambda item: item["total_score"], reverse=True)
    return results


if __name__ == "__main__":
    sample_path = Path(__file__).resolve().parent.parent / "data" / "sample_vendors.csv"
    print(json.dumps(score_csv(sample_path), indent=2))
