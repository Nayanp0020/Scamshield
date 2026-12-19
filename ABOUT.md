# About ScamShield

## Why I built this
Almost everyone in India has received a fake message like *"your SBI account will be blocked today, update KYC"* or *"you won Rs 50 lakh in a lottery."* It is easy to panic and tap a bad link.

I wanted to build a simple, fast tool that gives people a **second opinion** before they click or reply. Two things mattered most to me:

1. **Explain the answer.** A bare "87% scam" number does not help much. People want to know *which words* or *which part of the link* looked fishy, and *what they should do next*.
2. **Do not cry wolf on real bank alerts.** A scam checker that flags genuine SBI debit alerts or login OTPs gets deleted right away. That turned out to be the hardest part of the project.

## How it works (in plain English)
When you paste an SMS, WhatsApp message, or link, ScamShield runs four simple steps:

1. **Clean the text.** Scammers try to sneak past filters using hidden zero-width characters, look-alike Cyrillic letters (`а` instead of `a`), spaced words (`K Y C`), or numbers inside words (`bl0cked`). ScamShield strips and fixes those first. It also replaces links, phone numbers, emails, and long numbers with placeholders so the model focuses on the message pattern instead of memorizing specific numbers.
2. **Score the message text.** A TF-IDF (word + character pattern) + Logistic Regression model scores how scammy the message sounds. I chose a linear model because it is fast on a free CPU and lets us highlight the exact words that pushed the score up or down.
3. **Score every link separately.** For any link inside the message, ScamShield checks **only the link text itself** (never opening the webpage, because opening a scam link is unsafe and page HTML does not exist before someone clicks). It runs a gradient-boosting model on 26 host-focused features, then checks a small rule layer for:
   - Brand look-alikes (like `sbi.co.in.kyc-verify.xyz`, where the real website is `kyc-verify.xyz`).
   - Shortened links (`bit.ly`, `tinyurl.com`) that hide where they go.
   - Free hosting and form links (`forms.gle`, `github.io`, `netlify.app`) that anyone can create.
   - A Tranco top-100k popular-site allow-list (used *after* the model, never as a training feature).
4. **Pick the safer verdict and explain it.** The final score is the higher of the message score and the worst link score—because a polite message with a bad link is still dangerous. Then ScamShield labels the scam type (KYC, lottery, UPI request, job, refund, courier, etc.), lists clear red flags, and shows a safe-action tip.

## The biggest lesson I learned
My first models looked **almost perfect (99%+)—and both were misleading**:

- **Duplicate SMS rows** leaked between train and test on a naive split (128 out of 1,115 test rows were already in training). I fixed this by removing exact and near duplicates *before* splitting.
- **Hidden shortcuts in the phishing URL dataset** let a model hit `0.997` PR-AUC on the dataset's own test set, because 100% of its "safe" URLs looked like `https://www.example.com` with no path! On realistic Indian URLs, that shortcut model crashed to `0.54` and flagged 59% of genuine sites. Dropping those shortcut features gave an honest `0.886` on the held-out dataset and `0.959` on the Indian URL set.
- **Domain shift hurt SMS badly.** A model trained only on the old UCI SMS dataset scored `0.987` on its own test set, then dropped to `0.471` on Indian-style messages and flagged **34 out of 38 (89%)** genuine bank/OTP alerts. Adapting it with Indian-style examples (using grouped 5-fold cross-validation so a scam template never sits in both train and test) brought PR-AUC up to `0.950` and cut false bank/OTP alerts to **7 out of 38 (18%)** at threshold `0.5`, and **3 out of 38 (8%)** at `0.8`.

## Tech stack
- **ML & data:** Python, `scikit-learn`, `pandas`, `numpy`, `scipy`, `joblib`
- **Web app:** Streamlit with separate HTML/CSS templates (`templates/`)
- **Standalone browser preview:** Plain HTML, CSS, and JavaScript (`index.html`, `web/`) — works without installing Python
- **Testing:** `pytest` unit and end-to-end tests

## What I would build next
- Collect a larger, more diverse Indian message dataset across more languages (Hindi in Devanagari script, Marathi, Tamil, Bengali, Telugu).
- Add a real independent test set written by multiple people (not one author).
- Test better ways to catch **friendly-padding evasion** (adding a normal sentence dropped scam recall from 94% to 44%) without hurting genuine bank/OTP false positives.
- Add optional live checks like domain age or safe reputation lookups, plus QR/screenshot OCR support.

## Privacy
Everything runs in memory. Messages you paste are not saved to a database or sent to an external server. Still, never paste real OTPs, UPI PINs, card numbers, or Aadhaar numbers into any online tool.
