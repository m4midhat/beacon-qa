"""Keeps a running tally of model usage against the session budget.

Ollama's chat endpoint reports prompt/completion token counts on every
response, so the tracker just has to add those up and compare the running
total against the context window configured in settings.yaml. When the run
crosses the configured ceiling, the coordinator is expected to stop handing
out new work and move straight to writing out whatever is already done.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .logging_setup import get_logger

logger = get_logger("usage")


class BudgetExceeded(RuntimeError):
    """Raised when a caller asks to proceed after the hard ceiling is hit."""


@dataclass
class UsageTracker:
    context_window_tokens: int
    max_usage_percent: float
    warn_at_percent: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    _warned: bool = field(default=False, repr=False)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    @property
    def usage_percent(self) -> float:
        if self.context_window_tokens <= 0:
            return 0.0
        return (self.total_tokens / self.context_window_tokens) * 100

    def record(self, prompt_tokens: int, completion_tokens: int) -> None:
        self.prompt_tokens += max(prompt_tokens, 0)
        self.completion_tokens += max(completion_tokens, 0)
        pct = self.usage_percent
        logger.debug(
            "usage now %.1f%% (%d/%d tokens)",
            pct, self.total_tokens, self.context_window_tokens,
        )
        if pct >= self.warn_at_percent and not self._warned:
            logger.warning(
                "session usage at %.1f%%, approaching the %.0f%% ceiling",
                pct, self.max_usage_percent,
            )
            self._warned = True

    def is_over_budget(self) -> bool:
        return self.usage_percent >= self.max_usage_percent

    def check(self) -> None:
        """Raise if the hard ceiling has already been crossed."""
        if self.is_over_budget():
            raise BudgetExceeded(
                f"session usage reached {self.usage_percent:.1f}% of the "
                f"{self.max_usage_percent:.0f}% budget — stopping before the next stage"
            )

    def summary(self) -> str:
        return (
            f"{self.total_tokens} tokens used "
            f"({self.usage_percent:.1f}% of a {self.context_window_tokens}-token budget)"
        )
