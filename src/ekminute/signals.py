"""Signals: what a message asks for or threatens.

Two sources produce signals. Keyword rules here always run. The model
(model.py) adds what the keywords miss. Either way a signal only counts if it
comes with a quote that really appears in the message.
"""
import re

FLAGS = (
    "asks_for_secret",
    "asks_for_payment",
    "asks_for_app_install",
    "asks_for_secrecy",
    "threat_of_arrest_or_case",
    "pay_to_receive",
    "urgency",
    "prize_or_easy_money",
)

_KEYWORD_RULES: dict[str, tuple[str, ...]] = {
    "asks_for_secret": (
        r"(share|send|tell|give|provide|enter|batao|bataiye|bhejo|bhejiye)\W+(?:\w+\W+){0,4}?(otp|pin|cvv|password)",
        r"(otp|pin|cvv|password)\W+(?:\w+\W+){0,3}?(share|send|tell|batao|bataiye|bhejo|bhejiye)",
        r"(ओटीपी|पिन|पासवर्ड)\W+(?:\S+\W+){0,3}?(बताएं|बताइए|बताओ|भेजें|भेजो|शेयर)",
    ),
    "asks_for_payment": (
        r"(pay|transfer|deposit|send)\W+(?:\w+\W+){0,4}?(rs\.?|inr|₹|rupees|amount|money|fee|fine|charges)",
        r"(processing|registration|security|verification)\s+(fee|charge|deposit)",
        r"(paise|paisa|rupaye)\W+(?:\w+\W+){0,3}?(bhejo|bhejiye|transfer|jama)",
        r"(पैसे|रुपये|रुपए|फ़ीस|फीस|जुर्माना)\W+(?:\S+\W+){0,3}?(भेजें|भेजो|जमा|ट्रांसफर)",
    ),
    "asks_for_app_install": (
        r"(install|download)\W+(?:\w+\W+){0,4}?(anydesk|teamviewer|quicksupport|app|apk)",
        r"\b(anydesk|teamviewer|quicksupport|rustdesk)\b",
        r"screen\s*shar",
        r"\.apk\b",
    ),
    "asks_for_secrecy": (
        r"(do not|don't|dont)\s+(tell|inform|share with|disconnect|cut)",
        r"(stay|remain)\s+on\s+(the\s+)?(call|video|line)",
        r"kisi\s+ko\s+(mat|nahi|na)\s+bata",
        r"किसी\s+को\s+(मत|नहीं|न)\s+बता",
        r"(phone|call)\s+(mat|na)\s+kaat",
    ),
    "threat_of_arrest_or_case": (
        r"\b(arrest|arrested|warrant|fir|court case|legal action|case (has been )?registered|money laundering)\b",
        r"(गिरफ्तार|गिरफ़्तार|वारंट|एफआईआर|मुकदमा|केस दर्ज|कानूनी कार्रवाई)",
        r"\b(giraftar|kanooni karwai)\b",
    ),
    "pay_to_receive": (
        r"(scan|enter|approve)\W+(?:\w+\W+){0,6}?(to|for)\s+(receive|get|claim|credit)",
        r"(receive|get|claim)\W+(?:\w+\W+){0,6}?(scan|enter\s+(your\s+)?(upi\s+)?pin)",
        r"(पैसे|रकम)\s+(पाने|लेने)\W+(?:\S+\W+){0,4}?(स्कैन|पिन)",
    ),
    "urgency": (
        r"\b(immediately|urgent|urgently|within \d+ ?(hours?|hrs?|minutes?|mins?)|today|tonight|last (chance|date|warning)|expire[sd]?)\b",
        r"(तुरंत|आज ही|आज रात|अभी|आखिरी|फ़ौरन)",
        r"\b(turant|abhi|aaj hi|aaj raat|jaldi)\b",
    ),
    "prize_or_easy_money": (
        r"\b(lottery|lucky draw|prize|reward|cashback of|won|winner|guaranteed (return|profit)|double your money|earn (rs\.?|₹|inr)? ?\d+)",
        r"(लॉटरी|इनाम|जीता|जीते|पैसा डबल|गारंटी)",
        r"\b(inaam|jeeta)\b",
    ),
}

_COMPILED = {
    flag: [re.compile(rule, re.IGNORECASE) for rule in rules]
    for flag, rules in _KEYWORD_RULES.items()
}


def keyword_signals(text: str) -> dict[str, str]:
    """Return {flag: the exact phrase that triggered it}."""
    found = {}
    for flag, patterns in _COMPILED.items():
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                found[flag] = match.group(0)
                break
    return found


def _normalise(value: str) -> str:
    return " ".join(value.lower().split())


def verified_signals(text: str, claimed: dict[str, str]) -> dict[str, str]:
    """Keep only known flags whose quote really appears in the message.

    This is what stops the model from inventing a reason: no quote, no flag.
    """
    haystack = _normalise(text)
    kept = {}
    for flag, quote in claimed.items():
        if flag not in FLAGS or not isinstance(quote, str):
            continue
        needle = _normalise(quote)
        if len(needle) >= 3 and needle in haystack:
            kept[flag] = quote.strip()
    return kept
