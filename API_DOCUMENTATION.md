# API reference

[OpenAPI specification](openapi.json) includes request formats and schema definitions. Interactive documentation is at /docs. JSON login uses email and password. Send the returned token in the Authorization header as Bearer followed by a space and the token. Multipart requests use the file field. Invalid requests return detail. A missing token gives 401, denied consent 403, an inconclusive scan 422 and unavailable models 503.

## Compatibility

Registration requires explicit terms_consent and at least 10 characters within bcrypt’s 72-byte limit. Biometric consent defaults off. Record processing:v2, retention:v2 or profile:v2 with is_granted. Scan scores without a supported measurement are nullable. The weekly plan now requires screened=true and returns days instead of invented meal quantities. This is a breaking change for legacy v1 plan clients. The service no longer serves /storage URLs. Histories are capped at 20 assessments or 30 journal entries.

| Method | Path | Operation |
| --- | --- | --- |
| GET | `/api/v1/me/products` | Notes |
| PUT | `/api/v1/me/products/{product_id}` | Update |
| GET | `/api/v1/me/events` | Events |
| GET | `/api/v1/wellness/history` | Menus |
| GET | `/api/v1/routine` | Current |
| POST | `/api/v1/routine` | Save |
| POST | `/api/v1/auth/register` | Register User |
| POST | `/api/v1/auth/login` | Login User |
| GET | `/api/v1/users/me` | Get Current User Profile |
| PUT | `/api/v1/users/profile` | Update Profile |
| GET | `/api/v1/users/consent` | Preferences |
| POST | `/api/v1/users/consent` | Manage Consent |
| POST | `/api/v1/skin/quality-check` | Check Image Quality |
| POST | `/api/v1/skin/analyze` | Analyze Facial Skin |
| GET | `/api/v1/skin/assessments` | Get Skin Assessments History |
| GET | `/api/v1/skin/assessments/{id}` | Get Skin Assessment Detail |
| POST | `/api/v1/body/bmi` | Calculate Bmi Endpoint |
| POST | `/api/v1/body/pose` | Analyze Pose Endpoint |
| POST | `/api/v1/body/assessment` | Create Body Assessment |
| GET | `/api/v1/body/history` | Get Body Assessments History |
| POST | `/api/v1/wellness/plan` | Generate Wellness Plan |
| GET | `/api/v1/wellness/exercises` | List Exercises |
| GET | `/api/v1/wellness/foods` | List Foods |
| GET | `/api/v1/products` | Get Products |
| GET | `/api/v1/products/{id}` | Get Product By Id |
| POST | `/api/v1/products/ingredients/check` | Check |
| POST | `/api/v1/recommendations` | Get Or Generate Recommendations |
| POST | `/api/v1/recommendations/feedback` | Submit Recommendation Feedback |
| POST | `/api/v1/assistant/chat` | Chat With Assistant |
| POST | `/api/v1/rag/ingest` | Trigger Rag Ingest |
| GET | `/api/v1/progress` | Get Progress Summary |
| POST | `/api/v1/progress` | Log Daily Progress |
| DELETE | `/api/v1/account/images` | Delete All User Images |
| GET | `/api/v1/account/images/{id}` | Link |
| DELETE | `/api/v1/account` | Close |
| GET | `/health` | Health Check |
| GET | `/` | Root |
| GET | `/ready` | Ready |
| GET | `/api/v1/models` | Models |
