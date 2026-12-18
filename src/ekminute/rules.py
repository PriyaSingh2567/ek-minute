"""The verdict rules. Code decides the level; the model never does.

Rules run in order and the first match wins. When unsure the answer is
"cant_tell" or "suspicious", never "fine".
"""
from dataclasses import dataclass, field

from .links import LinkFinding

SCAM = "scam"
SUSPICIOUS = "suspicious"
FINE = "fine"
CANT_TELL = "cant_tell"

MIN_READABLE_CHARS = 12
REPORTS_THRESHOLD = 3


@dataclass
class Evidence:
    text: str
    signals: dict[str, str] = field(default_factory=dict)  # flag -> quote
    links: list[LinkFinding] = field(default_factory=list)
    scam_type: str | None = None
    match_strength: str = "none"
    sender_number: str | None = None
    number_report_count: int = 0


@dataclass
class Verdict:
    level: str
    rule: str
    reasons: list[str]  # reason codes, most important first


def _foreign_number(number: str | None) -> bool:
    if not number:
        return False
    digits = number.strip().replace(" ", "").replace("-", "")
    return digits.startswith("+") and not digits.startswith("+91")


def decide(evidence: Evidence) -> Verdict:
    s = evidence.signals
    has = lambda flag: flag in s  # noqa: E731

    if len(evidence.text.strip()) < MIN_READABLE_CHARS:
        return Verdict(CANT_TELL, "unreadable", ["unreadable"])

    # Rule 2: any one of these alone is enough.
    hard = [f for f in ("asks_for_secret", "asks_for_app_install", "pay_to_receive") if has(f)]
    if hard:
        return Verdict(SCAM, "hard_signal", hard + _soft_reasons(evidence, skip=hard))

    # Rule 3: a threat together with a demand for money or silence.
    if has("threat_of_arrest_or_case") and (has("asks_for_payment") or has("asks_for_secrecy")):
        reasons = ["threat_of_arrest_or_case"] + [
            f for f in ("asks_for_payment", "asks_for_secrecy") if has(f)
        ]
        return Verdict(SCAM, "threat_plus_demand", reasons)

    # Rule 4: wording close to a known script, plus a demand for money.
    if evidence.match_strength == "strong" and has("asks_for_payment"):
        return Verdict(SCAM, "known_script_plus_payment", ["known_script", "asks_for_payment"])

    # Rules 5 and 6: softer signals make it suspicious.
    soft = _soft_reasons(evidence)
    if soft:
        return Verdict(SUSPICIOUS, "soft_signals", soft)

    # Rule 7: nothing found, and every link (if any) is a known real site.
    if all(link.official for link in evidence.links):
        return Verdict(FINE, "nothing_found", [])

    # Rule 8: an unknown link and nothing else to go on.
    return Verdict(CANT_TELL, "unknown_link", ["unknown_link"])


def _soft_reasons(evidence: Evidence, skip: list[str] | None = None) -> list[str]:
    skip = skip or []
    reasons = [
        flag
        for flag in (
            "threat_of_arrest_or_case",
            "asks_for_payment",
            "asks_for_secrecy",
            "urgency",
            "prize_or_easy_money",
        )
        if flag in evidence.signals and flag not in skip
    ]
    if any(link.lookalike for link in evidence.links):
        reasons.append("lookalike_link")
    if any(link.shortener for link in evidence.links):
        reasons.append("short_link")
    if any(link.young for link in evidence.links):
        reasons.append("new_website")
    if any(link.raw_ip for link in evidence.links):
        reasons.append("raw_ip_link")
    if _foreign_number(evidence.sender_number):
        reasons.append("foreign_number")
    if evidence.number_report_count >= REPORTS_THRESHOLD:
        reasons.append("reported_number")
    if evidence.match_strength in ("strong", "weak") and reasons:
        reasons.append("known_script")
    return reasons
