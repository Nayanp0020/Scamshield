"""Transparent rule layer: keyword baseline, scam category, red flags and safe-action tips."""
import re

from .normalize import prepare_for_model


def _rx(words):
    return [re.compile(w if w.startswith("(") or "\\" in w else r"\b" + re.escape(w) + r"\b") for w in words]


# ---------------------------------------------------------------- baseline 1: keyword rules
BASELINE_KEYWORDS = _rx([
    "urgent", "immediately", "kyc", "blocked", "suspended", "verify", "winner", "won", "prize", "lottery",
    "claim", "refund", "free", "click", "congratulations", "otp", "expire", "expires", "expired", "offer",
    "cashback", "loan", "guaranteed", "reward", "account will", "link", "urltok", "turant", "abhi", "badhai",
])


def keyword_rule_score(text):
    """Baseline 1. score = distinct keyword hits / 3 (capped at 1). >= 0.5 means 2+ hits => 'scam'."""
    t = text.lower()
    t = re.sub(r"https?://\S+|www\.\S+", " urltok ", t)
    hits = sum(1 for rx in BASELINE_KEYWORDS if rx.search(t))
    return min(hits, 3) / 3.0


# ---------------------------------------------------------------- scam category (rule based)
CATEGORIES = {
    "kyc": ("KYC / account-block", [
        (r"\bkyc\b", 3), (r"\bpan\b", 1), (r"aadhaar|aadhar", 1),
        (r"(account|a/c|sim|number|net ?banking).{0,40}(block|suspend|lock|freez|frozen|deactivat|disconnect|band ho)", 2),
        (r"block ho|band ho|freeze", 2), (r"re-?verif", 2), (r"update.{0,20}(kyc|pan|details|aadhaar)", 1)]),
    "lottery": ("Lottery / prize", [
        (r"lottery|lucky draw|lucky winner", 3), (r"\bwon\b|\bwinner\b|\bprize\b", 2), (r"congratulations|badhai ho", 1),
        (r"\bkbc\b|jeeti|claim your", 2)]),
    "job": ("Fake job / task offer", [
        (r"\bjob\b|hiring|work from home|part ?time", 2), (r"earn.{0,15}(rs|inr)|daily income|per day|roz ke", 2),
        (r"registration fee|security deposit|deposit rs|\bdeposit karna", 2), (r"telegram|t\.me", 1),
        (r"ghar baithe|paise kamaye", 3), (r"task", 1), (r"data entry", 1)]),
    "refund": ("Fake refund", [
        (r"refund", 3), (r"income tax|\bitr\b|\bgst\b", 1), (r"anydesk|teamviewer|quicksupport", 3),
        (r"order (is )?cancel", 2)]),
    "upi_request": ("UPI collect / payment request", [
        (r"collect request|payment request", 3), (r"upi pin|enter.{0,15}pin|pin daal", 3), (r"\bqr\b|qr code", 2),
        (r"by mistake|galti se|wapas kar", 3), (r"@(ok\w+|ybl|paytm|ibl|axl|upi)\b", 2), (r"cashback", 1)]),
    "utility": ("Electricity / gas / FASTag threat", [
        (r"electricity|bijli|power supply|gas connection|fastag|water supply", 3),
        (r"disconnect|connection kat|will be cut|stopped", 2), (r"\bbill\b", 1)]),
    "courier": ("Parcel / courier scam", [
        (r"parcel|courier|package|redelivery|customs|speedpost|india post|fedex|dtdc|delhivery", 3),
        (r"deliver", 1), (r"address", 1), (r"\border\b", 1)]),
    "loan": ("Fake loan", [
        (r"\bloan\b", 3), (r"cibil|no documents?|bina document", 2), (r"processing fee", 2),
        (r"pre-?approved|overdue|repayment", 1), (r"inform all.{0,20}contacts|sabhi contacts", 3)]),
    "investment": ("Investment / crypto", [
        (r"invest|bitcoin|crypto|stock tips|share market|\bipo\b|demat", 2), (r"guarantee|double your money|paisa double|10x|\d+% ", 2),
        (r"profit|returns?", 1), (r"vip group", 2)]),
    "impersonation": ("Police / government impersonation", [
        (r"\bcbi\b|cyber cell|police|\btrai\b|narcotics|\bcourt\b", 3), (r"arrest|legal action|illegal", 2),
        (r"video call|press 1", 2)]),
    "govt_scheme": ("Fake government scheme / challan", [
        (r"pm[ -]?kisan|yojana|subsidy|scheme", 3), (r"challan|\brto\b|parivahan", 4), (r"\.apk\b|apk", 3)]),
    "otp_card": ("OTP / card-details phishing", [
        (r"share.{0,20}otp|otp share|send.{0,30}otp", 4), (r"\bcvv\b|card number|expiry", 3), (r"reward points", 2),
        (r"card.{0,25}(block|deactivat)|deactivate ho", 2), (r"customer care", 1), (r"\botp\b", 1)]),
}

