# Audit of 910f7d9 and delivery order

The baseline has async SQLAlchemy relationships, JWT authentication, basic OpenCV metrics, catalogue scoring, Markdown retrieval, client routes and pytest fixtures. CI lacks a frontend lockfile and dependencies for email validation. Alembic has no revisions. Recommendations reference unseeded products and return IDs before flush.

1. Remove public storage and implicit consent. Scope conversation writes and feedback. Migrate and test deletion.
2. Replace guessed crops, pose values, severity and confidence with measured observations or explicit failure. Keep annotated frames transient.
3. Filter demo recommendations, parse labels and restrict knowledge to reviewed records.
4. Route read-only tools via LangGraph. Avoid unsupported wellness targets and fictional progress.
5. Connect the existing Next client, run acceptance checks and document remaining deployment gates.

Existing installs need a private inventory of old storage, including unlinked annotated_*.jpg files. No reliable owner mapping exists for those derivatives. Quarantine and reconcile them before relaunch. Treat old scores and prechecked consent as unreliable.
