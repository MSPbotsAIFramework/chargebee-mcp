"""Chargebee object state without amounts, customer information or event content."""

import re
import json
from mcp.types import ToolAnnotations
from ..api_client import ChargebeeError
from .._json import error_envelope
from ._common import NO_CREDS

RESOURCES = (
    "invoice",
    "transaction",
    "event",
    "order",
    "quote",
    "coupon",
    "item",
    "item_family",
    "item_price",
    "feature",
    "credit_note",
    "dispute",
    "product",
    "variant",
)


def register(mcp, client_factory, *, check_grant=None):
    def add(resource):
        collection = "item_families" if resource == "item_family" else resource + "s"
        name = "chargebee_retrieve_" + resource
        gated = resource not in ("invoice", "transaction", "event")

        @mcp.tool(
            name=name,
            description=f"Retrieve {resource.replace('_', ' ')} ID and "
            + ("event type." if resource == "event" else "status only."),
            annotations=ToolAnnotations(
                readOnlyHint=True, destructiveHint=False, idempotentHint=True
            ),
            meta={
                "category": collection,
                "tags": ["chargebee", resource],
                "requiresExplicitGrant": gated,
            },
        )
        async def detail(id: str) -> str:
            if gated and (check_grant is None or check_grant(name) is not True):
                return error_envelope("unauthorized", "Explicit grant required", False)
            if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,149}", id):
                return error_envelope("invalid_argument", "Invalid resource ID", False)
            client = client_factory()
            if client is None:
                return NO_CREDS
            try:
                body = await client.get(f"/{collection}/{id}")
            except ChargebeeError as exc:
                return ChargebeeError(exc.status_code, "Resource lookup failed").to_envelope()
            row = body.get(resource) if isinstance(body, dict) else None
            key = "event_type" if resource == "event" else "status"
            if (
                not isinstance(row, dict)
                or row.get("id") != id
                or not isinstance(row.get(key), str)
            ):
                return error_envelope("upstream_error", "Unexpected resource response", False)
            return json.dumps({resource: {"id": id, key: row[key]}})

    for resource in RESOURCES:
        add(resource)
