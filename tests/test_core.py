import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scamshield.normalize import extract_urls, normalize_text, prepare_for_model  # noqa: E402
from scamshield.metrics import fpr_at_recall, wilson  # noqa: E402
from scamshield.rules import classify_category, keyword_rule_score  # noqa: E402
from scamshield.urls import brand_mismatch, registered_domain, url_features  # noqa: E402


def test_homoglyphs_and_spacing_are_undone():
    assert normalize_text("Your K Y C is bl0cked") == "your kyc is blocked"
    assert normalize_text("раytm") == "paytm"            # Cyrillic а and р
    assert normalize_text("ver\u200bify") == "verify"    # zero-width space


def test_entities_are_masked():
    t = prepare_for_model("Call 98XXXXXX02 or open http://x-kyc.xyz/login to get Rs 25,00,000")
    assert "phonetok" in t and "urltok" in t and "bignum" in t


def test_extract_urls():
    assert extract_urls("pay at bit.ly/3kYcHd now.") == ["bit.ly/3kYcHd"]
    assert extract_urls("no link here, just a.m. and p.m.") == []


def test_registered_domain():
    assert registered_domain("login.paytm.com.secure-update.work") == "secure-update.work"
    assert registered_domain("www.sbi.co.in") == "sbi.co.in"


def test_brand_lookalike_rule():
    assert brand_mismatch("sbi.co.in.kyc-verify.xyz")[0] == "sbi"
    assert brand_mismatch("www.sbi.co.in") is None
    assert brand_mismatch("раytm-refund.top")[0] == "paytm"      # Cyrillic look-alike


def test_url_features_basic():
    f = url_features("http://103.45.221.9/sbi/login.php")
    assert f["host_is_ip"] == 1 and f["kw_path"] >= 1
    assert url_features("https://paytm.com/recharge")["host_is_ip"] == 0


def test_metrics():
    assert fpr_at_recall([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == 0.0
    lo, hi = wilson(7, 38)
    assert 0.08 < lo < 0.20 < hi < 0.35


def test_category_and_baseline():
    assert classify_category("Your account will be blocked, update KYC now")[0] == "kyc"
    assert classify_category("You won the lottery! claim your prize")[0] == "lottery"
    assert keyword_rule_score("urgent click this link to claim your prize") >= 0.5


MODELS = Path(__file__).resolve().parent.parent / "models" / "text_model.joblib"


@pytest.mark.skipif(not MODELS.exists(), reason="run `python run_all.py` first")
def test_end_to_end_examples():
    from scamshield.analyze import ScamShield
    ss = ScamShield()
    scam = ss.analyze("Dear SBI customer your account will be blocked today. Update KYC: http://sbi-kyc-update.xyz/login")
    assert scam["level"] in ("HIGH", "SUSPICIOUS") and scam["category"] == "kyc"
    ok = ss.analyze("Hi, are we meeting at 7 for dinner? Mom is also coming.")
    assert ok["level"] == "LOW"
    lookalike = ss.analyze("http://sbi.co.in.kyc-verify.xyz/login")
    assert lookalike["level"] == "HIGH"
    assert ss.analyze("   ")["empty"] is True       # bad input handled gracefully
    assert ss.analyze("a" * 20000)["mode"] in ("message", "url")   # very long input does not crash
