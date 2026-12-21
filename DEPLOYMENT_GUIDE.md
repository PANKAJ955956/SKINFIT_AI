# Deployment guide

## Local Compose

From the repository root create .env from .env.example if absent. On Windows use `Copy-Item .env.example .env` only for a fresh configuration. Generate JWT_SECRET_KEY with `python -c "import secrets; print(secrets.token_urlsafe(48))"` and store it privately. For CPU landmark support run `python backend/scripts/models.py models` after reviewing the [model register](MODEL_CARDS.md). Run python backend/scripts/embeddings.py models and set EMBEDDING_PROVIDER=minilm for semantic ranking.

```sh
docker compose config --quiet
docker compose up --build --wait
docker compose ps
docker compose logs backend
```

The database is private to Compose. PostgreSQL data persists in the pgdata volume. The backend mounts the local models directory read-only. Visit http://localhost:3000 and http://localhost:8000/ready. Use `docker compose down` to stop services while retaining the volume. Development Compose credentials must stay local.

## Hosted demonstration

1. Create a [Neon database with pgvector](https://neon.com/docs/extensions/pgvector). Use its SQL editor to run `CREATE EXTENSION IF NOT EXISTS vector;`. Use a direct connection for migrations, preserve sslmode=require and change only the URI scheme to postgresql+psycopg. Protect the role credentials. Back up any prior database before migration.
2. Create a Vercel Next.js project with frontend as the root. Record its actual HTTPS origin. Use the appropriate [Vercel plan](https://vercel.com/docs/plans/hobby) for the intended use. Reserve Hobby for eligible personal demonstrations. No custom route rewrites are needed.
3. Connect the branch to Render using render.yaml from repository root. Set DATABASE_URL and CORS_ORIGINS, the latter as a JSON array containing only the real Vercel origin without a trailing slash. The blueprint enables MiniLM and generates JWT_SECRET_KEY. Confirm ENVIRONMENT=production. The Docker command runs Alembic before starting Uvicorn. Use one instance. The Render Docker build fetches checksum-pinned landmark and MiniLM assets by default. Review distribution rights before building. For a model-free deployment set INCLUDE_MODELS=false and EMBEDDING_PROVIDER=local. Compose disables asset downloads at build time and uses the host's models folder. Without bundles the model status is unavailable. No database, original or vector index should depend on the Render filesystem.
4. Use the actual Render HTTPS origin as NEXT_PUBLIC_API_URL at Vercel build time. Redeploy the frontend after changing it. Only the API origin belongs in frontend configuration. Never expose provider or object credentials. Keep preview deployments off the production origin allowlist.
5. For retention create an R2 bucket with public access disabled and a token limited to that bucket with object read, write and delete. Configure R2_BUCKET, R2_ENDPOINT (the account S3 HTTPS endpoint without a bucket suffix), R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY on Render. Verify an unauthenticated object request is denied, the owner can open a [signed URL](https://developers.cloudflare.com/r2/api/s3/presigned-urls/), expiry works after 60 seconds and erasure removes the object. Leave retention off if storage is absent.
6. Default LLM_PROVIDER=local works without billing. Optional settings are gemini with GEMINI_API_KEY or openai with OPENAI_API_KEY, plus LLM_MODEL. Confirm availability and protocol support for your account before enabling. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) and [Gemini quota discussion](https://discuss.ai.google.dev/t/gemini-free-tier-interactions-v1-quota-applicability/211328) identify candidate gemini-3.5-flash-lite. Verify access to the OpenAI-compatible endpoint separately. [OpenAI GPT-5 mini](https://developers.openai.com/api/docs/models/gpt-5-mini) is another candidate. Neither provider was exercised with a live key. Do not assume free access, data-use eligibility or continued model availability.
7. Test /health, /ready, /api/v1/models and the browser flow with a disposable account. Check the deployed database for journal persistence across restarts and verify erasure. A healthy API alone does not verify optional services. See [retrieval setup](RAG_ARCHITECTURE.md) for local checkpoint requirements.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Cold start or timeout | Inspect [Render free service limits](https://render.com/docs/free), memory use and startup logs. Keep the lexical fallback for small instances. |
| 403 on photo submission | Grant processing in Privacy and retry. |
| 422 on a scan | Use an evenly lit, sharp, single-person still within the size and resolution limits. |
| 503 on inference | Verify model hashes and MODEL_DIR in the running image. Check optional R2 settings if retention is active. |
| Browser network failure | Compare the built API origin, HTTPS and exact CORS origin. Rebuild after changing public configuration. |
| Test ports busy | Stop the development servers on 3000 and 8000 before launching Playwright. |
| Migrations fail | Check TLS, direct Neon URL, database permissions and vector extension. Restore a backup if an existing installation was partially upgraded. |
