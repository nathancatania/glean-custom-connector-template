"""Configuration management for custom Glean connector."""

from functools import lru_cache

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Vendor configuration
    vendor_base_url: HttpUrl = Field(
        ...,
        description="Base URL for vendor API (e.g., https://api.yourvendor.com)",
    )
    vendor_api_key: str | None = Field(
        None,
        description="API key for vendor authentication",
    )
    vendor_page_size: int = Field(
        100,
        description="Number of items to fetch per page from vendor API",
        ge=1,
        le=1000,
    )

    # Glean configuration
    glean_instance_name: str = Field(
        ...,
        description="Glean instance name (e.g., mycompany)",
    )
    glean_indexing_api_key: str = Field(
        ...,
        description="API key for Glean Indexing API",
    )
    glean_client_api_key: str | None = Field(
        None,
        description="API key for Glean Client API (if different from indexing key)",
    )
    glean_datasource_id: str = Field(
        "custom-vendor",
        description="ID of the datasource in Glean",
    )
    glean_datasource_display_name: str = Field(
        "Custom Vendor",
        description="Display name for the datasource in Glean",
    )

    # Sync configuration
    sync_batch_size: int = Field(
        50,
        description="Number of documents to push to Glean in a single batch",
        ge=1,
        le=100,
    )
    sync_users_enabled: bool = Field(
        True,
        description="Whether to sync users from vendor",
    )
    sync_groups_enabled: bool = Field(
        True,
        description="Whether to sync groups from vendor",
    )
    sync_documents_enabled: bool = Field(
        True,
        description="Whether to sync documents from vendor",
    )
    sync_document_types: list[str] = Field(
        default_factory=lambda: ["all"],
        description="Document types to sync (e.g., ['tickets', 'conversations']). Use ['all'] to sync all types.",
    )

    # Feature flags
    dry_run: bool = Field(
        False,
        description="If true, fetch data but don't push to Glean",
    )
    output_json: bool = Field(
        False,
        description="If true, save JSON files of data that would be sent to Glean (only works with dry_run)",
    )
    output_json_dir: str = Field(
        "vendor-sync-output",
        description="Directory to save JSON output files when output_json is enabled",
    )
    verify_ssl: bool = Field(
        True,
        description="Whether to verify SSL certificates",
    )
    
    # Permissions settings
    default_permissions: str = Field(
        "datasource-users",
        description="Default permissions for documents: 'none', 'owner', 'datasource-users', 'all-users'",
        pattern="^(none|owner|datasource-users|all-users)$",
    )



@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
