# Buddy Gmail Daily Briefing Integration

**Status:** Approved design; implementation not yet enabled.
**Target branch:** `complete-buddy-build`
**Owner:** Founder
**Timezone:** `America/Chicago`
**Delivery schedule:** Monday-Friday at 6:00 AM local time.

## Founder authorization

The founder approved an outbound-only Gmail integration for automatic weekday delivery of Buddy's Daily Briefing, restricted to the founder's own verified email address, after testing.

This approval authorizes implementation of the described capability. It does not authorize connecting an account, creating Google Cloud credentials, sending an email, enabling the schedule, or activating Buddy's paused mission engine without the founder completing the relevant setup and tests.

## Permission boundary

- Request Gmail API scope `https://www.googleapis.com/auth/gmail.send` only for Gmail access.
- Use OpenID Connect identity scopes only if needed to identify and verify the connected Google account; do not request Gmail read, compose, modify, metadata, labels, settings, or full-mailbox scopes.
- Use the Gmail API, not SMTP/IMAP.
- No inbox, message, thread, attachment, draft, label, settings, or mailbox-reading endpoints.
- No sending to arbitrary recipients. The recipient must equal a founder-configured, verified address stored in Buddy's protected configuration.
- Reject CC, BCC, additional recipients, aliases, and recipient overrides.
- No other external email may use this integration.
- Do not expose OAuth access or refresh tokens, client secrets, authorization codes, or raw credentials in logs, API responses, UI, or activity details.

Google classifies `gmail.send` as a sensitive scope that permits sending only; it does not grant mailbox read or modify privileges. The Gmail API is preferred over SMTP/IMAP because the latter requires the broad `mail.google.com` scope.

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
10. Confirm delivery and audit record; verify the integration cannot read inbox content or send to any other recipient.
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
- No email is sent until a successful test and a separate founder activation action.
