"""Generated from pinned vendor specifications; server opt-in only."""

from typing import Annotated
from pydantic import Field
from mcp.types import ToolAnnotations
from .business_runtime import run

SPECS = [
    {
        "allowed": ["*.chargebee.com/api/v2"],
        "family": "chargebee",
        "method": "GET",
        "name": "chargebee_list_coupons_summary_d345c897",
        "operation": "list_coupons",
        "params": {"limit": {"kind": "query", "max": 50, "min": 1, "type": "integer"}},
        "path": "/coupons",
        "resource": "coupons",
        "response": {
            "fields": {"id": "string", "name": "string", "status": "string"},
            "inner": "coupon",
            "many": True,
            "mime": "application/json",
            "wrap": ["list"],
        },
        "scope": "chargebee",
        "source": "52a6ea78d4fa73e99ee519f6baf6b1add6de78080be017ccf613f016fcf55dbb",
    },
    {
        "allowed": ["*.chargebee.com/api/v2"],
        "family": "chargebee",
        "method": "GET",
        "name": "chargebee_list_item_families_summary_dc98e67c",
        "operation": "list_item_families",
        "params": {"limit": {"kind": "query", "max": 50, "min": 1, "type": "integer"}},
        "path": "/item_families",
        "resource": "item_families",
        "response": {
            "fields": {"id": "string", "name": "string", "status": "string"},
            "inner": "item_family",
            "many": True,
            "mime": "application/json",
            "wrap": ["list"],
        },
        "scope": "chargebee",
        "source": "52a6ea78d4fa73e99ee519f6baf6b1add6de78080be017ccf613f016fcf55dbb",
    },
    {
        "allowed": ["*.chargebee.com/api/v2"],
        "family": "chargebee",
        "method": "GET",
        "name": "chargebee_list_products_summary_da70d472",
        "operation": "list_products",
        "params": {"limit": {"kind": "query", "max": 50, "min": 1, "type": "integer"}},
        "path": "/products",
        "resource": "products",
        "response": {
            "fields": {"id": "string", "name": "string", "status": "string"},
            "inner": "product",
            "many": True,
            "mime": "application/json",
            "wrap": ["list"],
        },
        "scope": "chargebee",
        "source": "52a6ea78d4fa73e99ee519f6baf6b1add6de78080be017ccf613f016fcf55dbb",
    },
    {
        "allowed": ["*.chargebee.com/api/v2"],
        "family": "chargebee",
        "method": "GET",
        "name": "chargebee_list_items_summary_76e5e63b",
        "operation": "list_items",
        "params": {"limit": {"kind": "query", "max": 50, "min": 1, "type": "integer"}},
        "path": "/items",
        "resource": "items",
        "response": {
            "fields": {"id": "string", "name": "string", "status": "string", "type": "string"},
            "inner": "item",
            "many": True,
            "mime": "application/json",
            "wrap": ["list"],
        },
        "scope": "chargebee",
        "source": "52a6ea78d4fa73e99ee519f6baf6b1add6de78080be017ccf613f016fcf55dbb",
    },
    {
        "allowed": ["*.chargebee.com/api/v2"],
        "family": "chargebee",
        "method": "GET",
        "name": "chargebee_list_credit_units_summary_ca4a1d32",
        "operation": "list_credit_units",
        "params": {"limit": {"kind": "query", "max": 50, "min": 1, "type": "integer"}},
        "path": "/credit_units",
        "resource": "credit_units",
        "response": {
            "fields": {"id": "string", "name": "string", "status": "string"},
            "inner": "credit_unit",
            "many": True,
            "mime": "application/json",
            "wrap": ["list"],
        },
        "scope": "chargebee",
        "source": "52a6ea78d4fa73e99ee519f6baf6b1add6de78080be017ccf613f016fcf55dbb",
    },
]


def register(mcp, host=None):
    annotations = ToolAnnotations(
        readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True
    )

    @mcp.tool(
        name="chargebee_list_coupons_summary_d345c897",
        description="List coupons summary (id, name, status). Requires a trusted host grant.",
        annotations=annotations,
        meta={
            "requiresExplicitGrant": True,
            "category": "business",
            "tags": ["chargebee", "coupons"],
        },
    )
    async def chargebee_list_coupons_summary_d345c897(
        limit: Annotated[int | None, Field(strict=True, ge=1, le=50)] = None,
    ) -> str:
        return await run(host, SPECS[0], {"limit": limit})

    @mcp.tool(
        name="chargebee_list_item_families_summary_dc98e67c",
        description="List item families summary (id, name, status). Requires a trusted host grant.",
        annotations=annotations,
        meta={
            "requiresExplicitGrant": True,
            "category": "business",
            "tags": ["chargebee", "item_families"],
        },
    )
    async def chargebee_list_item_families_summary_dc98e67c(
        limit: Annotated[int | None, Field(strict=True, ge=1, le=50)] = None,
    ) -> str:
        return await run(host, SPECS[1], {"limit": limit})

    @mcp.tool(
        name="chargebee_list_products_summary_da70d472",
        description="List products summary (id, name, status). Requires a trusted host grant.",
        annotations=annotations,
        meta={
            "requiresExplicitGrant": True,
            "category": "business",
            "tags": ["chargebee", "products"],
        },
    )
    async def chargebee_list_products_summary_da70d472(
        limit: Annotated[int | None, Field(strict=True, ge=1, le=50)] = None,
    ) -> str:
        return await run(host, SPECS[2], {"limit": limit})

    @mcp.tool(
        name="chargebee_list_items_summary_76e5e63b",
        description="List items summary (id, name, status, type). Requires a trusted host grant.",
        annotations=annotations,
        meta={
            "requiresExplicitGrant": True,
            "category": "business",
            "tags": ["chargebee", "items"],
        },
    )
    async def chargebee_list_items_summary_76e5e63b(
        limit: Annotated[int | None, Field(strict=True, ge=1, le=50)] = None,
    ) -> str:
        return await run(host, SPECS[3], {"limit": limit})

    @mcp.tool(
        name="chargebee_list_credit_units_summary_ca4a1d32",
        description="List credit units summary (id, name, status). Requires a trusted host grant.",
        annotations=annotations,
        meta={
            "requiresExplicitGrant": True,
            "category": "business",
            "tags": ["chargebee", "credit_units"],
        },
    )
    async def chargebee_list_credit_units_summary_ca4a1d32(
        limit: Annotated[int | None, Field(strict=True, ge=1, le=50)] = None,
    ) -> str:
        return await run(host, SPECS[4], {"limit": limit})
