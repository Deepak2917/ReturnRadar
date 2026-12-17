"""Run 5-direction cross-lingual policy retrieval benchmark and update reports."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal, init_db
from app.services.evaluation_service import EvaluationService


def main() -> None:
    init_db()
    with SessionLocal() as db:
        service = EvaluationService(db)
        cl = service.run_cross_lingual_benchmark()

        json_path = PROJECT_ROOT / "evaluation_results.json"
        if json_path.exists():
            payload = json.loads(json_path.read_text(encoding="utf-8"))
        else:
            payload = {"generated_at": "", "split": "test", "total_queries_in_split": 0, "total_benchmark_queries": 96, "benchmarks": []}
        payload["cross_lingual_retrieval"] = cl
        service._write_reports(payload)

    print(json.dumps(cl, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
