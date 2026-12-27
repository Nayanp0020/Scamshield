
import joblib
import numpy as np

from scamshield import config
from scamshield.data_prep import load_sms, load_india_messages
from scamshield.textmodel import TextModel

print("Loading training data...")

sms, info = load_sms(dedupe=True)
ind = load_india_messages()

texts = list(sms.text) + list(ind.text)
y = np.r_[sms.y.values, ind.label.values]
w = np.r_[
    np.ones(len(sms)),
    np.full(len(ind), config.INDIA_WEIGHT)
]

print("Training text model...")
print("Total messages:", len(texts))

tm = TextModel().fit(texts, y, sample_weight=w)

config.MODELS.mkdir(parents=True, exist_ok=True)

output = config.MODELS / "text_model.joblib"
joblib.dump(tm, output, compress=3)

print("Text model successfully rebuilt!")
print("Saved to:", output)
print("Training info:", info)
