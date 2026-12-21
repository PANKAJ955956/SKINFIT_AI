# Security and privacy

Registration uses bcrypt and a JWT valid for 60 minutes by default. Tokens are stored in browser session storage, which remains accessible to JavaScript. Use HTTPS, a restricted origin list, a secret manager and an upstream request size limit. Production rejects missing secrets, development database URLs and non-HTTPS origins. Rotate the signing secret to invalidate outstanding tokens. Browser logout clears the active token. The current service has no per-token revocation list.

## Data controls

- Only the newest processing:v2 grant permits face, quality or pose uploads. Older preselected consents have no effect. The client opens the camera on demand. The server checks MIME, decode format, size and pixel count. Multipart parsing can spool temporary bytes. Configure a secure temporary volume.
- retention:v2 enables storage of re-encoded JPEG skin originals in private R2. Without this choice the service saves only assessment data. Annotated bytes are returned to the requesting browser and never written to object storage. Pose coordinates are returned for rendering. Report numbers and finding boxes remain sensitive.
- profile:v2 allows Copilot context. Signed-in questions and replies are retained until account deletion. External excerpt selection requires a separate per-message choice. Disable external tracing and request-body logging. Safety matching is limited and may miss phrasing in any supported language.
- The owner may request a 60-second signed link. Treat the link as a credential. Disabling retention affects future uploads. Delete photos removes tracked objects and marks metadata deleted. Delete account also removes owned database records. Storage failures may require retry. Verify backups, orphan cleanup, incomplete transactions and concurrent deletion before launch.

Private reviews, saved routine versions and menu history belong to the account. Account deletion removes these and the consent and agent event rows. Label OCR uses self-hosted browser assets. Only edited text is submitted to the ingredient service.

## Migration and operations

Take the old public storage route offline before upgrade. Inventory legacy originals, untracked annotated images and backups. Migrate paths or configure IMAGE_STORAGE_PATH to the old private directory for erasure. The service refuses to delete legacy paths outside that root. Missing mappings require operator review. Do not expose the old folder through a reverse proxy.

Only superusers can reindex. No agent can approve purchases or edit the user. Limit POST traffic at the proxy in addition to the local process limiter. Apply body limits to chunked uploads. Run independent privacy, accessibility, safety and security reviews before use with real customers. No regulatory certification is claimed.
