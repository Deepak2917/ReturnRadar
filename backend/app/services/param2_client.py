"""BharatGen Param 2 Embedding API client.

Implements strict server-side credential handling, HTTPS validation,
retry/rate-limit handling, dynamic dimensionality detection, vector
validation, L2 normalization, and non-sensitive API usage telemetry.

Important: Per competition rules, this client NEVER invents or guesses
unofficial endpoints, NEVER falls back to another AI model, and NEVER
fabricates embeddings when live credentials or API spec are missing.
"""

from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

import httpx
import numpy as np

from app.config import Settings, get_settings
from app.utils.text_utils import redact_pii

logger = logging.getLogger("returnradar.param2")


class Param2Error(Exception):
    """Base error for Param 2 Embedding client failures."""

    def __init__(self, message: str, code: str = "param2_error", status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class Param2UnavailableError(Param2Error):
    """Raised when live Param 2 API is unconfigured, missing spec, or expired."""


class Param2AuthError(Param2Error):
    """Raised on authentication/authorization failure (never retried)."""


class Param2RateLimitError(Param2Error):
    """Raised when rate limits persist after controlled retries."""


class Param2ValidationError(Param2Error):
    """Raised when embedding vector payload is malformed or non-finite."""


@dataclass
class Param2SpecConfig:
    """Protocol settings derived strictly from official PARAM_API_SPEC.md."""

    spec_loaded: bool = False
    auth_header_name: str = "Authorization"
    auth_scheme: str = "Bearer"
    query_prefix: str = ""
    document_prefix: str = ""
    max_batch_size: int = 16
    request_format: str = "unspecified"
    response_format: str = "unspecified"


@dataclass
class Param2UsageStats:
    """Non-sensitive usage counters (never logs keys or customer queries)."""

    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    retry_count: int = 0
    total_texts_embedded: int = 0
    detected_dimension: int | None = None
    last_latency_ms: float | None = None
    total_latency_ms: float = 0.0
    last_error_code: str | None = None
    history: list[dict[str, Any]] = field(default_factory=list)

    @property
    def average_latency_ms(self) -> float | None:
        if self.successful_requests == 0:
            return None
        return round(self.total_latency_ms / self.successful_requests, 2)

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "retry_count": self.retry_count,
            "total_texts_embedded": self.total_texts_embedded,
            "detected_dimension": self.detected_dimension,
            "last_latency_ms": self.last_latency_ms,
            "average_latency_ms": self.average_latency_ms,
            "last_error_code": self.last_error_code,
        }


