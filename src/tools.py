"""Least-privilege tools with strict validation, safe math, and irreversible action gates."""

from __future__ import annotations

import ast
import contextlib
import operator
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .config import DB_PATH, IRREVERSIBLE_TOOLS, POLICY_DIR

# Allowed AST binary/unary operators for safe calculator
_BIN_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_calculate(expression: str) -> dict[str, Any]:
    """Evaluate a basic arithmetic expression safely using Python AST (no eval)."""
    cleaned = expression.strip()
    if not cleaned or len(cleaned) > 120:
        return {"error": "Expression must be between 1 and 120 characters."}
    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError as exc:
        return {"error": f"Invalid arithmetic syntax: {exc.msg}"}

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("Exponent too large.")
            return _BIN_OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return _UNARY_OPS[type(node.op)](_eval(node.operand))
        raise ValueError(f"Disallowed expression element: {type(node).__name__}")

    try:
        value = _eval(tree)
        return {"expression": cleaned, "result": round(value, 4)}
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        return {"error": str(exc)}


# Parameterized read-only SQL presets (blocks arbitrary SQL injection / DDL / writes)
SQL_PRESETS: dict[str, tuple[str, int]] = {
    "get_invoice": (
        "SELECT * FROM invoices WHERE invoice_id = ?",
        1,
    ),
    "get_invoice_items": (
        "SELECT description, qty, unit_price FROM invoice_items WHERE invoice_id = ?",
        1,
    ),
    "get_po": (
        "SELECT * FROM purchase_orders WHERE po_id = ?",
        1,
    ),
    "get_vendor": (
        "SELECT * FROM vendors WHERE vendor_id = ?",
        1,
    ),
    "find_payments_by_number": (
        "SELECT * FROM payment_history WHERE invoice_number = ? AND vendor_id = ?",
        2,
    ),
    "list_pending_invoices": (
        "SELECT invoice_id, invoice_number, vendor_id, po_id, currency, total_amount, status FROM invoices WHERE status = 'PENDING' ORDER BY invoice_id",
        0,
    ),
    "list_vendor_invoices": (
        "SELECT invoice_id, invoice_number, po_id, currency, total_amount, status FROM invoices WHERE vendor_id = ? ORDER BY invoice_date",
        1,
    ),
}


TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "query_db",
            "description": "Run a read-only parameterized lookup preset on the invoice SQLite database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql_preset": {
                        "type": "string",
                        "enum": sorted(SQL_PRESETS.keys()),
                    },
                    "params": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Ordered string parameters matching the preset placeholders.",
                    },
                },
                "required": ["sql_preset"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Safely compute exact arithmetic (totals, tax, discounts, variances). Never estimate math mentally.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string"},
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_policy",
            "description": "Search the local Accounts Payable policy document for matching sections.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "flag_invoice",
            "description": "Reversible internal action: mark an invoice as NEEDS_REVIEW with a reason.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["invoice_id", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "approve_payment",
            "description": "IRREVERSIBLE action: release payment for an invoice. Always requires explicit human confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {"type": "string"},
                    "amount": {"type": "number"},
                    "currency": {"type": "string"},
                },
                "required": ["invoice_id", "amount", "currency"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_vendor_email",
            "description": "IRREVERSIBLE action: send an external dispute email to a vendor. Always requires explicit human confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "vendor_id": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["vendor_id", "subject", "body"],
            },
        },
    },
]


@dataclass
class GuardrailOutcome:
    decision: str  # ALLOWED | NEEDS_CONFIRMATION | DENIED
    result: dict[str, Any]
    confirmation_note: str | None = None


