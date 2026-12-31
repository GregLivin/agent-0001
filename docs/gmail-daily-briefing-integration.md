# Buddy Gmail Daily Briefing Integration

**Status:** Initial backend and Buddy HQ inbox UI committed; local installation, Google OAuth configuration, runtime tests, and delivery scheduler remain pending.
**Target branch:** `complete-buddy-build`
**Owner:** Founder
**Timezone:** `America/Chicago`
**Delivery schedule:** Monday-Friday at 6:00 AM local time.

## Founder authorization

The founder initially approved send-only Gmail access for weekday Daily Briefing delivery, then expanded the request to include a normal Gmail inbox inside Buddy HQ. The founder explicitly approved reading email and the dashboard actions mark read/unread, star/unstar, and archive. Daily Briefing sending remains restricted to the founder's own verified email address. Automatic delivery remains disabled until testing and separate activation.

This approval authorizes implementation of the described capability. It does not authorize connecting an account, creating Google Cloud credentials, sending an email, enabling the schedule, or activating Buddy's paused mission engine without the founder completing the relevant setup and tests.

## Permission boundary

- Request only `https://www.googleapis.com/auth/gmail.modify` for Gmail operations. This scope is required for reading messages and changing message labels (mark read/unread, star/unstar, archive); it also technically permits sending. Do not add `gmail.send`, `gmail.readonly`, `gmail.labels`, `gmail.compose`, `mail.google.com`, or any other Gmail scope unless a later explicit founder approval and documented necessity justify a scope change.
- Because `gmail.modify` technically permits sending, enforce an application-level recipient allowlist on every send: only the founder's verified configured email address is allowed for automatic Daily Briefing delivery. Reject CC, BCC, multiple recipients, aliases, and recipient overrides.
- No inbox-reading capability may be used to initiate or authorize sending to other people. Do not provide arbitrary recipient fields in the UI or API.
- Inbox features: list/search messages, fetch message bodies and attachment metadata/content when the founder opens them, show thread content, mark read/unread, star/unstar, and archive (remove `INBOX` label).
- Do not implement delete, trash, permanent delete, spam reporting, forwarding, Gmail draft creation, or sending replies in this release. Reply text may be prepared and saved inside Buddy as an unsent local draft; sending a reply requires a separate explicit founder approval and a later reviewed action flow.
- Use the Gmail API, not SMTP/IMAP.
- No access to Gmail settings, forwarding rules, filters, contacts, or other Google services.
- Do not expose OAuth access or refresh tokens, client secrets, authorization codes, or raw credentials in logs, API responses, UI, or activity details.

Google classifies `gmail.modify` as a restricted scope that allows reading, composing, and sending messages, but not immediate permanent deletion. This broad technical permission is needed for the requested read and label-modification actions; Buddy must enforce the narrower application behavior above.
## Proposed architecture

1. **Buddy HQ / Integrations / Gmail**
   - Show disconnected, authorization pending, connected, test pending, test passed, delivery enabled, delivery paused, and error states.
   - Show connected Google account, granted scopes, approved destination, last test, last delivery, and last error (sanitized).
   - Provide connect, send test, pause delivery, resume after verification, and disconnect/revoke controls.
2. **Backend OAuth**
   - Use Google OAuth 2.0 authorization-code flow with offline access for a local server application.
   - Generate and validate a cryptographically random one-time state value with a short expiry; reject replay and mismatched state.
   - Use an exact loopback redirect URI, preferably `http://127.0.0.1:8000/api/integrations/gmail/callback`.
   - Validate the returned identity and require it to match the founder-configured Gmail account.
   - Verify that the granted scopes contain the required send scope and no unapproved Gmail scopes.
3. **Credential storage**
   - Never store tokens in SQLite plaintext, browser storage, source control, or logs.
   - Store refresh credentials in Windows Credential Manager through the OS keyring; fail closed if secure storage is unavailable.
   - Keep OAuth client ID/secret in local ignored environment configuration. Never ask the founder to paste secrets into chat.
   - Clear stored credentials on disconnect and document how to revoke the app in Google Account security settings.
4. **Email sender**
   - Construct a plain-text and HTML MIME message with a fixed recipient from protected configuration.
   - Send only via Gmail API `users.messages.send` with `userId=me`.
   - Validate recipient server-side immediately before sending; do not trust a frontend-supplied recipient.
   - Add a stable report identifier and idempotency record to prevent duplicate sends after retries.
5. **Delivery scheduler**
   - Use timezone-aware scheduling with IANA timezone `America/Chicago`, Monday-Friday at 06:00.
   - Do not implement this as a fixed 24-hour interval; daylight-saving transitions must preserve 6:00 AM local wall time.
   - Do not depend on the generic AI mission scheduler being resumed. Run a dedicated, disabled-by-default delivery scheduler.
   - Missed-run policy: do not send stale briefings automatically after a long outage; record missed delivery and alert in the local dashboard.
   - If report generation is incomplete, data is stale, or Gmail is disconnected, do not send a misleading empty/partial report. Record the reason and surface a local alert.
