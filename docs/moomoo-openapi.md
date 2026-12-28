# Future moomoo OpenAPI boundary

## Current scope

This repository does not implement a moomoo connection. The current milestone is a minimal, reproducible NautilusTrader setup with a synthetic-data backtest.

Future moomoo work should use a custom NautilusTrader adapter over moomoo's current cloud OpenAPI. It must not migrate legacy OpenD code or add the `moomoo-api` package.

## Why `moomoo-api` is excluded

The `moomoo-api` PyPI package is associated with the legacy OpenD/Protobuf gateway SDK. This project targets moomoo's current cloud REST and WebSocket OpenAPI instead. Using that package would create the wrong transport boundary and conflict with the planned Nautilus adapter design.

The optional `moomoo` dependency group therefore contains only direct-client building blocks:

- `httpx` for REST transport
- `websockets` for quote and trade streams
- `pydantic` for response and domain models
- `cryptography` for future authentication and security work

Installing the extra does not add moomoo clients or change runtime behavior.

## Official service surfaces

- REST: `https://webapi.moomoo.com`
- Quote WebSocket: `wss://webapi-quote.moomoo.com/ws`
- Trade WebSocket: `wss://webapi-trade.moomoo.com/ws`

Recheck the official moomoo documentation and package versions before implementation because endpoints, schemas, entitlements, and limits can change.

## Authentication direction

Prefer OAuth 2.1 with PKCE for a user-authorized application. Keep AppKey signing as a later fallback only if the selected use case requires it.

Relevant scopes are expected to include:

- `quote:read`
- `quote:write`
- `trade:read`
- `trade:write`

Never commit access tokens, refresh tokens, private-key material, account IDs, or other credentials. Use an operating-system keychain, secret manager, or encrypted runtime secret store when implementation begins.

## Future adapter ownership

A future implementation should own these responsibilities inside the project:

- OAuth/token lifecycle and signed-request fallback
- HTTP retries, pagination, business-error parsing, and quota handling
- quote and trade WebSocket authentication, heartbeat, reconnect, resubscription, and stale-state handling
- moomoo symbol-to-Nautilus instrument mapping
- historical-data and subscription normalization
- order submission, modification, cancellation, fill translation, account reports, and reconciliation
- serializable configuration and node-registration factories

The adapter should submit typed Nautilus data/events through official client interfaces. It must not mutate Nautilus core state directly.

## Implementation gates

1. Complete market-data and instrument mapping without account credentials.
2. Import a bounded historical range into a versioned catalog.
3. Validate mapping, precision, adjustment policy, pagination, and deduplication.
4. Implement simulated-account order workflows and reconciliation.
5. Add a read-only monitor before considering any account-affecting controls.
6. Require a separate explicit live-trading gate, stable dependency review, and operator action before real-capital code is enabled.

No live-trading implementation belongs in this repository milestone.