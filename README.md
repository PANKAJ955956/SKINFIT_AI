# SkinFit AI 2.0

This branch upgrades the existing FastAPI and Next.js application from 910f7d9. It is a local demonstration with optional cloud adapters. See [the audit](AUDIT.md) before migrating an existing installation.

## Run locally

Use Python 3.12, Node 22 and two terminals at repository root. Activate the environment in both terminals for browser testing. On Windows use `.venv\Scripts\Activate.ps1`. On Linux use `source .venv/bin/activate`.

```sh
python -m venv .venv
# Activate the environment
cd backend
python -m pip install -r requirements.txt
python -m alembic upgrade head
python scripts/models.py
python scripts/embeddings.py
python -m uvicorn app.main:app --port 8000
```

The model command checks existing files and downloads missing Google bundles. Review [model provenance](MODEL_CARDS.md) first. Skip it for a model-free demo. All other tools still run. The local SQLite database is backend/skinfit.db. Set a random JWT_SECRET_KEY in .env to preserve sessions across restarts.

```sh
cd frontend
npm ci
npm run dev
```

Open [the app](http://localhost:3000) and [API explorer](http://localhost:8000/docs). Register a disposable example.org address with a unique password. Accept educational terms. Leave photo consent off until needed. Choose dry skin, save, then open Routine and match demo products. Try the label “Ceramide NP, Parfum” with “fragrance” as the declared allergy. Ask Copilot about sunscreen. For a scan, enable processing in Privacy and leave retention off. Delete the demo account from Privacy after testing. No shared account or real customer records are seeded.

## Verification

In backend install test helpers with `python -m pip install -r requirements-test.txt` and run `python -m pytest -q`. The successful face test needs the model bundle. Stop development servers before running the frontend commands below. Playwright starts its own API with an in-memory database. Local tests use installed Chrome. CI uses Playwright Chromium.

```sh
npm run lint
npx tsc --noEmit
npm run build
npx playwright test
```

## Scope

The catalogue, exercise library and sample food data are illustrative. Product prices are USD examples. Real retail feeds, clinical detection, prescribed macro targets and unrestricted multilingual conversation are outside this build. The language model can rank reviewed material. Core responses are deterministic. Use Inside the label for local English OCR. Product reviews and favourites are private. Set EMBEDDING_PROVIDER=minilm after provisioning the ONNX files to enable semantic retrieval. The web manifest provides app metadata without offline storage of sensitive pages.

## Engineering notes

- [System and data flow](ARCHITECTURE.md) · [Database](DATABASE_SCHEMA.md) · [API](API_DOCUMENTATION.md)
- [Vision](AI_AND_CV_ARCHITECTURE.md) · [Models](MODEL_CARDS.md) · [Retrieval](RAG_ARCHITECTURE.md) · [Copilot](AGENTIC_AI_ARCHITECTURE.md)
- [Security](SECURITY_AND_PRIVACY.md) · [Deployment and troubleshooting](DEPLOYMENT_GUIDE.md) · [Acceptance](ACCEPTANCE.md)
