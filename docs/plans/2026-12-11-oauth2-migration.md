# Plan: move wfirma-mcp from API keys to OAuth 2.0, and add a login CLI

Date: 2026-12-11
Status: draft, not started

## Why

wFirma no longer issues API keys. The server authenticates only with
`accessKey` / `secretKey` / `appKey` headers (`wfirma_mcp/client.py:15-22`),
so it cannot be used by new accounts. The supported path is OAuth 2.0
(Authorization Code grant).

## What the wFirma docs say

Source: https://doc.wfirma.pl/ (a Postman documenter; the raw collection is at
`https://doc.wfirma.pl/api/collections/10072824/UVJfkvxJ?segregateAuth=true&versionTag=latest`,
section "Autoryzacja > Oauth 2.0").

**Registering an app**
- In wFirma: *Ustawienia >> Bezpieczeństwo >> Aplikacje >> Aplikacje OAuth 2.0*.
- Fields: application name, scope, redirect address (`redirect_uri`) and
  **client IP address**.
- Only a verified company can create an app. wFirma staff review each app before
  it gets a `client_id` and `client_secret`.

**Authorization (Authorization Code grant only)**
1. Open in a browser:
   `https://wfirma.pl/oauth2/auth?response_type=code&client_id={client_id}&scope=invoices-read invoices-write&redirect_uri={redirect_uri}`
   Required: `response_type`, `client_id`, `scope`, `redirect_uri`.
2. wFirma redirects back with an `authorization_code`.
3. Exchange it at `https://api2.wfirma.pl/oauth2/token?oauth_version=2` with
   `grant_type=authorization_code`, `code`, `redirect_uri`, `client_id`,
   `client_secret`.
4. The response has an `access_token`.

**Calling the API**
- Header `Authorization: Bearer {access_token}`.
- Query parameter `?oauth_version=2` on every call.
- Query parameter `company_id={id}` selects the company. Without it, the call may
  hit the wrong company, or fail with `COMPANY ID REQUIRED` for multi-company
  accounts. `user_companies/find` lists companies.
- `inputFormat` / `outputFormat` = `xml` (default) or `json`.

**Scopes**: `<module>-read` (find/get) and `<module>-write` (add/edit/delete),
for example `invoices-read`. A call outside the granted scopes returns
`DENIED SCOPE REQUESTED`.

**Not in the docs** (we must find out by testing; see "Open questions"):
token lifetime, `expires_in`, refresh tokens, PKCE, `state` support, the token
request body format, and whether a `http://127.0.0.1` redirect is accepted.

## Current code that changes

| File | Today | After |
|---|---|---|
| `wfirma_mcp/config.py` | Reads 3 API keys from env; also parses commented-out `# KEY=` lines in `.env` | Reads OAuth client settings and the token store. Drop the commented-line fallback. |
| `wfirma_mcp/client.py` | Sends key headers, `companyId` header | Sends `Authorization: Bearer`, query `oauth_version=2` and `company_id`. Maps the new error codes. |
| `wfirma_mcp/server.py` | One `main()` that starts the server | Unchanged entry point (`wfirma-mcp`). Only the HTTP transport hardening below. |
| `wfirma_mcp/cli.py` (new) | - | `wfirma-cli` entry point with the login subcommands. |
| `wfirma_mcp/exceptions.py` | 4 codes | Add `AUTH`, `DENIED SCOPE REQUESTED`, `COMPANY ID REQUIRED`, `TOTAL REQUESTS LIMIT EXCEEDED`. Check the exact spelling (space or underscore) against a live response. |
| `scripts/probe_api.py` | Builds key headers | Uses the shared client and the stored token. |
| `.env.example`, `docker-compose.yml`, `README.md` | API keys | OAuth settings and the login flow. |

The 16 tool modules do not change. They only call `client.call(...)`.

## Design

### CLI

A separate command, `wfirma-cli`, built with `argparse` (stdlib, no new dependency):

```
wfirma-cli login [--read-only] [--port 8765]   # browser OAuth flow, saves the token
wfirma-cli companies                            # list companies from user_companies/find
wfirma-cli use <company_id>                     # store the default company
wfirma-cli status                               # who is logged in, company, scopes, token age
wfirma-cli logout                               # delete the stored token
```

`wfirma-mcp` stays the MCP server command and is not changed, so existing MCP
client configs keep working. Both commands share the same token store.

### Login flow

1. Read `client_id` and `client_secret` from `WFIRMA_CLIENT_ID` and
   `WFIRMA_CLIENT_SECRET`. The user registered the app in wFirma beforehand.
2. Start a one-shot HTTP listener on `127.0.0.1:<port>` (`http.server`), on the
   path `/callback`. The redirect URI registered in wFirma must match it exactly,
   so the default port is fixed (`8765`).
3. Make a random `state` (`secrets.token_urlsafe`). Open the authorize URL with
   `webbrowser.open`, and print it too for headless use.
4. On the callback, reject a missing or mismatched `state`, and accept only one
   request. Read `code` and stop the listener. Time out after 5 minutes.
5. POST the token request with `httpx` (form-encoded; confirm the format in
   step 0 below).
6. Save the token response and the time it was issued.
7. If the account has one company, store its id. If it has several, list them
   and ask the user to run `wfirma-cli use <id>`.

`--read-only` asks only for `*-read` scopes. Write tools then fail with
`DENIED SCOPE REQUESTED`, which is a cheap way to limit what an AI agent can do.
The full scope list is derived from the registered modules, so it stays in one
place: each module exposes `SCOPES = ("invoices",)`. The requested scopes must
fit inside the scopes set on the app in wFirma.

### OAuth library: Authlib

