"""Mask personal details before the text reaches the model, the logs or storage.

The sender's number and any links are kept, because the checks need them.
"""
import re

# Order matters: longer and more specific patterns first.
_PATTERNS = [
    # A code that follows a word like OTP, PIN, code, CVV (English or Hindi).
    (
        re.compile(
            r"(?i)\b(otp|pin|cvv|code|password|passcode|ओटीपी|पिन|कोड)\b(\D{0,20}?)(\d{3,8})\b"
        ),
        lambda m: f"{m.group(1)}{m.group(2)}[CODE]",
    ),
    # The same, with the code first: "482913 is your OTP".
    (
        re.compile(
            r"(?i)\b(\d{4,8})\b(\D{0,20}?)\b(otp|pin|cvv|code|password|passcode|ओटीपी|पिन|कोड)\b"
        ),
        lambda m: f"[CODE]{m.group(2)}{m.group(3)}",
    ),
    # Account numbers: a long run of digits after a word like account or a/c.
    (
        re.compile(r"(?i)\b(account|a/c|acct|खाता|खाते)\b(\D{0,20}?)(\d{9,18})\b"),
        lambda m: f"{m.group(1)}{m.group(2)}[ACCOUNT]",
    ),
    # Card numbers: 16 digits, optionally grouped in fours.
    (re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b"), lambda m: "[CARD]"),
    # Aadhaar: 12 digits, optionally grouped in fours.
    (re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b"), lambda m: "[ID]"),
    # PAN: five letters, four digits, one letter.
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), lambda m: "[ID]"),
]


def scrub(text: str) -> str:
    """Return the text with codes, card, ID and account numbers masked."""
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text
