\# BharatGen Param 2 Embedding API Spec



\## Endpoint \& Authentication

\- Method: `POST`

\- URL: `https://api-3cf4b59f.bharatgen.com/v1/embeddings`

\- Headers:

&#x20; - `Authorization: Bearer <REDACTED>`

&#x20; - `Content-Type: application/json`

\- Model ID: `param2-embedding`



\## Reference cURL Example

```bash

curl https://api-3cf4b59f.bharatgen.com/v1/embeddings \\

&#x20; -H "Authorization: Bearer $PARAM\_API\_KEY" \\

&#x20; -H "Content-Type: application/json" \\

&#x20; -d '{"model":"param2-embedding","input":"Namaste from Param Embedding"}'

```



\## Request Format

\- JSON object with:

&#x20; - `"model"`: `"param2-embedding"`

&#x20; - `"input"`: string or list of strings (batching to be verified in live smoke test)

\- Note: Do not send unsupported extra fields such as `"input\_type"` unless confirmed by the endpoint.



\## Response Format \& Limits

\- Response format: `/v1/embeddings` JSON payload (`data\[].embedding` or `embeddings` — exact shape and embedding dimensions to be detected dynamically during live smoke test).

\- Query / document prefixes: None specified in official snippet.

\- Max batch size / rate limits: Not specified in snippet; use conservative batching with `429 Retry-After` handling.