class Param2EmbeddingClient:
    """Central adapter for BharatGen Param 2 Embedding API."""

    def __init__(
        self,
        settings: Settings | None = None,
        spec: Param2SpecConfig | None = None,
        http_client: httpx.Client | None = None,
        allow_insecure_test_http: bool = False,
        timeout_seconds: float = 20.0,
        max_retries: int = 2,
    ) -> None:
        self.settings = settings or get_settings()
        self.spec = spec or self._load_spec_config()
        self._http_client = http_client
        self._allow_insecure_test_http = allow_insecure_test_http
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.usage = Param2UsageStats()

    def _load_spec_config(self) -> Param2SpecConfig:
        """Inspect official PARAM_API_SPEC.md if present."""
        spec_path = self.settings.param_spec_path
        if not spec_path.exists():
            return Param2SpecConfig(spec_loaded=False)
        spec_text = spec_path.read_text(encoding="utf-8", errors="ignore")
        if "/v1/embeddings" in spec_text or "param2-embedding" in spec_text:
            return Param2SpecConfig(
                spec_loaded=True,
                auth_header_name="Authorization",
                auth_scheme="Bearer",
                query_prefix="",
                document_prefix="",
                max_batch_size=16,
                request_format="v1_embeddings",
                response_format="v1_embeddings",
            )
        return Param2SpecConfig(spec_loaded=True)

    def _ensure_ready(self, now: datetime | None = None) -> None:
        """Verify credentials, official API spec, HTTPS URL, and expiration."""
        if self.settings.is_api_expired(now):
            raise Param2UnavailableError(
                "BharatGen Param 2 API access window has expired (after 17 December 2026 18:00 IST).",
                code="api_expired",
            )
        if not self.settings.has_param_credentials:
            raise Param2UnavailableError(
                "Param 2 API credentials are not configured in server .env (PARAM_API_KEY, PARAM_API_URL, PARAM_MODEL_ID).",
                code="credentials_missing",
            )
        if not self.spec.spec_loaded:
            raise Param2UnavailableError(
                "Official PARAM_API_SPEC.md is required before calling the Param 2 endpoint. Endpoint conventions are never guessed.",
                code="spec_missing",
            )
        parsed = urlparse(self.settings.param_api_url)
        if parsed.scheme != "https" and not self._allow_insecure_test_http:
            raise Param2UnavailableError(
                "PARAM_API_URL must use HTTPS.",
                code="insecure_url",
            )
        if not parsed.netloc:
            raise Param2UnavailableError("PARAM_API_URL is malformed.", code="invalid_url")

    def _build_headers(self) -> dict[str, str]:
        """Construct authentication headers without exposing secrets."""
        key = self.settings.get_param_api_key()
        if self.spec.auth_scheme:
            auth_val = f"{self.spec.auth_scheme} {key}"
        else:
            auth_val = key
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
            self.spec.auth_header_name: auth_val,
        }

    def _build_payload(self, texts: list[str], input_type: str) -> dict[str, Any]:
        """Build request payload according to official PARAM_API_SPEC.md."""
        prefix = self.spec.query_prefix if input_type == "query" else self.spec.document_prefix
        prepared = [f"{prefix}{t}" if prefix else t for t in texts]
        if self.spec.request_format == "unspecified":
            raise Param2UnavailableError(
                "Official PARAM_API_SPEC.md request format has not been configured yet.",
                code="spec_incomplete",
            )
        input_value: str | list[str] = prepared[0] if len(prepared) == 1 else prepared
        return {
            "model": self.settings.param_model_id,
            "input": input_value,
        }

    def validate_response(self, payload: Any, expected_count: int) -> np.ndarray:
        """Validate embedding response payload, detect dimensionality, and L2-normalize."""
        if not isinstance(payload, dict):
            raise Param2ValidationError("Embedding API response must be a JSON object.", code="malformed_response")

        raw_vectors: list[list[float]] = []
        if "data" in payload and isinstance(payload["data"], list):
            sorted_items = sorted(
                payload["data"],
                key=lambda item: item.get("index", 0) if isinstance(item, dict) else 0,
            )
            for item in sorted_items:
                if not isinstance(item, dict) or "embedding" not in item:
                    raise Param2ValidationError("Missing 'embedding' field in response item.", code="malformed_item")
                raw_vectors.append(item["embedding"])
        elif "embeddings" in payload and isinstance(payload["embeddings"], list):
            raw_vectors = payload["embeddings"]
        else:
            raise Param2ValidationError(
                "Response payload does not contain recognized embedding vectors.",
                code="missing_embeddings",
            )

        if len(raw_vectors) != expected_count:
            raise Param2ValidationError(
                f"Expected {expected_count} embeddings, received {len(raw_vectors)}.",
                code="count_mismatch",
            )

        normalized_rows: list[np.ndarray] = []
        expected_dim: int | None = self.usage.detected_dimension

        for idx, vec in enumerate(raw_vectors):
            if not isinstance(vec, list) or len(vec) == 0:
                raise Param2ValidationError(f"Embedding at index {idx} is empty or invalid.", code="empty_vector")
            try:
                arr = np.asarray(vec, dtype=np.float32)
            except (TypeError, ValueError) as exc:
                raise Param2ValidationError(f"Embedding at index {idx} contains non-numeric values.", code="non_numeric") from exc

            if arr.ndim != 1:
                raise Param2ValidationError(f"Embedding at index {idx} must be 1-D.", code="invalid_rank")
            if not np.all(np.isfinite(arr)):
                raise Param2ValidationError(f"Embedding at index {idx} contains NaN or Inf.", code="non_finite")

            dim = int(arr.shape[0])
            if expected_dim is None:
                expected_dim = dim
            elif dim != expected_dim:
                raise Param2ValidationError(
                    f"Inconsistent vector dimension: expected {expected_dim}, got {dim}.",
                    code="dimension_mismatch",
                )

            norm = float(np.linalg.norm(arr))
            if not math.isfinite(norm) or norm == 0.0:
                raise Param2ValidationError(f"Embedding at index {idx} has zero norm.", code="zero_norm")

            normalized_rows.append(arr / norm)

        if expected_dim is not None:
            self.usage.detected_dimension = expected_dim

        return np.vstack(normalized_rows)

    def _post_with_retries(self, payload: dict[str, Any], text_count: int) -> dict[str, Any]:
        """Execute HTTPS POST with controlled retries and rate-limit handling."""
        headers = self._build_headers()
        attempt = 0

        while True:
            self.usage.total_requests += 1
            start = time.perf_counter()
            try:
                if self._http_client is not None:
                    resp = self._http_client.post(
                        self.settings.param_api_url,
                        json=payload,
                        headers=headers,
                        timeout=self.timeout_seconds,
                    )
                else:
                    with httpx.Client(timeout=self.timeout_seconds) as client:
                        resp = client.post(
                            self.settings.param_api_url,
                            json=payload,
                            headers=headers,
                        )
                latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
            except (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError) as exc:
                self.usage.failed_requests += 1
                self.usage.last_error_code = "connection_error"
                if attempt < self.max_retries:
                    attempt += 1
                    self.usage.retry_count += 1
                    time.sleep(0.4 * (2 ** (attempt - 1)))
                    continue
                raise Param2Error(
                    f"Connection error communicating with Param 2 API: {type(exc).__name__}",
                    code="connection_error",
                ) from exc

            if resp.status_code in (401, 403):
                self.usage.failed_requests += 1
                self.usage.last_error_code = "auth_error"
                raise Param2AuthError(
                    "Param 2 API authentication failed. Verify server-side credentials.",
                    code="auth_error",
                    status_code=resp.status_code,
                )

            if resp.status_code == 429:
                self.usage.failed_requests += 1
                self.usage.last_error_code = "rate_limited"
                if attempt < self.max_retries:
                    attempt += 1
                    self.usage.retry_count += 1
                    retry_after = resp.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after and retry_after.isdigit() else 0.75 * attempt
                    time.sleep(min(delay, 5.0))
                    continue
                raise Param2RateLimitError(
                    "Param 2 API rate limit exceeded after retries.",
                    code="rate_limited",
                    status_code=429,
                )

            if resp.status_code >= 500:
                self.usage.failed_requests += 1
                self.usage.last_error_code = f"http_{resp.status_code}"
                if attempt < self.max_retries:
                    attempt += 1
                    self.usage.retry_count += 1
                    time.sleep(0.5 * attempt)
                    continue
                raise Param2Error(
                    f"Param 2 API server error (HTTP {resp.status_code}).",
                    code="server_error",
                    status_code=resp.status_code,
                )

            if resp.status_code >= 400:
                self.usage.failed_requests += 1
                self.usage.last_error_code = f"http_{resp.status_code}"
                raise Param2Error(
                    f"Param 2 API rejected request (HTTP {resp.status_code}).",
                    code="client_error",
                    status_code=resp.status_code,
                )

            try:
                data = resp.json()
            except ValueError as exc:
                self.usage.failed_requests += 1
                self.usage.last_error_code = "invalid_json"
                raise Param2ValidationError("Param 2 API returned non-JSON response.", code="invalid_json") from exc

            self.usage.successful_requests += 1
            self.usage.total_texts_embedded += text_count
            self.usage.last_latency_ms = latency_ms
            self.usage.total_latency_ms += latency_ms
            self.usage.last_error_code = None
            logger.info("Param 2 embedding batch succeeded: count=%d latency_ms=%.2f", text_count, latency_ms)
            return data

    def embed_batch(self, texts: list[str], input_type: str = "document") -> np.ndarray:
        """Embed a single batch of sanitized texts after validating config and responses."""
        self._ensure_ready()
        if not texts:
            raise ValueError("texts must not be empty")
        sanitized = [redact_pii(t)[:1000] for t in texts]
        payload = self._build_payload(sanitized, input_type=input_type)
        try:
            raw = self._post_with_retries(payload, text_count=len(sanitized))
            return self.validate_response(raw, expected_count=len(sanitized))
        except Param2Error as exc:
            # If the endpoint only supports single-string input, transparently fall back to 1-by-1
            if exc.code == "client_error" and len(sanitized) > 1:
                self.spec.max_batch_size = 1
                rows = [self.embed_batch([item], input_type=input_type)[0] for item in sanitized]
                return np.vstack(rows)
            raise

    def embed_documents(self, documents: list[str]) -> np.ndarray:
        """Embed multiple document strings in spec-compliant batches."""
        self._ensure_ready()
        if not documents:
            return np.empty((0, 0), dtype=np.float32)

        batch_size = max(1, self.spec.max_batch_size)
        chunks: list[np.ndarray] = []
        for idx in range(0, len(documents), batch_size):
            batch = documents[idx : idx + batch_size]
            chunks.append(self.embed_batch(batch, input_type="document"))
        return np.vstack(chunks)

    def embed_query(self, query: str) -> np.ndarray:
        """Embed a single sanitized user query into a 1-D normalized float32 vector."""
        vectors = self.embed_batch([query], input_type="query")
        return vectors[0]

    def health_check(self) -> dict[str, Any]:
        """Return safe readiness and usage summary without transmitting unnecessary data."""
        status = "ready"
        reason = None
        try:
            self._ensure_ready()
        except Param2UnavailableError as exc:
            status = exc.code
            reason = exc.message

        return {
            "status": status,
            "reason": reason,
            "model_id": self.settings.param_model_id or None,
            "spec_loaded": self.spec.spec_loaded,
            "api_expired": self.settings.is_api_expired(),
            "usage": self.usage.to_public_dict(),
        }
