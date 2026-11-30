import os
import shutil
import socket
import subprocess
import time

SSH_USER = "ubuntu"
MOUNTED_SSH_KEY = "/tmp/ssh/id_ed25519"
SSH_KEY = "/tmp/id_ed25519"
LOCAL_PORT = "2222"


def _prepare_ssh_key() -> str:
    if not os.path.exists(MOUNTED_SSH_KEY):
        raise FileNotFoundError(f"SSH key not found at {MOUNTED_SSH_KEY}")

    shutil.copyfile(MOUNTED_SSH_KEY, SSH_KEY)
    os.chmod(SSH_KEY, 0o600)
    return SSH_KEY


def _wait_for_local_port(port: int, timeout: int = 15) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.5)
    raise TimeoutError(f"SSH tunnel port 127.0.0.1:{port} did not open within {timeout}s")


def open_tunnel(instance_id: str) -> subprocess.Popen:
    process = subprocess.Popen(
        [
            "aws",
            "ssm",
            "start-session",
            "--target",
            instance_id,
            "--document-name",
            "AWS-StartPortForwardingSession",
            "--parameters",
            f"portNumber=22,localPortNumber={LOCAL_PORT}",
        ]
    )

    try:
        _wait_for_local_port(int(LOCAL_PORT))
    except Exception:
        close_tunnel(process)
        raise

    return process


def download_dump(database_name: str) -> str:
    key_path = _prepare_ssh_key()
    remote_dump = f"{SSH_USER}@127.0.0.1:/tmp/{database_name}.dump"
    local_dump = f"/tmp/{database_name}.dump"

    subprocess.run(
        [
            "scp",
            "-o",
            "StrictHostKeyChecking=no",
            "-i",
            key_path,
            "-P",
            LOCAL_PORT,
            remote_dump,
            local_dump,
        ],
        check=True,
    )

    return local_dump


def close_tunnel(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return

    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)