"""URL features that exist BEFORE anyone opens the page (pure string analysis).

Deliberately NOT used: the PhiUSIIL page-content columns (HTML size, forms, title, images ...)
because they only exist after the page is downloaded, i.e. after the user already clicked.
Also NOT used: URLSimilarityIndex / TLDLegitimateProb / URLCharProb / CharContinuationRate,
which are pre-computed against the dataset itself and are not reproducible for a new URL.
"""
import math
import re
from urllib.parse import urlsplit

from .normalize import HOMOGLYPHS

MULTI_SUFFIX = {
    "co.uk", "org.uk", "gov.uk", "ac.uk", "com.au", "net.au", "org.au", "co.in", "org.in", "gov.in",
    "ac.in", "net.in", "nic.in", "res.in", "edu.in", "co.jp", "com.br", "co.za", "com.cn", "co.nz",
    "com.sg", "com.mx", "co.kr", "com.tr", "com.pk", "com.bd", "co.id", "com.my", "com.hk", "com.tw",
    "com.ar", "com.ng", "co.il", "com.ph", "com.vn", "com.ua", "co.th", "or.jp", "ne.jp", "gen.in",
    "firm.in", "ind.in", "in.net",
}
SUSPICIOUS_TLDS = {
    "xyz", "top", "cc", "tk", "ml", "ga", "cf", "gq", "icu", "click", "link", "online", "site", "live",
    "buzz", "rest", "shop", "vip", "work", "support", "win", "bid", "monster", "cyou", "fun", "life",
    "today", "world", "cam", "pw", "ws", "zip", "mov", "su", "date", "loan", "download", "stream",
}
COMMON_TLDS = {"com", "org", "net", "in", "edu", "gov", "co", "io", "uk", "de", "fr", "jp", "au", "ca"}
SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "ow.ly", "buff.ly", "shorturl.at",
    "tiny.cc", "rebrand.ly", "s.id", "t.ly", "v.gd", "bl.ink", "wa.me", "lnkd.in", "amzn.to", "fkrt.it",
}
FREE_HOSTS = {
    "blogspot.com", "weebly.com", "wixsite.com", "github.io", "firebaseapp.com", "web.app", "netlify.app",
    "herokuapp.com", "pages.dev", "vercel.app", "000webhostapp.com", "godaddysites.com", "sites.google.com",
    "forms.gle", "docs.google.com", "t.me", "workers.dev", "glitch.me", "repl.co", "ipfs.io",
    "infura-ipfs.io", "cloudflare-ipfs.com", "mystrikingly.com", "webflow.io", "carrd.co", "wordpress.com",
}
KEYWORDS = [
    "login", "signin", "verify", "secure", "account", "update", "kyc", "bank", "upi", "refund", "claim",
    "reward", "free", "gift", "bonus", "confirm", "wallet", "support", "otp", "aadhaar", "aadhar", "pan",
    "prize", "winner", "lucky", "cashback", "offer", "recharge", "suspend", "blocked", "unlock", "alert",
    "invoice", "payment", "netbanking", "billing", "password", "challan", "yojana",
]

