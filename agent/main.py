"""Run the Agent-0001 API locally."""
import uvicorn
from agent.config import settings

if __name__ == "__main__":
    uvicorn.run("agent.api.main:app", host=settings.agent_bind_host, port=settings.agent_port, reload=settings.agent_env == "development")
