"""Runs one stage's mini group chat and hands back the final message plus
the token usage it cost.

Every stage follows the same shape: a writer and a reviewer take turns,
round robin, until the reviewer says the stage's approval phrase or the
turn limit is hit. That shared shape is what "autonomous workflow" means
here — nobody has to babysit the back-and-forth between writer and
reviewer, the termination phrase decides when it's done.
"""

from __future__ import annotations

from dataclasses import dataclass

from autogen_agentchat.base import TaskResult
from autogen_agentchat.conditions import MaxMessageTermination, TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat

from ..logging_setup import get_logger
from ..usage_tracker import UsageTracker

logger = get_logger("stage_runner")


@dataclass
class StageResult:
    final_text: str
    approved: bool
    transcript: list[str]
    by_source: dict[str, str]

    def last_from(self, source: str) -> str:
        """The writer's own last message — what reviewers said about it
        doesn't belong in the artifact we keep."""
        return self.by_source.get(source, self.final_text)


async def run_stage_chat(
    agents: list,
    task: str,
    approval_phrase: str,
    usage_tracker: UsageTracker,
    max_messages: int = 10,
) -> StageResult:
    termination = TextMentionTermination(approval_phrase) | MaxMessageTermination(max_messages)
    team = RoundRobinGroupChat(agents, termination_condition=termination)

    result: TaskResult = await team.run(task=task)

    transcript: list[str] = []
    by_source: dict[str, str] = {}
    final_text = ""
    approved = False
    for message in result.messages:
        content = getattr(message, "content", "")
        text = content if isinstance(content, str) else str(content)
        transcript.append(f"{message.source}: {text}")
        if text.strip():
            final_text = text
            by_source[message.source] = text
        if approval_phrase in text:
            approved = True
        usage = getattr(message, "models_usage", None)
        if usage is not None:
            usage_tracker.record(usage.prompt_tokens, usage.completion_tokens)

    logger.info(
        "stage finished — approved=%s, messages=%d, %s",
        approved, len(result.messages), usage_tracker.summary(),
    )
    return StageResult(final_text=final_text, approved=approved, transcript=transcript, by_source=by_source)


async def run_single_agent(agent, task: str, usage_tracker: UsageTracker) -> str:
    """One-shot call for stages that don't need a writer/reviewer pair —
    intake and clarification just need a single, direct answer."""
    result: TaskResult = await agent.run(task=task)
    final_text = ""
    for message in result.messages:
        content = getattr(message, "content", "")
        text = content if isinstance(content, str) else str(content)
        if text.strip():
            final_text = text
        usage = getattr(message, "models_usage", None)
        if usage is not None:
            usage_tracker.record(usage.prompt_tokens, usage.completion_tokens)
    logger.info("single-agent stage finished — %s", usage_tracker.summary())
    return final_text
