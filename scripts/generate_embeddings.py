"""Index products, policy clauses, and multilingual issue exemplars using Param 2."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.repositories.embedding_repository import EmbeddingRepository
from app.services.param2_client import Param2EmbeddingClient, Param2Error


def main() -> int:
    init_db()
    settings = get_settings()
    client = Param2EmbeddingClient(settings=settings)
    health = client.health_check()
    if health["status"] != "ready":
        print("Cannot index embeddings:", health["reason"])
        return 1

    try:
        with SessionLocal() as db:
            repo = EmbeddingRepository(db)
            prod_stats = repo.sync_product_embeddings(client, settings.param_model_id)
            pol_stats = repo.sync_policy_embeddings(client, settings.param_model_id)
            ex_stats = repo.sync_issue_exemplars(client, settings.param_model_id)
        print("Embedding sync complete:", {"products": prod_stats, "policies": pol_stats, "exemplars": ex_stats})
        return 0
    except Param2Error as exc:
        print(f"Embedding sync failed ({exc.code}): {exc.message}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
