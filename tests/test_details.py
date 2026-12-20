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
