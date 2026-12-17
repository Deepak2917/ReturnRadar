"""Verify BharatGen Param 2 Embedding API connectivity and run multilingual smoke test."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.param2_client import Param2EmbeddingClient, Param2Error


def main() -> int:
    client = Param2EmbeddingClient()
    health = client.health_check()
    print("Param 2 Health Check:", health)

    if health["status"] != "ready":
        print("Live Param 2 smoke test skipped:", health["reason"])
        return 1

    samples = [
        "Left side of my wireless earbuds has stopped working.",
        "నా హెడ్‌ఫోన్స్‌లో ఒక వైపు సౌండ్ రావడం లేదు",
        "मेरे ईयरबड्स की बाईं तरफ़ से आवाज़ नहीं आ रही है",
    ]
    try:
        vectors = client.embed_documents(samples)
        print(
            f"Live smoke test PASSED: count={vectors.shape[0]}, "
            f"detected_dimension={vectors.shape[1]}, "
            f"usage={client.usage.to_public_dict()}"
        )
        return 0
    except Param2Error as exc:
        print(f"Live smoke test FAILED ({exc.code}): {exc.message}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
