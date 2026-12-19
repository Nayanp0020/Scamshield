"""Text model: TF-IDF (word 1-2 grams + char 2-5 grams) -> Logistic Regression.
Chosen because it is fast, runs on a free CPU host, and its weights can be shown to the user."""
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from .normalize import prepare_for_model


class TextModel:
    def __init__(self, normalize=True, C=10.0):
        self.normalize = normalize
        self.C = C

    def _prep(self, texts):
        return [prepare_for_model(t, self.normalize) for t in texts]

    def fit(self, texts, y, sample_weight=None):
        X = self._prep(texts)
        self.wv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        self.cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True, max_features=120000)
        M = hstack([self.wv.fit_transform(X), self.cv.fit_transform(X)]).tocsr()
        self.clf = LogisticRegression(C=self.C, max_iter=3000, class_weight="balanced")
        self.clf.fit(M, y, sample_weight=sample_weight)
        self.n_word = len(self.wv.vocabulary_)
        return self

    def _matrix(self, prepped):
        return hstack([self.wv.transform(prepped), self.cv.transform(prepped)]).tocsr()

    def predict_proba(self, texts):
        return self.clf.predict_proba(self._matrix(self._prep(texts)))[:, 1]

    def explain(self, text, topk=6):
        """Words / phrases that pushed the score UP (+) or DOWN (-). Only word n-grams are shown
        (character n-grams are fragments that are not readable)."""
        prepped = self._prep([text])
        xw = self.wv.transform(prepped)
        names = self.wv.get_feature_names_out()
        coef = self.clf.coef_[0][: self.n_word]
        idx = xw.nonzero()[1]
        contrib = [(names[j], float(coef[j] * xw[0, j])) for j in idx]
        pos = sorted([c for c in contrib if c[1] > 0], key=lambda c: -c[1])[:topk]
        neg = sorted([c for c in contrib if c[1] < 0], key=lambda c: c[1])[:topk]
        return pos, neg
