"""Score YOUR OWN fresh messages that were never used for training or tuning.
1) Write 30+ new messages (synthetic, no real personal data) into data/india/my_fresh_messages.csv
   columns:  text,label        label = 1 scam, 0 genuine
2) python scripts/eval_fresh.py
This is the cleanest 'unseen data' number you can quote in the interview."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scamshield.analyze import ScamShield  # noqa: E402
from scamshield.metrics import summarize, wilson  # noqa: E402

f = Path(__file__).resolve().parent.parent / "data" / "india" / "my_fresh_messages.csv"
df = pd.read_csv(f, encoding="utf-8").dropna()
if len(df) < 5:
    sys.exit("Add more rows to data/india/my_fresh_messages.csv first (text,label).")
ss = ScamShield()
s = df.text.map(lambda t: ss.analyze(t)["risk"])
print(summarize(df.label.values, s.values))
for thr in (0.4, 0.5, 0.8):
    pred = s >= thr
    fp = int((pred & (df.label == 0)).sum()); n0 = int((df.label == 0).sum())
    print(f"thr {thr}: recall {(pred & (df.label == 1)).sum() / max((df.label == 1).sum(), 1):.2f}, FPR {fp}/{n0} CI95 {tuple(round(x, 2) for x in wilson(fp, n0))}")
df["risk"] = s.round(3)
print(df[(df.risk >= 0.5) != (df.label == 1)].to_string())
