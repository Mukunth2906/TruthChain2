"""Metrics store for TruthChain nodes."""
import json
import os
import threading
import time
from collections import Counter
from datetime import datetime
from typing import Any, Dict, List


class MetricsStore:
    def __init__(self, path: str):
        self.path = path
        self.lock = threading.Lock()
        self.data: Dict[str, Any] = {
            "block_creation_time": [],   # [{block_index, duration_ms}]
            "network_delay": [],         # [{block_index, delay_ms}]
            "mined_timestamps": [],      # [epoch_seconds]
            "scalability": {},           # { "1": {total_ms, count}, ... }
        }
        self._load()

    def _load(self) -> None:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    self.data.update(loaded)
                    self.data.setdefault("block_creation_time", [])
                    self.data.setdefault("network_delay", [])
                    self.data.setdefault("mined_timestamps", [])
                    self.data.setdefault("scalability", {})
            except Exception:
                pass

    def _save(self) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
        os.replace(tmp, self.path)

    def append_block_time(self, block_index: int, duration_ms: float) -> None:
        with self.lock:
            self.data["block_creation_time"].append(
                {"block_index": block_index, "duration_ms": round(duration_ms, 3)}
            )
            self.data["mined_timestamps"].append(time.time())
            self._save()

    def append_network_delay(self, block_index: int, delay_ms: float) -> None:
        with self.lock:
            self.data["network_delay"].append(
                {"block_index": block_index, "delay_ms": round(delay_ms, 3)}
            )
            self._save()

    def append_scalability(self, peer_count: int, duration_ms: float) -> None:
        with self.lock:
            key = str(peer_count)
            bucket = self.data["scalability"].get(key, {"total_ms": 0.0, "count": 0})
            bucket["total_ms"] += float(duration_ms)
            bucket["count"] += 1
            self.data["scalability"][key] = bucket
            self._save()

    def _throughput(self) -> List[Dict[str, Any]]:
        buckets: Counter = Counter()
        for ts in self.data.get("mined_timestamps", []):
            minute = datetime.utcfromtimestamp(ts).strftime("%Y-%m-%dT%H:%M")
            buckets[minute] += 1
        return [{"minute": k, "blocks": v} for k, v in sorted(buckets.items())]

    def _scalability_avg(self) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for k, v in self.data.get("scalability", {}).items():
            cnt = v.get("count", 0)
            total = v.get("total_ms", 0.0)
            out[k] = round(total / cnt, 3) if cnt else 0.0
        return out

    def get_metrics(self) -> Dict[str, Any]:
        with self.lock:
            block_times = list(self.data["block_creation_time"])
            delays = list(self.data["network_delay"])
            throughput = self._throughput()
            scalability = self._scalability_avg()

        avg_block = (
            round(sum(b["duration_ms"] for b in block_times) / len(block_times), 3)
            if block_times else 0.0
        )
        avg_delay = (
            round(sum(d["delay_ms"] for d in delays) / len(delays), 3)
            if delays else 0.0
        )
        current_tp = throughput[-1]["blocks"] if throughput else 0
        return {
            "block_creation_time": block_times,
            "network_delay": delays,
            "throughput": throughput,
            "scalability": scalability,
            "summary": {
                "avg_block_time_ms": avg_block,
                "total_blocks_mined": len(block_times),
                "avg_network_delay_ms": avg_delay,
                "current_throughput_per_min": current_tp,
            },
        }
