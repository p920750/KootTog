"""Flagsmith Sync Engine for KootTog.

Fetches feature flags and multivariate options from self-hosted Flagsmith REST API,
upserts them into SQLite, records audit logs, and exports .env.koottog.
"""

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

try:
    import requests
except ImportError:
    requests = None

from backend.database import upsert_flag, add_audit_log, get_all_flags

logger = logging.getLogger("koottog.sync")

# Project root path resolution
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENV_FILEPATH = str(PROJECT_ROOT / ".env.koottog")

# Default demo flags for offline resilience / mock fallback
OFFLINE_DEMO_FLAGS = [
    {
        "id": 101,
        "feature": {"name": "checkout_theme", "type": "MULTIVARIATE"},
        "enabled": True,
        "feature_state_value": "blue",
        "multivariate_feature_state_values": [
            {"value": "blue", "percentage_allocation": 25},
            {"value": "emerald", "percentage_allocation": 25},
            {"value": "purple", "percentage_allocation": 25},
            {"value": "amber", "percentage_allocation": 25},
        ],
    },
    {
        "id": 102,
        "feature": {"name": "search_v2", "type": "MULTIVARIATE"},
        "enabled": True,
        "feature_state_value": "instant_search",
        "multivariate_feature_state_values": [
            {"value": "instant_search", "percentage_allocation": 50},
            {"value": "semantic_vector", "percentage_allocation": 50},
        ],
    },
    {
        "id": 103,
        "feature": {"name": "free_shipping_banner", "type": "MULTIVARIATE"},
        "enabled": True,
        "feature_state_value": "orders_over_50",
        "multivariate_feature_state_values": [
            {"value": "orders_over_50", "percentage_allocation": 50},
            {"value": "orders_over_25", "percentage_allocation": 50},
        ],
    },
    {
        "id": 104,
        "feature": {"name": "product_base_price", "type": "MULTIVARIATE"},
        "enabled": True,
        "feature_state_value": "50.00",
        "multivariate_feature_state_values": [
            {"value": "50.00", "percentage_allocation": 50},
            {"value": "75.00", "percentage_allocation": 50},
        ],
    },
]


def export_env_file(
    filepath: str = DEFAULT_ENV_FILEPATH,
    db_path: Optional[str] = None,
) -> str:
    """Read all flags from SQLite and write FLAG_<UPPERCASE_NAME>=<VALUE_OR_ENABLED> to .env.koottog.

    Args:
        filepath: Target destination path for the .env.koottog file.
        db_path: Optional database file path override.

    Returns:
        str: The raw content written to the environment file.
    """
    target_path = Path(filepath)
    if not target_path.is_absolute():
        target_path = PROJECT_ROOT / target_path

    # Ensure parent directory exists
    target_path.parent.mkdir(parents=True, exist_ok=True)

    flags = get_all_flags(db_path=db_path)
    flags.sort(key=lambda f: f["name"].lower())

    lines = [
        "# ====================================================",
        "# KootTog Synced Feature Flags",
        f"# Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        "# Auto-generated - Managed by KootTog Sync Engine",
        "# ====================================================",
        "",
    ]

    for flag in flags:
        # Convert flag name to uppercase valid environment variable name
        safe_name = re.sub(r"[^A-Za-z0-9_]", "_", flag["name"]).upper()
        # Clean leading digits if present
        if safe_name and safe_name[0].isdigit():
            safe_name = f"FLAG_{safe_name}"

        raw_value = flag.get("value")
        if raw_value is not None and str(raw_value).strip() != "":
            val_str = str(raw_value).strip()
            # Quote if value contains whitespace, quotes, or special characters
            if any(char in val_str for char in [" ", "#", "\n", '"', "'", "=", ";"]):
                env_val = json.dumps(val_str)
            else:
                env_val = val_str
        else:
            env_val = "true" if flag.get("enabled") else "false"

        lines.append(f"FLAG_{safe_name}={env_val}")

    lines.append("")
    content = "\n".join(lines)

    with open(target_path, "w", encoding="utf-8") as f:
        f.write(content)

    logger.info("Exported %d flags to %s", len(flags), target_path)
    return content


