"""Runs a ticket through an engine: validate, retry once, verify grounding, fall back."""

from __future__ import annotations

from typing import Sequence

from engines import EngineError
from prompts import TicketPromptBuilder
from schema import TicketAnalysis, clause_exists


class TriageError(Exception):
    """Raised when every engine failed to produce a valid result."""


def classify_ticket(engine, builder: TicketPromptBuilder, ticket_text: str) -> TicketAnalysis:
    """Single-engine classification: parse, retry once on invalid output, check citation."""
    system, user = builder.build_messages(ticket_text)

    raw = engine.generate(system, user)
    try:
        result = TicketAnalysis.from_llm_output(raw)
    except ValueError as err:
        retry_user = (
            f"{user}\n\nYour previous output was invalid: {err}\n"
            "Return only a corrected JSON object that follows the allowed values exactly."
        )
        raw = engine.generate(system, retry_user)
        result = TicketAnalysis.from_llm_output(raw)  # ValueError propagates if still bad

    # Verify grounding in code instead of trusting the model.
    if not clause_exists(result.policy_clause_cited, builder.company_policy):
        result.needs_human_review = True

    return result


def classify_with_fallback(
    engines: Sequence, builder: TicketPromptBuilder, ticket_text: str
) -> tuple[TicketAnalysis, str]:
    """Try each engine in order. Returns (result, label of the engine that worked)."""
    if not engines:
        raise TriageError("No engine is configured.")

    errors: list[str] = []
    for engine in engines:
        try:
            return classify_ticket(engine, builder, ticket_text), engine.label
        except (EngineError, ValueError) as exc:
            errors.append(f"{engine.label}: {exc}")

    raise TriageError("All engines failed:\n" + "\n".join(errors))