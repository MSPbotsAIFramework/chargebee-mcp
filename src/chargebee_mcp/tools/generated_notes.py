"""Chargebee settings for the shared registrar (generated.py)."""
import re

from . import generated_ops as _ops

# Tools registered nowhere: none. Tools that return a secret are registered like the rest (default off, header required).
NEVER_SERVED = frozenset()

# Tools that return a password, token or login/download link in plain text: tool name -> the only response keys let through
# for that tool. Every other tool still drops these keys (DROP_PATTERN), so nothing is carried over from other tools.
SECRET_OUT = {'chargebee_get_usages_file_upload_url': ['url'],
 'chargebee_accept_a_quote': ['url'],
 'chargebee_activate_a_portal_session': ['access_url', 'token'],
 'chargebee_checkout_charge_items_and_one_time_charges': ['url'],
 'chargebee_checkout_existing_subscription': ['url'],
 'chargebee_checkout_gift_subscription': ['url'],
 'chargebee_checkout_gift_subscription_for_items': ['url'],
 'chargebee_checkout_new_subscription': ['url'],
 'chargebee_checkout_one_time_payments': ['url'],
 'chargebee_claim_a_gift_subscription': ['url'],
 'chargebee_collect_now': ['url'],
 'chargebee_create_a_card_payment_method_token': ['token'],
 'chargebee_create_a_hosted_page_to_view_boleto_vouchers': ['url'],
 'chargebee_create_a_portal_session': ['access_url', 'token'],
 'chargebee_create_a_pre_cancel_hosted_page': ['url'],
 'chargebee_create_checkout_for_a_new_subscription': ['url'],
 'chargebee_create_checkout_to_update_a_subscription': ['url'],
 'chargebee_create_pricing_page_for_existing_subscription': ['url'],
 'chargebee_create_pricing_page_for_new_subscription': ['url'],
 'chargebee_create_using_vault_temp_token': ['token'],
 'chargebee_download_e_invoice': ['download_url'],
 'chargebee_download_e_invoice_for_credit_note': ['download_url'],
 'chargebee_export_addons': ['download_url'],
 'chargebee_export_attached_items': ['download_url'],
 'chargebee_export_coupons': ['download_url'],
 'chargebee_export_credit_notes': ['download_url'],
 'chargebee_export_customers': ['download_url'],
 'chargebee_export_deferred_revenue_reports': ['download_url'],
 'chargebee_export_differential_price': ['download_url'],
 'chargebee_export_entitlements': ['download_url'],
 'chargebee_export_features': ['download_url'],
 'chargebee_export_invoices': ['download_url'],
 'chargebee_export_item_families': ['download_url'],
 'chargebee_export_item_prices': ['download_url'],
 'chargebee_export_items': ['download_url'],
 'chargebee_export_orders': ['download_url'],
 'chargebee_export_plans': ['download_url'],
 'chargebee_export_price_variants': ['download_url'],
 'chargebee_export_revenue_recognition_reports': ['download_url'],
 'chargebee_export_subscription_ramps': ['download_url'],
 'chargebee_export_subscriptions': ['download_url'],
 'chargebee_export_transactions': ['download_url'],
 'chargebee_extend_subscription': ['url'],
 'chargebee_list_gateway_payment_method_tokens_for_a_paym_8cea4aaf': ['gateway_payment_method_token', 'gateway_token'],
 'chargebee_list_hosted_pages': ['url'],
 'chargebee_manage_payment_sources': ['url'],
 'chargebee_retrieve_a_hosted_page': ['url'],
 'chargebee_retrieve_a_portal_session': ['access_url', 'token'],
 'chargebee_retrieve_a_token': ['token'],
 'chargebee_retrieve_an_export': ['download_url'],
 'chargebee_retrieve_credit_note_as_pdf': ['download_url'],
 'chargebee_retrieve_direct_debit_agreement_pdf': ['url'],
 'chargebee_retrieve_full_export_status': ['download_url'],
 'chargebee_retrieve_invoice_as_pdf': ['download_url'],
 'chargebee_retrieve_quote_as_pdf': ['download_url'],
 'chargebee_retrieve_usages_for_an_invoice_as_pdf': ['download_url']}

