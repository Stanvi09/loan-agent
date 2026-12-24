"""Catch money amounts the model made up.

Every rupee amount in the agent's answer must also appear in a tool result or in
something the person said. If it doesn't, the answer is not shown.
"""

import re

_SCALES = {"lakh": 100_000, "lakhs": 100_000, "lac": 100_000, "crore": 10_000_000, "crores": 10_000_000}
_NUMBER = re.compile(
    r"(?P<currency>₹|rs\.?|inr)?\s*(?P<number>\d[\d,]*(?:\.\d+)?)\s*(?P<scale>lakhs?|lac|crores?)?\b(?P<percent>\s*%)?",
    re.IGNORECASE,
)


def _all_numbers(text: str):
    for match in _NUMBER.finditer(text):
        value = float(match["number"].replace(",", ""))
        scale = _SCALES.get((match["scale"] or "").lower(), 1)
        is_money = bool(match["currency"] or match["scale"]) or value >= 1000
        yield value * scale, scale, is_money and not match["percent"]


def unsupported_amounts(answer: str, sources: list[str]) -> list[float]:
    """Money amounts in the answer that no source contains."""
    known = {value for source in sources for value, _, _ in _all_numbers(source)}
    missing = []
    for value, scale, is_money in _all_numbers(answer):
        # "1.5 lakh" may be a rounded 1,48,950, so allow rounding to the last digit shown.
        tolerance = 1 if scale == 1 else scale * 0.05
        if is_money and not any(abs(value - k) <= tolerance for k in known):
            missing.append(value)
    return missing
