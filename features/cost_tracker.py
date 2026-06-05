"""Cost tracker — real-time token usage and API cost estimation."""
import threading
from datetime import datetime, date
from collections import defaultdict

# Claude API pricing (per million tokens, as of 2026)
PRICING = {
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "claude-opus-4-6":   {"input": 15.00, "output": 75.00},
    "claude-haiku-4-5-20251001": {"input": 0.25, "output": 1.25},
}


class CostTracker:
    def __init__(self):
        self._lock = threading.Lock()
        self._records = []  # list of {date, model, input_tokens, output_tokens, feature, cost}
        self._session_start = datetime.utcnow()

    def record(self, model: str, input_tokens: int, output_tokens: int, feature: str = ""):
        pricing = PRICING.get(model, {"input": 3.00, "output": 15.00})
        cost = (input_tokens * pricing["input"] + output_tokens * pricing["output"]) / 1_000_000

        with self._lock:
            self._records.append({
                "date": str(date.today()),
                "model": model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
                "feature": feature,
                "cost_usd": round(cost, 6),
                "timestamp": datetime.utcnow().isoformat(),
            })

    def summary(self) -> dict:
        today = str(date.today())
        with self._lock:
            records = list(self._records)

        total_cost = sum(r["cost_usd"] for r in records)
        today_cost = sum(r["cost_usd"] for r in records if r["date"] == today)
        total_tokens = sum(r["total_tokens"] for r in records)
        today_tokens = sum(r["total_tokens"] for r in records if r["date"] == today)

        by_feature = defaultdict(float)
        for r in records:
            by_feature[r["feature"]] += r["cost_usd"]

        by_model = defaultdict(float)
        for r in records:
            by_model[r["model"]] += r["cost_usd"]

        return {
            "total_cost_usd": round(total_cost, 4),
            "today_cost_usd": round(today_cost, 4),
            "total_tokens": total_tokens,
            "today_tokens": today_tokens,
            "by_feature": dict(sorted(by_feature.items(), key=lambda x: x[1], reverse=True)),
            "by_model": dict(by_model),
            "session_started": self._session_start.isoformat(),
            "total_requests": len(records),
        }

    def recent(self, limit: int = 20) -> list:
        with self._lock:
            return list(reversed(self._records[-limit:]))
