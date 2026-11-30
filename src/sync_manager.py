from datetime import datetime
import os
import time

from jobs_loader import load_jobs
from secrets_manager import get_secret
from rclone_config import generate_rclone_config
from rclone_runner import sync_bucket, copy_dump_to_rustfs
from database_backup import create_dump, verify_dump
from scp_transfer import open_tunnel, download_dump, close_tunnel


def run(config: dict) -> None:
    for env in config["environments"]:
        env_name = env["name"]
        local_dump = None

        try:
            print(f"Processing environment: {env_name}")

            db_secret = get_secret(env["db_secret"])
            config_path = generate_rclone_config(env["rclone_secret"])
            print(f"Rclone config generated: {config_path}")
            print("Secrets loaded successfully")

            bucket = env.get("bucket")
            if bucket:
                print(f"Synchronizing {env_name} bucket")
                sync_bucket(bucket["source"], bucket["destination"])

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


if __name__ == "__main__":
    config = load_jobs()
    interval = config["interval_hours"]

    while True:
        print("Starting sync cycle")
        run(config)
        print(f"Sleeping for {interval} hours")
        time.sleep(interval * 3600)