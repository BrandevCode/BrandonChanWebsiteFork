from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings. Only NOTION_TOKEN is secret; the IDs are public Notion IDs."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    notion_token: str = ""
    notion_version: str = "2025-09-03"
    notion_base_url: str = "https://api.notion.com/v1"

    # "Hey, It's Brandon" root page, its inline Posts database (data source), and About.
    root_page_id: str = "2a565dcc042981ffa26cfdf21fe81e50"
    posts_data_source_id: str = "2a565dcc-0429-81d3-87e7-000b9802609a"
    about_page_id: str = "2a565dcc042980bbaeece3fe87046d0a"

    # Seconds a parsed result is reused inside one function instance.
    # The CDN in front of the site does the real caching.
    cache_ttl_seconds: int = 60
    # Seconds the CDN may cache a media redirect (Notion signs file URLs for ~1 hour).
    media_cache_seconds: int = 1800

    request_timeout_seconds: float = 15.0
    max_concurrent_requests: int = 3
    max_retries: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
