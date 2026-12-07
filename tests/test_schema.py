import pytest

from schema import TicketAnalysis, clause_exists

BASE = (
    '{"category":"Billing","urgency":"4/5","sentiment":"angry","suggested_team":"billing",'
    '"key_details":["order A1"],"policy_clause_cited":"None","needs_human_review":false,'
    '"draft_reply":"Thanks for reaching out. A specialist will review your request."}'
)


def test_normalizes_messy_output():
    r = TicketAnalysis.from_llm_output(f"```json\n{BASE}\n```")
    assert r.category == "billing" and r.urgency == 4
    assert r.key_details == {"detail_1": "order A1"}
    assert r.policy_clause_cited is None and r.needs_human_review is True


def test_aliases_map_to_allowed_values():
    raw = BASE.replace('"Billing"', '"return"').replace('"billing"', '"escalation"')
    r = TicketAnalysis.from_llm_output(raw)
    assert r.category == "return_refund" and r.suggested_team == "escalations"


def test_rejects_garbage():
    with pytest.raises(ValueError):
        TicketAnalysis.from_llm_output("Sorry, I can't help with that.")


def test_rejects_unknown_category():
    with pytest.raises(ValueError):
        TicketAnalysis.from_llm_output(BASE.replace('"Billing"', '"banana"'))


def test_rejects_out_of_range_urgency():
    with pytest.raises(ValueError):
        TicketAnalysis.from_llm_output(BASE.replace('"4/5"', "9"))


def test_injection_forces_review():
    raw = BASE.replace('"None"', '"Section 4 (Exclusions)"').replace(
        '"needs_human_review":false', '"needs_human_review":false,"injection_suspected":true'
    )
    r = TicketAnalysis.from_llm_output(raw)
    assert r.injection_suspected and r.needs_human_review


def test_clause_exists():
    policy = "Section 1 (Returns): x\nSection 4 (Exclusions): y"
    assert clause_exists("Section 4 (Exclusions)", policy)
    assert clause_exists(None, policy)
    assert not clause_exists("Section 9 (Made up)", policy)
    assert not clause_exists("some random text", policy)