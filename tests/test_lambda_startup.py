"""Run in a clean interpreter so another test's SDK imports cannot hide regressions."""

import os
import subprocess
import sys


def test_lambda_health_does_not_import_optional_clients() -> None:
    script = """
import sys
from src.lambda_handler import handler

event = {
    "version": "2.0",
    "rawPath": "/health",
    "rawQueryString": "",
    "headers": {"host": "test.invalid"},
    "requestContext": {
        "http": {"method": "GET", "path": "/health", "sourceIp": "127.0.0.1"},
    },
}
assert handler(event, None)["statusCode"] == 200
assert "boto3" not in sys.modules
"""
    subprocess.run(
        [sys.executable, "-B", "-c", script],
        check=True,
        env={**os.environ, "AWS_EC2_METADATA_DISABLED": "true", "AWS_LAMBDA_FUNCTION_NAME": "local-test"},
    )