Use `authlib.integrations.httpx_client.AsyncOAuth2Client`. Authlib 1.6.11 is
already installed as a dependency of `fastmcp`. Declare it in `pyproject.toml`
(`authlib>=1.6`) so we don't rely on a transitive dependency.

- `create_authorization_url(url, state=...)` builds the authorize URL and the
  `state`. `scope` is space-joined, which matches the wFirma example.
- `fetch_token(token_url, code=..., redirect_uri=...)` does the exchange.
  `token_endpoint_auth_method="client_secret_post"` puts `client_id` and
  `client_secret` in the body, as the wFirma docs list them.
- `update_token=` callback plus `ensure_active_token()` refreshes the token
  automatically, if wFirma returns `refresh_token` and `expires_in`.
- It is an `httpx` client, so it can replace the plain `httpx.AsyncClient` in
  `client.py`. `token_placement="header"` sends `Authorization: Bearer`.

Rejected: `requests-oauthlib` (uses `requests`, not async), `httpx-oauth` (built
around FastAPI login, adds a dependency), raw `httpx` (we would hand-write
refresh and token expiry).

### Token storage

- File `~/.config/wfirma-mcp/token.json` (on Windows, `%APPDATA%\wfirma-mcp\token.json`).
  Create it with mode `0600`. It holds `access_token`, plus `refresh_token`,
  `expires_at`, `scope` and `company_id` when present.
- `WFIRMA_ACCESS_TOKEN` and `WFIRMA_COMPANY_ID` env vars override the file, for
  Docker and CI, where no browser and no home directory exist.
- Never log the token or put it in error messages.

Alternative: the OS keyring (`keyring` package). It is safer on desktops, but it
adds a dependency and does not work in containers. Decide in open question 5.

### Client

```python
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/xml"}
params = {"oauth_version": "2", "inputFormat": "xml", "outputFormat": "xml"}
if company_id:
    params["company_id"] = company_id
```

- Read the token from the store **on each call**. After `wfirma-cli login`, a
  running server then picks up the new token without a restart.
- If `expires_at` has passed and a `refresh_token` exists, refresh first, once,
  under an `asyncio.Lock`. Without a refresh token, raise `WfirmaAuthError`
  with the message "Session expired, run `wfirma-cli login`".
- On an `AUTH` response, raise the same error. Do not retry in a loop.
- Keep XML. A JSON switch is a separate change and is not needed for auth.
- Use one `httpx.AsyncClient` with an explicit timeout, instead of a new client per call.

### HTTP transport (fixes the critical finding from the security review)

- Bind to `127.0.0.1` by default. Allow another host only through `WFIRMA_HTTP_HOST`.
- In `docker-compose.yml`, publish `"127.0.0.1:8000:8000"`.
- Require a bearer token on the MCP endpoint (`WFIRMA_MCP_TOKEN`, checked with
  FastMCP's `StaticTokenVerifier`). Refuse to start in HTTP mode without it.
  This token protects the MCP server. It is not the wFirma token.

## Steps

0. **Spike against a real app** (blocks the rest). Register an app with redirect
   `http://127.0.0.1:8765/callback`. Run the flow by hand and record: the token
   request format, the response fields (`expires_in`? `refresh_token`?), whether
   `state` comes back, error code spellings, and how the "client IP" field behaves.
   Write the results into this file.
1. `token_store.py`: load, save and delete; env override; `0600`. Tests.
2. `oauth.py`: authorize URL, callback listener with `state` check, code
   exchange, refresh if supported. Tests with `respx` and a fake callback request.
3. `client.py`: bearer header, query parameters, new error map, shared `AsyncClient`.
   Update `tests/test_client.py`.
4. `cli.py`: subcommands. Add `wfirma-cli = "wfirma_mcp.cli:main"` to
   `[project.scripts]`, next to the existing `wfirma-mcp`.
5. HTTP transport hardening (above).
6. Remove the API-key code: env vars, the `.env` comment parser, headers in `probe_api.py`.
7. Update `README.md`, `.env.example` and `docker-compose.yml`. Add a short
   "Registering the OAuth app" section with the wFirma menu path.
8. Smoke test end to end: `wfirma-cli login`, `wfirma-cli companies`, `wfirma-mcp`, then `find_invoices`
   from Claude Code.

Each step is one commit. Steps 1-3 can go in before the CLI exists.

## Tests

- Token store: round trip, env override wins, file mode `0600` on POSIX.
- OAuth: authorize URL has every required parameter. A wrong `state` is rejected.
  A second callback is ignored. A token response is parsed and saved.
- Client: the bearer header and `oauth_version=2` / `company_id` are sent, and no
  key headers are sent. `DENIED SCOPE REQUESTED` and `AUTH` map to their exceptions.
- HTTP mode refuses to start without `WFIRMA_MCP_TOKEN`.

## Open questions

1. **Token lifetime and refresh.** The docs do not mention `expires_in` or
   `refresh_token`. If tokens expire and there is no refresh, the user has to run
   `login` again each time. The spike answers this.
2. **Loopback redirect.** Does wFirma accept `http://127.0.0.1:8765/callback`?
   If it requires HTTPS or a public domain, `login` needs a fallback: the user
   pastes the redirected URL or the code into the terminal.
3. **Client IP field.** If wFirma limits API calls to the registered IP, users on
   dynamic home IPs will break. We need to know whether the field is required and
   whether it can be a range or left empty.
4. **Distribution.** Each user registers their own app (needs a verified
   company and a wFirma review), or we register one shared public app. A shared
   app cannot keep `client_secret` secret in a local CLI. The docs do not mention
   PKCE, so per-user apps are the safe default.
5. **Token storage.** File with `0600` (planned) or the OS keyring.
