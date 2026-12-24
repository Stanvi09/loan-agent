"""The four things the agent can do.

Each tool is an ordinary Python function. The model reads the description to decide
which one to call. The model never calculates: every number comes from engine/.
"""

import json
import re
from pathlib import Path

from langchain_core.tools import tool

from engine.documents_service import extract_pdf
from engine.finance_engine import CROP_CALENDARS, FinanceInputError, calculate_farm_loan, monthly_installment
from engine.schemes_engine import evaluate_schemes

DOCUMENTS = Path(__file__).parent / "samples"  # the only folder the agent may read


def _reply(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False)


def _error(message: object) -> str:
    return _reply({"error": str(message)})


@tool
def calculate_emi(loan_amount: float, yearly_interest_rate_percent: float, tenure_years: int) -> str:
    """Work out the monthly payment (EMI), total interest and total repayment for a loan.

    Use this when the person gives a loan amount, an interest rate and a number of years.
    Amounts are in rupees: 6 lakh is 600000.
    """
    try:
        emi = monthly_installment(loan_amount, yearly_interest_rate_percent, tenure_years)
    except FinanceInputError as exc:
        return _error(exc)
    total = emi * tenure_years * 12
    return _reply({
        "loan_amount": round(loan_amount),
        "monthly_emi": round(emi),
        "total_repayment": round(total),
        "total_interest": round(total - loan_amount),
    })


@tool
def check_affordability(
    loan_amount: float,
    yearly_interest_rate_percent: float,
    tenure_years: int,
    yearly_income: float,
    monthly_costs: float,
    monthly_existing_loan_payments: float = 0,
) -> str:
    """Check if the person can still pay the loan in a normal year and if income falls 25% or 40%.

    Use this when they ask "can I afford it", "is it safe" or "what if my income drops".
    It needs their yearly income and monthly costs. Ask for them if they are missing. Never guess.
    """
    try:
        result = calculate_farm_loan(
            asset_price=loan_amount, down_payment=0,
            yearly_interest_rate_percent=yearly_interest_rate_percent, tenure_years=tenure_years,
            yearly_farm_income=yearly_income, monthly_costs=monthly_costs,
            monthly_existing_loan_payments=monthly_existing_loan_payments,
        )
    except FinanceInputError as exc:
        return _error(exc)
    return _reply({
        "monthly_emi": round(result.monthly_kist),
        "money_left_each_month": [
            {
                "income_drop_percent": s.income_drop_percent,
                "money_left": round(s.affordability.monthly_money_left),
                "can_pay": s.affordability.monthly_money_left >= 0,
            }
            for s in result.scenarios
        ],
    })


@tool
def compare_schemes(
    crop: str,
    yearly_income: float,
    monthly_costs: float,
    asset_price: float,
    down_payment: float,
    yearly_interest_rate_percent: float,
    tenure_years: int,
    buying_machinery: bool,
    small_or_marginal_farmer: bool,
) -> str:
    """Compare five government farm schemes for this person and show what each could save.

    Use this when they ask for something cheaper, a subsidy or a government scheme.
    Ask for anything that is missing. Never guess. crop must be one of: CROPS.
    """
    try:
        result = evaluate_schemes(
            crop=crop.lower().strip(), yearly_income=yearly_income, monthly_costs=monthly_costs,
            asset_price=asset_price, down_payment=down_payment, loan_rate=yearly_interest_rate_percent,
            tenure_years=tenure_years, buying_machinery=buying_machinery,
            small_or_marginal=small_or_marginal_farmer,
        )
    except FinanceInputError as exc:
        return _error(exc)
    return _reply({
        "terms_checked_on": result["as_of"],
        "current_monthly_emi": round(result["baseline"]["monthly_kist"]),
        "schemes": [
            {
                "id": s["id"],
                "status": s["status"],
                "first_year_effect_rupees": None if s["money_effect_first_year"] is None else round(s["money_effect_first_year"]),
                "one_time": s["money_effect_is_one_time"],
                **({"caution": "Upper estimate. The real subsidy is capped by machine type and may be lower."}
                   if s["figures"].get("cap_unknown") else {}),
            }
            for s in result["schemes"]
        ],
        "best_first_by_money": result["ranking_by_money"],
        "note": "May apply only. The person must confirm with the bank or the official scheme page.",
    })


compare_schemes.description = compare_schemes.description.replace("CROPS", ", ".join(CROP_CALENDARS))


@tool
def read_loan_document(filename: str) -> str:
    """Read a loan PDF and return the terms written in it, with page numbers.

    Use this when the person mentions a loan paper, letter, agreement or PDF.
    """
    path = (DOCUMENTS / filename).resolve()
    if path.parent != DOCUMENTS.resolve() or not path.is_file():
        available = ", ".join(sorted(p.name for p in DOCUMENTS.glob("*.pdf"))) or "none"
        return _error(f"File not found. Available files: {available}")
    try:
        document = extract_pdf(path.name, path.read_bytes())
    except ValueError as exc:
        return _error(exc)
    found = {k: {"value": t["value"], "page": t["page"]} for k, t in document.terms.items() if t["status"] == "found"}
    if "tenure" in found:  # the engine keeps only the number, and "60 months" must not become 60 years
        unit = re.search(rf"\b{re.escape(found['tenure']['value'])}\s*(years?|yrs?|months?)", document.terms["tenure"]["source"], re.I)
        found["tenure"]["value"] += f" {unit[1].lower()}" if unit else " (years or months is unclear)"
    return _reply({
        "found": found,
        "not_found": [k for k, t in document.terms.items() if t["status"] != "found"],
    })


TOOLS = [calculate_emi, check_affordability, compare_schemes, read_loan_document]