# brand token -> its genuine registered domains.  Used for look-alike detection.
BRANDS = {
    "sbi": {"sbi.co.in", "onlinesbi.sbi", "sbicard.com", "sbilife.co.in", "sbi.bank.in", "sbi.in"},
    "hdfc": {"hdfcbank.com", "hdfc.com", "hdfclife.com", "hdfcfund.com", "hdfcergo.com"},
    "hdfcbank": {"hdfcbank.com"},
    "icici": {"icicibank.com", "icicidirect.com", "iciciprulife.com", "icicilombard.com"},
    "axis": {"axisbank.com", "axis.bank.in"},
    "kotak": {"kotak.com", "kotakbank.com"},
    "paytm": {"paytm.com", "paytmbank.com"},
    "phonepe": {"phonepe.com"},
    "gpay": {"pay.google.com", "google.com"},
    "googlepay": {"pay.google.com", "google.com"},
    "npci": {"npci.org.in"},
    "uidai": {"uidai.gov.in"},
    "aadhaar": {"uidai.gov.in"},
    "irctc": {"irctc.co.in"},
    "amazon": {"amazon.in", "amazon.com", "amazonpay.in", "amazon.co.uk", "amazonaws.com", "amazon.jobs"},
    "flipkart": {"flipkart.com"},
    "jio": {"jio.com", "ril.com"},
    "airtel": {"airtel.in", "airtel.com"},
    "incometax": {"incometax.gov.in", "incometaxindia.gov.in"},
    "epfo": {"epfindia.gov.in", "epfindia.com"},
    "netflix": {"netflix.com"},
    "whatsapp": {"whatsapp.com", "wa.me"},
    "indiapost": {"indiapost.gov.in"},
    "fedex": {"fedex.com"},
    "dtdc": {"dtdc.in", "dtdc.com"},
    "delhivery": {"delhivery.com"},
    "pmkisan": {"pmkisan.gov.in"},
    "parivahan": {"parivahan.gov.in"},
    "msedcl": {"mahadiscom.in", "msedcl.in"},
    "google": {"google.com", "google.co.in", "googleapis.com", "gstatic.com"},
    "facebook": {"facebook.com", "fb.com"},
    "instagram": {"instagram.com"},
    "microsoft": {"microsoft.com", "live.com", "office.com"},
    "apple": {"apple.com", "icloud.com"},
    "swiggy": {"swiggy.com"},
    "zomato": {"zomato.com"},
    "myntra": {"myntra.com"},
}


def registered_domain(host):
    labels = [l for l in host.split(".") if l]
    if len(labels) <= 2:
        return ".".join(labels)
    last2 = ".".join(labels[-2:])
    if last2 in MULTI_SUFFIX and len(labels) >= 3:
        return ".".join(labels[-3:])
    return last2


def entropy(s):
    if not s:
        return 0.0
    n = len(s)
    counts = {}
    for c in s:
        counts[c] = counts.get(c, 0) + 1
    return -sum(v / n * math.log2(v / n) for v in counts.values())


def _longest(pattern, s):
    runs = re.findall(pattern, s)
    return max((len(r) for r in runs), default=0)


def parse_url(raw):
    raw = raw.strip()[:2048]
    has_scheme = bool(re.match(r"^[a-z][a-z0-9+.-]*://", raw, re.I))
    u = raw if has_scheme else "http://" + raw
    try:
        p = urlsplit(u)
        host = (p.hostname or "").lower()
        netloc = p.netloc
        port = p.port
        path, query = p.path or "", p.query or ""
    except ValueError:
        host, netloc, port, path, query = "", "", None, "", ""
    return {"raw": raw, "has_scheme": has_scheme, "scheme": (urlsplit(u).scheme if host else ""),
            "host": host, "netloc": netloc, "port": port, "path": path, "query": query}


def skeleton_host(host):
    """Decode punycode labels and map look-alike characters to plain Latin."""
    out = []
    for lab in host.split("."):
        if lab.startswith("xn--"):
            try:
                lab = lab.encode("ascii").decode("idna")
            except Exception:
                pass
        out.append("".join(HOMOGLYPHS.get(c, c) for c in lab))
    return ".".join(out).lower()


def brand_mismatch(host):
    """Returns (brand, official_domains) if host mentions a brand but is not its real domain."""
    sk = skeleton_host(host)
    reg = registered_domain(sk)
    segs = [s for s in re.split(r"[.\-_]", sk) if s]
    for brand, official in BRANDS.items():
        hit = brand in segs or (len(brand) >= 5 and brand in sk)
        if hit and reg not in official and not any(sk == o or sk.endswith("." + o) for o in official):
            return brand, sorted(official)
    return None


IP_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")

