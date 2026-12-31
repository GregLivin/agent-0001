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

    # OpenAI-compatible provider settings. Credentials remain backend-only.
    llm_provider: str = "openai_compatible"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = ""
    llm_api_key: str = ""
    llm_timeout_seconds: float = 60.0
    llm_temperature: float = 0.3
    founder_password_salt: str = ""
    founder_password_hash: str = ""
    founder_session_secret: str = ""
    founder_session_ttl_seconds: int = 43200

    # Gmail integration remains disconnected until the founder configures OAuth locally.
    gmail_oauth_client_file: str = "secrets/gmail-oauth-client.json"
    gmail_oauth_redirect_uri: str = "http://127.0.0.1:8000/api/integrations/gmail/callback"
    gmail_founder_email: str = ""

    @property
    def database_path(self) -> Path:
        return self.agent_data_dir / "agent-0001.sqlite3"


settings = Settings()
