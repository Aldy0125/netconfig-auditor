# Infrastructure workspace integration candidate

Read-only declared inventory through `/api/v1/devices`. Source is `backend/config/devices.json` via the existing authenticated FastAPI route. The local private Vite proxy uses the same origin; no external API base is used for the credential. A token is entered for one request and not retained in React state, localStorage, sessionStorage or build variables. Clear/exit discards the loaded view; refresh requires a new token. Never treat manifest interfaces or OSPF configuration as live state.

No router writes, new endpoints, authentication changes or deployment. CI uses an ephemeral token generated on the runner and the real local backend; checks unauthorized access, exact manifest values, invalid response, clearing and leaving the view, responsive themes and GET-only behavior. Candidate verification pending.
