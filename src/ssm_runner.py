import time
import boto3

REGION = "eu-central-1"
FINAL_STATES = [
    "Success",
    "Failed",
    "TimedOut",
    "Cancelled",
]


def send_command(instance_id: str, commands: list[str]) -> str:
    ssm = boto3.client(
        "ssm",
        region_name=REGION,
    )

    response = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName="AWS-RunShellScript",
        Parameters={
            "commands": commands,
        },
    )

    return response["Command"]["CommandId"]


def get_command_result(instance_id: str, command_id: str) -> dict:
    ssm = boto3.client(
        "ssm",
        region_name=REGION,
    )

    return ssm.get_command_invocation(
        CommandId=command_id,
        InstanceId=instance_id,
    )


def run_command(
    instance_id: str,
    commands: list[str],
    timeout: int = 300,
    poll_interval: int = 2,
) -> dict:
    command_id = send_command(instance_id, commands)
    elapsed = 0

    while True:
        result = get_command_result(instance_id, command_id)
        status = result["Status"]

        if status in FINAL_STATES:
            if status != "Success":
                stderr = result.get("StandardErrorContent", "")
                raise RuntimeError(
                    f"SSM command {command_id} ended with status '{status}': {stderr}"
                )
            return result

        if elapsed >= timeout:
            raise TimeoutError(
                f"SSM command {command_id} timed out after {timeout} seconds"
            )

        time.sleep(poll_interval)
        elapsed += poll_interval