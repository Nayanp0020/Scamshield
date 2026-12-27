# 🛡️ ScamShield — SMS, WhatsApp & Link Scam Checker

A practical machine learning project that helps users spot scams and phishing links in **plain English**, instead of just showing a black-box score.

> Built for the Nexora AI Lab screening challenge (Round 1, problem **B4**).

**🔗 Live demo:** https://scamshield-nayanp0020.streamlit.app/ *(free hosting: if it was asleep, the first load can take ~60 s)*
**💻 Source code:** https://github.com/Nayanp0020/Scamshield

## What this project does
Millions of people get messages like *"your KYC will expire today"* or *"claim your Rs 50 lakh prize."* ScamShield gives you a quick, explained second opinion:

- **Scores any SMS, WhatsApp message, or URL** as *Low*, *Suspicious*, or *Very likely a scam*.
- **Shows why**: highlights risky words in the message, breaks down risky URL parts, and spots brand look-alikes like `sbi.co.in.kyc-verify.xyz`.
- **Handles evasion tricks**: undoes hidden zero-width characters, look-alike Cyrillic letters (`а` vs `a`), spaced words (`K Y C`), and leetspeak (`bl0cked`).
- **Labels the scam type** (KYC, lottery, fake job, refund, UPI collect request, electricity/FASTag, courier, loan, investment, impersonation, govt scheme, OTP/card) and tells you **what to do next**.
- **Works on English and Hinglish** and keeps your privacy (everything runs in memory, nothing is saved).

## Two ways to try it

### 1. Full ML app (Python + Streamlit)
Runs the trained scikit-learn models (`text_model.joblib` + `url_model.joblib`), the Tranco allow-list, and interactive charts:
```bash
pip install -r requirements.txt
python run_all.py            # downloads data if missing, trains, runs all experiments (~3 min on CPU)
streamlit run app.py
```
If the automatic download fails, copy `SMSSpamCollection`, `PhiUSIIL_Phishing_URL_Dataset.csv`, and `tranco_*.csv` into `data/raw/` manually. Trained models are already saved in `models/`, so you can run `streamlit run app.py` directly.

To run the unit tests:
```bash
pip install -r requirements-dev.txt
pytest
```

> **Reproducibility note:** the saved models were trained with Python 3.11, scikit-learn 1.5.2 and numpy 1.26.4 (pinned in `requirements.txt`). A different scikit-learn or numpy version can fail to load them with errors like `No module named '_loss'` or `PCG64 is not a known BitGenerator module`. If that happens, retrain with `python -m scamshield.train` inside an environment built from `requirements.txt`.

### 2. Instant browser preview (no Python needed)
Open **[index.html](index.html)** directly in any browser. It gives you:
- A live interactive scam checker using ScamShield's **client-side cleaning, URL look-alike, and rule layers** (clearly labelled as a browser preview, since browsers cannot load `.joblib` ML models directly).
- An interactive **Evaluation Dashboard** built from the exact real numbers in `results/results.json`, including a threshold slider and evasion toggle.
- Full Model Card and plain-English About sections.

> Live demo (full ML app): **https://scamshield-nayanp0020.streamlit.app/** *(free hosting can take ~60 s to wake up)*

## How it works
| Part | Method | Why I chose it |
|---|---|---|
| Message text | Clean + mask links/phones/numbers → TF-IDF (word 1–2 + char 2–5 grams) → Logistic Regression | Fast on a free CPU and weights are readable, so we can highlight *why* |
| Links (URLs) | 26 string-only features → Gradient Boosting (`HistGradientBoostingClassifier`); explanations by occlusion | Checks the link *before* anyone opens the webpage |
| Rule layer | Tranco top-100k allow-list, brand look-alike check, shortener/free-host flags, category keywords, red flags | Catches obvious patterns and tricks that public datasets miss |
| Final score | `max(text score, worst link score)` | A polite message with a dangerous link is still dangerous |