# ---------------------------------------------------------------- safe-action tips
TIPS = {
    "kyc": "Banks never ask you to update KYC through an SMS link or a phone call. Do not click. Visit the branch or open the bank's own app, and call the number printed on your card.",
    "lottery": "You cannot win a lottery you never entered. Never pay a 'fee' to receive a prize. Delete the message.",
    "job": "Genuine employers do not charge a registration or security fee. Be careful with 'like videos and earn' task jobs. Verify the company on its official website.",
    "refund": "Refunds are sent to the account you paid from. They never need your UPI PIN, card details or a remote-access app (AnyDesk / TeamViewer). Check the official app.",
    "upi_request": "You never need to enter a UPI PIN to RECEIVE money. A 'collect request' takes money OUT. Decline it and do not scan unknown QR codes.",
    "utility": "Utility companies do not disconnect service by SMS at night or ask you to call a personal mobile number. Check your bill on the official website or app.",
    "courier": "Do not pay 'redelivery' or 'customs' fees through a link. Track the parcel only on the courier's official site or app using your tracking ID.",
    "loan": "Real lenders do not ask for money before disbursing a loan and do not threaten to message your contacts. Use only RBI-registered lenders. Report loan-app harassment.",
    "investment": "No one can guarantee profit. Do not join WhatsApp/Telegram 'tips' groups or send money to unknown people. Check SEBI registration.",
    "impersonation": "Police, CBI and TRAI never arrest anyone over a phone or video call and never ask for money. Hang up. This is a 'digital arrest' scam. Call 1930 to report.",
    "govt_scheme": "Never install an .apk file received by message. Government services are only on official .gov.in websites. Check challans on the official parivahan portal.",
    "otp_card": "Never share an OTP, CVV, PIN or card number with anyone, even if they say they are from the bank. Hang up and call the number on the back of your card.",
    "other": "Do not click links or call numbers in unexpected messages. Contact the organisation using the official app, website or the number printed on your card or bill.",
}
GENERIC_TIP_REPORT = "If money is lost, call 1930 (National Cyber Crime Helpline) or report at cybercrime.gov.in as soon as possible."


def classify_category(text):
    t = prepare_for_model(text)
    t_raw = t
    scores = {}
    for cat, (_, pats) in CATEGORIES.items():
        s = 0
        for pat, w in pats:
            if re.search(pat, t_raw):
                s += w
        if s:
            scores[cat] = s
    if not scores:
        return "other", {}
    best = max(scores.items(), key=lambda kv: kv[1])[0]
    return best, dict(sorted(scores.items(), key=lambda kv: -kv[1]))


def category_label(cat):
    return CATEGORIES[cat][0] if cat in CATEGORIES else "Other / unclear"


# ---------------------------------------------------------------- human-readable red flags
FLAGS = [
    ("Creates urgency", r"urgent|immediately|within \d+ ?(hours?|hrs?|minutes?|mins?)|\d+ ghante|tonight|today only|last chance|turant|abhi |aaj raat|expires? today|in 24 hrs"),
    ("Threatens to block / cut / arrest", r"block|suspend|disconnect|deactivat|freez|frozen|arrest|legal action|penalty|band ho|kat jayega|will be cut"),
    ("Asks for OTP / PIN / CVV / card details", r"(share|send|give|enter|dalein|daalein|batao).{0,30}(otp|pin|cvv)|\bcvv\b|card number|upi pin|otp share|share.{0,10}code"),
    ("Asks for a fee or deposit before you get anything", r"processing fee|registration fee|security deposit|deposit rs|redelivery fee|pay rs ?\d|fees bhej|pehle rs|\bdeposit karna"),
    ("Promises a prize or guaranteed money", r"lottery|lucky draw|you have won|\bwinner\b|aapne .{0,20}jeeti|guaranteed|double your money|paisa double|10x|300%"),
    ("Pushes you to a link", r"urltok"),
    ("Pushes you to call / WhatsApp a personal number", r"phonetok"),
    ("Asks you to install an app / remote-access tool", r"anydesk|teamviewer|quicksupport|\.apk|apk\b"),
    ("Claims to be a bank, government or courier", r"\bsbi\b|hdfc|icici|axis bank|\brbi\b|\bcbi\b|\btrai\b|income tax|\buidai\b|india post|fedex|dtdc|delhivery|customer care"),
    ("Mixes money request with 'by mistake'", r"by mistake|galti se"),
]
REASSURING = [
    ("Standard 'do not share this OTP' warning", r"(do not|don't|never|na kare).{0,25}share|do not disclose"),
    ("Masked account / card number (XX1234) like real bank alerts", r"maskedacct|card ending"),
    ("Tells you to use the official app / number on your card", r"official (app|website)|number (printed )?on the back|bank app"),
]


def red_flags(text):
    t = prepare_for_model(text)
    return [name for name, pat in FLAGS if re.search(pat, t)]


def reassuring_signs(text):
    t = prepare_for_model(text)
    return [name for name, pat in REASSURING if re.search(pat, t)]
