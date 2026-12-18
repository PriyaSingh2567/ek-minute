"""Turn a verdict into plain words, in Hindi and English.

Fixed wording on purpose: the same evidence always produces the same reply.
"""
from . import library
from .rules import CANT_TELL, FINE, SCAM, SUSPICIOUS, Evidence, Verdict

LEVEL_LABEL = {
    SCAM: ("धोखा है", "Scam"),
    SUSPICIOUS: ("शक है", "Suspicious"),
    FINE: ("ठीक लगता है", "Looks fine"),
    CANT_TELL: ("पक्का नहीं कह सकते", "Can't tell"),
}

ADVICE = {
    SCAM: (
        "पैसे मत भेजिए, कोई कोड मत बताइए, और फ़ोन काट दीजिए।",
        "Do not pay, do not share any code, and end the call.",
    ),
    SUSPICIOUS: (
        "इस मैसेज पर कुछ मत कीजिए। अपने कार्ड, बिल या पासबुक पर छपे नंबर पर ख़ुद फ़ोन करके पूछिए।",
        "Do not act on this message. Call the organisation yourself on the number "
        "printed on your card, bill or passbook.",
    ),
    FINE: (
        "इसमें कुछ ग़लत नहीं मिला। फिर भी ओटीपी किसी को मत बताइए।",
        "Nothing wrong was found. Still, never share an OTP with anyone.",
    ),
    CANT_TELL: (
        "इस मैसेज के बारे में पक्का नहीं कह सकते। इसे शक वाला मानिए और घर में किसी से पूछ लीजिए।",
        "We could not judge this one. Treat it as suspicious and check with a family member.",
    ),
}

REASONS = {
    "asks_for_secret": (
        "यह ओटीपी, पिन या पासवर्ड माँग रहा है। असली बैंक कभी नहीं माँगता।",
        "It asks for an OTP, PIN or password. A real bank never does.",
    ),
    "asks_for_app_install": (
        "यह कोई ऐप डलवाना या आपकी स्क्रीन देखना चाहता है।",
        "It wants you to install an app or share your screen.",
    ),
    "pay_to_receive": (
        "यह कहता है कि पैसे पाने के लिए कोड स्कैन करें या पिन डालें। पैसे पाने के लिए ऐसा कभी नहीं करना पड़ता।",
        "It says to scan a code or enter a PIN to receive money. You never need to.",
    ),
    "threat_of_arrest_or_case": (
        "यह गिरफ़्तारी या केस की धमकी दे रहा है।",
        "It threatens arrest or a legal case.",
    ),
    "asks_for_payment": (
        "यह पैसे भेजने को कह रहा है।",
        "It asks you to send money.",
    ),
    "asks_for_secrecy": (
        "यह कहता है कि किसी को मत बताओ या फ़ोन मत काटो।",
        "It tells you to keep it secret or stay on the call.",
    ),
    "urgency": (
        "यह बहुत जल्दी करने का दबाव डाल रहा है।",
        "It pushes you to act in a hurry.",
    ),
    "prize_or_easy_money": (
        "यह इनाम या आसान कमाई का लालच दे रहा है।",
        "It promises a prize or easy money.",
    ),
    "lookalike_link": (
        "इसका लिंक असली वेबसाइट जैसा दिखता है, पर असली नहीं है।",
        "Its link imitates a real website but is not the real one.",
    ),
    "short_link": (
        "इसमें छोटा किया हुआ लिंक है, जिससे असली पता छिप जाता है।",
        "It uses a shortened link that hides the real address.",
    ),
    "new_website": (
        "इसके लिंक की वेबसाइट अभी हाल ही में बनी है।",
        "Its link goes to a website created very recently.",
    ),
    "raw_ip_link": (
        "इसके लिंक में वेबसाइट के नाम की जगह सिर्फ़ नंबर हैं।",
        "Its link is a bare number address, not a named website.",
    ),
    "foreign_number": (
        "यह विदेशी नंबर से आया है।",
        "It came from a foreign number.",
    ),
    "reported_number": (
        "इस नंबर की शिकायत पहले भी कई लोग कर चुके हैं।",
        "Several people have reported this number before.",
    ),
    "known_script": (
        "इसके शब्द एक जानी-पहचानी धोखाधड़ी से मिलते हैं।",
        "Its wording matches a known scam.",
    ),
    "unknown_link": (
        "इसमें ऐसा लिंक है जिसे हम पहचान नहीं पाए।",
        "It has a link we could not recognise.",
    ),
    "unreadable": (
        "मैसेज बहुत छोटा है या साफ़ नहीं है।",
        "The message is too short or unclear.",
    ),
}

MAX_REASONS = 3


def build(verdict: Verdict, evidence: Evidence) -> dict:
    reasons = [r for r in verdict.reasons if r in REASONS][:MAX_REASONS]
    label_hi, label_en = LEVEL_LABEL[verdict.level]
    advice_hi, advice_en = ADVICE[verdict.level]

    truth_hi = truth_en = None
    scam = library.get(evidence.scam_type) if evidence.scam_type else None
    if scam and verdict.level in (SCAM, SUSPICIOUS):
        truth_hi, truth_en = scam.truth_hi, scam.truth_en

    def spoken(index: int) -> str:
        parts = [label_hi + "।" if index == 0 else label_en + "."]
        parts += [REASONS[r][index] for r in reasons]
        truth = (truth_hi, truth_en)[index]
        if truth:
            parts.append(truth)
        parts.append((advice_hi, advice_en)[index])
        return " ".join(parts)

    return {
        "level": verdict.level,
        "label_hi": label_hi,
        "label_en": label_en,
        "reasons": [
            {
                "code": r,
                "hi": REASONS[r][0],
                "en": REASONS[r][1],
                "quote": evidence.signals.get(r),
            }
            for r in reasons
        ],
        "truth_hi": truth_hi,
        "truth_en": truth_en,
        "advice_hi": advice_hi,
        "advice_en": advice_en,
        "spoken_hi": spoken(0),
        "spoken_en": spoken(1),
        "scam_type": scam.name if scam else None,
    }
