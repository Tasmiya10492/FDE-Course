"""Application configuration managed through Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Locate the .env file in the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Load and validate application settings."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Required: application cannot start without a database connection.
    database_url: str
    # Secret used to sign browser session cookies.
    session_secret: str = ""

    # Dedicated secret for pseudonymizing MCP audit identities.
    mcp_audit_hmac_secret: str = ""

    # Snowflake warehouse connection settings.
    warehouse_backend: Literal["demo", "snowflake", "databricks"] = "demo"
    snowflake_account: str = ""
    snowflake_user: str = "DAY23_MCP_SERVICE"
    snowflake_warehouse: str = "COMPUTE_WH"
    snowflake_database: str = "DAY23_MCP_DEMO"
    snowflake_schema: str = "RAW"
    snowflake_role: str = "DAY23_MCP_READONLY"
    snowflake_private_key_path: str = ""
    snowflake_private_key_passphrase: str = ""

    # Databricks SQL Warehouse OAuth M2M settings.
    databricks_server_hostname: str = ""
    databricks_http_path: str = ""
    databricks_client_id: str = ""
    databricks_client_secret: str = ""
    databricks_catalog: str = "day23_demo"
    databricks_schema: str = "raw"

    # API keys for trusted machine-to-machine callers.
    employee_api_key: str = ""
    hr_api_key: str = ""

    # Optional Microsoft Entra ID authentication settings.
    entra_enabled: bool = False
    entra_client_id: str = ""
    entra_client_secret: str = ""
    entra_tenant_id: str = ""
    entra_redirect_uri: str = "http://localhost:8000/auth/entra/callback"
    entra_api_audience: str = ""
    # Public resource URL identifying the governed HTTP MCP server.
    entra_mcp_resource_url: str = "http://localhost:8001"

    # Local MCP authentication is strictly for development and testing.
    local_mcp_auth_enabled: bool = False
    local_mcp_auth_secret: SecretStr = SecretStr("")

    # Explicit comma-separated origins allowed to call the API.
    # Empty means no cross-origin browser access is allowed.
    cors_allowed_origins: str = ""

    # Optional settings with sensible defaults.
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "nomic-embed-text:latest"
    ollama_chat_model: str = "qwen3.5:2b"
    ollama_simple_chat_model: str = "qwen2.5:0.5b"
    ollama_fallback_chat_model: str = ""
    daily_model_cost_limit: str = "1.00"
    daily_model_token_limit: int = 100000

    # Controls whether interactive API documentation is enabled.
    environment: Literal["development", "test", "production"] = "development"

    @property
    def docs_enabled(self) -> bool:
        """Enable interactive API documentation only in development."""
        return self.environment == "development"

    @property
    def cors_origins(self) -> list[str]:
        """Return validated, non-empty HTTP or HTTPS origins."""
        origins = []

        for value in self.cors_allowed_origins.split(","):
            origin = value.strip().rstrip("/")

            if not origin:
                continue

            parsed = urlsplit(origin)

            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
                or "*" in origin
            ):
                raise ValueError(f"Invalid CORS origin: {origin}")

            try:
                _ = parsed.port
            except ValueError:
                raise ValueError(f"Invalid CORS origin: {origin}") from None

            origins.append(origin)

        return origins


@lru_cache
def get_settings() -> Settings:
    """Return a cached application settings instance."""
    return Settings()  # pyright: ignore[reportCallIssue]