FEATURES = [
    "url_len", "host_len", "path_len", "query_len", "n_dots_url", "n_dots_host", "n_subdomains",
    "n_hyphens_host", "n_digits_host", "digit_ratio_host", "n_digits_url", "digit_ratio_url", "host_is_ip",
    "has_at", "has_port", "path_depth", "n_params", "n_special_url", "tld_len", "tld_suspicious",
    "tld_common", "tld_gov_edu", "has_punycode", "n_non_ascii", "host_entropy", "path_entropy",
    "longest_digit_run", "max_consonant_run", "kw_host", "kw_path", "has_apk_or_exe", "is_shortener",
    "is_free_host", "reg_len", "reg_hyphens", "reg_digits", "sub_len", "double_slash_path",
]
# Path/format-shape features. In PhiUSIIL they are shortcuts (every "legit" row is https://www.x.com with NO path),
# so the final model does NOT use them. See README "The trap".
PATH_SHAPE_FEATURES = ["path_len", "query_len", "path_depth", "n_params", "n_special_url", "n_digits_url",
                       "digit_ratio_url", "n_dots_url", "url_len", "path_entropy", "longest_digit_run", "double_slash_path"]
HOST_FEATURES = [f for f in FEATURES if f not in PATH_SHAPE_FEATURES]
SCHEME_FEATURES = ["is_https", "has_www"]  # ablation only: dataset-format artefacts


def url_features(raw, with_scheme=False):
    d = parse_url(raw)
    host, path, query = d["host"], d["path"], d["query"]
    full = d["raw"]
    reg = registered_domain(host)
    labels = [l for l in host.split(".") if l]
    tld = labels[-1] if labels else ""
    sub = host[: -len(reg)].rstrip(".") if reg and host.endswith(reg) else ""
    n_sub = len([l for l in sub.split(".") if l and l != "www"]) if sub else 0
    reg_label = reg.split(".")[0] if reg else ""
    host_is_ip = bool(IP_RE.match(host))
    low_path = (path + "?" + query).lower()
    f = {
        "url_len": len(full), "host_len": len(host), "path_len": len(path), "query_len": len(query),
        "n_dots_url": full.count("."), "n_dots_host": host.count("."), "n_subdomains": n_sub,
        "n_hyphens_host": host.count("-"), "n_digits_host": sum(c.isdigit() for c in host),
        "digit_ratio_host": sum(c.isdigit() for c in host) / max(len(host), 1),
        "n_digits_url": sum(c.isdigit() for c in full),
        "digit_ratio_url": sum(c.isdigit() for c in full) / max(len(full), 1),
        "host_is_ip": int(host_is_ip), "has_at": int("@" in d["netloc"]), "has_port": int(d["port"] is not None),
        "path_depth": len([s for s in path.split("/") if s]), "n_params": len(query.split("&")) if query else 0,
        "n_special_url": sum(full.count(c) for c in "?&=_%~#;"),
        "tld_len": len(tld), "tld_suspicious": int(tld in SUSPICIOUS_TLDS),
        "tld_common": int(tld in COMMON_TLDS), "tld_gov_edu": int(bool(re.search(r"(^|\.)(gov|edu|ac|nic|mil)(\.|$)", host))),
        "has_punycode": int("xn--" in host), "n_non_ascii": sum(ord(c) > 127 for c in full),
        "host_entropy": entropy(host), "path_entropy": entropy(path),
        "longest_digit_run": _longest(r"\d+", full), "max_consonant_run": _longest(r"[bcdfghjklmnpqrstvwxyz]+", reg_label),
        "kw_host": sum(k in host for k in KEYWORDS), "kw_path": sum(k in low_path for k in KEYWORDS),
        "has_apk_or_exe": int(bool(re.search(r"\.(apk|exe|scr|msi|bat|jar|dmg)(\?|$)", low_path))),
        "is_shortener": int(reg in SHORTENERS or host in SHORTENERS),
        "is_free_host": int(reg in FREE_HOSTS or host in FREE_HOSTS or any(host.endswith("." + h) for h in FREE_HOSTS)),
        "reg_len": len(reg), "reg_hyphens": reg.count("-"), "reg_digits": sum(c.isdigit() for c in reg),
        "sub_len": len(sub), "double_slash_path": int("//" in path),
    }
    if with_scheme:
        f["is_https"] = int(d["scheme"] == "https")
        f["has_www"] = int(host.startswith("www."))
    return f