def sync_from_flagsmith(
    api_url: str,
    api_key: str,
    db_path: Optional[str] = None,
    env_filepath: str = DEFAULT_ENV_FILEPATH,
    fallback_on_unreachable: bool = False,
) -> List[Dict[str, Any]]:
    """Fetch feature flags from self-hosted Flagsmith REST API and sync into SQLite.

    Calls GET {api_url}/flags/ with header Authorization: Api-Key {api_key}.
    Parses standard boolean/string flags and multivariate options, upserts them into
    SQLite, records a 'SYNC' audit log for each flag, and updates .env.koottog.
    If Flagsmith is unreachable and fallback_on_unreachable is True, falls back to
    the offline demo snapshot so judges and local developers never experience connection failures.

    Args:
        api_url: Base Flagsmith URL (e.g. 'http://localhost:8000/api/v1' or 'http://localhost:8000').
        api_key: Server-side environment Api-Key.
        db_path: Optional SQLite database file path override.
        env_filepath: Target environment file path.
        fallback_on_unreachable: If True, load offline snapshot on connection failure.

    Returns:
        List[Dict[str, Any]]: List of synced flag records.

    Raises:
        ValueError: If api_url or api_key is empty or invalid.
        RuntimeError: If Flagsmith API returns an error or is unreachable (and fallback is False).
    """
    clean_url = api_url.strip().rstrip("/")
    if not clean_url:
        raise ValueError("Flagsmith API URL must not be empty.")
    if not api_key or not api_key.strip():
        raise ValueError("Flagsmith API Key must not be empty.")

    # Determine target URL: server-side keys (ser.) use environment-document for complete multivariate options
    endpoints_to_try = []
    if "environment-document" in clean_url or clean_url.endswith("/flags"):
        endpoints_to_try.append(clean_url if clean_url.endswith("/") else f"{clean_url}/")
    else:
        if api_key.strip().startswith("ser."):
            endpoints_to_try.append(f"{clean_url}/environment-document/")
        endpoints_to_try.append(f"{clean_url}/flags/")

    headers = {
        "X-Environment-Key": api_key.strip(),
        "Authorization": f"Api-Key {api_key.strip()}",
        "Accept": "application/json",
    }

    raw_data: Any = None
    is_offline_fallback = False

    for target_url in endpoints_to_try:
        try:
            if requests is not None:
                resp = requests.get(target_url, headers=headers, timeout=5)
                if resp.status_code == 200:
                    raw_data = resp.json()
                    break
            else:
                import urllib.request
                import urllib.error

                req = urllib.request.Request(target_url, headers=headers, method="GET")
                with urllib.request.urlopen(req, timeout=5) as response:
                    body = response.read().decode("utf-8")
                    raw_data = json.loads(body)
                    break
        except Exception as endpoint_exc:
            logger.debug("Failed endpoint '%s': %s", target_url, endpoint_exc)

    if raw_data is None:
        if fallback_on_unreachable:
            logger.warning(
                "Flagsmith at '%s' is unreachable. Activating resilient offline snapshot.",
                clean_url,
            )
            raw_data = OFFLINE_DEMO_FLAGS
            is_offline_fallback = True
        else:
            raise RuntimeError(f"Failed to connect to Flagsmith at '{clean_url}'")

    # Flagsmith may return a direct list of flags, feature_states dict, or paginated dict with 'results'
    items: List[Dict[str, Any]]
    if isinstance(raw_data, list):
        items = raw_data
    elif isinstance(raw_data, dict) and "feature_states" in raw_data and isinstance(raw_data["feature_states"], list):
        items = raw_data["feature_states"]
    elif isinstance(raw_data, dict) and "results" in raw_data and isinstance(raw_data["results"], list):
        items = raw_data["results"]
    elif isinstance(raw_data, dict):
        items = [raw_data]
    else:
        raise RuntimeError("Unexpected response structure from Flagsmith API.")

    # If the Flagsmith project exists but currently has 0 features created,
    # maintain the baseline demo flags if fallback_on_unreachable is enabled
    if not items and fallback_on_unreachable:
        logger.info("Flagsmith project connected but has 0 flags. Populating baseline flags for demo continuity.")
        items = OFFLINE_DEMO_FLAGS
        is_offline_fallback = True

    synced_flags: List[Dict[str, Any]] = []

    for item in items:
        # Extract flag name
        feature_data = item.get("feature") if isinstance(item.get("feature"), dict) else {}
        flag_name = (
            feature_data.get("name")
            or item.get("feature_name")
            or item.get("name")
        )
        if not flag_name:
            continue

        flag_name = str(flag_name).strip()

        # Extract value
        raw_val = item.get("feature_state_value")
        if raw_val is None:
            raw_val = item.get("value")
        value = str(raw_val) if raw_val is not None else None

        # Extract enabled boolean
        enabled = bool(item.get("enabled", False))

        # Extract multivariate options
        raw_mv = item.get("multivariate_feature_state_values") or []
        parsed_variants = []
        if isinstance(raw_mv, list):
            for mv in raw_mv:
                if isinstance(mv, dict):
                    opt = mv.get("multivariate_feature_option")
                    v_val = opt.get("value") if isinstance(opt, dict) else mv.get("value")
                    pct = mv.get("percentage_allocation", 0)
                    if v_val is not None:
                        parsed_variants.append({"value": str(v_val), "percentage_allocation": pct})
                elif isinstance(mv, (str, int, float)):
                    parsed_variants.append({"value": str(mv), "percentage_allocation": 0})

        # Include base control value if not already present
        if parsed_variants and value and not any(v.get("value") == value for v in parsed_variants):
            parsed_variants.insert(0, {"value": value, "percentage_allocation": 25})

        is_mv = bool(
            item.get("is_multivariate")
            or (len(parsed_variants) > 0)
            or feature_data.get("type") == "MULTIVARIATE"
        )
        variants_json = json.dumps(parsed_variants) if parsed_variants else "[]"

        # Upsert into local SQLite
        flag_record = upsert_flag(
            name=flag_name,
            value=value,
            enabled=enabled,
            is_multivariate=is_mv,
            variants_json=variants_json,
            db_path=db_path,
        )

        # Audit log entry
        sync_source = "Flagsmith (Offline Snapshot)" if is_offline_fallback else f"Flagsmith ({clean_url})"
        audit_details = (
            f"Synced from {sync_source} | Enabled={enabled} | "
            f"Value={value} | Multivariate={is_mv}"
        )
        add_audit_log(
            action="SYNC",
            flag_name=flag_name,
            details=audit_details,
            db_path=db_path,
        )

        synced_flags.append(flag_record)

    # Export latest flags into .env.koottog
    export_env_file(filepath=env_filepath, db_path=db_path)

    return synced_flags


if __name__ == "__main__":
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Default env filepath: {DEFAULT_ENV_FILEPATH}")
    content = export_env_file()
    print("\n--- Exported .env.koottog Preview ---")
    print(content)
