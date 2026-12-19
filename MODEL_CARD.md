# Model Card & Limitations — ScamShield

**Status: Student research project / demo.** Think of ScamShield as a helpful second opinion, not a final guarantee. Never rely on it alone when money or personal details are involved.

## What is inside
- **Text model:** TF-IDF (word 1–2 grams + character 2–5 grams) with Logistic Regression. Before scoring, the text is cleaned to fix look-alike letters, spaced letters (`K Y C`), leetspeak (`bl0cked`), and hidden zero-width characters. Links, phone numbers, emails, and long numbers are replaced with placeholders.
- **URL model:** Gradient boosting (`HistGradientBoostingClassifier`) using 26 string-only features that exist *before* anyone opens the link (domain shape, TLD, scam keywords, entropy, shortener/free-host flags). Path-shape and `https`/`www` features are left out on purpose because they acted as dataset shortcuts (see README).
- **Rule layer:** Tranco top-100k allow-list, brand look-alike check (for example, `sbi.co.in.kyc-verify.xyz`), scam-category keywords, red-flag checks, reassuring-sign checks, and plain-English safety tips.
- **Risk levels:** Final score = `max(text score, worst link score)`.
  - `80%+` — Very likely a scam
  - `40%–79%` — Suspicious, check carefully first
  - `< 40%` — No strong scam signs (still not a guarantee)

## Data used
- **UCI SMS Spam Collection:** 5,572 messages (5,097 left after removing exact and near duplicates).
- **PhiUSIIL Phishing URL Dataset:** 235,370 unique URLs (label flipped so `1 = phishing`).
- **Tranco top-sites list:** 40,000 benign domains turned into URLs with common paths (plus top 100k used as a post-model allow-list only).
- **Synthetic India-style set:** 121 hand-crafted messages (63 scam, 58 genuine, including 38 genuine bank/OTP messages and 25 Hinglish messages; weighted ×4 during final training) and 60 URLs. All phone and account numbers are fake/masked.

## Where it can go wrong
1. **False alarms on real bank and OTP alerts.** On the 38 genuine bank/OTP test messages, the cross-validated adapted model flagged **7/38 (18%)** at threshold `0.5` and **3/38 (8%)** at threshold `0.8`. Alerts about spending, "KYC updated successfully", bill due dates, or WhatsApp verification links are common triggers. Always read the *reasons*, not just the score.
2. **Friendly or polite scams.** Scams that start like normal chat, polite job messages, or scams padded with a friendly sentence can slip through. Adding one friendly sentence to a scam dropped recall from **94% to 44%** in testing.
3. **Small Indian dataset & limited languages.** 121 messages is small and comes from a single drafting pass. Non-Roman Indian scripts (Devanagari, Tamil, Bengali, Marathi, etc.) are not tested yet.
4. **URL-only blind spots.** ScamShield only reads the link string. It cannot detect a hacked legitimate website or a brand-new, normal-looking scam domain. Shortened links (`bit.ly`) are flagged by rule because their real target is hidden. Brand look-alike matching covers ~38 popular brands.
5. **Unsupported inputs.** Images, QR codes, phone calls, `.apk` file contents, and PDF/file attachments are not scanned.
6. **Rule-based scam categories.** New scam styles may be labelled "Other / unclear" or put in the wrong bucket.
7. **No live threat feeds.** It does not query WHOIS, domain age, or live phishing blocklists.

## Honest evaluation notes
- The 121 India-style messages were drafted with an AI assistant and used for both grouped cross-validation and writing category rules. Treat those numbers as **development-set** scores. Use `scripts/eval_fresh.py` with your own unseen messages for a cleaner check.
- The **1.00** score for the full URL pipeline on the 60 Indian URLs is only a sanity check, because the brand look-alike rule and allow-list were built knowing those examples.
- The benign Tranco URLs use real domains with synthetic paths, not real browsing logs.
- 38 genuine bank/OTP messages is a small sample, so the 95% confidence interval for 18% (7/38) is wide: **9% to 33%**.

## Standalone browser demo (`index.html`) note
The separate `index.html` file runs purely in your browser using JavaScript, so it cannot run the saved scikit-learn `.joblib` models. It runs the **transparent cleaning, URL parsing, brand look-alike, and rule/heuristic layers** for instant offline testing, and clearly labels itself as a browser preview. For the full ML predictions, run the Streamlit app (`streamlit run app.py`).

## Privacy & safety
- Input is checked in memory and never saved or uploaded by the app.
- Please do not paste real OTPs, UPI PINs, passwords, card numbers, or Aadhaar numbers into any tool.
- If you have already lost money to a scam, call **1930** (National Cyber Crime Helpline) or report at **cybercrime.gov.in** right away, and contact your bank.