## The three traps I caught (and fixed)
Before trusting any score, I checked why my first models looked "too good to be true":

1. **Duplicate SMS leaked into the test set.** Removing exact and near duplicates (ignoring case, digits, and punctuation) shrank the UCI dataset from **5,572 → 5,097** rows. On a naive random split, **128 of 1,115** test messages were already in training. I now de-duplicate *before* splitting.
2. **Page-content columns in PhiUSIIL are leaky.** Columns like `NoOfImage`, `HasPasswordField`, and `LineOfCode` only exist *after* a webpage is loaded. A model using them alone gets **PR-AUC 1.000**, which is useless before someone clicks. I use only URL-string features, and also drop pre-computed dataset columns (`URLSimilarityIndex`, `TLDLegitimateProb`, `URLCharProb`, `CharContinuationRate`).
3. **A hidden format shortcut in PhiUSIIL.** **100%** of "legitimate" rows are `https://www.…` with **0%** having a path, while only **2.4%** of phishing rows look like that. A model using path/length features scored **0.997** on the dataset test set, then crashed to **0.537** on my Indian URL set (flagging **59%** of real sites). Dropping those shortcut features gave an honest **0.886** on the held-out dataset and **0.959** on the Indian URLs.
   - Also: PhiUSIIL labels `1 = legitimate`, so I flipped it to `1 = scam`. And `in_tranco` is **never** a model feature (it is only used as a post-model allow-list).

**How I split the data**
- **SMS:** de-duplicated, stratified 80/20 split (4,079 train / 1,018 test).
- **URLs:** **grouped by registered domain** (hash of domain → 70 train / 10 val / 20 test). Train/test domain overlap = **0**.
- **Indian messages:** used as a shifted test set for the SMS-only model, and with **grouped 5-fold CV** (a scam family never sits in both train and test) for the adapted model.

## Results
All numbers come directly from `python -m scamshield.evaluate` ([results/results.json](results/results.json) / [results/results.md](results/results.md)).

### A. SMS clean held-out test (`n = 1,018`, 119 spam)
| Model | PR-AUC | FPR @ 95% recall | Recall @ 0.5 | FPR @ 0.5 |
|---|---|---|---|---|
| Baseline 1: keyword rules | 0.542 | 1.000 | 0.193 | 0.000 |
| Baseline 2: Naive Bayes | 0.961 | 0.109 | 0.899 | 0.001 |
| **ScamShield text model** | **0.987** | **0.004** | **0.933** | **0.003** |

### B. Shifted test on 121 Indian-style messages (63 scam / 58 genuine; 38 bank/OTP, 25 Hinglish)
| Model | PR-AUC | FPR @ 95% recall | Recall @ 0.5 | Bank/OTP FPR @ 0.5 |
|---|---|---|---|---|
| Baseline 1: keyword rules | 0.728 | 1.000 | 0.286 | 2/38 (5%) |
| Baseline 2: Naive Bayes | 0.546 | 0.810 | 0.746 | 27/38 (71%) |
| ScamShield text (SMS-only) | **0.471** | 0.776 | 0.603 | 34/38 (**89%**) |
| **ScamShield text (adapted, grouped 5-fold CV)** | **0.950** | 0.293 | **0.937** | 7/38 (**18%**, CI 9–33%) |

At the stricter `0.80` ("Very likely a scam") line, the adapted model flags **3/38 (8%)** genuine bank/OTP alerts and catches **84%** of scams. Hinglish scam recall jumped from **43%** (SMS-only) to **100%** (adapted).

