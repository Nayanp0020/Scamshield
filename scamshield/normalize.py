"""Text normalisation + URL/number masking.

Why: scammers dodge keyword filters with look-alike letters (Cyrillic 'а' for 'a'),
spaced letters ("K Y C"), leetspeak ("bl0cked") and invisible characters.
We undo these tricks BEFORE the text reaches the model.
"""
import re
import unicodedata

# Cyrillic / Greek / misc characters that look like Latin letters
HOMOGLYPHS = {
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "і": "i", "ј": "j",
    "ѕ": "s", "һ": "h", "ԁ": "d", "ɡ": "g", "ո": "n", "ս": "u", "ν": "v", "ɩ": "i", "ӏ": "l",
    "А": "a", "В": "b", "Е": "e", "К": "k", "М": "m", "Н": "h", "О": "o", "Р": "p", "С": "c",
    "Т": "t", "Х": "x", "І": "i", "Ѕ": "s",
    "α": "a", "ο": "o", "ρ": "p", "ε": "e", "ι": "i", "κ": "k", "τ": "t", "υ": "u", "ν": "v",
    "Α": "a", "Β": "b", "Ε": "e", "Ι": "i", "Κ": "k", "Μ": "m", "Ν": "n", "Ο": "o", "Ρ": "p",
    "Τ": "t", "Χ": "x", "Υ": "y", "Ζ": "z",
}
ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad\u180e]")

URL_RE = re.compile(
    r"(?i)(?<![\w@.-])("
    r"(?:https?://|www\.)[^\s<>\"']+"
    r"|(?:[a-z0-9][a-z0-9-]*\.)+(?:com|in|net|org|xyz|top|cc|co|info|online|site|click|link|app|gov|"
    r"shop|store|club|live|buzz|icu|vip|win|work|support|fun|bid|tk|ml|ga|cf|gq|me|io|ly|gl|"
    r"page|world|today|life|cloud|rest|monster|digital|sbi|bank)(?:/[^\s<>\"']*)?(?![\w@])"
    r")"
)
PHONE_RE = re.compile(r"(?<![\w])(?:\+?91[\s-]?)?[6-9][\dxX]{9}(?![\w])")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
MASKED_ACCT_RE = re.compile(r"(?i)\b[x*]{2,}\d{2,4}\b")
NUM_RE = re.compile(r"\d[\d,]{3,}")


def strip_url_punct(u):
    return u.rstrip(").,;:!?'\"")


def extract_urls(text):
    """URLs found in the ORIGINAL text (homoglyphs intact, so the URL model can see them)."""
    text = ZERO_WIDTH.sub("", text)
    return [strip_url_punct(m.group(1)) for m in URL_RE.finditer(text)]


def normalize_text(s):
    s = ZERO_WIDTH.sub("", s)
    s = unicodedata.normalize("NFKC", s)
    s = "".join(HOMOGLYPHS.get(c, c) for c in s)
    s = s.lower()
    # "k y c", "k.y.c", "o-t-p"  ->  "kyc", "otp"
    s = re.sub(r"\b(?:[a-z0-9][ .\-_*]){2,}[a-z0-9]\b",
               lambda m: re.sub(r"[ .\-_*]", "", m.group(0)), s)
    # leetspeak inside words: bl0cked, p@n, kyc, 1nfo
    s = re.sub(r"(?<=[a-z])[0@$](?=[a-z])", lambda m: {"0": "o", "@": "a", "$": "s"}[m.group(0)], s)
    s = re.sub(r"(?<=[a-z])[1!](?=[a-z])", "i", s)
    s = re.sub(r"(?<=[a-z])3(?=[a-z])", "e", s)
    return re.sub(r"\s+", " ", s).strip()


def mask_entities(s):
    """Replace links, phones, e-mails, masked accounts and long numbers by generic tokens."""
    s = URL_RE.sub(" urltok ", s)
    s = EMAIL_RE.sub(" emailtok ", s)
    s = PHONE_RE.sub(" phonetok ", s)
    s = MASKED_ACCT_RE.sub(" maskedacct ", s)
    s = NUM_RE.sub(" bignum ", s)
    return s


def prepare_for_model(text, normalize=True):
    """Text -> model input. normalize=False is the ablation (only lowercase)."""
    t = ZERO_WIDTH.sub("", text) if normalize else text
    t = mask_entities(t)
    if normalize:
        t = normalize_text(t)
    else:
        t = re.sub(r"\s+", " ", t.lower()).strip()
    return t
