import os
import time
from typing import Any

import boto3

TTL_SECONDS = 1200
_mem: dict[str, tuple[float, Any]] = {}
_table = None


def _dynamo():
    global _table
    if _table is None:
        _table = boto3.resource("dynamodb", region_name=os.getenv("REGION", "ap-south-1")).Table(
            os.environ["TABLE_NAME"]
        )
    return _table


def key(locality_id: str, child_age: int, planned_time: str) -> str:
    return f"{locality_id}|{child_age}|{planned_time}"


def get(k: str) -> Any | None:
    if os.getenv("CACHE_MODE", "memory") == "memory":
        hit = _mem.get(k)
        if not hit:
            return None
        expires, value = hit
        return value if expires > time.time() else None
    try:
        row = _dynamo().get_item(Key={"pk": k}).get("Item")
        return row["payload"] if row else None
    except Exception:
        return None


def put(k: str, value: Any) -> None:
    if os.getenv("CACHE_MODE", "memory") == "memory":
        _mem[k] = (time.time() + TTL_SECONDS, value)
        return
    try:
        _dynamo().put_item(Item={"pk": k, "payload": value, "ttl": int(time.time()) + TTL_SECONDS})
    except Exception:
        return
