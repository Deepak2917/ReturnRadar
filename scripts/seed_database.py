"""Initialize SQLite database and load synthetic ReturnRadar dataset."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal, init_db
from app.services.seed_service import export_synthetic_snapshots, seed_demo_data


def main() -> None:
    init_db()
    with SessionLocal() as db:
        counts = seed_demo_data(db, reset_existing_demo=False)
    export_synthetic_snapshots(PROJECT_ROOT / "data")
    print("Database seeded successfully:", counts)


if __name__ == "__main__":
    main()