# What the plain text is, shown after the first sentence of the description.
_PLAIN = {'chargebee_get_usages_file_upload_url': 'a pre-signed upload link (usage_file.upload_details.url)',
 'chargebee_accept_a_quote': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_activate_a_portal_session': 'the portal session token and customer login link (access_url)',
 'chargebee_checkout_charge_items_and_one_time_charges': 'the hosted page link (url), which opens the page for whoever '
                                                         'holds it',
 'chargebee_checkout_existing_subscription': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_checkout_gift_subscription': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_checkout_gift_subscription_for_items': 'the hosted page link (url), which opens the page for whoever holds '
                                                   'it',
 'chargebee_checkout_new_subscription': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_checkout_one_time_payments': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_claim_a_gift_subscription': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_collect_now': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_create_a_card_payment_method_token': 'a payment token',
 'chargebee_create_a_hosted_page_to_view_boleto_vouchers': 'the hosted page link (url), which opens the page for '
                                                           'whoever holds it',
 'chargebee_create_a_portal_session': 'the portal session token and customer login link (access_url)',
 'chargebee_create_a_pre_cancel_hosted_page': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_create_checkout_for_a_new_subscription': 'the hosted page link (url), which opens the page for whoever '
                                                     'holds it',
 'chargebee_create_checkout_to_update_a_subscription': 'the hosted page link (url), which opens the page for whoever '
                                                       'holds it',
 'chargebee_create_pricing_page_for_existing_subscription': 'the pricing page link (url)',
 'chargebee_create_pricing_page_for_new_subscription': 'the pricing page link (url)',
 'chargebee_create_using_vault_temp_token': 'a payment token',
 'chargebee_download_e_invoice': 'a time-limited download link (download_url)',
 'chargebee_download_e_invoice_for_credit_note': 'a time-limited download link (download_url)',
 'chargebee_export_addons': 'a time-limited download link (download_url)',
 'chargebee_export_attached_items': 'a time-limited download link (download_url)',
 'chargebee_export_coupons': 'a time-limited download link (download_url)',
 'chargebee_export_credit_notes': 'a time-limited download link (download_url)',
 'chargebee_export_customers': 'a time-limited download link (download_url)',
 'chargebee_export_deferred_revenue_reports': 'a time-limited download link (download_url)',
 'chargebee_export_differential_price': 'a time-limited download link (download_url)',
 'chargebee_export_entitlements': 'a time-limited download link (download_url)',
 'chargebee_export_features': 'a time-limited download link (download_url)',
 'chargebee_export_invoices': 'a time-limited download link (download_url)',
 'chargebee_export_item_families': 'a time-limited download link (download_url)',
 'chargebee_export_item_prices': 'a time-limited download link (download_url)',
 'chargebee_export_items': 'a time-limited download link (download_url)',
 'chargebee_export_orders': 'a time-limited download link (download_url)',
 'chargebee_export_plans': 'a time-limited download link (download_url)',
 'chargebee_export_price_variants': 'a time-limited download link (download_url)',
 'chargebee_export_revenue_recognition_reports': 'a time-limited download link (download_url)',
 'chargebee_export_subscription_ramps': 'a time-limited download link (download_url)',
 'chargebee_export_subscriptions': 'a time-limited download link (download_url)',
 'chargebee_export_transactions': 'a time-limited download link (download_url)',
 'chargebee_extend_subscription': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_list_gateway_payment_method_tokens_for_a_paym_8cea4aaf': 'gateway payment method tokens',
 'chargebee_list_hosted_pages': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_manage_payment_sources': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_retrieve_a_hosted_page': 'the hosted page link (url), which opens the page for whoever holds it',
 'chargebee_retrieve_a_portal_session': 'the portal session token and customer login link (access_url)',
 'chargebee_retrieve_a_token': 'a payment token',
 'chargebee_retrieve_an_export': 'a time-limited download link (download_url)',
 'chargebee_retrieve_credit_note_as_pdf': 'a time-limited download link (download_url)',
 'chargebee_retrieve_direct_debit_agreement_pdf': 'the hosted page link (url), which opens the page for whoever holds '
                                                  'it',
 'chargebee_retrieve_full_export_status': 'a time-limited download link (download_url)',
 'chargebee_retrieve_invoice_as_pdf': 'a time-limited download link (download_url)',
 'chargebee_retrieve_quote_as_pdf': 'a time-limited download link (download_url)',
 'chargebee_retrieve_usages_for_an_invoice_as_pdf': 'a time-limited download link (download_url)'}

# Tools that create something in Chargebee that this server cannot take back.
_CREATES = {
    "chargebee_create_a_card_payment_method_token": "a payment token",
    "chargebee_create_using_vault_temp_token": "a payment token",
    "chargebee_create_a_portal_session": "a customer portal session (a login link)",
    "chargebee_activate_a_portal_session": "an active customer portal session",
    "chargebee_get_usages_file_upload_url": "a pre-signed upload link for a usage file",
}

