from pathlib import Path
from jobs_loader import load_jobs
from secrets_manager import get_secret

CONFIG_PATH = "/root/.config/rclone/rclone.conf"


def generate_rclone_config(secret_name: str) -> str:
    secret = get_secret(secret_name)

    config = f"""
[aws3]
type = s3
provider = AWS
access_key_id = {secret["aws_access_key_id"]}
secret_access_key = {secret["aws_secret_access_key"]}
region = eu-central-1

[rustfs]
type = s3
provider = Other
access_key_id = {secret["access_key_id"]}
secret_access_key = {secret["secret_access_key"]}
endpoint = http://dr-rustfs:9000
acl = private
"""

    config_file = Path(CONFIG_PATH)
    config_file.parent.mkdir(parents=True, exist_ok=True)
    config_file.write_text(
        config.strip() + "\n",
        encoding="utf-8",
    )

    return CONFIG_PATH


if __name__ == "__main__":
    config = load_jobs()
    first_secret = config["environments"][0]["rclone_secret"]
    path = generate_rclone_config(first_secret)
    print(f"Rclone config generated at: {path}")