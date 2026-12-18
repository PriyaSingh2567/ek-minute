"""The whole check: scrub, gather evidence, decide, word the reply."""
import logging
import time
from typing import Callable

from . import library, reply
from .links import find_links, rdap_age_days
from .rules import Evidence, decide
from .scrub import scrub
from .signals import keyword_signals, verified_signals

log = logging.getLogger(__name__)

MAX_CHARS = 4000


def check(
    text: str,
    sender_number: str | None = None,
    number_report_count: int = 0,
    model: Callable[[str], dict[str, str]] | None = None,
    age_lookup: Callable[[str], int | None] | None = rdap_age_days,
) -> dict:
    started = time.time()
    clean = scrub(text[:MAX_CHARS])

    signals = keyword_signals(clean)
    used_model = False
    if model is not None:
        try:
            proposed = verified_signals(clean, model(clean))
            # Keyword quotes win when both sources found the same flag.
            signals = {**proposed, **signals}
            used_model = True
        except Exception:
            log.exception("Model call failed; continuing with keyword signals")

    scam_type, strength = library.closest(clean)
    evidence = Evidence(
        text=clean,
        signals=signals,
        links=find_links(clean, age_lookup=age_lookup),
        scam_type=scam_type,
        match_strength=strength,
        sender_number=sender_number,
        number_report_count=number_report_count,
    )
    verdict = decide(evidence)

    result = reply.build(verdict, evidence)
    result.update(
        {
            "rule": verdict.rule,
            "scrubbed_text": clean,
            "used_model": used_model,
            "links": [
                {
                    "host": link.host,
                    "official": link.official,
                    "shortener": link.shortener,
                    "lookalike": link.lookalike,
                    "age_days": link.age_days,
                }
                for link in evidence.links
            ],
            "seconds": round(time.time() - started, 2),
        }
    )
    return result
