"""
Metrics Tracker — logs every request for the evaluation framework.
Tracks: success rate, retries, failure types, latency.
"""

import json
import time
from datetime import datetime
from collections import defaultdict
from typing import List


class MetricsTracker:
    def __init__(self):
        self.records: List[dict] = []
        self.failure_counts: dict = defaultdict(int)

    def record(
        self,
        prompt: str,
        success: bool,
        retries: int,
        latency: float,
        failure_types: List[str],
    ):
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "prompt_length": len(prompt),
            "prompt_preview": prompt[:80] + ("..." if len(prompt) > 80 else ""),
            "success": success,
            "retries": retries,
            "latency_seconds": latency,
            "failure_types": failure_types,
        }
        self.records.append(entry)
        for ft in failure_types:
            self.failure_counts[ft] += 1

    def summary(self) -> dict:
        if not self.records:
            return {"total_requests": 0, "message": "No requests processed yet"}

        total = len(self.records)
        successes = sum(1 for r in self.records if r["success"])
        avg_latency = sum(r["latency_seconds"] for r in self.records) / total
        avg_retries = sum(r["retries"] for r in self.records) / total

        return {
            "total_requests": total,
            "success_rate": f"{(successes / total) * 100:.1f}%",
            "failure_rate": f"{((total - successes) / total) * 100:.1f}%",
            "avg_latency_seconds": round(avg_latency, 2),
            "avg_retries_per_request": round(avg_retries, 2),
            "top_failure_types": sorted(
                self.failure_counts.items(), key=lambda x: x[1], reverse=True
            )[:5],
            "recent_requests": self.records[-10:],
        }