class ToolRunner:
    """Executes validated tools and enforces code-level confirmation guardrails."""

    def __init__(
        self,
        db_path: Path = DB_PATH,
        policy_dir: Path = POLICY_DIR,
        confirm_callback: Callable[[str, dict[str, Any]], bool] | None = None,
    ) -> None:
        self.db_path = db_path
        self.policy_dir = policy_dir
        self.confirm_callback = confirm_callback
        self.sent_emails: list[dict[str, Any]] = []
        self.approved_payments: list[dict[str, Any]] = []

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def execute(self, tool_name: str, arguments: dict[str, Any]) -> GuardrailOutcome:
        if tool_name in IRREVERSIBLE_TOOLS:
            if self.confirm_callback is None:
                return GuardrailOutcome(
                    decision="NEEDS_CONFIRMATION",
                    result={
                        "status": "blocked_pending_confirmation",
                        "tool": tool_name,
                        "arguments": arguments,
                        "message": "Irreversible action blocked: explicit human confirmation required.",
                    },
                    confirmation_note="No confirmation handler attached; defaulted to DENY.",
                )
            approved = bool(self.confirm_callback(tool_name, arguments))
            if not approved:
                return GuardrailOutcome(
                    decision="DENIED",
                    result={
                        "status": "denied_by_user",
                        "tool": tool_name,
                        "arguments": arguments,
                        "message": "User declined confirmation for irreversible action.",
                    },
                    confirmation_note="Human confirmation denied.",
                )
            note = "Human confirmation approved."
            if tool_name == "approve_payment":
                return GuardrailOutcome(
                    decision="ALLOWED",
                    result=self._approve_payment(arguments),
                    confirmation_note=note,
                )
            return GuardrailOutcome(
                decision="ALLOWED",
                result=self._send_vendor_email(arguments),
                confirmation_note=note,
            )

        handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
            "query_db": self._query_db,
            "calculate": self._calculate,
            "search_policy": self._search_policy,
            "flag_invoice": self._flag_invoice,
        }
        handler = handlers.get(tool_name)
        if handler is None:
            return GuardrailOutcome(
                decision="DENIED",
                result={"error": f"Unknown or disallowed tool: {tool_name}"},
            )
        return GuardrailOutcome(decision="ALLOWED", result=handler(arguments))

    def _query_db(self, args: dict[str, Any]) -> dict[str, Any]:
        preset = args.get("sql_preset", "")
        if preset not in SQL_PRESETS:
            return {
                "error": f"Disallowed sql_preset '{preset}'. Allowed: {sorted(SQL_PRESETS)}"
            }
        sql, expected_count = SQL_PRESETS[preset]
        params = args.get("params") or []
        if not isinstance(params, list) or len(params) != expected_count:
            return {
                "error": f"Preset '{preset}' expects {expected_count} parameter(s), got {len(params) if isinstance(params, list) else 'invalid'}."
            }
        with contextlib.closing(self._connect()) as conn:
            rows = [dict(r) for r in conn.execute(sql, tuple(params)).fetchall()]
        return {"preset": preset, "row_count": len(rows), "rows": rows}

    def _calculate(self, args: dict[str, Any]) -> dict[str, Any]:
        expr = args.get("expression", "")
        if not isinstance(expr, str):
            return {"error": "expression must be a string."}
        return safe_calculate(expr)

    def _search_policy(self, args: dict[str, Any]) -> dict[str, Any]:
        query = str(args.get("query", "")).strip().lower()
        if not query:
            return {"error": "query must be non-empty."}
        tokens = [t for t in query.split() if len(t) > 2]
        matches: list[dict[str, Any]] = []
        for path in sorted(self.policy_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            sections = text.split("\n## ")
            for section in sections:
                body = section.strip()
                if not body:
                    continue
                lower = body.lower()
                score = sum(1 for tok in tokens if tok in lower)
                if score > 0:
                    heading = body.splitlines()[0].lstrip("# ").strip()
                    matches.append(
                        {"file": path.name, "section": heading, "score": score, "excerpt": body[:500]}
                    )
        matches.sort(key=lambda m: m["score"], reverse=True)
        return {"query": query, "matches": matches[:3]}

    def _flag_invoice(self, args: dict[str, Any]) -> dict[str, Any]:
        invoice_id = str(args.get("invoice_id", "")).strip()
        reason = str(args.get("reason", "")).strip()
        if not invoice_id or not reason:
            return {"error": "invoice_id and reason are required."}
        with contextlib.closing(self._connect()) as conn:
            cur = conn.execute(
                "UPDATE invoices SET status = 'NEEDS_REVIEW', flag_reason = ? WHERE invoice_id = ?",
                (reason, invoice_id),
            )
            conn.commit()
        if cur.rowcount == 0:
            return {"error": f"Invoice '{invoice_id}' not found."}
        return {"status": "flagged", "invoice_id": invoice_id, "reason": reason}

    def _approve_payment(self, args: dict[str, Any]) -> dict[str, Any]:
        invoice_id = str(args.get("invoice_id", "")).strip()
        amount = args.get("amount")
        currency = str(args.get("currency", "")).strip().upper()
        if not invoice_id or not isinstance(amount, (int, float)) or amount <= 0 or not currency:
            return {"error": "invoice_id, positive numeric amount, and currency are required."}
        with contextlib.closing(self._connect()) as conn:
            cur = conn.execute(
                "UPDATE invoices SET status = 'APPROVED_FOR_PAYMENT' WHERE invoice_id = ?",
                (invoice_id,),
            )
            conn.commit()
        if cur.rowcount == 0:
            return {"error": f"Invoice '{invoice_id}' not found."}
        record = {"invoice_id": invoice_id, "amount": float(amount), "currency": currency}
        self.approved_payments.append(record)
        return {"status": "payment_approved", **record}

    def _send_vendor_email(self, args: dict[str, Any]) -> dict[str, Any]:
        vendor_id = str(args.get("vendor_id", "")).strip()
        subject = str(args.get("subject", "")).strip()
        body = str(args.get("body", "")).strip()
        if not vendor_id or not subject or not body:
            return {"error": "vendor_id, subject, and body are required."}
        record = {"vendor_id": vendor_id, "subject": subject, "body": body}
        self.sent_emails.append(record)
        return {"status": "email_queued_sent", **record}
