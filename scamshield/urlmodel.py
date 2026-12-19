import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .urls import FEATURES, HOST_FEATURES, url_features

HUMAN = {
    "url_len": "very long URL", "host_len": "long domain name", "path_len": "long path", "query_len": "long query string",
    "n_dots_url": "many dots", "n_dots_host": "many dots in domain", "n_subdomains": "many sub-domains",
    "n_hyphens_host": "hyphens in domain (brand-hyphen-word style)", "n_digits_host": "digits inside the domain",
    "digit_ratio_host": "high share of digits in domain", "n_digits_url": "many digits in URL", "digit_ratio_url": "high share of digits in URL",
    "host_is_ip": "raw IP address instead of a domain name", "has_at": "'@' hides the real destination", "has_port": "unusual port number",
    "path_depth": "deep folder path", "n_params": "many query parameters", "n_special_url": "many special characters (?&=_%)",
    "tld_len": "unusual domain ending length", "tld_suspicious": "domain ending often abused (.xyz, .top, .cc ...)",
    "tld_common": "common domain ending", "tld_gov_edu": "government/education domain", "has_punycode": "look-alike (punycode) characters",
    "n_non_ascii": "non-English look-alike characters", "host_entropy": "random-looking domain name", "path_entropy": "random-looking path",
    "longest_digit_run": "long run of digits", "max_consonant_run": "unpronounceable domain name",
    "kw_host": "scam words in the domain (login/verify/kyc/refund...)", "kw_path": "scam words in the path (login/verify/kyc/refund...)",
    "has_apk_or_exe": "downloads an app/executable file (.apk/.exe)", "is_shortener": "shortened link hides the real destination",
    "is_free_host": "free hosting / form service that anyone can use", "reg_len": "long main domain", "reg_hyphens": "hyphens in main domain",
    "reg_digits": "digits in main domain", "sub_len": "long sub-domain part", "double_slash_path": "double slash in path",
}


def feature_frame(urls, with_scheme=False):
    return pd.DataFrame([url_features(u, with_scheme=with_scheme) for u in urls])


def rule_score(F):
    """Baseline 1 for URLs: classic red flags. score = min(flags, 3) / 3, so >= 0.5 means 2+ flags => scam."""
    f = F
    flags = [
        f.host_is_ip > 0, f.has_at > 0, f.tld_suspicious > 0, f.n_hyphens_host >= 2, f.host_len > 30,
        f.n_subdomains >= 3, f.kw_host >= 1, f.kw_path >= 2, f.has_punycode > 0, f.url_len > 75,
        f.digit_ratio_host > 0.2, f.has_apk_or_exe > 0, f.is_shortener > 0, f.is_free_host > 0,
    ]
    return np.minimum(sum(x.astype(int) for x in flags), 3) / 3.0


class UrlModel:
    """Gradient boosting on string-only URL features. Explanations by occlusion:
    replace one feature by its training median and see how much the score drops."""

    def __init__(self, kind="hgb", features=None):
        self.kind = kind
        self.features = features or HOST_FEATURES

    def fit(self, F, y):
        X = F[self.features].astype(float)
        if self.kind == "hgb":
            self.clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, max_leaf_nodes=31,
                                                      l2_regularization=1.0, random_state=42)
        else:
            self.clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
        self.clf.fit(X, y)
        self.medians = X.median().to_dict()
        return self

    def predict_proba(self, F):
        return self.clf.predict_proba(F[self.features].astype(float))[:, 1]

    def explain(self, url, topk=5):
        F = feature_frame([url], with_scheme=any(f in self.features for f in ("is_https", "has_www")))
        base = float(self.predict_proba(F)[0])
        rows = []
        for f in self.features:
            G = F.copy()
            G[f] = self.medians[f]
            drop = base - float(self.predict_proba(G)[0])
            if drop > 0.01:
                rows.append((f, float(F[f].iloc[0]), drop))
        rows.sort(key=lambda r: -r[2])
        return base, [(HUMAN.get(f, f), v, d) for f, v, d in rows[:topk]]
