# Approved NBA and Webull Data Integrations

**Status:** Founder-approved architecture and read-only data scope. No provider accounts are connected and no credentials have been configured.

## Founder decision

The founder approved:
- Keep Buddy's AI inference local on Ollama.
- Permit outbound network access only to explicitly approved NBA, Webull, and Gmail service endpoints.
- Keep general web browsing, arbitrary HTTP requests, and unapproved domains blocked.
- NBA integration for sports intelligence data and analysis.
- Webull market data plus actual account balances and positions, only if Webull permits an account-data-only authorization.
- No trading authority: no order placement, replacement, cancellation, transfer, deposit, withdrawal, or other brokerage actions.

This is a permission decision, not a claim that access is already available.

## Network security boundary

- Implement a centralized outbound egress policy in the backend. Do not let departments or model-generated text issue arbitrary HTTP requests.
- Permit only exact HTTPS hostnames and ports required by the approved provider integrations and OAuth flows. No wildcard domains, user-controlled base URLs, redirects to unapproved hosts, raw IP destinations, or arbitrary proxy settings.
- Validate DNS results and each redirect/connection target against the allowlist; reject private, loopback, link-local, multicast, and reserved destinations except the explicitly configured loopback OAuth callback.
- Keep local Ollama traffic on loopback and do not route prompts or private memory to provider APIs.
- Gmail remains the separately approved integration and must retain its founder-only recipient restriction.
- Log provider, endpoint class, time, status, and request correlation IDs; never log credentials, tokens, signed headers, or sensitive account payloads.
- Use separate provider clients, credential stores, permission checks, and audit events. No generic tool that accepts arbitrary URLs.
- Fail closed if provider hostname, credential, scope, subscription, or permission checks fail.
- Outbound access remains off until each integration passes tests and founder activates it.

## NBA Sports Intelligence

### Approved data use
- Game schedules, scores, game status, box scores, player/team statistics, historical statistics, and game results.
- Use these for matchup analysis, statistical projections, prediction tracking, and post-game evaluation.
- Sports reports remain informational research only. No betting, wagering, sportsbook connection, or bet placement.
- Clearly distinguish source facts, computed statistics, projections, and uncertainty.
- Store source, retrieval time, event/game identifiers, season, and freshness.
- Cache data within provider terms and respect documented quotas and attribution requirements.
- Do not use unofficial scraping or browser automation as a substitute for a permitted API.

### Provider onboarding
- Use the official NBA Developer Portal app registration and enable only the required API products.
- Do not commit API keys or secrets. Store them in Windows Credential Manager.
- Verify exact available endpoints, quota, data retention, display, redistribution, and commercial-use rights before enabling production or subscription reports.
- If API terms do not grant commercial redistribution, keep the integration personal/internal and do not resell raw or derived NBA data until permission is obtained.

## Webull Market and Account Intelligence

### Approved data use
- Market data for configured founder watchlists.
- Actual account list, balances, cash/buying power values, and positions only if Webull grants an account-data-only/non-trading capability.
- Display account data privately in Buddy HQ; restrict it to the founder's authenticated session.
- Persist only the minimum required snapshots and metadata. Encrypt sensitive account payloads at rest and apply retention controls.
- Label quote timestamps, exchange session, delayed/real-time status, and entitlement. Never present delayed or stale data as real time.
- Do not calculate or claim tax basis, realized P&L, or performance unless source fields and calculation methodology are verified.

### Explicit no-trading boundary
- Do not implement order, preview-order, replace-order, cancel-order, trading strategy execution, transfer, deposit, or withdrawal endpoints.
- Do not include trading SDK modules or trading tools in the agent tool registry.
- Do not request or store credentials with trading authority if Webull offers a non-trading option.
- Before account connection, verify with Webull whether account balance/positions can be authorized without order permissions. Prefer a documented Non-Trading authorization capability.
- If Webull requires broad trading permission for direct OpenAPI account endpoints, do not connect live brokerage account credentials under this approval. Use market data only and ask the founder for a separately reviewed alternative.
- No live or simulated trading action may be initiated by this integration. Simulated portfolio remains a separate local research ledger.

### Provider onboarding
- Use Webull's official developer application process and current API documentation.
- Verify separate OpenAPI market-data subscription and product entitlements. Webull states standard mobile/desktop quote subscriptions do not automatically apply to OpenAPI.
- Use sandbox for connectivity tests where available; clearly label sandbox or delayed data.
- Store App Key, App Secret, and any user authorization token in Windows Credential Manager, never in SQLite, source control, browser storage, logs, or chat.
- Enforce endpoint-level allowlists; the market-data client and account-read client must expose only approved GET/read operations.

## Dashboard and reporting

- Add NBA Data status, data freshness, schedules/results, player/team lookup, and prediction evaluation to Sports Intelligence.
- Add Webull Data status, market watchlists, quote snapshots, account balances, and positions to Finance.
- Show provider connection status, granted permissions, last successful sync, last error, and data timestamp.
- Separate actual brokerage account figures from Buddy's simulated portfolio and business ledgers.
- Account values are private founder data and must not enter public reports or subscription products.
- Never expose API credentials in the frontend.

## Test and activation gates

1. Unit tests verify exact hostname allowlists and reject unapproved URLs, redirects, IP literals, and private network destinations.
2. Test provider clients against mocks and provider sandbox where available.
3. Verify no provider integration can invoke trading, messaging, transfer, or other write endpoints.
4. Verify no model-generated instruction can bypass the typed provider tools or approval layer.
5. Verify credential redaction, encryption, access control, audit logging, rate limiting, stale-data warnings, and graceful provider outages.
6. Verify Buddy continues local inference with all external providers disabled.
7. Activate one provider at a time only after tests pass and the founder explicitly enables it.

## Official provider references

- NBA Developer Portal: https://developer.nba.com/get-started
- NBA Developer Terms: https://developer.nba.com/terms
- Webull OpenAPI overview: https://developer.webull.com/apis/docs/about-open-api/
- Webull Market Data API: https://developer.webull.com/apis/docs/market-data-api/overview/
- Webull Market Data FAQ: https://developer.webull.com/apis/docs/market-data-api/faq/
- Webull Accounts API: https://developer.webull.com/apis/docs/trade-api/account/
- Webull Cloud MCP capability authorization: https://developer.webull.com/apis/docs/AI-friendly-Resources/mcp/
- Webull Connect API: https://developer.webull.com/apis/docs/connect-api/about-connect-api/

## Current implementation status

Design and founder permission are approved. Provider clients, outbound egress enforcement, dashboard data views, credential setup, account authorization, and end-to-end tests are not yet implemented. No live account has been connected.
