# GitSage Frontend

React + TypeScript dashboard for the GitSage FastAPI backend.

## Included

- Repository synchronization through `POST /api/v1/github/{owner}/{repo}/sync`
- Issue listing through `GET /api/v1/issues/?skip=0&limit=100`
- Category and state filters, search, classification confidence
- Issue detail drawer with model metadata
- Summary metrics and classification distribution
- Responsive dark developer-tool interface

## Requirements

- Node.js 20.19+ or 22.12+
- GitSage backend running at `http://127.0.0.1:8000`

## Run locally

Open PowerShell in the `frontend` directory:

```powershell
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

The Vite development server proxies `/api/*` requests to `http://127.0.0.1:8000`, so the backend does not need CORS configuration for local development.

## API assumptions

The frontend expects these existing backend routes:

- `GET /api/v1/issues/?skip=0&limit=100`
- `POST /api/v1/github/{owner}/{repo}/sync?state=open&max_pages=1`
- `GET /api/v1/health`

The issue-list adapter accepts either a JSON array or an object containing an `items`, `issues`, `results`, or `data` array. If the health route in your backend uses a different path, update `checkHealth()` in `src/api.ts`; this does not affect issue listing or synchronization.

The UI intentionally shows `Not available` for priority and duplicate detection when the backend has not produced those fields. It does not invent these outputs.

## Production build

```powershell
npm run build
npm run preview
```

## Integration

Extract this folder into the GitSage project root so the structure is:

```text
GitSage/
  backend/
  datasets/
  docs/
  models/
  research/
  tests/
  frontend/
    package.json
    src/
    ...
```

Do not extract over or replace the existing backend.
