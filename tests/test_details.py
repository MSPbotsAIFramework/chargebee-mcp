from unittest.mock import AsyncMock
import pytest
import json
from mcp.server.fastmcp import FastMCP
from chargebee_mcp.tools.details import register, RESOURCES


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", RESOURCES)
async def test_detail(kind):
    client = AsyncMock()
    name = "chargebee_retrieve_" + kind
    key = "event_type" if kind == "event" else "status"
    row = {"id": "A_1", key: "state"}
    client.get.return_value = {kind: {**row, "content": "hidden", "customer": "hidden"}}
    for check in (None, lambda _: False, lambda n: n == name):
        mcp = FastMCP("test")
        register(mcp, lambda: client, check_grant=check)

        async def run(id):
            blocks, _ = await mcp.call_tool(name, {"id": id})
            return json.loads(blocks[0].text)

        if kind not in ("invoice", "transaction", "event") and (not check or not check(name)):
            assert (await run("A_1"))["error"]["code"] == "unauthorized"
            client.get.assert_not_called()
            continue
        assert (await run("../other"))["error"]["code"] == "invalid_argument"
        assert await run("A_1") == {kind: row}
        path = "item_families" if kind == "item_family" else kind + "s"
        client.get.assert_awaited_once_with("/" + path + "/A_1")
        assert (await run("other"))["error"]["code"] == "upstream_error"
        client.reset_mock()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "suffix,args,path,params,body,expected",
    [
        (
            "get_customer_hierarchy",
            {"customer_id": "A", "hierarchy_operation_type": "subordinates"},
            "/customers/A/hierarchy",
            {"hierarchy_operation_type": "subordinates"},
            {"hierarchies": [{"customer_id": "A", "parent_id": "hidden"}]},
            {"customer_id": "A", "node_count": 1},
        ),
        (
            "list_credit_notes",
            {"offset": "page"},
            "/credit_notes",
            {"offset": "page", "limit": 10},
            {
                "list": [{"credit_note": {"id": "A", "status": "paid", "balance": "hidden"}}],
                "next_offset": "next",
            },
            {"items": [{"id": "A", "status": "paid"}], "next_offset": "next"},
        ),
        (
            "retrieve_subscription_with_scheduled_changes",
            {"subscription_id": "A"},
            "/subscriptions/A/retrieve_with_scheduled_changes",
            None,
            {"subscription": {"id": "A", "status": "active"}, "card": "hidden"},
            {"id": "A", "status": "active"},
        ),
    ],
)
async def test_history(suffix, args, path, params, body, expected):
    name = "chargebee_" + suffix
    client = AsyncMock()
    for check in [None, lambda _: False, lambda _: 1, lambda n: n == name]:
        server = FastMCP()
        register(server, lambda: client, check_grant=check)
        client.get.return_value = body
        blocks, _ = await server.call_tool(name, args)
        result = json.loads(blocks[0].text)
        if check is None or check(name) is not True:
            assert result["error"]["code"] == "unauthorized"
            client.get.assert_not_called()
            continue
        assert result == expected
        client.get.assert_awaited_once_with(path, params=params)
        client.get.return_value = {
            "subscription": {"id": "B", "status": "active"},
            "hierarchies": [{"customer_id": "B"}],
            "list": [{}],
        }
        assert "upstream_error" in str(await server.call_tool(name, args))
