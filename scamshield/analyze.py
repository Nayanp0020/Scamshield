
"""The one function the web app calls: ScamShield().analyze(text_or_url)."""

import html
import re

import joblib

from . import config
from .normalize import HOMOGLYPHS, ZERO_WIDTH, extract_urls, prepare_for_model
from .rules import (
    GENERIC_TIP_REPORT,
    TIPS,
    category_label,
    classify_category,
    red_flags,
    reassuring_signs,
)
from .urlmodel import feature_frame
from .urls import (
    FREE_HOSTS,
    SHORTENERS,
    brand_mismatch,
    parse_url,
    registered_domain,
    skeleton_host,
)

HIGH, MEDIUM = 0.80, 0.40

LEVEL_TEXT = {
    "HIGH": "Very likely a scam",
    "SUSPICIOUS": "Suspicious - verify before acting",
    "LOW": "No strong scam signs (not a guarantee)",
}


def level(p):
    if p >= HIGH:
        return "HIGH"
    if p >= MEDIUM:
        return "SUSPICIOUS"
    return "LOW"


class ScamShield:

    def __init__(self, models_dir=None):
        d = models_dir or config.MODELS

        # Load text model with a clear error message
        try:
            self.text_model = joblib.load(d / "text_model.joblib")
        except Exception as e:
            raise RuntimeError(
                f"TEXT MODEL loading failed: {type(e).__name__}: {e}"
            ) from e

        # Load URL model with a clear error message
        try:
            self.url_model = joblib.load(d / "url_model.joblib")
        except Exception as e:
            raise RuntimeError(
                f"URL MODEL loading failed: {type(e).__name__}: {e}"
            ) from e

        # Load popular domains list
        f = d / "tranco_top100k.txt"

        self.tranco = (
            set(f.read_text(encoding="utf-8").split())
            if f.exists()
            else set()
        )

    # ------------------------------------------------------------
    # URL ANALYSIS
    # ------------------------------------------------------------

    def analyze_url(self, url):
        d = parse_url(url)
        host = d["host"]
        notes = []

        if not host or "." not in host:
            return {
                "url": url,
                "risk": 0.0,
                "level": "LOW",
                "reasons": [],
                "notes": ["Could not read a web address."],
                "valid": False,
            }

        reg = registered_domain(host)
        sk_reg = registered_domain(skeleton_host(host))

        p, reasons = self.url_model.explain(url)
        risk = p

        shortener = reg in SHORTENERS or host in SHORTENERS

        free = any(
            host == h or host.endswith("." + h)
            for h in FREE_HOSTS
        )

        popular = (
            reg in self.tranco
            and not shortener
            and not free
            and sk_reg == reg
        )

        bm = brand_mismatch(host)

        if bm:
            risk = max(risk, 0.90)
            notes.append(
                f"Look-alike: the address uses the name '{bm[0]}' "
                f"but is NOT an official {bm[0]} domain "
                f"(official: {', '.join(bm[1][:3])}). "
                f"The real site name is '{reg}'."
            )

        elif popular:
            risk = min(risk, 0.25)
            notes.append(
                f"'{reg}' is a very popular website (Tranco top 100k), "
                "which lowers the risk. A popular site can still host "
                "a harmful page or be impersonated, so check the exact spelling."
            )

        if shortener:
            risk = max(risk, 0.60)
            notes.append(
                "Shortened link: the real destination is hidden. "
                "Do not open it from an unknown sender."
            )

        if free:
            risk = max(risk, 0.50)
            notes.append(
                "This is a free hosting / forms service that anyone can use, "
                "so the brand name in it proves nothing."
            )

        if re.search(r"[^\x00-\x7f]", d["host"]) or "xn--" in host:
            risk = max(risk, 0.85)
            notes.append(
                "The domain uses look-alike (non-English) characters, "
                "a classic phishing trick."
            )

        if popular is False and reg not in self.tranco:
            notes.append(
                f"'{reg}' is not among the 100,000 most popular websites."
            )

        return {
            "url": url,
            "host": host,
            "registered_domain": reg,
            "risk": float(risk),
            "model_risk": float(p),
            "level": level(risk),
            "reasons": [
                {
                    "reason": r,
                    "value": v,
                    "impact": round(dd, 3),
                }
                for r, v, dd in reasons
            ],
            "notes": notes,
            "valid": True,
        }

    # ------------------------------------------------------------
    # MESSAGE ANALYSIS
    # ------------------------------------------------------------

    def analyze(self, text):
        text = (text or "").strip()[:5000]

        if not text:
            return {"empty": True}

        urls = extract_urls(text)
        pure_url = len(urls) == 1 and len(text.split()) == 1

        if pure_url:
            r = self.analyze_url(urls[0])

            cat = "other"
            flags = []

            if r.get("valid") and r["level"] != "LOW":
                cat, _ = classify_category(
                    re.sub(r"[/._\-?=&:]+", " ", r["url"])
                )

            tip = (
                TIPS[cat]
                if r["level"] != "LOW"
                else "Even if the link looks fine, open it by typing "
                     "the official address yourself, not by tapping "
                     "links from messages."
            )

            return {
                "mode": "url",
                "risk": r["risk"],
                "level": r["level"],
                "headline": LEVEL_TEXT[r["level"]],
                "category": cat,
                "category_label": (
                    category_label(cat)
                    if r["level"] != "LOW"
                    else None
                ),
                "tip": tip,
                "report_tip": GENERIC_TIP_REPORT,
                "urls": [r],
                "text_risk": None,
                "red_flags": flags,
                "reassuring": [],
                "triggers_pos": [],
                "triggers_neg": [],
                "highlight_html": html.escape(text),
                "normalised": None,
            }

        p_text = float(
            self.text_model.predict_proba([text])[0]
        )

        pos, neg = self.text_model.explain(text)

        url_res = [
            self.analyze_url(u)
            for u in urls
        ]

        url_risk = max(
            [
                u["risk"]
                for u in url_res
                if u.get("valid")
            ],
            default=0.0,
        )

        risk = max(p_text, url_risk)

        cat, scores = classify_category(text)
        flags = red_flags(text)
        reassure = reassuring_signs(text)

        lv = level(risk)
        norm = prepare_for_model(text)

        note = None

        if ZERO_WIDTH.search(text) or any(
            c in HOMOGLYPHS for c in text
        ):
            note = (
                "This message contains hidden or look-alike characters, "
                "a trick used to dodge spam filters. "
                "We cleaned them before scoring."
            )

        tip = (
            TIPS[cat if lv != "LOW" else "other"]
            if lv != "LOW"
            else "No strong scam signs found. Still, if the message asks "
                 "for money, OTP, PIN or a click, confirm through "
                 "the official app or the number on your card."
        )

        return {
            "mode": "message",
            "risk": float(risk),
            "level": lv,
            "headline": LEVEL_TEXT[lv],
            "text_risk": p_text,
            "category": cat if lv != "LOW" else None,
            "category_label": (
                category_label(cat)
                if lv != "LOW"
                else None
            ),
            "category_scores": scores,
            "tip": tip,
            "report_tip": GENERIC_TIP_REPORT,
            "urls": url_res,
            "red_flags": flags,
            "reassuring": reassure,
            "triggers_pos": pos,
            "triggers_neg": neg,
            "evasion_note": note,
            "highlight_html": self._highlight(
                text,
                [w for w, _ in pos],
            ),
            "normalised": norm,
        }

    # ------------------------------------------------------------
    # TEXT HIGHLIGHTING
    # ------------------------------------------------------------

    @staticmethod
    def _highlight(text, phrases):
        esc = html.escape(text)

        stop = {
            "your", "will", "the", "you", "are", "and", "for",
            "this", "that", "have", "has", "with", "from",
            "urltok", "phonetok", "bignum", "emailtok",
            "maskedacct", "not", "can", "our", "was", "its", "but",
        }

        words = set()

        for ph in phrases:
            for w in ph.split():
                if len(w) >= 3 and w not in stop:
                    words.add(w)

        if not words:
            return esc

        rx = re.compile(
            r"(?i)\b("
            + "|".join(
                sorted(
                    map(re.escape, words),
                    key=len,
                    reverse=True,
                )
            )
            + r")\b"
        )

        return rx.sub(r"<mark>\1</mark>", esc)
