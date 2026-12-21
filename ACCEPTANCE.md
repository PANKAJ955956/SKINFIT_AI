# SkinFit 2.0 verification

This revision extends a1d9950. Local checks used Python 3.12, Windows, production Next.js and Chrome.

| Check | Observed result |
| --- | --- |
| Backend | 42 tests passed, including the real CPU face pipeline, semantic retrieval, menu eligibility, preference isolation, deletion and agent routing. |
| Browser | 3 passed. Coverage includes local OCR, mobile width, sign-up and login, consent, invalid and successful scans, dashboard history, routine saving, wishlist persistence, journal, cited chat and deletion. |
| Frontend | TypeScript, ESLint and production build exited zero. 20 static outputs. |
| Schema | SQLite upgrade from v2 to v21 passed. The PostgreSQL migration ran on a local PGlite socket with pgvector. |
| Hybrid search | Indexed 13 records twice, verified 384-dimensional MiniLM output, vector similarity, full-text rank and the leading sunscreen result. |
| Infrastructure | Docker Compose config validated. Render and Vercel configuration passed the providers’ published JSON schemas. |
| External contracts | S3 upload, retrieval and erasure used Moto. R2 signing used a test double. Both LLM selectors handled simulated quota exhaustion and valid structured responses. |

## Boundaries

No public service or private cloud credentials were used. The local machine had no Docker engine. Verify the separate GitHub Actions run for actual Linux Compose startup. Live Neon, Cloudflare R2, Render, Vercel, model quotas and retailer feeds require account provisioning. Schema checks alone cannot validate capacity or availability.

Landmark inference and contrast measurements have no clinical validation. Side-view geometry was tested using synthetic coordinates. Camera permission behavior and performance across physical devices, skin tones and lighting remain unverified. Only approved educational topics have translations. OCR is English only. Product data is illustrative and reviews are private. Food-label arithmetic uses declared amounts. The menus are examples, without individual macro or deficit targets. No billing, purchasing, autonomous medical decisions, diagnosis, automatic deletion schedule or exhaustive accessibility audit is provided.
