"""Runs EVERY experiment reported in the README and the web app. Output: results/results.json + results.md"""
import json
import time

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.model_selection import GroupKFold, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

from . import config
from .adversarial import PERTURBATIONS
from .data_prep import (CONTENT_COLS, build_url_frame, load_india_messages, load_india_urls, load_sms, split_sms)
from .metrics import summarize, wilson
from .normalize import prepare_for_model
from .rules import classify_category, keyword_rule_score
from .textmodel import TextModel
from .urlmodel import UrlModel, feature_frame, rule_score
from .urls import FEATURES, HOST_FEATURES, SCHEME_FEATURES


def nb_model():
    return make_pipeline(CountVectorizer(ngram_range=(1, 2), min_df=1, binary=True), MultinomialNB(alpha=0.5))


class NBText:
    def fit(self, texts, y):
        self.m = nb_model().fit([prepare_for_model(t) for t in texts], y); return self

    def predict_proba(self, texts):
        return self.m.predict_proba([prepare_for_model(t) for t in texts])[:, 1]


def rule_scores(texts):
    return np.array([keyword_rule_score(t) for t in texts])


def row(name, y, s, **extra):
    d = summarize(y, s); d["model"] = name; d.update(extra); return d


def fp_subset(y, s, mask, thr=0.5):
    y = np.asarray(y); s = np.asarray(s); mask = np.asarray(mask)
    k = int(((s >= thr) & mask & (y == 0)).sum()); n = int((mask & (y == 0)).sum())
    lo, hi = wilson(k, n)
    return {"fp": k, "n": n, "fpr": k / n if n else float("nan"), "ci95": [lo, hi]}


