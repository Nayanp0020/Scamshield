"""Trains the FINAL models on all available data and saves them to models/.
(The honest held-out numbers come from evaluate.py, which trains on train splits only.)"""
import joblib
import numpy as np
import pandas as pd

from . import config
from .data_prep import build_url_frame, load_india_messages, load_sms, tranco_top_domains
from .textmodel import TextModel
from .urlmodel import UrlModel


def main():
    config.MODELS.mkdir(exist_ok=True)
    sms, info = load_sms(dedupe=True)
    ind = load_india_messages()
    texts = list(sms.text) + list(ind.text)
    y = np.r_[sms.y.values, ind.label.values]
    w = np.r_[np.ones(len(sms)), np.full(len(ind), config.INDIA_WEIGHT)]
    tm = TextModel().fit(texts, y, sample_weight=w)
    joblib.dump(tm, config.MODELS / "text_model.joblib", compress=3)
    print("text model trained on", len(texts), "messages", info)

    df = build_url_frame()
    um = UrlModel("hgb").fit(df, df.y)
    joblib.dump(um, config.MODELS / "url_model.joblib", compress=3)
    print("url model trained on", len(df), "urls")

    (config.MODELS / "tranco_top100k.txt").write_text("\n".join(tranco_top_domains(100000)), encoding="utf-8")
    print("saved models to", config.MODELS)


if __name__ == "__main__":
    main()
