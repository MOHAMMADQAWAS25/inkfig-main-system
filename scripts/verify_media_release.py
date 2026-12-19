"""Read-only release check for InkFig's shared API and publication package."""
import argparse

import boto3


WORKERS = {
    "ImageWorker": "ImageQueue",
    "VideoWorker": "VideoQueue",
    "ExhibitionMediaWorker": "WatermarkQueue",
}


def verify(stack: str, region: str) -> None:
    cloud = boto3.client("cloudformation", region_name=region)
    functions = boto3.client("lambda", region_name=region)
    resources = {
        entry["LogicalResourceId"]: entry["PhysicalResourceId"]
        for page in cloud.get_paginator("list_stack_resources").paginate(StackName=stack)
        for entry in page["StackResourceSummaries"]
        if entry["ResourceStatus"] != "DELETE_COMPLETE"
    }
    expected = None
    failures = []
    for name in ("ApiFunction", *WORKERS):
        fn = functions.get_function_configuration(FunctionName=resources[name])
        if fn["State"] != "Active" or fn["LastUpdateStatus"] != "Successful":
            failures.append(f"{name} is not ready")
        if name == "ApiFunction":
            expected = fn["CodeSha256"]
            continue
        if fn["CodeSha256"] != expected:
            failures.append(f"{name} package differs from ApiFunction")
        queue = resources[WORKERS[name]].rsplit("/", 1)[-1]
        mappings = functions.get_paginator("list_event_source_mappings")
        if not any(
            item["State"] == "Enabled"
            and item["FunctionArn"] == fn["FunctionArn"]
            and item["EventSourceArn"].endswith(":" + queue)
            for page in mappings.paginate(FunctionName=resources[name])
            for item in page["EventSourceMappings"]
        ):
            failures.append(f"{name} has no enabled mapping from {WORKERS[name]} to the current function")
    if failures:
        raise SystemExit("\n".join(failures))
    print("API and all three media workers have the same active package and enabled worker queues.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stack", default="inkfig-main-system")
    parser.add_argument("--region", default="eu-west-1")
    args = parser.parse_args()
    verify(args.stack, args.region)
