"""Run reproducible evaluation benchmarks and generate JSON/CSV/Markdown reports."""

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
        payload = service.run_all_benchmarks(split="test")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
