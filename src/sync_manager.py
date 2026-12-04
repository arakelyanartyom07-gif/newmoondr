from datetime import datetime, timedelta
import os
import time

from jobs_loader import load_jobs
from secrets_manager import get_secret
from rclone_config import generate_rclone_config
from rclone_runner import sync_bucket, copy_dump_to_rustfs
from database_backup import create_dump, verify_dump
from scp_transfer import open_tunnel, download_dump, close_tunnel


def run_environment(env: dict, default_interval: float | int | None) -> None:
    env_name = env["name"]
    interval_hours = env.get("interval_hours", default_interval)

    has_bucket = bool(env.get("bucket"))
    has_db = bool(env.get("db_secret") and env.get("bastion"))

    local_dump = None

    try:
        print(f"Processing environment: {env_name} (interval: {interval_hours}h)")

        config_path = generate_rclone_config(env["rclone_secret"])
        print(f"Rclone config generated: {config_path}")

        if has_bucket:
            bucket = env["bucket"]
            print(f"Synchronizing {env_name} bucket: {bucket['source']} -> {bucket['destination']}")
            sync_bucket(bucket["source"], bucket["destination"])

        if has_db:
            db_secret = get_secret(env["db_secret"])
            instance_id = env["bastion"]["instance_id"]
            database_name = db_secret["database-name"]
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

            print(f"Creating database dump for {env_name}")
            dump_result = create_dump(instance_id, db_secret)
            print(dump_result["Status"])

            verify_result = verify_dump(instance_id, db_secret)
            print(verify_result["StandardOutputContent"])

            print(f"Opening tunnel for {env_name}")
            session = open_tunnel(instance_id)
            try:
                print(f"Downloading {database_name}.dump")
                local_dump = download_dump(database_name)
            finally:
                close_tunnel(session)

            remote_filename = f"{database_name}_{timestamp}.dump"
            destination = f"rustfs:database-backups/{env_name}/{remote_filename}"
            print(f"Uploading {database_name}.dump to RustFS ({destination})")
            copy_dump_to_rustfs(local_dump, destination)

        print(f"Environment {env_name} completed")

    except Exception as exc:
        print(f"{env_name} : {exc}")

    finally:
        if local_dump and os.path.exists(local_dump):
            os.remove(local_dump)
            print(f"{local_dump} removed")


def main() -> None:
    config = load_jobs()
    default_interval = config.get("default_interval_hours")
    environments = config["environments"]

    now = time.monotonic()
    schedule = []

    print("Initializing sync schedule:")
    for env in environments:
        interval_hours = env.get("interval_hours", default_interval)
        interval_seconds = interval_hours * 3600

        schedule.append({
            "env": env,
            "interval_seconds": interval_seconds,
            "next_run": now,  # Run immediately on startup in sequential order
        })
        print(f"  - {env['name']}: every {interval_hours}h (starting immediately)")

    while True:
        current_time = time.monotonic()

        for item in schedule:
            if current_time >= item["next_run"]:
                # Set next run based on the exact moment this environment starts running
                run_started = time.monotonic()
                while item["next_run"] <= run_started:
                    item["next_run"] += item["interval_seconds"]

                run_environment(item["env"], default_interval)

                next_wall = datetime.now() + timedelta(
                    seconds=max(0.0, item["next_run"] - time.monotonic())
                )
                print(
                    f"Next run for {item['env']['name']} at "
                    f"{next_wall.strftime('%Y-%m-%d %H:%M:%S')}"
                )

        next_wake = min(item["next_run"] for item in schedule)
        sleep_seconds = max(1.0, min(30.0, next_wake - time.monotonic()))
        time.sleep(sleep_seconds)


if __name__ == "__main__":
    main()