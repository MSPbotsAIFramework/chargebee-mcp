"""Chargebee object state without amounts, customer information or event content."""

import re
from typing import Annotated, Literal
from pydantic import Field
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

    def tool(name, category):
        return mcp.tool(
            name=name,
            annotations=ToolAnnotations(
                readOnlyHint=True, destructiveHint=False, idempotentHint=True
            ),
            meta={
                "requiresExplicitGrant": True,
                "category": category,
                "tags": ["chargebee", category],
            },
        )

    def valid(value):
        return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,149}", value)

    async def lookup(name, path, params, project):
        if check_grant is None or check_grant(name) is not True:
            return error_envelope("unauthorized", "Explicit grant required", False)
        client = client_factory()
        if client is None:
            return NO_CREDS
        try:
            return json.dumps(project(await client.get(path, params=params)))
        except ChargebeeError as exc:
            return ChargebeeError(exc.status_code, "Resource lookup failed").to_envelope()
        except (ValueError, TypeError, KeyError, AttributeError):
            return error_envelope("upstream_error", "Unexpected resource response", False)

    @tool("chargebee_get_customer_hierarchy", "customers")
    async def hierarchy(
        customer_id: str,
        hierarchy_operation_type: Literal["complete_hierarchy", "subordinates", "path_to_root"],
    ) -> str:
        """Summarize the selected customer hierarchy by node count only."""
        if not valid(customer_id):
            return error_envelope("invalid_argument", "Invalid customer ID", False)

        def project(body):
            rows = body["hierarchies"]
            if (
                not isinstance(rows, list)
                or any(not valid(row["customer_id"]) for row in rows)
                or customer_id not in {row["customer_id"] for row in rows}
            ):
                raise ValueError
            return {"customer_id": customer_id, "node_count": len(rows)}

        return await lookup(
            "chargebee_get_customer_hierarchy",
            f"/customers/{customer_id}/hierarchy",
            {"hierarchy_operation_type": hierarchy_operation_type},
            project,
        )

    @tool("chargebee_retrieve_subscription_with_scheduled_changes", "subscriptions")
    async def scheduled(subscription_id: str) -> str:
        """Read the subscription status with scheduled changes applied."""
        if not valid(subscription_id):
            return error_envelope("invalid_argument", "Invalid subscription ID", False)

        def project(body):
            row = body["subscription"]
            if row["id"] != subscription_id or not isinstance(row["status"], str):
                raise ValueError
            return {"id": subscription_id, "status": row["status"]}

        return await lookup(
            "chargebee_retrieve_subscription_with_scheduled_changes",
            f"/subscriptions/{subscription_id}/retrieve_with_scheduled_changes",
            None,
            project,
        )

    @tool("chargebee_list_credit_notes", "credit_notes")
    async def notes(
        limit: Annotated[int, Field(strict=True, ge=1, le=100)] = 10,
        offset: Annotated[str, Field(min_length=1, max_length=1000)] | None = None,
    ) -> str:
        """List credit note IDs and statuses, without amounts or customer data."""

        def project(body):
            rows = body["list"]
            cursor = body.get("next_offset")
            if (
                not isinstance(rows, list)
                or len(rows) > limit
                or (
                    cursor is not None
                    and (not isinstance(cursor, str) or not 1 <= len(cursor) <= 1000)
                )
            ):
                raise ValueError
            result = []
            for item in rows:
                row = item["credit_note"]
                if not valid(row["id"]) or not isinstance(row["status"], str):
                    raise ValueError
                result.append({"id": row["id"], "status": row["status"]})
            return {"items": result, "next_offset": cursor}

        params = {"limit": limit}
        if offset is not None:
            params["offset"] = offset
        return await lookup("chargebee_list_credit_notes", "/credit_notes", params, project)
