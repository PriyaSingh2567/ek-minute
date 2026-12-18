"""Find the links in a message and judge each one."""
import ipaddress
import json
import re
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

YOUNG_DAYS = 90

# A starting list of real sites. Checked against each organisation's own
# material before being relied on; extend it in one place here.
OFFICIAL_DOMAINS = frozenset({
    "sbi.co.in", "onlinesbi.sbi", "bank.sbi", "hdfcbank.com", "icicibank.com",
    "axisbank.com", "kotak.com", "pnbindia.in", "bankofbaroda.in",
    "paytm.com", "phonepe.com", "npci.org.in", "rbi.org.in",
    "irctc.co.in", "amazon.in", "flipkart.com", "airtel.in", "jio.com",
})
OFFICIAL_SUFFIXES = (".gov.in", ".nic.in")

# Names scammers borrow. A link that contains one but is not official is a lookalike.
BRAND_WORDS = (
    "sbi", "hdfc", "icici", "axis", "kotak", "pnb", "paytm", "phonepe", "npci",
    "irctc", "uidai", "aadhaar", "incometax", "indiapost", "kyc", "bank",
)

SHORTENERS = frozenset({
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy",
    "ow.ly", "shorturl.at", "tiny.cc",
})

_TWO_PART_SUFFIXES = (
    "co.in", "org.in", "net.in", "gov.in", "nic.in", "ac.in", "edu.in",
    "co.uk", "com.au",
)

_URL = re.compile(
    r"(?i)\b((?:https?://|www\.)[^\s<>\"']+|[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}(?:/[^\s<>\"']*)?)"
)


@dataclass
class LinkFinding:
    url: str
    host: str
    domain: str
    official: bool
    shortener: bool
    lookalike: bool
    raw_ip: bool
    age_days: int | None

    @property
    def young(self) -> bool:
        return self.age_days is not None and self.age_days < YOUNG_DAYS

    @property
    def risky(self) -> bool:
        return self.shortener or self.lookalike or self.raw_ip or self.young


def _host(url: str) -> str:
    rest = re.sub(r"(?i)^https?://", "", url)
    host = rest.split("/")[0].split("?")[0].split("@")[-1].split(":")[0]
    return host.lower().rstrip(".")


def registrable_domain(host: str) -> str:
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    if ".".join(parts[-2:]) in _TWO_PART_SUFFIXES:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def is_official(host: str) -> bool:
    domain = registrable_domain(host)
    return domain in OFFICIAL_DOMAINS or host.endswith(OFFICIAL_SUFFIXES)


def rdap_age_days(domain: str, timeout: float = 3.0) -> int | None:
    """Look up when a website name was registered. None if it cannot be found."""
    try:
        request = urllib.request.Request(
            f"https://rdap.org/domain/{domain}", headers={"Accept": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.load(response)
        for event in data.get("events", []):
            if event.get("eventAction") == "registration":
                registered = datetime.fromisoformat(event["eventDate"].replace("Z", "+00:00"))
                return (datetime.now(timezone.utc) - registered).days
    except Exception:
        return None
    return None


def find_links(
    text: str, age_lookup: Callable[[str], int | None] | None = rdap_age_days
) -> list[LinkFinding]:
    findings, seen = [], set()
    for match in _URL.finditer(text):
        url = match.group(1).rstrip(".,;:!?)")
        host = _host(url)
        if host in seen or "." not in host:
            continue
        seen.add(host)

        raw_ip = _is_ip(host)
        domain = host if raw_ip else registrable_domain(host)
        official = not raw_ip and is_official(host)
        shortener = domain in SHORTENERS
        lookalike = (
            not official
            and not shortener
            and any(word in host for word in BRAND_WORDS)
        )
        age = None
        if age_lookup and not official and not shortener and not raw_ip:
            age = age_lookup(domain)
        findings.append(
            LinkFinding(url, host, domain, official, shortener, lookalike, raw_ip, age)
        )
    return findings
