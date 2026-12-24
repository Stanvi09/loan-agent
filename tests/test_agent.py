"""Tests that need no AI model: a scripted stand-in plays the model's part."""

import json

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent import SAFE_REPLY, LoanAgent
from number_check import unsupported_amounts
from tools import calculate_emi, check_affordability, compare_schemes, read_loan_document

LOAN = {"loan_amount": 600_000, "yearly_interest_rate_percent": 11.5, "tenure_years": 5}


class ScriptedModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def call(name, args, number=1):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"call-{number}"}])


def agent_with(*replies):
    return LoanAgent(ScriptedModel(messages=iter(replies)))


def run(tool, **args):
    return json.loads(tool.invoke(args))


# Tools

def test_emi_matches_the_standard_formula():
    r = 11.5 / 1200
    expected = 600_000 * r * (1 + r) ** 60 / ((1 + r) ** 60 - 1)
    assert run(calculate_emi, **LOAN)["monthly_emi"] == round(expected) == 13_196


def test_affordability_shows_the_bad_year():
    result = run(check_affordability, **LOAN, yearly_income=500_000, monthly_costs=15_000)
    assert [row["can_pay"] for row in result["money_left_each_month"]] == [True, True, False]


def test_bad_input_returns_an_error_the_model_can_read():
    assert "error" in run(calculate_emi, loan_amount=-1, yearly_interest_rate_percent=10, tenure_years=5)


def test_unknown_crop_returns_an_error():
    assert "wheat" in run(
        compare_schemes, crop="coffee", yearly_income=1, monthly_costs=1, asset_price=2, down_payment=0,
        yearly_interest_rate_percent=1, tenure_years=1, buying_machinery=True, small_or_marginal_farmer=True,
    )["error"]


def test_document_keeps_the_unit_of_the_tenure():
    found = run(read_loan_document, filename="sample_loan_letter.pdf")["found"]
    assert found["tenure"]["value"] == "5 years"
    assert found["loan_amount"]["value"] == "600000"


@pytest.mark.parametrize("name", ["../agent.py", "/etc/passwd", "missing.pdf", ""])
def test_agent_cannot_read_other_files(name):
    assert "not found" in run(read_loan_document, filename=name)["error"]


# Number check

@pytest.mark.parametrize("answer, bad", [
    ("Your EMI is ₹13,196.", []),
    ("You borrow 6 lakh.", []),
    ("About 1.9 lakh in interest.", []),
    ("Your EMI is ₹12,500.", [12_500]),
    ("Interest is 2.5 lakh.", [250_000]),
    ("The rate is 11.5% for 5 years.", []),
])
def test_number_check(answer, bad):
    source = '{"monthly_emi": 13196, "loan_amount": 600000, "total_interest": 191734}'
    assert unsupported_amounts(answer, [source]) == bad


# Agent

def test_agent_uses_two_tools_in_a_row():
    agent = agent_with(
        call("read_loan_document", {"filename": "sample_loan_letter.pdf"}, 1),
        call("calculate_emi", LOAN, 2),
        AIMessage("Your monthly payment is ₹13,196."),
    )
    assert "13,196" in agent.ask("What will I pay each month? See sample_loan_letter.pdf")
    assert agent.tools_used() == ["read_loan_document", "calculate_emi"]


def test_made_up_amount_is_retried():
    agent = agent_with(call("calculate_emi", LOAN), AIMessage("Your EMI is ₹12,000."), AIMessage("Your EMI is ₹13,196."))
    assert agent.ask("EMI for 6 lakh at 11.5% for 5 years?") == "Your EMI is ₹13,196."


def test_made_up_amount_twice_is_never_shown():
    agent = agent_with(call("calculate_emi", LOAN), AIMessage("₹12,000."), AIMessage("₹12,500."))
    assert agent.ask("EMI for 6 lakh at 11.5% for 5 years?") == SAFE_REPLY
    assert not any("12,000" in m.text or "12,500" in m.text for m in agent.messages)


def test_endless_tool_calls_are_stopped():
    agent = agent_with(*(call("calculate_emi", LOAN, i) for i in range(50)))
    assert agent.ask("EMI?") == SAFE_REPLY


def test_agent_remembers_the_first_question():
    agent = agent_with(call("calculate_emi", LOAN), AIMessage("₹13,196 a month."), AIMessage("Yes, ₹13,196."))
    agent.ask("EMI for 6 lakh at 11.5% for 5 years?")
    assert agent.ask("Say that again?") == "Yes, ₹13,196."
