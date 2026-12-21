# Application and data flow

Next App Router pages call the typed client in frontend/services/api.ts. FastAPI owns authentication, database sessions, scoring, CPU inference, knowledge retrieval and orchestration. Long image work runs in worker threads. There is no required queue, cache server, paid model or GPU.

```mermaid
flowchart LR
  Browser --> Next
  Browser -->|Bearer or anonymous| FastAPI
  FastAPI --> SQLAlchemy --> PostgreSQL
  FastAPI --> Vision
  FastAPI --> Graph
  Graph --> Retrieval --> PostgreSQL
  Retrieval --> ReviewedJSON
  Graph -->|Optional text selection| Provider
  FastAPI -->|Explicit retention| R2
```

```mermaid
flowchart TD
  File --> Auth --> Consent --> Validation --> Quality
  Quality -->|Reject| Retake
  Quality --> Landmarks --> Regions --> Observations
  Observations --> Database
  Observations --> Browser
  Regions -->|Transient JPEG| Browser
  Validation -->|Successful face scan and retention| Reencode --> PrivateBucket
```

SQLite and lexical lookup support standalone development. PostgreSQL is required by production configuration. The API is a single service. Rate limits and model caches are process-local. Scale with a shared limiter and bounded inference concurrency before multiple replicas. Chat history is scoped by owner and only the prior user question is loaded for short follow-ups.
