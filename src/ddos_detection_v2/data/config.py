"""Configuration loading and safety validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    pass


def load_config(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as stream:
        config = json.load(stream)
    if config.get("status") == "inactive_requires_explicit_approval":
        raise ConfigError("Protocol B template is inactive and cannot be used")
    features = config.get("feature_allowlist")
    excluded = config.get("excluded_features")
    if not features or len(features) != len(set(features)):
        raise ConfigError("feature_allowlist must be nonempty and unique")
    if set(features) & set(excluded or []):
        raise ConfigError("excluded feature occurs in the feature allowlist")
    if len(features) != 66 or len(excluded or []) != 16:
        raise ConfigError(f"Protocol A feature contract expected 66 inputs/16 exclusions; found {len(features)}/{len(excluded or [])}")
    needed = {"Timestamp", "Label", "Flow ID", "Source IP", "Destination IP"}
    if not needed.issubset(set(config.get("metadata_columns", []))):
        raise ConfigError("metadata_columns is missing required audit/target fields")
    groups = [set(features), set(excluded or []), set(config.get("metadata_columns", []))]
    if any(groups[i] & groups[j] for i in range(len(groups)) for j in range(i + 1, len(groups))):
        raise ConfigError("feature, exclusion and metadata column sets must be disjoint")
    if len(set.union(*groups)) != 88:
        raise ConfigError("Protocol A source schema contract must contain 88 distinct columns")
    if config.get("protocol_id") != "protocol_a_binary":
        raise ConfigError("this prototype only supports approved Protocol A")
    return config
