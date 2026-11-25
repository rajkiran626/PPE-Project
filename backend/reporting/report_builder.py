import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from backend.violation.violation_event import ViolationEvent


class ReportBuilder:
    def __init__(self, session_id: str, report_dir: Path):
        self.session_id = session_id
        self.dir = report_dir
        self.dir.mkdir(parents=True, exist_ok=True)
        self._period_start = datetime.utcnow()

    def build(
        self,
        violations: list[ViolationEvent],
        session_started: datetime,
        final: bool = False,
    ) -> Path:
        now = datetime.utcnow()

        # Aggregate per (track_id, violation_type)
        agg: dict[tuple, dict] = defaultdict(lambda: {
            "count": 0, "conf_sum": 0.0, "first": None, "last": None, "snapshots": []
        })
        for v in violations:
            key = (v.track_id, v.violation_type)
            rec = agg[key]
            rec["count"] += 1
            rec["conf_sum"] += v.confidence
            rec["last"] = v.timestamp
            if rec["first"] is None:
                rec["first"] = v.timestamp
            if v.snapshot_path:
                rec["snapshots"].append(v.snapshot_path)

        violation_records = []
        type_counts: dict[str, int] = defaultdict(int)
        unique_persons: set[int] = set()
        for (tid, vtype), rec in agg.items():
            type_counts[vtype] += rec["count"]
            unique_persons.add(tid)
            violation_records.append({
                "track_id": tid,
                "type": vtype,
                "occurrence_count": rec["count"],
                "confidence_avg": round(rec["conf_sum"] / rec["count"], 3),
                "first_seen": rec["first"].isoformat() if rec["first"] else None,
                "last_seen": rec["last"].isoformat() if rec["last"] else None,
                "snapshots": rec["snapshots"],
            })

        report = {
            "session_id": self.session_id,
            "final": final,
            "generated_at": now.isoformat(),
            "report_period": {
                "from": self._period_start.isoformat(),
                "to": now.isoformat(),
            },
            "session_started": session_started.isoformat(),
            "summary": {
                "total_violations": sum(type_counts.values()),
                "no_helmet": type_counts.get("no_helmet", 0),
                "no_vest": type_counts.get("no_vest", 0),
                "missing_both": len([
                    tid for tid in unique_persons
                    if any(r["type"] == "no_helmet" and r["track_id"] == tid for r in violation_records)
                    and any(r["type"] == "no_vest" and r["track_id"] == tid for r in violation_records)
                ]),
                "unique_persons_violated": len(unique_persons),
            },
            "violations": violation_records,
        }

        label = "final" if final else now.strftime("%Y%m%d_%H%M%S")
        path = self.dir / f"report_{label}.json"
        path.write_text(json.dumps(report, indent=2))
        self._period_start = now  # reset window
        return path