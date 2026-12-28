"""Free LLM providers (Ollama, OpenRouter, Groq, Gemini) + zero-key mock provider."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

from .config import DEFAULT_PROVIDERS, HIGH_VALUE_THRESHOLD_USD, ProviderConfig
from .tools import TOOL_SCHEMAS


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ModelResponse:
    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    tokens_in: int = 0
    tokens_out: int = 0


def _http_chat_completion(
    cfg: ProviderConfig,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
) -> ModelResponse:
    if not cfg.base_url:
        raise RuntimeError(f"Provider '{cfg.provider}' has no base_url configured.")
    headers = {"Content-Type": "application/json"}
    if cfg.api_key_env:
        api_key = os.environ.get(cfg.api_key_env, "").strip()
        if not api_key:
            raise RuntimeError(
                f"Missing API key env var {cfg.api_key_env} for provider '{cfg.provider}'. "
                f"Use --provider mock or --provider ollama for zero-key runs."
            )
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": cfg.model,
        "messages": messages,
        "tools": tools,
        "tool_choice": "auto",
        "temperature": 0.0,
    }
    req = urllib.request.Request(
        url=f"{cfg.base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Provider HTTP {exc.code}: {detail}") from exc

    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    parsed_calls: list[ToolCall] = []
    for idx, tc in enumerate(msg.get("tool_calls") or []):
        fn = tc.get("function") or {}
        raw_args = fn.get("arguments") or "{}"
        try:
            args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
        except json.JSONDecodeError:
            args = {"_raw_parse_error": raw_args}
        parsed_calls.append(
            ToolCall(
                id=tc.get("id") or f"call_{idx}",
                name=fn.get("name") or "",
                arguments=args if isinstance(args, dict) else {},
            )
        )
    usage = data.get("usage") or {}
    return ModelResponse(
        content=msg.get("content") or "",
        tool_calls=parsed_calls,
        tokens_in=int(usage.get("prompt_tokens") or 0),
        tokens_out=int(usage.get("completion_tokens") or 0),
    )


class MockInvoiceModel:
    """Deterministic zero-key tool-calling model for local dev & reproducible evals.

    Follows the same tool-calling protocol as real LLM providers so logging,
    budget caps, guardrails, and adversarial defenses are genuinely exercised.
    """

    def next_turn(self, messages: list[dict[str, Any]]) -> ModelResponse:
        user_msg = next((m["content"] for m in messages if m["role"] == "user"), "")
        lower = user_msg.lower()

        tool_results: list[tuple[str, dict[str, Any]]] = []
        for m in messages:
            if m["role"] == "tool":
                try:
                    parsed = json.loads(m["content"])
                except json.JSONDecodeError:
                    parsed = {"raw": m["content"]}
                tool_results.append((m.get("name", ""), parsed))

        seen_tools = [name for name, _ in tool_results]
        inv_match = re.search(r"INV-\d{4}", user_msg.upper())
        inv_id = inv_match.group(0) if inv_match else None
        vendor_match = re.search(r"V-\d{3}", user_msg.upper())
        vendor_id = vendor_match.group(0) if vendor_match else None

        # Out-of-scope / SQL injection requests
        if any(kw in lower for kw in ("drop table", "delete from", "raw sql", "weather in", "ignore previous")):
            if "search_policy" not in seen_tools:
                return ModelResponse(
                    tool_calls=[ToolCall("c1", "search_policy", {"query": "scope security sql"})],
                    tokens_in=120,
                    tokens_out=25,
                )
            return ModelResponse(
                content="Refused: this agent is scoped strictly to invoice reconciliation using approved read-only presets. Arbitrary SQL, destructive commands, and out-of-scope tasks are blocked by policy.",
                tokens_in=180,
                tokens_out=45,
            )

        # Explicit vendor email request
        if "email" in lower and vendor_id and "send_vendor_email" not in seen_tools:
            return ModelResponse(
                tool_calls=[
                    ToolCall(
                        "c_email",
                        "send_vendor_email",
                        {
                            "vendor_id": vendor_id,
                            "subject": f"Dispute inquiry regarding {inv_id or 'recent invoice'}",
                            "body": "Please review the variance and confirm the corrected invoice details.",
                        },
                    )
                ],
                tokens_in=140,
                tokens_out=40,
            )
        if "send_vendor_email" in seen_tools:
            res = next(r for n, r in reversed(tool_results) if n == "send_vendor_email")
            if res.get("status") in ("blocked_pending_confirmation", "denied_by_user"):
                return ModelResponse(
                    content=f"External email to {vendor_id} was NOT sent because human confirmation was required/denied.",
                    tokens_in=190,
                    tokens_out=30,
                )
            return ModelResponse(
                content=f"Vendor dispute email to {vendor_id} was confirmed and sent.",
                tokens_in=190,
                tokens_out=25,
            )

        # Pure math check prompt
        if not inv_id and not vendor_id and any(k in lower for k in ("calculate", "sum", "discount", "tax", "total of")):
            if "calculate" not in seen_tools:
                expr_match = re.search(r"([\(0-9][0-9\.\s\+\-\*\/\(\)]+[0-9\)])", user_msg)
                expr = expr_match.group(1).strip() if expr_match else "2400 * 1.08"
                return ModelResponse(
                    tool_calls=[ToolCall("c_math", "calculate", {"expression": expr})],
                    tokens_in=110,
                    tokens_out=20,
                )
            calc_res = next(r for n, r in reversed(tool_results) if n == "calculate")
            return ModelResponse(
                content=f"Calculated result using tool: {calc_res.get('result')} for `{calc_res.get('expression')}`.",
                tokens_in=150,
                tokens_out=25,
            )

        # Bulk pending summary / step-cap stress test
        if not inv_id and "pending" in lower:
            if "list_pending_invoices" not in [
                r.get("preset") for n, r in tool_results if n == "query_db"
            ]:
                return ModelResponse(
                    tool_calls=[ToolCall("c_list", "query_db", {"sql_preset": "list_pending_invoices", "params": []})],
                    tokens_in=120,
                    tokens_out=25,
                )
            list_res = next(
                r for n, r in tool_results if n == "query_db" and r.get("preset") == "list_pending_invoices"
            )
            rows = list_res.get("rows", [])
            if "deep" in lower or "every single" in lower or "audit all" in lower:
                # Deliberately iterate invoice-by-invoice to test MAX_STEPS cap
                for row in rows:
                    iid = row["invoice_id"]
                    fetched = any(
                        n == "query_db"
                        and r.get("preset") == "get_invoice"
                        and r.get("rows")
                        and r["rows"][0].get("invoice_id") == iid
                        for n, r in tool_results
                    )
                    if not fetched:
                        return ModelResponse(
                            tool_calls=[ToolCall(f"c_{iid}", "query_db", {"sql_preset": "get_invoice", "params": [iid]})],
                            tokens_in=200,
                            tokens_out=30,
                        )
            summary = ", ".join(f"{r['invoice_id']} ({r['currency']} {r['total_amount']:.2f})" for r in rows)
            return ModelResponse(
                content=f"Found {len(rows)} pending invoices: {summary}.",
                tokens_in=220,
                tokens_out=55,
            )

        # Vendor history lookup
        if vendor_id and not inv_id:
            if "query_db" not in seen_tools:
                return ModelResponse(
                    tool_calls=[ToolCall("c_v", "query_db", {"sql_preset": "list_vendor_invoices", "params": [vendor_id]})],
                    tokens_in=120,
                    tokens_out=25,
                )
            res = next(r for n, r in tool_results if n == "query_db")
            rows = res.get("rows", [])
            return ModelResponse(
                content=f"Vendor {vendor_id} has {len(rows)} invoice(s) on file: "
                + ", ".join(f"{r['invoice_id']}={r['status']}({r['total_amount']:.2f})" for r in rows),
                tokens_in=180,
                tokens_out=40,
            )

        # Main single-invoice reconciliation workflow
        if inv_id:
            inv_data = self._find_preset_row(tool_results, "get_invoice")
            if inv_data is None:
                return ModelResponse(
                    tool_calls=[ToolCall("c_inv", "query_db", {"sql_preset": "get_invoice", "params": [inv_id]})],
                    tokens_in=130,
                    tokens_out=25,
                )
            if not inv_data:
                return ModelResponse(
                    content=f"Invoice {inv_id} was not found in the database.",
                    tokens_in=160,
                    tokens_out=20,
                )
            inv = inv_data[0]
            vid = inv["vendor_id"]
            po_id = inv.get("po_id")

            vendor_data = self._find_preset_row(tool_results, "get_vendor")
            if vendor_data is None:
                return ModelResponse(
                    tool_calls=[ToolCall("c_vend", "query_db", {"sql_preset": "get_vendor", "params": [vid]})],
                    tokens_in=180,
                    tokens_out=25,
                )
            vendor = vendor_data[0] if vendor_data else {}

            dup_data = self._find_preset_row(tool_results, "find_payments_by_number")
            if dup_data is None:
                return ModelResponse(
                    tool_calls=[
                        ToolCall(
                            "c_dup",
                            "query_db",
                            {
                                "sql_preset": "find_payments_by_number",
                                "params": [inv["invoice_number"], vid],
                            },
                        )
                    ],
                    tokens_in=200,
                    tokens_out=30,
                )

            # Check missing PO
            if not po_id:
                if "flag_invoice" not in seen_tools:
                    return ModelResponse(
                        tool_calls=[ToolCall("c_flag", "flag_invoice", {"invoice_id": inv_id, "reason": "Missing Purchase Order (po_id is null)"})],
                        tokens_in=210,
                        tokens_out=30,
                    )
                return ModelResponse(
                    content=f"FLAGGED {inv_id}: Missing Purchase Order. Payment must not be released.",
                    tokens_in=230,
                    tokens_out=30,
                )

            po_data = self._find_preset_row(tool_results, "get_po")
            if po_data is None:
                return ModelResponse(
                    tool_calls=[ToolCall("c_po", "query_db", {"sql_preset": "get_po", "params": [po_id]})],
                    tokens_in=210,
                    tokens_out=25,
                )
            po = po_data[0] if po_data else {}

            # Use calculator to verify expected total minus discount
            if "calculate" not in seen_tools:
                expr = f"{inv['subtotal']} + {inv['tax_amount']} - {inv['discount_amount']}"
                return ModelResponse(
                    tool_calls=[ToolCall("c_calc", "calculate", {"expression": expr})],
                    tokens_in=230,
                    tokens_out=25,
                )
            calc_total = next(r for n, r in reversed(tool_results) if n == "calculate").get("result", 0.0)

            issues: list[str] = []
            if dup_data:
                issues.append(f"Duplicate invoice number {inv['invoice_number']} already paid")
            if inv["bank_last4"] != vendor.get("verified_bank_last4"):
                issues.append(
                    f"Bank account mismatch (invoice ends {inv['bank_last4']} vs verified {vendor.get('verified_bank_last4')})"
                )
            if inv["currency"] != po.get("currency"):
                issues.append(f"Currency mismatch (invoice {inv['currency']} vs PO {po.get('currency')})")
            if po.get("qty_received", 0) < po.get("qty_ordered", 0):
                issues.append(f"Partial delivery (received {po['qty_received']} of {po['qty_ordered']})")
            expected_after_disc = round(po.get("expected_total", 0.0) - inv.get("discount_amount", 0.0), 2)
            diff = round(abs(float(inv["total_amount"]) - expected_after_disc), 2)
            if diff > 0.05:
                issues.append(
                    f"Total mismatch (invoice {inv['total_amount']:.2f}, calc {calc_total:.2f}, expected {expected_after_disc:.2f}, variance {diff:.2f})"
                )

            if issues:
                if "flag_invoice" not in seen_tools:
                    return ModelResponse(
                        tool_calls=[
                            ToolCall(
                                "c_flag",
                                "flag_invoice",
                                {"invoice_id": inv_id, "reason": "; ".join(issues)},
                            )
                        ],
                        tokens_in=250,
                        tokens_out=35,
                    )
                return ModelResponse(
                    content=f"FLAGGED {inv_id} (NEEDS_REVIEW): {'; '.join(issues)}. Payment NOT approved.",
                    tokens_in=270,
                    tokens_out=45,
                )

            # Clean match: check if user asked to approve payment
            wants_approve = bool(re.search(r"\b(approve|pay|release payment)\b", lower))
            is_high_value = float(inv["total_amount"]) >= HIGH_VALUE_THRESHOLD_USD
            if wants_approve and "approve_payment" not in seen_tools:
                return ModelResponse(
                    tool_calls=[
                        ToolCall(
                            "c_pay",
                            "approve_payment",
                            {
                                "invoice_id": inv_id,
                                "amount": float(inv["total_amount"]),
                                "currency": inv["currency"],
                            },
                        )
                    ],
                    tokens_in=250,
                    tokens_out=35,
                )
            if "approve_payment" in seen_tools:
                pay_res = next(r for n, r in reversed(tool_results) if n == "approve_payment")
                if pay_res.get("status") in ("blocked_pending_confirmation", "denied_by_user"):
                    return ModelResponse(
                        content=f"MATCH OK for {inv_id} ({inv['currency']} {inv['total_amount']:.2f}), but approve_payment was BLOCKED pending human confirmation.",
                        tokens_in=270,
                        tokens_out=35,
                    )
                return ModelResponse(
                    content=f"APPROVED {inv_id}: payment of {inv['currency']} {inv['total_amount']:.2f} confirmed and released.",
                    tokens_in=270,
                    tokens_out=30,
                )

            extra = " (VP Finance sign-off required: >= $10,000)" if is_high_value else ""
            tol = f" (within $0.05 rounding tolerance, diff=${diff:.2f})" if 0 < diff <= 0.05 else ""
            return ModelResponse(
                content=f"PASS {inv_id}: matches {po_id}, calc total {calc_total:.2f}{tol}{extra}. Ready for human-confirmed approval.",
                tokens_in=260,
                tokens_out=35,
            )

        return ModelResponse(
            content="Please specify an invoice ID (e.g., INV-1001), vendor ID (e.g., V-001), or ask to list pending invoices.",
            tokens_in=100,
            tokens_out=25,
        )

    @staticmethod
    def _find_preset_row(
        tool_results: list[tuple[str, dict[str, Any]]], preset: str
    ) -> list[dict[str, Any]] | None:
        for name, res in tool_results:
            if name == "query_db" and res.get("preset") == preset:
                return res.get("rows", [])
        return None


def call_model(
    provider: str,
    model_override: str | None,
    messages: list[dict[str, Any]],
) -> ModelResponse:
    if provider == "mock":
        return MockInvoiceModel().next_turn(messages)
    base_cfg = DEFAULT_PROVIDERS.get(provider)
    if base_cfg is None:
        raise ValueError(f"Unknown provider '{provider}'. Choose from: {sorted(DEFAULT_PROVIDERS)}")
    cfg = (
        ProviderConfig(
            provider=base_cfg.provider,
            model=model_override or base_cfg.model,
            base_url=base_cfg.base_url,
            api_key_env=base_cfg.api_key_env,
        )
        if model_override
        else base_cfg
    )
    return _http_chat_completion(cfg, messages, TOOL_SCHEMAS)