### C. URLs held out by website (`n = 55,002`, 0 domain overlap)
| Model | PR-AUC | FPR @ 95% recall | Recall @ 0.5 | FPR @ 0.5 |
|---|---|---|---|---|
| Baseline 1: red-flag rules | 0.694 | 1.000 | 0.356 | 0.006 |
| Baseline 2: Logistic Regression | 0.865 | 0.733 | 0.717 | 0.076 |
| **ScamShield URL model (HGB, host-focused)** | **0.886** | 0.692 | 0.668 | **0.027** |
| *Ablation: + path-shape shortcut* | *0.997* | *0.003* | *0.979* | *0.009* |
| *Leaky: page-content columns only* | *1.000* | *0.000* | *0.997* | *0.001* |

On my 60 Indian-style URLs: rules `0.986`, Logistic Regression `0.997`, ScamShield HGB `0.959`, shortcut model `0.537`. Honest takeaway: on this small set, simple Logistic Regression performs as well as or slightly better than gradient boosting.

### D. Evasion tests (recall on 63 scam messages, threshold `0.5`, adapted model CV)
| Trick | Without cleaning | With cleaning (final) |
|---|---|---|
| Clean (no trick) | 0.94 | 0.94 |
| Look-alike Cyrillic letters | 0.59 | **0.81** |
| Spaced letters (`K Y C`) | 0.94 | 0.94 |
| Leetspeak (`bl0cked`) | 0.95 | 0.94 |
| Invisible characters | 0.49 | **0.94** |
| Friendly padding added | 0.44 | 0.44 |
| Prompt-injection suffix | 0.97 | 0.97 |

## What did not work (honest notes)
- **SMS-only failed on Indian messages** (`0.987 → 0.471`, flagging 89% of real bank/OTP messages). Old UK/Singapore SMS data looks completely different from modern Indian bank alerts. Even after adaptation, 18% of bank/OTP alerts are flagged at `0.5`.
- **Friendly padding still beats the text model** (`0.94 → 0.44`). Sentence-level max scoring helped recall (`0.86`) but pushed genuine bank/OTP false positives to `58%`, so I dropped it.
- **No cleaning gain on clean SMS** (`0.987` both ways). Cleaning only pays off when scammers use tricks like invisible characters (`0.49 → 0.94`).
- **Full URL pipeline `1.00` on my 60 Indian URLs is just a smoke test**, because I designed the look-alike rule and allow-list while looking at those examples.
- **Deployment broke on a version mismatch:** models trained on my laptop would not load on the cloud (numpy and scikit-learn versions differed). I fixed it by retraining in a virtual environment built from the pinned `requirements.txt`.
- **Not built yet:** LLM explanations, non-Roman Indian scripts (Devanagari, Tamil, etc.), QR/image scanning, and live threat feeds.

## Project structure
```text
index.html             Standalone interactive web demo (HTML entry point)
web/                   CSS & JS for the standalone browser demo
app.py                 Streamlit ML web app (loads separate templates)
templates/             Separate HTML & CSS files used by app.py
run_all.py             One-command data + train + evaluate pipeline
scamshield/            Core Python modules (normalize, urls, textmodel, urlmodel, rules, analyze, evaluate, train)
scripts/               Data downloader, synthetic India dataset builder, fresh-data evaluator
data/india/            121 synthetic messages + 60 URLs (raw datasets are git-ignored)
models/                Saved trained models + Tranco top-100k domain list
results/               results.json and results.md generated by evaluate.py
tests/                 pytest unit and end-to-end checks
```

## Documentation
- [ABOUT.md](ABOUT.md): plain-English overview & lessons learned
- [MODEL_CARD.md](MODEL_CARD.md): limitations, caveats & privacy notes
- [AI_USE_DISCLOSURE.md](AI_USE_DISCLOSURE.md): honest AI-use disclosure
- [INTERVIEW_PREP.md](INTERVIEW_PREP.md): quick pitch & Q&A notes for internship interviews

## Data & credits
UCI SMS Spam Collection (Almeida et al.), PhiUSIIL Phishing URL Dataset (Prasad & Chandra, UCI), and the Tranco top-sites list. AI-assistant usage is disclosed in [AI_USE_DISCLOSURE.md](AI_USE_DISCLOSURE.md).
