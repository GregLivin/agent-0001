from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    agent_id: str = "AGENT-0001"
    agent_name: str = "Agent-0001"
    agent_env: str = "development"
    agent_data_dir: Path = Path("./data")
    agent_bind_host: str = "127.0.0.1"
    agent_port: int = 8000

    @property
    def database_path(self) -> Path:
        return self.agent_data_dir / "agent-0001.sqlite3"


settings = Settings()
