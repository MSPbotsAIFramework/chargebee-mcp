"""Paging and size rules for generated reads: refuse oversized limits, slice unpaged lists locally, say how to get the rest."""
import json
from typing import Any

from . import generated
from .generated_ops import MAX_LIMIT


def _has_marker(o: Any) -> bool:
    """True when the rendered reply was cut: an omitted-items marker anywhere, or the size-cap wrapper."""
    if isinstance(o, dict):
        if o.get("truncated") is True and "partial" in o:
            return True
        return "_truncated" in o or any(_has_marker(v) for v in o.values())
    if isinstance(o, list):
        return any(_has_marker(v) for v in o)
    return False


async def guard(op: dict, kw: dict, client: Any) -> str | None:
    """Runs before any vendor call: a page size over the cap is refused, never passed upstream."""
    v = kw.get("limit")
    if v is not None and not 1 <= v <= MAX_LIMIT:
        return generated.error_envelope("invalid_argument", f"limit must be between 1 and {MAX_LIMIT}; nothing was requested.")
    off = kw.get("offset")
    if off is not None and any(p["py"] == "offset" and p.get("local") for p in op["params"]) and off < 0:
        return generated.error_envelope("invalid_argument", "offset must be 0 or more; nothing was requested.")
    return None


def shape(op: dict, kw: dict, data: Any) -> str | None:
    """Vendor paging hook for generated.register(shape=...): None keeps the default rendering."""
    allow = generated.SECRET_OUT.get(op["name"], frozenset())
    cap = op["name"] not in generated.SECRET_OUT
    local = {p["py"] for p in op["params"] if p.get("local")}
    names = {p["py"] for p in op["params"]}
    hints = []
    skip = 0
    if {"limit", "offset"} <= local and isinstance(data, dict) and isinstance(data.get("list"), list):
        rows = data["list"]
        skip = max(int(kw.get("offset") or 0), 0)
        n = min(max(int(kw.get("limit") or MAX_LIMIT), 1), MAX_LIMIT, max(len(rows) - skip, 0))
        while True:
            view = {**data, "list": rows[skip:skip + n]}
            text = generated.render(view, names, allow=allow, cap=cap)
            if not _has_marker(json.loads(text)) or n <= 1:
                break
            n = max(n // 2, 1)
        if skip + n < len(rows):
            hints.append(f"{len(rows) - skip - n} more items remain: call again with offset={skip + n} (same other arguments).")
        data = view
    next_offset = data.get("next_offset") if isinstance(data, dict) else None
    text = generated.render(data, names, allow=allow, cap=cap)
    parsed = json.loads(text)
    cut = _has_marker(parsed)
    if next_offset and not cut and "offset" in names:
        hints.append(f"More results exist: call this tool again with offset={next_offset} (same other arguments).")
    if cut and not hints:
        how = "a smaller limit (same offset)" if "limit" in names else "narrower filters"
        hints.append(f"This output was cut to fit the size cap; ask for less per call with {how}. next_offset is only valid for the full page.")
    if not hints:
        return text if skip else None
    hint = " ".join(hints)
    if isinstance(parsed, dict) and parsed.get("truncated") is True and "partial" in parsed:
        return json.dumps({**parsed, "next_page": hint}, ensure_ascii=False)
    body = {**parsed, "next_page": hint} if isinstance(parsed, dict) else {"data": parsed, "next_page": hint}
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"))
