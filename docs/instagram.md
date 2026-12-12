# Instagram / Meta integration

## Current status

The intended destination is @clipnest7876. Its name is non-secret configuration only. No Meta login, account lookup, token exchange, media upload, or real publication was attempted. CLIPFORGE_PUBLISHING_ENABLED defaults to false; the global database kill switch remains active.

## Code path

oauth.py implements single-use expiring OAuth state, the official Instagram Business Login authorization URL, code exchange, granted-scope checks, long-lived token exchange, /me identity/type checks, refresh-age checks, and Fernet-encrypted credential persistence. publishing.py implements guarded container creation, status polling, publication, and permalink retrieval. API calls are covered by mocks.

Regular Instagram Graph API and publishing requests send access tokens in the `Authorization: Bearer` header instead of the URL query or form body. The official long-lived token exchange and refresh endpoints retain their documented `access_token` query parameter. A regression test inspects constructed requests and verifies that bearer tokens are absent from ordinary request URLs and bodies. This is local mocked transport verification only; no real Meta request or authorization has occurred.

`clipforge instagram authorize` provides an opt-in local callback flow. It binds only to IPv4 loopback, accepts one callback on the configured path, suppresses request/error logging, bounds its wait to ten minutes, applies an absolute per-request deadline and 16 KiB HTTP request cap, rejects ambiguous or oversized query data, and returns generic browser errors. The owner must open the printed official authorization URL manually. On a successful callback, the existing OAuth client verifies the target account and required scopes before the token is encrypted and stored. No browser automation is used.

No Meta App ID/secret, token-encryption key, target-account confirmation, or production media CDN is configured. The callback flow is unit-tested with a local HTTP request and mocked Meta responses only; it has not been used to authorize the real account. A public HTTPS video URL is required by Meta's publishing flow; current source/render storage is local only.

### Owner-initiated local authorization

Set these values outside the repository (for example, in the shell session or an approved secret manager):

- `CLIPFORGE_META_APP_ID` — numeric Meta app ID.
- `CLIPFORGE_META_APP_SECRET` — Meta app secret.
- `CLIPFORGE_META_REDIRECT_URI` — exact registered redirect URI; defaults to `http://127.0.0.1:8765/instagram/callback`.
- `CLIPFORGE_TOKEN_ENCRYPTION_KEY` — Fernet key used to encrypt the stored token.

Then run `clipforge instagram authorize`. The command prints a URL, waits up to five minutes by default, and stores a credential only after successful official consent and account verification. You may set `--timeout-seconds` from 1 to 600. This command does not publish, submit, or join a campaign. Publishing remains disabled.

## Official flow checked

Current Business Login (https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/business-login), Get Started (https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/get-started), Content Publishing (https://developers.facebook.com/documentation/instagram-platform/content-publishing), and Graph API rate limit (https://developers.facebook.com/docs/graph-api/overview/rate-limiting/) documentation were checked on 29 November 2026. The official publishing examples use `Authorization: Bearer`; the official long-lived token exchange and refresh examples put `access_token` in their query strings, matching the implemented split.

Business Login uses the scopes instagram_business_basic and instagram_business_content_publish; the callback code is exchanged for a short-lived token and then a long-lived token. The account must be a professional Business or Media_Creator account. Content publishing creates a media container, checks its status, publishes it, and retrieves its permalink. Meta requires media at a public server for the documented publishing flow. The current publishing page states 100 API-published posts per rolling 24-hour period; ClipForge's configured limit is stricter (maximum three per day).

The publisher treats Meta throttling codes as non-retryable. Only bounded transient GETs are retried; a POST is never blindly replayed.

## Authorization still required

The account owner must configure a Meta Business app, App ID/Secret and exact redirect URI, supply a separate encryption key, complete OAuth, and verify that the API returns the intended username and supported account type. Any required Meta review/access level or Page Publishing Authorization must also be completed. Keep the global kill switch active and real publishing disabled until the owner explicitly authorizes a live publish.