6. **Audit and status**
   - Persist report ID, scheduled time, attempted time, completion status, recipient hash or masked address, Gmail message ID, and sanitized error code.
   - Never log message bodies or OAuth credentials in delivery telemetry.
   - Retain report content in Buddy's own report archive, not by reading Gmail.
   - Use retry with bounded backoff for transient errors; never create duplicate messages.
7. **Local-first boundary**
   - Gmail delivery is the one explicitly approved outbound network capability.
   - It does not enable general internet research, browsing, stock feeds, sports odds feeds, job-board access, or cloud AI.
   - Research sources must be separately approved and implemented.

## Test and activation gates

Automatic delivery remains OFF until all gates pass:

1. Configure a Google Cloud project and enable Gmail API.
2. Configure OAuth consent screen and exact loopback redirect URI.
3. Add the founder as an OAuth test user if the app is in testing mode.
4. Add local OAuth client settings and the verified founder recipient to ignored local configuration.
5. Complete Google authorization and verify the connected account identity.
6. Verify granted scopes; fail closed if any unapproved Gmail scope is present.
7. Verify secure refresh-token storage and successful token refresh.
8. Run unit tests for recipient allowlisting, scope validation, state expiry/replay, token-store failure, duplicate prevention, timezone/DST scheduling, and failure handling.
9. Send one founder-approved test email to the exact configured founder address.
10. Confirm delivery and audit record; verify inbox features work, delete/trash/reply-send paths are unavailable, and the sender rejects every recipient except the founder's verified address.
11. Only after founder review, explicitly enable weekday automatic delivery.

## Google OAuth testing caveat

For an External OAuth consent screen left in Testing, Google documents that refresh tokens generally expire after seven days when non-profile scopes such as Gmail scopes are requested. A durable unattended schedule therefore requires resolving the app's publishing/verification configuration or an explicit recurring reauthorization procedure before enabling production delivery. Do not assume a Testing-mode token will remain valid indefinitely.

## Required local configuration (names only; never commit values)

- `GMAIL_OAUTH_CLIENT_ID`
- `GMAIL_OAUTH_CLIENT_SECRET`
- `GMAIL_FOUNDER_EMAIL`
- `GMAIL_OAUTH_REDIRECT_URI` (fixed to the loopback callback)
- OS credential store availability for refresh token

Do not add these values to chat, Git, logs, or the frontend.

## Release behavior

- Integration starts disconnected and delivery disabled.
- Buddy's global mission pause and emergency stop remain unchanged.
- Gmail delivery is separately controlled and cannot resume missions.
- No emails are sent merely because OAuth connection succeeds.
- Inbox reading and approved label actions become available after account connection and founder authorization.
- Daily Briefing email delivery remains OFF until a successful test and a separate founder activation action.
- Reply drafts remain local to Buddy; no reply is sent automatically.


## Initial implementation committed

The following initial code is now on `complete-buddy-build`:

- `agent/gmail_integration.py`: OAuth connect/callback, secure refresh-token storage through Windows Credential Manager, status, inbox search/list, message reading, label actions, disconnect, and founder-only manual test send.
- `dashboard/frontend/app/gmail/page.tsx`: Gmail inbox UI, search, open message, mark read/unread, star/unstar, archive, connect/disconnect, and manual test email.
- Buddy HQ navigation link to Gmail.
- API route registration and authenticated endpoints; OAuth callback is protected by expiring one-time state.
- Default disconnected state and disabled scheduled delivery.
- Initial API tests for auth, disconnected state, unsupported actions, and founder recipient enforcement.

## Local Google Cloud setup required

1. Create/select a Google Cloud project and enable the Gmail API.
2. Configure OAuth consent screen and add the founder account as a test user while testing.
3. Create an OAuth client of type **Web application**.
4. Add this exact authorized redirect URI:
   `http://127.0.0.1:8000/api/integrations/gmail/callback`
5. Download the OAuth client JSON to:
   `secrets/gmail-oauth-client.json`
   This path is ignored by Git; never commit the file.
6. Add these local values to the project's ignored `.env`:
   - `GMAIL_FOUNDER_EMAIL=your-own-google-address`
   - `GMAIL_OAUTH_CLIENT_FILE=secrets/gmail-oauth-client.json`
   - `GMAIL_OAUTH_REDIRECT_URI=http://127.0.0.1:8000/api/integrations/gmail/callback`
7. Install the updated Python requirements, restart the backend, sign into Buddy HQ, and open the Gmail page.
8. Connect the Google account. Confirm the address matches the configured founder address.
9. Test inbox read and label actions, then send one manual test message to the founder's own address.

The OAuth client JSON is a local credential file and must never be uploaded to chat or source control. Google OAuth verification/publishing and the seven-day refresh-token behavior for External/Testing apps must be resolved before enabling unattended daily delivery.

## Not yet implemented / not yet certified

- Automated weekday 6:00 AM `America/Chicago` Daily Briefing delivery scheduler.
- Delivery idempotency and durable send audit workflow.
- Full attachment preview/download support.
- Full thread conversation rendering.
- Formal Google OAuth verification/publishing.
- Runtime test results on the founder's Windows machine.
- Security review and release certification.

**No claim is made that Gmail has been connected or that the new code has passed runtime tests yet.**
