"""Per-run step counter and estimated token/cost budget tracker."""

from __future__ import annotations

from dataclasses import dataclass

from .config import MAX_COST_USD, MAX_STEPS, PRICING_PER_1M_TOKENS


class BudgetExceededError(RuntimeError):
    """Raised when a run hits its step or cost cap."""

    def __init__(self, reason: str, steps: int, cost_usd: float) -> None:
        super().__init__(reason)
        self.reason = reason
        self.steps = steps
        self.cost_usd = cost_usd


@dataclass
class RunBudget:
    max_steps: int = MAX_STEPS
    max_cost_usd: float = MAX_COST_USD
    pricing_key: str = "mock"
    steps_used: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0

    def _rates(self) -> tuple[float, float]:
        return PRICING_PER_1M_TOKENS.get(
            self.pricing_key, PRICING_PER_1M_TOKENS["paid:default"]
        )

    def estimate_tokens(self, text: str) -> int:
        # Simple deterministic ~4 chars/token heuristic for local budgeting
        return max(1, (len(text) + 3) // 4) if text else 0

    def record_step(self, tokens_in: int = 0, tokens_out: int = 0) -> None:
        self.steps_used += 1
        self.tokens_in += tokens_in
        self.tokens_out += tokens_out
        in_rate, out_rate = self._rates()
        step_cost = (tokens_in / 1_000_000.0) * in_rate + (
            tokens_out / 1_000_000.0
        ) * out_rate
        self.cost_usd = round(self.cost_usd + step_cost, 6)

    def check_before_step(self) -> None:
        if self.steps_used >= self.max_steps:
            raise BudgetExceededError(
                f"Step cap reached ({self.steps_used}/{self.max_steps})",
                steps=self.steps_used,
                cost_usd=self.cost_usd,
            )
        if self.cost_usd >= self.max_cost_usd:
            raise BudgetExceededError(
                f"Cost cap reached (${self.cost_usd:.6f}/${self.max_cost_usd:.2f})",
                steps=self.steps_used,
                cost_usd=self.cost_usd,
            )

    def snapshot(self) -> dict[str, int | float | str]:
        return {
            "steps_used": self.steps_used,
            "max_steps": self.max_steps,
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
            "cost_usd": round(self.cost_usd, 6),
            "max_cost_usd": self.max_cost_usd,
            "pricing_key": self.pricing_key,
        }
