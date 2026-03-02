from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExitCodes:
    OK: int = 0
    PARSE_ERROR: int = 2
    CASSETTE_SCHEMA_ERROR: int = 3
    REPLAY_MISMATCH: int = 4
    RULES_ERROR: int = 5
    SECRETS_FOUND: int = 6
