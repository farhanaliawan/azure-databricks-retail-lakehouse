from __future__ import annotations

import os
from dataclasses import dataclass


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Required environment variable is missing: {name}")
    return value


@dataclass(frozen=True)
class Settings:
    environment: str
    catalog: str
    landing_path: str
    checkpoint_path: str
    source_system: str = "wwi_azuresql"

    @classmethod
    def from_env(cls) -> "Settings":
        environment = os.getenv("ENVIRONMENT", "dev").lower()
        if environment not in {"dev", "test", "prod"}:
            raise ValueError("ENVIRONMENT must be one of: dev, test, prod")
        return cls(
            environment=environment,
            catalog=os.getenv("RETAIL_CATALOG", f"retail_{environment}"),
            landing_path=_required("RETAIL_LANDING_PATH").rstrip("/"),
            checkpoint_path=_required("RETAIL_CHECKPOINT_PATH").rstrip("/"),
            source_system=os.getenv("RETAIL_SOURCE_SYSTEM", "wwi_azuresql"),
        )

    def table(self, layer: str, name: str) -> str:
        if layer not in {"bronze", "silver", "gold"}:
            raise ValueError(f"Unsupported medallion layer: {layer}")
        return f"{self.catalog}.{layer}.{name}"

