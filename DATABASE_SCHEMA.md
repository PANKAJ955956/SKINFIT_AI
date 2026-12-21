# Relational data

```mermaid
erDiagram
  users ||--o| user_profiles : has
  users ||--o{ consent_records : authorizes
  users ||--o{ image_metadata : owns
  users ||--o{ skin_assessments : records
  image_metadata o|--o{ skin_assessments : optional
  skin_assessments ||--o{ skin_findings : groups
  users ||--o{ body_assessments : measures
  users ||--o{ progress_records : logs
  users ||--o{ recommendations : receives
  products ||--o{ recommendations : informs
  recommendations ||--o{ recommendation_feedback : collects
  users ||--o{ chat_conversations : owns
  chat_conversations ||--o{ chat_messages : stores
  users ||--o{ audit_events : tracks
  users ||--o{ product_notes : reviews
  users ||--o{ routines : builds
  users ||--o{ weekly_menus : saves
  users ||--o{ wellness_plans : legacy
  wellness_plans ||--o{ meal_plans : legacy
```

Run `python -m alembic upgrade head` from backend. Revision v2 creates absent baseline tables, makes the prior mandatory clarity score nullable and creates PostgreSQL knowledge_chunks with JSONB metadata, a model key, vector and full-text index. The initial migration imports application metadata. Freeze a reviewed schema snapshot before evolving it. Restore from backup for rollback. Existing personal data and scores are never rewritten automatically.

Product rows are inserted when first recommended. Revision v21 adds versioned routine snapshots, weekly menus, account-scoped favourite and review rows, care preferences and consent and routing events. Profile preferences and region boxes use JSON. Events record action and elapsed time without copies of prompts. Ingredients remain catalogue data. Consent events store version in consent_type and are read newest first.
