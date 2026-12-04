import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def load_jobs() -> dict:
    with open(BASE_DIR / "jobs.json", encoding="utf-8") as file:
        data = json.load(file)

    environments = data.get("environments")
    if not isinstance(environments, list) or not environments:
        raise ValueError("jobs.json must contain a non-empty 'environments' list")

    default_interval = data.get("default_interval_hours")

    for env in environments:
        name = env.get("name", "<unnamed>")
        interval = env.get("interval_hours", default_interval)
        if interval is None or interval <= 0:
            raise ValueError(
                f"Environment '{name}' must have a positive 'interval_hours' (or 'default_interval_hours')"
            )

        has_bucket = bool(env.get("bucket"))
        has_db = bool(env.get("db_secret") and env.get("bastion"))

        if not has_bucket and not has_db:
            raise ValueError(
                f"Environment '{name}' must define 'bucket', or both 'db_secret' and 'bastion'"
            )

        if has_bucket and not env.get("rclone_secret"):
            raise ValueError(
                f"Environment '{name}' defines 'bucket' but is missing 'rclone_secret'"
            )

    return data