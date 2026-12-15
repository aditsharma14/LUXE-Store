# FDE findings: what I fixed, and what to raise with the client

## Fixed in this repo (the AI feature is ours)

| # | Problem | Fix |
|---|---|---|
| 1 | `asyncio.gather` over the two input guards: if one guard **errored** (Groq 413/429), the whole try/except failed open and a **positive** Prompt Guard verdict was thrown away. Injections reached the agent. | `return_exceptions=True`. Block if any guard says yes; fail open only for the guard that errored (`pipeline.py`). |
| 2 | `gpt-oss-safeguard-20b` on the free tier allows 2000 tokens/min. With no completion cap, a single request reserved 2418 tokens, so it got **413 on every attempt** and the guard was silently off. | `max_completion_tokens=256` (`guardrails.py`). |
| 3 | An unparseable guard reply (no JSON, no score) returned "safe" silently. | It now raises, so it is logged as a guard error. JSON is pulled out with a regex. |
| 4 | The eval checked "blocked?" by comparing text. The agent's off-topic refusal is the **same sentence** as the guardrail message, so the eval was flaky. | The pipeline returns `"blocked": True`, and the eval reads that flag. |
| 5 | The frontend aborts every request after 20 s. A chat makes 3–4 model calls; with free-tier retries it often takes longer, so the user saw "Something went wrong" even though the backend succeeded. | Chat gets its own 90 s timeout (`api/chat.js`). |
| 6 | Unpinned `fastapi` 0.166+ crashes at startup with `logfire.instrument_fastapi`. | Pinned `fastapi<0.166`. |
| 7 | No message length limit. Each message costs 3–4 LLM calls, and Prompt Guard reads only about 512 tokens, so a payload can hide after a long harmless preamble. | `CHAT_MAX_CHARS=500`. |
| 8 | `search_products` matched the keyword against `name` only. | It now matches `name` OR `description`. |

## Store auth: fixed after client sign-off

| Was | Now |
|---|---|
| Identity = whatever email the browser sent (URL, body, `X-User-Email` header) | Login/register/Google return a **signed session token** (HMAC-SHA256, 7 days, `backend/session.py`). Every protected route reads the user from `Authorization: Bearer …` (`backend/auth.py`). |
| Anyone knowing an admin's email could wipe the catalog | `require_admin` = valid token **and** `is_admin` on the user's DB document |
| `GET/DELETE /cart/{email}`, `GET /orders/{email}`: read or clear anyone's data | `GET/DELETE /cart` and `GET /orders`: your own data only |
| `POST /auth/avatar` changed anyone's avatar, no password needed | Needs a session |
| `GET /auth/is-admin?email=` let anyone probe who is an admin | Answers only for the caller's own token |
| `POST /orders` trusted the client's `price` | Price is looked up from the catalog; unknown products are rejected |
| Changing your email orphaned your cart and orders | They move to the new email; the token holds the user id, so the session survives |
| A deleted account kept "working" in the browser | Its token stops working at once (the user is re-read on every request) |

Regression check: `MONGO_DB_NAME=luxe_test python -m scripts.security_check` replays every attack above (21 checks).

## Still open (raise with the client)

1. **Token storage.** The token is kept in `localStorage`, so an XSS bug could steal it. The app escapes HTML everywhere, but an httpOnly cookie plus CSRF protection is the stronger next step.
2. **No login rate limit.** Passwords can be brute-forced; add rate limiting or a lockout.
3. **Category data is inconsistent.** The catalog has both `Men` and `men` (and so on); normalize the data on ingest.
4. **Secrets shipped in the handover zip:** `.env` (Mongo URI with password, Groq, Logfire, Portkey keys) and `.logfire/logfire_credentials.json`. Rotate them all.
5. **No rate limit on `/chat`.** Every message spends Groq quota, so one user can exhaust it for everyone.
6. **Chat has no memory.** Each message stands alone, so "show cheaper ones" fails. Send the last few turns as `message_history`.
