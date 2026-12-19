# AI-Use Disclosure

I used **Claude (Anthropic)** as an AI coding assistant while building this project.

## What the AI helped with
- Reading the challenge brief and the three public datasets, then helping plan what traps to check for (duplicate SMS rows, page-content leakage, and URL format shortcuts).
- Writing the first draft of the Python modules: data loading and de-duplication, text cleaning, URL feature extraction, the TF-IDF + Logistic Regression and gradient-boosting models, evaluation script, Streamlit app, and tests.
- Drafting the 121 synthetic India-style test messages and 60 test URLs (fake masked numbers like `98XXXXXX02`, no real personal data) and the keyword rules for scam categories.
- Helping write the first version of the README, model card, and evaluation summaries.

## What I did myself
- I read through the code and made sure I understand how each part works.
- I ran the pipeline on my own laptop, checked the output numbers, and tested the web app with my own examples.
- I reviewed the final UI, wording, and documentation before submitting.
- I added my own fresh test messages to `data/india/my_fresh_messages.csv` and ran `python scripts/eval_fresh.py`.

## How to verify the numbers
Every metric in the README, app, and standalone HTML demo comes from `python -m scamshield.evaluate`, which writes [results/results.json](results/results.json). You can run the unit tests with `pytest`.
