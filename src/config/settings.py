"""Configuration management using Pydantic Settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, validator
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Claude AI Configuration
    anthropic_api_key: str = Field(..., description="Anthropic API key for Claude")

    # JIRA Service Desk Configuration
    jira_url: str = Field(..., description="JIRA instance URL")
    jira_email: str = Field(..., description="JIRA user email")
    jira_api_token: str = Field(..., description="JIRA API token")
    jira_project_key: str = Field(default="NETOPS", description="JIRA project key")

    # Confluence Configuration
    confluence_url: str = Field(..., description="Confluence instance URL")
    confluence_email: str = Field(..., description="Confluence user email")
    confluence_api_token: str = Field(..., description="Confluence API token")
    confluence_space_key: str = Field(default="NETDOCS", description="Confluence space key")

    # Azure Configuration
    azure_subscription_id: Optional[str] = Field(default=None, description="Azure subscription ID")
    azure_tenant_id: Optional[str] = Field(default=None, description="Azure tenant ID")
    azure_client_id: Optional[str] = Field(default=None, description="Azure client ID")
    azure_client_secret: Optional[str] = Field(default=None, description="Azure client secret")

    # AWS Configuration
    aws_access_key_id: Optional[str] = Field(default=None, description="AWS access key ID")
    aws_secret_access_key: Optional[str] = Field(default=None, description="AWS secret access key")
    aws_default_region: str = Field(default="us-east-1", description="AWS default region")
    aws_session_token: Optional[str] = Field(default=None, description="AWS session token")

    # Agent Configuration
    log_level: str = Field(default="INFO", description="Logging level")
    agent_mode: str = Field(default="interactive", description="Agent mode: interactive or autonomous")
    auto_remediate: bool = Field(default=False, description="Enable automatic remediation")
    dry_run: bool = Field(default=True, description="Dry run mode (no actual changes)")

    # Webhook Configuration
    webhook_secret: Optional[str] = Field(default=None, description="Webhook secret for verification")
    webhook_port: int = Field(default=8080, description="Webhook server port")

    @validator("agent_mode")
    def validate_agent_mode(cls, v):
        """Validate agent mode is one of allowed values."""
        allowed_modes = ["interactive", "autonomous"]
        if v not in allowed_modes:
            raise ValueError(f"agent_mode must be one of {allowed_modes}")
        return v

    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate log level is one of allowed values."""
        allowed_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in allowed_levels:
            raise ValueError(f"log_level must be one of {allowed_levels}")
        return v.upper()

    def has_azure_credentials(self) -> bool:
        """Check if Azure credentials are configured."""
        return all([
            self.azure_subscription_id,
            self.azure_tenant_id,
            self.azure_client_id,
            self.azure_client_secret
        ])

    def has_aws_credentials(self) -> bool:
        """Check if AWS credentials are configured."""
        return all([
            self.aws_access_key_id,
            self.aws_secret_access_key
        ])


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """Reload settings from environment."""
    global _settings
    _settings = Settings()
    return _settings
