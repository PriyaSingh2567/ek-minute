"""The scam-type library: known scripts and the plain truth to tell the person.

Keywords cover English, Hindi and Hindi typed in Latin letters. The list is a
starting point and is tuned on the practice half of the test set.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ScamType:
    id: str
    name: str
    keywords: tuple[str, ...]
    truth_hi: str
    truth_en: str


SCAM_TYPES: tuple[ScamType, ...] = (
    ScamType(
        "S01",
        "Fake police or agency arrest",
        ("digital arrest", "cbi", "crime branch", "narcotics", "money laundering",
         "arrest warrant", "video call", "safe account", "enforcement directorate",
         "गिरफ्तार", "गिरफ़्तार", "वारंट", "पुलिस", "सीबीआई", "giraftar", "police"),
        "कोई भी पुलिस वीडियो कॉल पर गिरफ़्तार नहीं करती और पैसे नहीं माँगती।",
        "No police force arrests anyone over a video call or asks for money.",
    ),
    ScamType(
        "S02",
        "Courier or customs parcel",
        ("parcel", "courier", "customs", "fedex", "dhl", "illegal items", "seized",
         "पार्सल", "कूरियर", "कस्टम"),
        "कूरियर कंपनी आपको पुलिस से नहीं जोड़ती।",
        "Courier companies do not connect you to the police.",
    ),
    ScamType(
        "S03",
        "Bank KYC or account block",
        ("kyc", "account will be blocked", "account blocked", "account suspended",
         "pan update", "update your pan", "net banking will be blocked",
         "केवाईसी", "खाता बंद", "खाता ब्लॉक", "khata band", "khata block"),
        "बैंक कभी लिंक भेजकर केवाईसी नहीं करवाता और ओटीपी नहीं माँगता।",
        "Banks do not do KYC through links and never ask for an OTP.",
    ),
    ScamType(
        "S04",
        "Electricity disconnection",
        ("electricity", "power will be disconnected", "light will be cut",
         "electricity officer", "bijli", "बिजली", "कनेक्शन काट"),
        "बिजली विभाग निजी नंबर से कनेक्शन काटने का मैसेज नहीं भेजता।",
        "The electricity office does not send cut-off notices from personal numbers.",
    ),
    ScamType(
        "S05",
        "Fake customer care",
        ("anydesk", "teamviewer", "quicksupport", "screen share", "screen sharing",
         "remote access", "customer care", "refund", "स्क्रीन शेयर", "कस्टमर केयर"),
        "रिफंड देने के लिए किसी कंपनी को आपकी स्क्रीन देखने की ज़रूरत नहीं होती।",
        "No company needs to see your screen to give a refund.",
    ),
    ScamType(
        "S06",
        "Pay to receive",
        ("scan the qr", "scan this qr", "scan qr", "enter upi pin to receive",
         "collect request", "to receive money", "qr code", "क्यूआर", "स्कैन"),
        "पैसे पाने के लिए कभी पिन नहीं डालना पड़ता और कोड स्कैन नहीं करना पड़ता।",
        "You never enter a PIN or scan a code to receive money.",
    ),
    ScamType(
        "S07",
        "Lottery or prize",
        ("lottery", "lucky draw", "you have won", "you won", "prize", "kbc",
         "लॉटरी", "इनाम", "जीत", "inaam"),
        "असली इनाम के लिए पहले कोई फ़ीस नहीं देनी पड़ती।",
        "A real prize never needs a fee first.",
    ),
    ScamType(
        "S08",
        "Task or part-time job",
        ("part time job", "part-time job", "work from home", "daily income",
         "per day", "like videos", "task", "telegram", "पार्ट टाइम", "घर बैठे"),
        "असली नौकरी में आपसे पैसे जमा नहीं करवाए जाते।",
        "A real job does not ask you to pay in.",
    ),
    ScamType(
        "S09",
        "Investment group",
        ("guaranteed return", "guaranteed profit", "double your money", "stock tips",
         "trading group", "ipo allotment", "crypto", "पैसा डबल", "गारंटी"),
        "पक्के मुनाफ़े की गारंटी जैसी कोई चीज़ नहीं होती।",
        "Guaranteed returns do not exist.",
    ),
    ScamType(
        "S10",
        "Relative in trouble or sent by mistake",
        ("sent by mistake", "wrongly sent", "send it back", "accident", "hospital",
         "new number", "urgent help", "गलती से", "वापस भेज", "galti se"),
        "पहले उस रिश्तेदार को उनके अपने नंबर पर फ़ोन करके पूछिए।",
        "Call the relative on their own number first.",
    ),
    ScamType(
        "S11",
        "Phone number or ID misuse",
        ("trai", "sim will be", "number will be disconnected", "aadhaar misuse",
         "aadhaar has been used", "sim card", "सिम", "आधार"),
        "टेलीकॉम विभाग किसी को निजी तौर पर फ़ोन नहीं करता।",
        "The telecom regulator does not call individuals.",
    ),
)

_BY_ID = {s.id: s for s in SCAM_TYPES}


def get(scam_id: str) -> ScamType | None:
    return _BY_ID.get(scam_id)


def closest(text: str) -> tuple[str | None, str]:
    """Return (scam type ID or None, match strength: strong, weak or none)."""
    lowered = text.lower()
    best_id, best_hits = None, 0
    for scam in SCAM_TYPES:
        hits = sum(1 for keyword in scam.keywords if keyword in lowered)
        if hits > best_hits:
            best_id, best_hits = scam.id, hits
    if best_hits >= 2:
        return best_id, "strong"
    if best_hits == 1:
        return best_id, "weak"
    return None, "none"
