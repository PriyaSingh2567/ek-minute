from ekminute import library
from ekminute.links import find_links, registrable_domain
from ekminute.pipeline import check
from ekminute.rules import CANT_TELL, FINE, SCAM, SUSPICIOUS, Evidence, decide
from ekminute.scrub import scrub
from ekminute.signals import keyword_signals, verified_signals


def no_age(_domain):
    return None


def run(text, **kwargs):
    return check(text, age_lookup=kwargs.pop("age_lookup", no_age), **kwargs)


# --- scrub -----------------------------------------------------------------

def test_scrub_masks_code_after_otp_word():
    assert scrub("Your OTP is 482913. Do not share.") == "Your OTP is [CODE]. Do not share."


def test_scrub_masks_card_id_and_account():
    assert "[CARD]" in scrub("card 4111 1111 1111 1111 blocked")
    assert "[ID]" in scrub("Aadhaar 1234 5678 9012 linked")
    assert "[ID]" in scrub("PAN ABCDE1234F")
    assert "[ACCOUNT]" in scrub("credited to account 123456789012")


def test_scrub_keeps_links_and_sender_numbers():
    text = "Call 9876543210 or visit http://sbi-kyc-update.xyz/login"
    assert scrub(text) == text


# --- links -----------------------------------------------------------------

def test_registrable_domain():
    assert registrable_domain("retail.onlinesbi.sbi") == "onlinesbi.sbi"
    assert registrable_domain("www.sbi.co.in") == "sbi.co.in"


def test_official_link_is_not_risky():
    (link,) = find_links("Statement at https://www.sbi.co.in/web/personal", age_lookup=no_age)
    assert link.official and not link.risky


def test_lookalike_link():
    (link,) = find_links("update at http://sbi-kyc-update.xyz/login", age_lookup=no_age)
    assert link.lookalike and not link.official


def test_shortener_and_young_site():
    (short,) = find_links("click bit.ly/3xYz", age_lookup=no_age)
    assert short.shortener
    (young,) = find_links("see parcel-track-now.com", age_lookup=lambda d: 5)
    assert young.young and young.risky


def test_government_site_is_official():
    (link,) = find_links("https://myaadhaar.uidai.gov.in", age_lookup=no_age)
    assert link.official


# --- signals ---------------------------------------------------------------

def test_keyword_signals_english():
    found = keyword_signals("Share the OTP immediately or your account will be blocked")
    assert "asks_for_secret" in found and "urgency" in found


def test_keyword_signals_hindi():
    found = keyword_signals("आपके नाम पर वारंट है। किसी को मत बताना और तुरंत पैसे भेजें।")
    assert {"threat_of_arrest_or_case", "asks_for_secrecy", "urgency"} <= set(found)


def test_model_signal_without_real_quote_is_dropped():
    text = "Your parcel is on the way."
    claimed = {"asks_for_payment": "pay Rs 500 now", "urgency": "on the way"}
    assert verified_signals(text, claimed) == {"urgency": "on the way"}


def test_unknown_flag_from_model_is_dropped():
    assert verified_signals("hello there friend", {"is_scam": "hello"}) == {}


# --- rules -----------------------------------------------------------------

def test_too_short_is_cant_tell():
    assert decide(Evidence(text="hi")).level == CANT_TELL


def test_hard_signal_alone_is_scam():
    evidence = Evidence(text="please share the otp now", signals={"asks_for_secret": "share the otp"})
    assert decide(evidence).level == SCAM


def test_threat_alone_is_only_suspicious():
    evidence = Evidence(text="a case is registered on you", signals={"threat_of_arrest_or_case": "case"})
    assert decide(evidence).level == SUSPICIOUS


def test_threat_plus_secrecy_is_scam():
    evidence = Evidence(
        text="warrant issued, tell nobody",
        signals={"threat_of_arrest_or_case": "warrant", "asks_for_secrecy": "tell nobody"},
    )
    assert decide(evidence).level == SCAM


def test_foreign_number_is_suspicious():
    evidence = Evidence(text="hello this is your bank manager", sender_number="+92 300 1234567")
    assert decide(evidence).level == SUSPICIOUS


# --- whole pipeline --------------------------------------------------------

def test_digital_arrest_script_is_scam():
    result = run(
        "This is CBI crime branch. An arrest warrant is issued in a money laundering case. "
        "Stay on the video call, do not tell anyone, and transfer the amount to the safe account."
    )
    assert result["level"] == SCAM
    assert result["scam_type"] == "Fake police or agency arrest"
    assert result["truth_hi"]


def test_kyc_link_is_at_least_suspicious():
    result = run("Dear customer your SBI account will be blocked today. Update KYC: http://sbi-kyc-update.xyz")
    assert result["level"] in (SCAM, SUSPICIOUS)
    assert any(r["code"] == "lookalike_link" for r in result["reasons"])


def test_genuine_bank_alert_is_fine():
    result = run(
        "Rs 2,500.00 debited from A/c XX1234 on 18-Dec-26. Avl bal Rs 10,240.55. "
        "Not you? Visit https://www.sbi.co.in"
    )
    assert result["level"] == FINE


def test_otp_delivery_message_is_not_flagged_as_asking_for_secret():
    result = run("482913 is your OTP for login to SBI. Valid for 10 minutes.")
    assert result["level"] == FINE
    assert "482913" not in result["scrubbed_text"]


def test_unknown_link_with_nothing_else_is_cant_tell():
    result = run("Your order has shipped. Track here: https://track.somecourier.example.com/123")
    assert result["level"] == CANT_TELL


def test_model_adds_a_signal_keywords_missed():
    text = "Namaste ji, aapko apna gupt number humein dena hoga varna seva band."
    result = run(text, model=lambda t: {"asks_for_secret": "apna gupt number humein dena hoga"})
    assert result["level"] == SCAM and result["used_model"]


def test_model_cannot_invent_a_reason():
    text = "Your electricity bill of Rs 840 is generated. Pay by 28 Dec at the office."
    plain = run(text)
    lied = run(text, model=lambda t: {"asks_for_secret": "share your OTP"})
    assert lied["level"] == plain["level"]


def test_model_failure_falls_back_to_keywords():
    def broken(_text):
        raise RuntimeError("model down")

    result = run("Share the OTP to receive your refund", model=broken)
    assert result["level"] == SCAM and not result["used_model"]


def test_every_scam_type_has_both_languages():
    for scam in library.SCAM_TYPES:
        assert scam.truth_hi and scam.truth_en and scam.keywords
