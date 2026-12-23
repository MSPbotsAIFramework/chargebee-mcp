"""Local protocol checks. No real login or business traffic."""

import asyncio
import json
import re
import httpx
import pytest
from mcp.server.fastmcp import FastMCP
from chargebee_mcp.business_runtime import BoundRead
from chargebee_mcp.generated_business import SPECS, register


def example(s):
    rule = s["response"]
    body = {}
    for key, typ in rule["fields"].items():
        obj = body.setdefault("attributes", {}) if key.startswith("attributes.") else body
        obj[key.split(".")[-1]] = {"integer": 7, "string": "sample", "boolean": False}[typ]
    body["unexpected"] = "never_project"
    params = {}
    aliases = {}
    for k, p in s["params"].items():
        params[k] = (
            max(1, p.get("min", 1))
            if p["kind"] == "query"
            else 7
            if p["type"] == "integer"
            else "550e8400-e29b-41d4-a716-446655440000"
            if p["format"] == "uuid"
            else "seven"
        )
        aliases[re.sub("[^a-zA-Z0-9_]+", "_", k).strip("_")] = params[k]
    if rule.get("target"):
        arg, key = rule["target"]
        body[key] = str(params[arg]) if rule["fields"][key] == "string" else int(params[arg])
    return body, params, aliases


@pytest.mark.parametrize("s", SPECS, ids=lambda s: s["name"])
def test_protocol(s):
    async def check():
        name = s["name"]
        rule = s["response"]
        body, params, args = example(s)
        base = "https://" + s["allowed"][0].replace("*", "fixture")
        path = s["path"].format(**params)
        query = {k: v for k, v in params.items() if s["params"][k]["kind"] == "query"}
        mode = "ok"
        calls = []

        def route(req):
            calls.append(req)
            data = body.copy()
            if mode == "wrong" and rule.get("target"):
                data[rule["target"][1]] = "different"
            if mode == "redirect":
                return httpx.Response(302, headers={"location": "https://invalid.invalid"})
            if rule["inner"]:
                data = {rule["inner"]: data}
            if rule["many"]:
                data = [data]
            for key in reversed(rule["wrap"]):
                data = {key: data}
            return httpx.Response(200, json=data, headers={"Content-Type": rule["mime"]})

        async def call(m):
            res = await m.call_tool(name, args)
            return json.loads((res[0][0] if isinstance(res, tuple) else res[0]).text)

        closed = FastMCP("closed")
        register(closed)
        assert (await call(closed))["error"]["code"] == "forbidden"
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(route), headers={"authorization": "fixture"}
        ) as client:

            class Host:
                available = True

                async def consume(self, tool, req):
                    if not self.available or mode == "revoked":
                        raise PermissionError
                    assert name == tool and req == {
                        "vendor": s["scope"],
                        "source": s["source"],
                        "path": path,
                        "query": query,
                        "method": "GET",
                    }
                    self.available = False
                    return BoundRead(
                        client,
                        base if mode != "origin" else "https://invalid.invalid",
                        "a",
                        "b" if mode == "cross" else "a",
                    )

            host = Host()
            server = FastMCP("test")
            register(server, host)
            tool = next(t for t in await server.list_tools() if t.name == name)
            assert (
                tool.meta["requiresExplicitGrant"] is True
                and tool.annotations.readOnlyHint is True
                and tool.annotations.destructiveHint is False
            )
            for mode in ("revoked", "origin", "cross"):
                host.available = True
                assert (await call(server))["error"]["code"] == "forbidden"
                assert not calls
            host.available = True
            mode = "ok"
            result = await call(server)
            assert ("items" if rule["many"] else "item") in result and "never_project" not in str(
                result
            )
            assert len(calls) == 1 and calls[0].url == httpx.URL(base + path, params=query)
            assert (await call(server))["error"]["code"] == "forbidden" and len(calls) == 1
            mode = "redirect"
            host.available = True
            assert (await call(server))["error"]["code"] == "invalid_response" and len(calls) == 2
            if rule.get("target"):
                mode = "wrong"
                host.available = True
                assert (await call(server))["error"]["code"] == "invalid_response"

    asyncio.run(check())
