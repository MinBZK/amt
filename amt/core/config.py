import logging
import secrets
import tempfile
from pathlib import Path
from typing import Any, TypeVar

from pydantic import (
    computed_field,
    model_validator,
)
from pydantic_core import MultiHostUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

from amt.core.exceptions import AMTSettingsError
from amt.core.types import DatabaseSchemaType, EnvironmentType, LoggingLevelType

logger = logging.getLogger(__name__)


# Self type is not available in Python 3.10 so create our own with TypeVar
SelfSettings = TypeVar("SelfSettings", bound="Settings")

PROJECT_NAME: str = "AMT"
PROJECT_DESCRIPTION: str = "Algorithm Management Toolkit"
VERSION: str = "0.1.0"  # replace in CI/CD pipeline


class Settings(BaseSettings):
    SECRET_KEY: str = secrets.token_urlsafe(32)

    ENVIRONMENT: EnvironmentType = "local"

    LOGGING_LEVEL: LoggingLevelType = "INFO"
    LOGGING_CONFIG: dict[str, Any] | None = None
    LOG_TO_FILE: bool = False
    LOGFILE_LOCATION: Path = Path(tempfile.gettempdir())

    DEBUG: bool = False
    AUTO_CREATE_SCHEMA: bool = False
    VERIFY_SSL: bool = True

    OIDC_CLIENT_ID: str | None = None
    OIDC_CLIENT_SECRET: str | None = None
    OIDC_DISCOVERY_URL: str = "https://keycloak.rig.prd1.gn2.quattro.rijksapps.nl/realms/amt-odc-odcn-production/.well-known/openid-configuration"

    CARD_DIR: Path = Path("/tmp/")  # TODO(berry): create better location for model cards  # noqa: S108

    # todo(berry): create submodel for database settings
    APP_DATABASE_SCHEME: DatabaseSchemaType = "sqlite"
    APP_DATABASE_DRIVER: str | None = None

    APP_DATABASE_SERVER: str = "db"
    APP_DATABASE_PORT: int = 5432
    APP_DATABASE_USER: str = "amt"
    APP_DATABASE_PASSWORD: str | None = None
    APP_DATABASE_DB: str = "amt"

    APP_DATABASE_FILE: str = "/database.sqlite3"

    # Keep the pool small, but make sure a request that cannot get a connection fails fast, stale connections
    # are replaced and a connection that is never returned (a leak) is detected, see amt/core/db.py.
    APP_DATABASE_POOL_SIZE: int = 5
    APP_DATABASE_POOL_MAX_OVERFLOW: int = 5
    APP_DATABASE_POOL_TIMEOUT_SECONDS: int = 10
    APP_DATABASE_POOL_RECYCLE_SECONDS: int = 1800
    APP_DATABASE_POOL_LEAK_SECONDS: int = 300

    model_config = SettingsConfigDict(extra="ignore", env_file=".env")

    # FastAPI CSRF Protect Settings
    CSRF_PROTECT_SECRET_KEY: str = secrets.token_urlsafe(32)
    CSRF_TOKEN_LOCATION: str = "header"  # noqa: S105
    CSRF_TOKEN_KEY: str = "csrf-token"  # noqa: S105
    CSRF_COOKIE_SAMESITE: str = "strict"

    TASK_REGISTRY_URL: str = "https://task-registry.rijksapp.nl"

    ALGORITMEREGISTER_URL: str = "https://deployment-1-algor-dev.kind"
    ALGORITMEREGISTER_TOKEN_URL: str = "https://keycloak.kind/realms/algor-dev-local/protocol/openid-connect/token"  # noqa: S105
    ALGORITMEREGISTER_CLIENT_ID: str = "authentication-client"

    @computed_field
    @property
    def ALGORITMEREGISTER_BASE_API_URL(self) -> str:
        return f"{self.ALGORITMEREGISTER_URL}/aanleverapi"

    @computed_field
    @property
    def ALGORITMEREGISTER_API_URL(self) -> str:
        return f"{self.ALGORITMEREGISTER_BASE_API_URL}/v1_0"

    OBJECT_STORE_URL: str = "localhost:9000"
    OBJECT_STORE_USER: str = "amt"
    OBJECT_STORE_PASSWORD: str = "changeme"  # noqa: S105
    OBJECT_STORE_BUCKET_NAME: str = "amt"
    OBJECT_STORE_REGION: str = "us-east-1"

    SESSION_COOKIE_NAME: str = "session_id"
    SESSION_TTL_SECONDS: int = 60 * 60  # 1 hour
    SESSION_CLEANUP_INTERVAL_SECONDS: int = 60
    SESSION_COOKIE_SECURE: bool = False

    @computed_field
    def SQLALCHEMY_ECHO(self) -> bool:
        return self.DEBUG

    @computed_field
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        default_driver: str = "aiosqlite" if self.APP_DATABASE_SCHEME == "sqlite" else "asyncpg"

        scheme: str = (
            f"{self.APP_DATABASE_SCHEME}+{self.APP_DATABASE_DRIVER}"
            if isinstance(self.APP_DATABASE_DRIVER, str)
            else f"{self.APP_DATABASE_SCHEME}+{default_driver}"
        )

        if self.APP_DATABASE_SCHEME == "sqlite":
            return f"{scheme}://{self.APP_DATABASE_FILE}"

        return str(
            MultiHostUrl.build(
                scheme=scheme,
                username=self.APP_DATABASE_USER,
                password=self.APP_DATABASE_PASSWORD,
                host=self.APP_DATABASE_SERVER,
                port=self.APP_DATABASE_PORT,
                path=self.APP_DATABASE_DB,
            )
        )

    @model_validator(mode="after")
    def _enforce_database_rules(self: SelfSettings) -> SelfSettings:
        if self.ENVIRONMENT == "production" and self.APP_DATABASE_SCHEME == "sqlite":
            raise AMTSettingsError("APP_DATABASE_SCHEME")
        return self

    @model_validator(mode="after")
    def _enforce_debug_rules(self: SelfSettings) -> SelfSettings:
        if self.ENVIRONMENT == "production" and self.DEBUG:
            raise AMTSettingsError("DEBUG")
        return self

    @model_validator(mode="after")
    def _enforce_autocreate_rules(self: SelfSettings) -> SelfSettings:
        if self.ENVIRONMENT == "production" and self.AUTO_CREATE_SCHEMA:
            raise AMTSettingsError("AUTO_CREATE_SCHEMA")
        return self


def get_settings() -> Settings:
    return Settings()
