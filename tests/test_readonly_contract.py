"""Regression check at tools/list. No vendor requests."""
import asyncio

from chargebee_mcp.server import Settings, create_mcp_server


EXPECTED = {
    "chargebee_cancel_subscription": False,
    "chargebee_create_customer": False,
    "chargebee_update_customer": False,
}


def test_read_only_contract():
    mcp = create_mcp_server(Settings())
    tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}
    for name, expected in EXPECTED.items():
        assert tools[name].annotations.readOnlyHint is expected, name
