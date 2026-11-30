import shlex
from ssm_runner import run_command


def create_dump(instance_id: str, db_secret: dict) -> dict:
    host = str(db_secret["database-host"])
    port = str(db_secret["database-port"])
    database = str(db_secret["database-name"])
    user = str(db_secret["database-user"])
    password = str(db_secret["database-password"])

    dump_file = f"/tmp/{database}.dump"

    command = (
        f"PGPASSWORD={shlex.quote(password)} pg_dump "
        f"-h {shlex.quote(host)} "
        f"-p {shlex.quote(port)} "
        f"-U {shlex.quote(user)} "
        f"-d {shlex.quote(database)} "
        f"-Fc "
        f"-f {shlex.quote(dump_file)}"
    )

    return run_command(instance_id, [command])


def verify_dump(instance_id: str, db_secret: dict) -> dict:
    database = str(db_secret["database-name"])
    dump_file = f"/tmp/{database}.dump"

    return run_command(
        instance_id,
        [f"ls -lh {shlex.quote(dump_file)}"],
    )