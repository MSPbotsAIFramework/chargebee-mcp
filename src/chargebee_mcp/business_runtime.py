"""Optional fixed business summaries. See generated_business.py for the per-operation contract.

Only a server-side binding may supply an authorized, dedicated HTTPS client.
The host must atomically recheck the active user, tenant, private connection,
endpoint, resource visibility and tool grant for each exact request. No grant
is inferred from the MCP session or caller input. No pagination URLs are followed.
"""

from dataclasses import dataclass
import json
import re
import httpx


@dataclass(frozen=True)
class BoundRead:
    client: httpx.AsyncClient
    base: str
    authorized_account: str
    session_account: str


def error(code):
    return json.dumps({"error": {"code": code}})


def origin_ok(allowed, base):
    if type(base) is not str:
        return False
    for host in allowed:
        if host.startswith("*."):
            if re.fullmatch(
                r"https://[a-z0-9][a-z0-9-]{0,60}[a-z0-9]?" + re.escape(host[1:]), base
            ):
                return True
        elif base == "https://" + host:
            return True
    return False


def project(spec, body, args):
    rule = spec["response"]
    for k in rule["wrap"]:
        body = body[k]
    rows = body if rule["many"] else [body]
    if not isinstance(rows, list) or len(rows) > 1000:
        raise ValueError
    out = []
    for raw in rows:
        if rule["inner"]:
            raw = raw[rule["inner"]]
        if not isinstance(raw, dict):
            raise ValueError
        row = {}
        for path, kind in rule["fields"].items():
            parts = path.split(".")
            item = raw if len(parts) == 1 else raw.get("attributes", {})
            val = item.get(parts[-1])
            if val is None:
                continue
            if type(val) is not {"string": str, "integer": int, "boolean": bool}[kind]:
                raise ValueError
            if type(val) is str and (len(val) > 256 or any(ord(c) < 32 for c in val)):
                raise ValueError
            if type(val) is int and abs(val) > 9007199254740991:
                val = str(val)
            row[parts[-1]] = val
        if not any(
            k in row and str(row[k]).strip() for k in ("id", "uid", "slug", "identifier", "code")
        ):
            raise ValueError
        if not (set(row) - {"id", "uid", "type"}):
            raise ValueError
        if rule.get("target"):
            param, key = rule["target"]
            if str(row[key]) != str(args[param]):
                raise ValueError
        out.append(row)
    return {"items": out} if rule["many"] else {"item": out[0]}


async def run(host, spec, args):
    if host is None:
        return error("forbidden")
    try:
        path = spec["path"]
        query = {}
        if set(args) - set(spec["params"]):
            return error("invalid_argument")
        for name, p in spec["params"].items():
            v = args.get(name)
            if p["kind"] == "query":
                if v is not None:
                    if type(v) is not int or not p["min"] <= v <= p["max"]:
                        raise ValueError
                    query[name] = v
                continue
            if p["type"] == "integer":
                if type(v) is not int or not 1 <= v <= 9007199254740991:
                    raise ValueError
            elif type(v) is not str or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,126}", v):
                raise ValueError
            if p.get("format") == "uuid" and not re.fullmatch(
                r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", str(v)
            ):
                raise ValueError
            if p.get("enum") and v not in p["enum"]:
                raise ValueError
            path = path.replace("{" + name + "}", str(v))
    except (TypeError, ValueError):
        return error("invalid_argument")
    try:
        grant = await host.consume(
            spec["name"],
            {
                "vendor": spec["scope"],
                "source": spec["source"],
                "method": "GET",
                "path": path,
                "query": dict(query),
            },
        )
        if type(grant) is not BoundRead or not origin_ok(spec["allowed"], grant.base):
            raise ValueError
        if (
            type(grant.authorized_account) is not str
            or not grant.authorized_account.strip()
            or type(grant.session_account) is not str
            or grant.authorized_account != grant.session_account
        ):
            raise ValueError
        client = grant.client
        if (
            type(client) is not httpx.AsyncClient
            or client.params
            or any(client.event_hooks.values())
        ):
            raise ValueError
        if client.auth is not None:
            raise ValueError
        url = grant.base + path
        expected = httpx.URL(url, params=query)
        request = client.build_request(
            "GET", url, params=query, headers={"accept": spec["response"]["mime"]}, timeout=12
        )
        if request.url != expected or request.headers.get("host") != expected.host:
            raise ValueError
        if (
            not request.headers.get("authorization")
            and not request.headers.get("cookie")
            and not (
                request.headers.get("dd-api-key") and request.headers.get("dd-application-key")
            )
        ):
            raise ValueError
    except Exception:  # noqa: BLE001 - host failures and stale grants are not retryable.
        return error("forbidden")
    try:
        response = await client.send(request, follow_redirects=False, auth=None, stream=True)
        try:
            if (
                response.status_code != 200
                or response.url != expected
                or response.headers.get("content-type", "").partition(";")[0].lower().strip()
                != spec["response"]["mime"]
            ):
                raise ValueError
            data = bytearray()
            async for part in response.aiter_bytes():
                if len(data) + len(part) > 2_000_000:
                    raise ValueError
                data.extend(part)
            body = json.loads(data)
            return json.dumps(project(spec, body, args), allow_nan=False)
        finally:
            await response.aclose()
    except Exception:  # noqa: BLE001 - never expose provider payloads or errors.
        return error("invalid_response")
