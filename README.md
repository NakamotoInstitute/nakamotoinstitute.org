# Satoshi Nakamoto Institute

Website: FastAPI headless CMS in `server/`, Next.js frontend in `client/`.

## Server

Needs Docker Compose. `just` wraps it.

```sh
cd server
echo ENV=local > .justenv
just build && just up   # runs migrations and content import
```

API: http://localhost:8000. For local PDFs/ePubs, unzip
https://cdn.nakamotoinstitute.org/docs/sni-docs.zip into `server/static/docs`.

## Client

```sh
cd client
cp .env.example .env.local
bun install && bun dev
```

Site: http://localhost:3000.

## Checks

CI (`.github/workflows/ci.yml`) runs ruff, pytest, and `alembic check` on the
server and eslint, prettier, and tsc on the client. Test failures name the rule
that broke.

---

NakamotoInstitute.org is licensed under the GNU Affero License.
