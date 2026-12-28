# Development setup — Windows 11

## Requirements

- Windows 11
- Python 3.11 or newer (Python 3.13 is supported by the project constraints; verify installed packages locally)
- Node.js LTS compatible with the pinned Next.js toolchain
- Git
- VS Code (recommended)

## First-time setup

From the repository root in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Install the dashboard dependencies:

```powershell
Set-Location dashboard\frontend
npm ci
Set-Location ..\..
```

Edit the local `.env` only on your computer. Set `LLM_API_KEY` and `LLM_MODEL` for an OpenAI-compatible model provider. Keep the key private and never commit `.env`.

## Start services

Terminal 1, from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn agent.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Terminal 2:

```powershell
Set-Location dashboard\frontend
npm run dev
```

Open `http://localhost:3000`. API health and interactive development docs are at `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/docs`.

## Verify backend

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Security notes

The development API is unauthenticated and loopback-only. Do not bind it to `0.0.0.0`, forward its port, or expose it publicly. Do not paste provider keys into chat, source files, screenshots, or GitHub. Remote/mobile access requires authentication, HTTPS, scoped permissions, and secure secret storage first.
