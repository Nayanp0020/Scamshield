"""Loading, de-duplicating and splitting the three datasets (this is where the traps are handled)."""
import hashlib
import re
import random

import numpy as np
import pandas as pd

from . import config
from .urls import FEATURES, SCHEME_FEATURES, registered_domain, url_features, parse_url

# ------------------------------------------------------------------ SMS
def _dedupe_key(t):
    """Near-duplicate key: lower-case, digits -> 0, drop punctuation/space."""
    return re.sub(r"[^a-z0]+", "", re.sub(r"\d", "0", t.lower()))


def load_sms(dedupe=True):
    df = pd.read_csv(config.SMS_FILE, sep="\t", header=None, names=["label", "text"], encoding="utf-8", encoding_errors="replace")
    df["y"] = (df.label == "spam").astype(int)
    n0 = len(df)
    info = {"raw_rows": n0}
    if dedupe:
        df["key"] = df.text.map(_dedupe_key)
        # keys that appear with BOTH labels are ambiguous -> drop all of them
        conflict = df.groupby("key").y.nunique()
        bad = set(conflict[conflict > 1].index)
        df = df[~df.key.isin(bad)]
        df = df.drop_duplicates("key").drop(columns="key")
        info.update({"conflicting_keys_dropped": len(bad), "rows_after_dedupe": len(df)})
    return df.reset_index(drop=True), info


def split_sms(df, test_size=0.2, seed=config.SEED):
    rng = np.random.RandomState(seed)
    idx_test = []
    for y in (0, 1):
        ids = df.index[df.y == y].to_numpy().copy()
        rng.shuffle(ids)
        idx_test += list(ids[: int(len(ids) * test_size)])
    mask = df.index.isin(idx_test)
    return df[~mask].reset_index(drop=True), df[mask].reset_index(drop=True)


def load_india_messages():
    return pd.read_csv(config.INDIA / "india_messages.csv", encoding="utf-8")


def load_india_urls():
    return pd.read_csv(config.INDIA / "india_urls.csv", encoding="utf-8")


# ------------------------------------------------------------------ URLs
BENIGN_PATHS = ["", "", "", "/", "/", "/login", "/signin", "/account", "/help", "/contact-us", "/about", "/products",
                "/blog/2024/05/new-features", "/en/support/kyc", "/customer-care", "/search?q=phone",
                "/category/electronics?page=2", "/news/article/123456", "/careers", "/privacy-policy",
                "/user/profile", "/pay", "/offers", "/app/download", "/account/verify-email", "/track-order?id=88231",
                "/update-profile", "/refund-policy"]

# page-content columns of PhiUSIIL: only exist AFTER the page was downloaded -> leaky for our use-case
CONTENT_COLS = ["LineOfCode", "LargestLineLength", "HasTitle", "DomainTitleMatchScore", "URLTitleMatchScore", "HasFavicon",
                "Robots", "IsResponsive", "NoOfURLRedirect", "NoOfSelfRedirect", "HasDescription", "NoOfPopup", "NoOfiFrame",
                "HasExternalFormSubmit", "HasSocialNet", "HasSubmitButton", "HasHiddenFields", "HasPasswordField", "Bank", "Pay",
                "Crypto", "HasCopyrightInfo", "NoOfImage", "NoOfCSS", "NoOfJS", "NoOfSelfRef", "NoOfEmptyRef", "NoOfExternalRef"]


def _bucket(domain, salt="scamshield"):
    return int(hashlib.md5((salt + domain).encode()).hexdigest(), 16) % 100


def split_name(domain):
    """Group split: all URLs of one registered domain land in the SAME split (no domain leakage)."""
    b = _bucket(domain)
    return "test" if b < 20 else ("val" if b < 30 else "train")


def build_url_frame(n_tranco=40000, use_cache=True):
    cache = config.CACHE / "url_frame.pkl"
    if use_cache and cache.exists():
        return pd.read_pickle(cache)
    ph = pd.read_csv(config.PHISH_FILE, encoding="utf-8", encoding_errors="replace")
    n_raw = len(ph)
    ph = ph.drop_duplicates("URL").reset_index(drop=True)
    ph["y"] = 1 - ph["label"]  # !!! PhiUSIIL: label 1 = LEGITIMATE, 0 = phishing. We want 1 = scam.
    ph["source"] = np.where(ph.y == 1, "phiusiil_phish", "phiusiil_legit")
    base = ph[["URL", "y", "source"] + CONTENT_COLS].rename(columns={"URL": "url"})

    tr = pd.read_csv(config.tranco_file(), header=None, names=["rank", "domain"], encoding_errors="replace")
    tr = tr.dropna().copy()
    tr["domain"] = tr.domain.astype(str).str.lower()
    # keep plain hostnames only
    tr = tr[tr.domain.str.match(r"^[a-z0-9.-]+\.[a-z]{2,}$")]
    rnd = random.Random(config.SEED)
    sample = tr.sample(n=min(n_tranco, len(tr)), random_state=config.SEED)
    urls = []
    for d in sample.domain:
        host = ("www." + d) if (d.count(".") == 1 and rnd.random() < 0.5) else d
        scheme = "https" if rnd.random() < 0.85 else "http"
        urls.append(f"{scheme}://{host}{rnd.choice(BENIGN_PATHS)}")
    tdf = pd.DataFrame({"url": urls, "y": 0, "source": "tranco_synthetic"})
    df = pd.concat([base, tdf], ignore_index=True)

    feats = [url_features(u, with_scheme=True) for u in df.url]
    F = pd.DataFrame(feats)
    df = pd.concat([df.reset_index(drop=True), F], axis=1)
    df["reg_domain"] = [registered_domain(parse_url(u)["host"]) for u in df.url]
    df["split"] = df.reg_domain.map(split_name)
    df.attrs["n_raw_phishiil"] = n_raw
    config.CACHE.mkdir(parents=True, exist_ok=True)
    df.to_pickle(cache)
    return df


def tranco_top_domains(n=100000):
    tr = pd.read_csv(config.tranco_file(), header=None, names=["rank", "domain"], encoding_errors="replace").dropna()
    return [str(d).lower() for d in tr.sort_values("rank").domain.head(n)]
