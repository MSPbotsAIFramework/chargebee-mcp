"""Payment source + event tools (payment method verification, audit trail).

Tool naming convention: chargebee_<action>_<resource>
"""

from collections.abc import Callable
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from .._json import error_envelope
from ..api_client import ChargebeeClient, ChargebeeError
from ._common import (
    NO_CREDS,
    OFFSET_DESC,
    InvalidCursorError,
    decode_cursor,
    list_with_cursor,
    to_request_offset,
)

_MAX_LIMIT = 100  # Chargebee's own documented per_page max


def register(mcp: FastMCP, client_factory: Callable[[], ChargebeeClient | None]) -> None:
    @mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
    async def chargebee_list_payment_sources(
        limit: Annotated[int, Field(description="Max results per page (1-100, default 10).")] = 10,
        offset: Annotated[str | list[str] | None, Field(description=OFFSET_DESC)] = None,
        include_deleted: Annotated[
            bool | None, Field(description="Include deleted payment sources in the results.")
        ] = None,
        filters: Annotated[
            dict[str, str] | None,
            Field(
                description=(
                    "Optional Chargebee compound filter fields, passed through "
                    'as literal query keys, e.g. {"customer_id[is]": "cus123", '
                    '"type[is]": "direct_debit", "status[is]": '
                    '"pending_verification"}. Supported fields: id, customer_id, '
                    "type, status, created_at, updated_at. status values: valid/"
                    "expiring/expired/invalid/pending_verification. type examples: "
                    "card, direct_debit (ACH / bank account), paypal_express_checkout, "
                    "generic. Supported operators vary by field type: [is], "
                    "[is_not], [in], [not_in], [between], [after], [before], [on]."
                )
            ),
        ] = None,
    ) -> str:
        """List payment sources (cards, ACH/bank accounts) and their verification status.

        Use it to find payment methods that are pending verification, invalid
        or expiring — e.g. ACH bank accounts not yet verified:
        {"type[is]": "direct_debit", "status[is]": "pending_verification"}.
        Card and bank details come back masked. Filter by customer_id[is] for
        one customer; one source by id: {"id[is]": "pm_..."}.
        """
        client = client_factory()
        if client is None:
            return NO_CREDS
        try:
            chargebee_offset = decode_cursor(offset, "payment_sources")
        except InvalidCursorError as e:
            return error_envelope("invalid_argument", str(e), False)

        async def fetch(page_limit: int) -> dict:
            params: dict = {
                "limit": page_limit,
                "offset": to_request_offset(chargebee_offset),
                "include_deleted": include_deleted,
            }
            if filters:
                params.update(filters)
            return await client.get("/payment_sources", params=params)

        try:
            return await list_with_cursor("payment_sources", fetch, min(limit, _MAX_LIMIT))
        except ChargebeeError as e:
            return e.to_envelope()

    @mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
    async def chargebee_list_events(
        limit: Annotated[int, Field(description="Max results per page (1-100, default 10).")] = 10,
        offset: Annotated[str | list[str] | None, Field(description=OFFSET_DESC)] = None,
        filters: Annotated[
            dict[str, str] | None,
            Field(
                description=(
                    "Optional Chargebee compound filter fields, passed through "
                    'as literal query keys, e.g. {"event_type[in]": '
                    '"[\\"payment_source_added\\",\\"payment_source_updated\\"]", '
                    '"occurred_at[after]": "1700000000"}. Supported fields: id, '
                    "event_type, source, webhook_status, occurred_at (Unix "
                    "seconds). Event type examples: payment_source_added, "
                    "payment_source_updated, payment_source_expired, "
                    "payment_succeeded, payment_failed, subscription_cancelled. "
                    "Supported operators vary by field type: [is], [is_not], [in], "
                    "[not_in], [between], [after], [before], [on]."
                )
            ),
        ] = None,
    ) -> str:
        """List account events (what changed and when), newest first.

        Each event has event_type, occurred_at and the affected objects in
        content — e.g. when a payment source was added or updated, or a
        payment failed. Always narrow with occurred_at[after] and event_type;
        events are large, so keep limit small. Chargebee keeps events for a
        limited period only.
        """
        client = client_factory()
        if client is None:
            return NO_CREDS
        try:
            chargebee_offset = decode_cursor(offset, "events")
        except InvalidCursorError as e:
            return error_envelope("invalid_argument", str(e), False)

        async def fetch(page_limit: int) -> dict:
            params: dict = {
                "limit": page_limit,
                "offset": to_request_offset(chargebee_offset),
            }
            if filters:
                params.update(filters)
            return await client.get("/events", params=params)

        try:
            return await list_with_cursor("events", fetch, min(limit, _MAX_LIMIT))
        except ChargebeeError as e:
            return e.to_envelope()