# ======================================================================= TEXT
def eval_text(res):
    t0 = time.time()
    raw, _ = load_sms(dedupe=False)
    clean, info = load_sms(dedupe=True)
    res["sms_data"] = {**info, "spam_share_clean": float(clean.y.mean())}

    # ---- naive split on raw data (duplicates leak)
    tr, te = train_test_split(raw, test_size=0.2, random_state=config.SEED, stratify=raw.y)
    leaked = int(te.text.str.lower().isin(set(tr.text.str.lower())).sum())
    m = TextModel().fit(tr.text, tr.y)
    res["sms_naive_split"] = {**summarize(te.y, m.predict_proba(te.text)), "test_rows": len(te),
                              "test_rows_also_in_train": leaked}

    # ---- clean split
    tr, te = split_sms(clean)
    ytr, yte = tr.y.values, te.y.values
    final = TextModel().fit(tr.text, ytr)
    nonorm = TextModel(normalize=False).fit(tr.text, ytr)
    nb = NBText().fit(tr.text, ytr)
    scores = {"Baseline 1: keyword rules": rule_scores(te.text), "Baseline 2: Naive Bayes (bag of words)": nb.predict_proba(te.text),
              "Ablation: our model WITHOUT text normalisation": nonorm.predict_proba(te.text),
              "ScamShield text model (TF-IDF + LogReg)": final.predict_proba(te.text)}
    res["sms_clean_test"] = [row(k, yte, v) for k, v in scores.items()]
    res["sms_clean_test_size"] = {"train": len(tr), "test": len(te), "test_spam": int(yte.sum())}

    # ---- India-style set as a different distribution (models trained on SMS only)
    ind = load_india_messages()
    y = ind.label.values
    is_bo = ind.category.isin(["genuine_bank", "genuine_otp"]).values
    sc = {"Baseline 1: keyword rules": rule_scores(ind.text), "Baseline 2: Naive Bayes (bag of words)": nb.predict_proba(ind.text),
          "ScamShield text model (TF-IDF + LogReg)": final.predict_proba(ind.text)}
    out, fpr_bo = [], {}
    for k, v in sc.items():
        out.append(row(k + "  [trained on SMS only]", y, v, **{"fpr_bank_otp": fp_subset(y, v, is_bo)}))
    # ---- India adapted: grouped 5-fold CV (families never shared between train and test)
    oof = np.zeros(len(ind)); adv = {p: np.zeros(len(ind)) for p in PERTURBATIONS}
    adv_nonorm = {p: np.zeros(len(ind)) for p in PERTURBATIONS}
    adv_sms_norm = {p: np.zeros(len(ind)) for p in PERTURBATIONS}
    sms_nonorm_models = TextModel(normalize=False).fit(clean.text, clean.y)
    gkf = GroupKFold(n_splits=5)
    for fi, (a, b) in enumerate(gkf.split(ind, y, groups=ind.family)):
        txt = list(clean.text) + list(ind.text.iloc[a])
        yy = np.r_[clean.y.values, y[a]]
        w = np.r_[np.ones(len(clean)), np.full(len(a), config.INDIA_WEIGHT)]
        mA = TextModel().fit(txt, yy, sample_weight=w)
        mB = TextModel(normalize=False).fit(txt, yy, sample_weight=w)
        oof[b] = mA.predict_proba(ind.text.iloc[b])
        for p, fn in PERTURBATIONS.items():
            pert = [fn(t, i) for i, t in enumerate(ind.text.iloc[b])]
            adv[p][b] = mA.predict_proba(pert)
            adv_nonorm[p][b] = mB.predict_proba(pert)
    out.append(row("ScamShield text model  [adapted: SMS + India train folds, grouped 5-fold CV]", y, oof, **{"fpr_bank_otp": fp_subset(y, oof, is_bo)}))
    res["india_text"] = out
    res["india_adapted_thr08"] = {"fpr_bank_otp": fp_subset(y, oof, is_bo, thr=0.8),
                                  "fpr_all_genuine": float(((oof >= .8) & (y == 0)).sum() / (y == 0).sum()),
                                  "recall": float(((oof >= .8) & (y == 1)).sum() / (y == 1).sum())}
    res["india_size"] = {"total": len(ind), "scam": int(y.sum()), "genuine": int((y == 0).sum()),
                         "genuine_bank_otp": int((is_bo & (y == 0)).sum())}
    lang = {}
    for lg in ind.lang.unique():
        mk = (ind.lang == lg).values
        lang[lg] = {"n": int(mk.sum()),
                    "sms_only_recall": float(((sc["ScamShield text model (TF-IDF + LogReg)"] >= .5) & (y == 1) & mk).sum() / max(((y == 1) & mk).sum(), 1)),
                    "adapted_recall": float(((oof >= .5) & (y == 1) & mk).sum() / max(((y == 1) & mk).sum(), 1))}
    res["india_by_language"] = lang

    # ---- adversarial recall on scam messages (threshold 0.5)
    scam = (y == 1)
    kw_scores = lambda texts: rule_scores(texts)
    rows = []
    for p, fn in PERTURBATIONS.items():
        pert = [fn(t, i) for i, t in enumerate(ind.text)]
        r_kw = float((kw_scores(pert)[scam] >= 0.5).mean())
        r_sms_no = float((sms_nonorm_models.predict_proba(pert)[scam] >= .5).mean())
        r_sms = float((final.predict_proba(pert)[scam] >= .5).mean())
        rows.append({"perturbation": p, "keyword_rules": r_kw, "sms_only_no_normalisation": r_sms_no,
                     "sms_only_with_normalisation": r_sms, "adapted_no_normalisation_cv": float((adv_nonorm[p][scam] >= .5).mean()),
                     "adapted_with_normalisation_cv": float((adv[p][scam] >= .5).mean())})
    res["adversarial_text_recall"] = rows

    # ---- category accuracy (rules written by me while looking at this set -> optimistic)
    sc_df = ind[ind.label == 1]
    pred = [classify_category(t)[0] for t in sc_df.text]
    res["category_accuracy"] = {"accuracy": float(np.mean(np.array(pred) == sc_df.category.values)), "n": len(sc_df),
                                "confusions": [(t[:70], a, b) for t, a, b in zip(sc_df.text, sc_df.category, pred) if a != b]}
    res["_text_secs"] = time.time() - t0
    return oof


