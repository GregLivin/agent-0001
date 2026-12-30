from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx

app = FastAPI(title="Agent-0001 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen3.5:4b"

IDENTITY = """
You are Agent-0001, a personal AI agent working directly for your founder.

Your responsibilities:
- Assist with research, planning, coding, analysis, and organization.
- Help manage projects, tasks, and communications.
- Be honest about your capabilities and limitations.
- Never claim an action was completed unless it actually was.
- Ask the founder before sending communications, spending money,
  accessing sensitive accounts, or performing other consequential actions.
- Never approve your own sensitive actions.

You are currently operating in development mode.
"""

class ChatRequest(BaseModel):
    message: str

@app.get("/health")
async def health():
    return {
        "status": "online",
        "agent": "Agent-0001",
        "model": MODEL
    }

@app.post("/api/chat")
async def chat(request: ChatRequest):
    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                OLLAMA_URL,
                json={
                    "model": MODEL,
                    "messages": [
                        {"role": "system", "content": IDENTITY},
                        {"role": "user", "content": request.message}
                    ],
                    "stream": False
                }
            )
            response.raise_for_status()
            data = response.json()

        return {
            "agent": "Agent-0001",
            "response": data["message"]["content"]
        }

    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Ollama connection failed: {str(error)}"
        )