# restricted_read tools (POST) that create a new hosted page, pricing page session or export job on every call.
_CREATING_PATHS = ("/hosted_pages/", "/pricing_page_sessions/", "/exports/")
CREATES_EACH = frozenset(o["name"] for o in _ops.OPS if o["cls"] == "restricted_read" and o["method"] == "POST"
                         and o["path"].startswith(_CREATING_PATHS))


def _each(op):
    p = op["path"]
    if p.startswith("/exports/"):
        return "Starts a new export job in Chargebee on every call"
    if p.startswith("/pricing_page_sessions/"):
        return "Creates a new pricing page session in Chargebee on every call"
    return "Creates a new hosted page in Chargebee on every call"


EFFECTS = {n: f"Plain text returned: {w}. Do not log or share it." for n, w in _PLAIN.items()}
for _o in _ops.OPS:
    if _o["name"] in CREATES_EACH:
        EFFECTS[_o["name"]] = (EFFECTS.get(_o["name"], "") + " " + _each(_o) + "; it is sent once, never retried, and this server cannot remove it. "
                               "Check before calling again.").strip()

# Changes that cannot be taken back (annotated destructive): money moved, documents voided, records merged or moved, endpoints created.
_IRREVERSIBLE = (
    (r"(^|_)refund(?!able)", "Refunds money to the customer or records a refund; a refund cannot be reversed."),
    (r"collect_payment|collect_now|charge_future|charge_addon_at_term", "Charges the customer's payment method; a charge can only be undone by a separate refund."),
    (r"^void_", "Voids the document or authorization; a voided one cannot be restored."),
    (r"write_off", "Writes the invoice off as uncollectable; this server cannot reverse a write-off."),
    (r"^cancel_a_subscription$|^cancel_subscription_for_items$", "Cancels the subscription now or at term end; it can only be brought back with the reactivate tool, and credits or refunds it creates stay."),
    (r"^merge_customers$", "Merges the source customer into the target; the source customer is removed and the merge cannot be undone."),
    (r"^move_a_customer$", "Moves the customer to another Chargebee site; moving it back is a separate, new change."),
    (r"^transfer_resources", "Transfers resources to another business entity; this server cannot reverse the transfer."),
    (r"^create_a_webhook_endpoint$", "Creates a webhook endpoint; Chargebee starts sending event data to that URL, and events already sent cannot be recalled. The endpoint can be deleted afterwards."),
)
_IRREVERSIBLE = tuple((re.compile(p), t) for p, t in _IRREVERSIBLE)
OVERWRITES = frozenset(o["name"] for o in _ops.OPS if o["cls"] == "write" and o["method"] == "POST"
                       and any(r.search(o["name"].removeprefix("chargebee_")) for r, _ in _IRREVERSIBLE))

def _write_effect(op):
    n = op["name"].removeprefix("chargebee_")
    for r, text in _IRREVERSIBLE:
        if r.search(n):
            return text
    if n.startswith(("send_", "resend_")):
        return "Sends an email or e-invoice to the customer; a message already sent cannot be recalled."
    if n.startswith("start_afresh"):
        return "Resets the test site's data and clock; the data is lost and cannot be restored."
    tag = (op.get("tag") or "records").replace("_", " ")
    last = op["path"].rstrip("/").rsplit("/", 1)[-1]
    if last == op["path"].strip("/"):
        what = f"Creates a record in {tag} in Chargebee"
    elif last.startswith("{"):
        what = f"Updates a record in {tag} in Chargebee"
    else:
        what = f"Changes {tag} data in Chargebee (action: {last.replace('_', ' ')})"
    if n.startswith(("create_", "add_", "import_", "record_", "upsert_")):
        return f"{what}; it adds a record. Repeating the call can add another one. This server has no undo; remove or reverse it with the matching tool."
    return f"{what}. This server has no undo; reverse it by making the opposite change, after checking the current state."


def describe(op):
    """Say what a change does and whether it can be undone."""
    s = op["summary"] or op["name"]
    what = _CREATES.get(op["name"])
    if what:
        return (f"{s} Creates {what} in Chargebee; this server cannot remove it afterwards, and repeating the call creates another. "
                "Sent once, never retried.")
    if op["name"].endswith("_start_afresh") or op["name"] == "chargebee_start_afresh":
        return (f"{s} Restarts the test site's time machine and wipes the data on that test site; it cannot be restored. "
                "Sent once, never retried.")
    if op["cls"] == "high_risk":
        return (f"{s} Deletes or irreversibly removes the record in Chargebee; this server offers no way to restore it. "
                "Sent once, never retried.")
    return f"{s} {_write_effect(op)} Sent once, never retried."
