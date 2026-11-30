import subprocess
from rclone_config import CONFIG_PATH


def bucket_exists(remote: str, bucket: str) -> bool:
    result = subprocess.run(
        [
            "rclone",
            "--config",
            CONFIG_PATH,
            "lsd",
            f"{remote}:",
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    for line in result.stdout.splitlines():
        parts = line.strip().split()
        if parts and parts[-1] == bucket:
            return True

    return False


def create_bucket(remote: str, bucket: str) -> None:
    subprocess.run(
        [
            "rclone",
            "--config",
            CONFIG_PATH,
            "mkdir",
            f"{remote}:{bucket}",
        ],
        check=True,
    )


def sync_bucket(source: str, destination: str) -> None:
    if ":" not in destination:
        raise ValueError(f"Invalid rclone destination: {destination}")

    bucket_name = destination.split(":", 1)[1].split("/", 1)[0]

    if not bucket_exists("rustfs", bucket_name):
        create_bucket("rustfs", bucket_name)

    subprocess.run(
        [
            "rclone",
            "--config",
            CONFIG_PATH,
            "sync",
            source,
            destination,
            "--progress",
            "--create-empty-src-dirs",
        ],
        check=True,
    )


def copy_dump_to_rustfs(source: str, destination: str) -> None:
    if ":" not in destination:
        raise ValueError(f"Invalid rclone destination: {destination}")

    bucket_name = destination.split(":", 1)[1].split("/", 1)[0]

    if not bucket_exists("rustfs", bucket_name):
        create_bucket("rustfs", bucket_name)

    subprocess.run(
        [
            "rclone",
            "--config",
            CONFIG_PATH,
            "copyto",
            source,
            destination,
        ],
        check=True,
    )