# ======================================================================= URL
def eval_urls(res):
    t0 = time.time()
    df = build_url_frame()
    tr, va, te = [df[df.split == s] for s in ("train", "val", "test")]
    trn = pd.concat([tr, va])
    res["url_data"] = {"rows": len(df), "train": len(trn), "test": len(te), "test_phish_share": float(te.y.mean()),
                       "sources": df.source.value_counts().to_dict(), "test_domains": int(te.reg_domain.nunique()),
                       "domain_overlap_train_test": int(len(set(trn.reg_domain) & set(te.reg_domain)))}
    ind = load_india_urls(); Fi = feature_frame(ind.url, with_scheme=True); yi = ind.label.values
    lr = UrlModel("lr").fit(trn, trn.y)
    hgb = UrlModel("hgb").fit(trn, trn.y)
    hgb_full = UrlModel("hgb", features=FEATURES).fit(trn, trn.y)
    hgb_s = UrlModel("hgb", features=FEATURES + SCHEME_FEATURES).fit(trn, trn.y)
    sets = {"Baseline 1: hand-written red-flag rules": lambda F: rule_score(F).values,
            "Baseline 2: Logistic regression (same features)": lr.predict_proba,
            "ScamShield URL model (gradient boosting, host-focused features)": hgb.predict_proba,
            "Ablation: + path-shape features (url length, path, query ...)": hgb_full.predict_proba,
            "Ablation: + path-shape + 'https'/'www' features": hgb_s.predict_proba}
    res["url_test_group_split"] = [row(k, te.y.values, f(te)) for k, f in sets.items()]
    res["url_india"] = [row(k, yi, f(Fi)) for k, f in sets.items()]
    # per-source false positives of the final model on benign test rows
    s = hgb.predict_proba(te)
    res["url_test_fpr_by_source"] = {src: float(((s >= .5) & (te.source == src)).sum() / max((te.source == src).sum(), 1))
                                     for src in ("phiusiil_legit", "tranco_synthetic")}
    # ---- the leak: page-content columns, on PhiUSIIL rows only
    ph_tr = trn[trn.source.str.startswith("phiusiil")]; ph_te = te[te.source.str.startswith("phiusiil")]
    leaky = UrlModel("hgb", features=CONTENT_COLS).fit(ph_tr, ph_tr.y)
    ours = UrlModel("hgb").fit(ph_tr, ph_tr.y)
    ours_full = UrlModel("hgb", features=FEATURES).fit(ph_tr, ph_tr.y)
    res["url_leak_demo"] = [
        row("LEAKY: page-content columns only (not available before clicking)", ph_te.y.values, leaky.predict_proba(ph_te)),
        row("URL-string features incl. path shape (PhiUSIIL rows only)", ph_te.y.values, ours_full.predict_proba(ph_te)),
        row("URL-string, host-focused features = final set (PhiUSIIL rows only)", ph_te.y.values, ours.predict_proba(ph_te))]
    # full system (model + Tranco allow-list + brand look-alike rule) on India URLs
    from .analyze import ScamShield
    ss = ScamShield()
    sys_s = np.array([ss.analyze_url(u)["risk"] for u in ind.url])
    res["url_india"].append(row("Full ScamShield URL pipeline (model + allow-list + look-alike rule)  [uses saved models]", yi, sys_s))
    # ---- the format artefact in PhiUSIIL
    leg = df[df.source == "phiusiil_legit"]; phs = df[df.source == "phiusiil_phish"]
    res["phiusiil_artefacts"] = {
        "legit_https_www_share": float(((leg.is_https == 1) & (leg.has_www == 1)).mean()),
        "legit_with_path_share": float((leg.path_len > 1).mean()),
        "phish_https_www_share": float(((phs.is_https == 1) & (phs.has_www == 1)).mean()),
        "phish_with_path_share": float((phs.path_len > 1).mean())}
    res["_url_secs"] = time.time() - t0
    return hgb


def to_markdown(res):
    def tab(rows, cols, names):
        h = "| Model | " + " | ".join(names) + " |\n|---|" + "---|" * len(names) + "\n"
        for r in rows:
            h += f"| {r['model']} | " + " | ".join(f"{r[c]:.3f}" if isinstance(r[c], float) else str(r[c]) for c in cols) + " |\n"
        return h
    cols = ["pr_auc", "fpr_at_95recall", "precision@thr", "recall@thr", "fpr@thr"]
    names = ["PR-AUC", "FPR @ 95% recall", "Precision @0.5", "Recall @0.5", "FPR @0.5"]
    md = "# ScamShield results (auto-generated by `python -m scamshield.evaluate`)\n\n"
    md += "## 1. SMS, clean held-out test (duplicates removed before the split)\n" + tab(res["sms_clean_test"], cols, names)
    md += f"\nNaive split on raw data: PR-AUC {res['sms_naive_split']['pr_auc']:.3f}, {res['sms_naive_split']['test_rows_also_in_train']} of {res['sms_naive_split']['test_rows']} test rows also in train.\n"
    md += "\n## 2. India-style messages (different distribution)\n" + tab(res["india_text"], cols, names)
    md += "\n## 3. URLs, domain-grouped held-out test\n" + tab(res["url_test_group_split"], cols, names)
    md += "\n## 4. URLs, my India-style URL set\n" + tab(res["url_india"], cols, names)
    md += "\n## 5. Leak demonstration\n" + tab(res["url_leak_demo"], cols, names)
    return md


def main():
    config.RESULTS.mkdir(exist_ok=True)
    res = {}
    eval_text(res)
    eval_urls(res)
    (config.RESULTS / "results.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    (config.RESULTS / "results.md").write_text(to_markdown(res), encoding="utf-8")
    print(to_markdown(res))


if __name__ == "__main__":
    main()
