"""Explicit operator command. Never called from a workflow, migration runner or Lambda."""
import argparse
import asyncio
from pathlib import Path
from typing import Any

from scripts.private_exhibition_media import check, run
from src.infrastructure.config.settings import get_settings

STACKS = ("inkfig-main-system", "inkfig-user-system")


def parameters(current: list[dict[str, str]], mode: str) -> list[dict[str, Any]]:
    check(mode in ("legacy", "r2"), "Invalid mode")
    keys = {item["ParameterKey"]: item.get("ParameterValue") for item in current}
    check("MediaStorageMode" in keys, "Deploy the compatible SAM templates first")
    if mode == "r2":
        settings = get_settings()
        check(keys.get("R2AccountId") == settings.r2_account_id and
              keys.get("R2MediaBaseUrl") == settings.r2_media_base_url and
              keys.get("CloudflareZoneId") == settings.cloudflare_zone_id and settings.cloudflare_zone_id,
              "Stack media configuration does not match the verified account")
        check(all(keys.get(k) for k in ("R2AccessKeyId","R2SecretAccessKey","MediaPurgeToken")),
              "Missing media credentials")
    return [{"ParameterKey": name, "ParameterValue": mode} if name == "MediaStorageMode"
            else {"ParameterKey": name, "UsePreviousValue": True} for name in keys]


def require_active_stacks(account: str | None, region: str) -> None:
    import boto3  # type: ignore[import-untyped]
    check(account, "Confirm AWS account before R2 retirement")
    client = boto3.client("cloudformation", region_name=region)
    for stack in STACKS:
        current = client.describe_stacks(StackName=stack)["Stacks"][0]
        check(current["StackStatus"] in ("CREATE_COMPLETE", "UPDATE_COMPLETE"), "Stack not ready")
        check(current["StackId"].split(":")[4] == account, "AWS account mismatch")
        values = current["Parameters"]
        parameters(values, "r2")
        check(any(v["ParameterKey"] == "MediaStorageMode" and v["ParameterValue"] == "r2"
                  for v in values), "Both stacks must use R2 before retirement")


def update(client: Any, args: argparse.Namespace) -> None:
    plans = []
    for stack in STACKS:
        current = client.describe_stacks(StackName=stack)["Stacks"][0]
        check(current["StackStatus"] in ("CREATE_COMPLETE","UPDATE_COMPLETE","UPDATE_ROLLBACK_COMPLETE"),
              "Stack not ready")
        check(args.account == current["StackId"].split(":")[4], "AWS account mismatch")
        values = current["Parameters"]
        params = parameters(values, args.mode)
        if any(v["ParameterKey"] == "MediaStorageMode" and v["ParameterValue"] != args.mode for v in values):
            plans.append((stack, params))
    for stack, params in plans:
        client.update_stack(StackName=stack, UsePreviousTemplate=True, Parameters=params,
                            Capabilities=["CAPABILITY_IAM","CAPABILITY_NAMED_IAM","CAPABILITY_AUTO_EXPAND"])
        client.get_waiter("stack_update_complete").wait(StackName=stack)
        print(stack, args.mode)


async def switch(args: argparse.Namespace) -> None:
    import boto3  # type: ignore[import-untyped]
    args.stage = "check-active" if args.mode == "r2" else "check-rollback"
    await run(args)
    update(boto3.client("cloudformation", region_name=args.region), args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("r2","legacy"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--account", required=True)
    parser.add_argument("--region", default="eu-west-1")
    parser.add_argument("--freeze", required=True, action="store_true")
    try:
        asyncio.run(switch(parser.parse_args()))
    except Exception as exc:
        print("Stopped. Keep writes frozen and inspect both stacks.", type(exc).__name__,
              str(exc) if type(exc) is ValueError else "")
        raise SystemExit(1) from None
