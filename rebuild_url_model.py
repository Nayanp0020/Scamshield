
import joblib

from scamshield import config
from scamshield.data_prep import build_url_frame
from scamshield.urlmodel import UrlModel

print("Building URL training data...")

df = build_url_frame()

print("Training URL model...")
model = UrlModel("hgb").fit(df, df.y)

config.MODELS.mkdir(parents=True, exist_ok=True)

output = config.MODELS / "url_model.joblib"

joblib.dump(model, output, compress=3)

print("URL model successfully rebuilt!")
print("Saved to:", output)
print("Training rows:", len(df))
