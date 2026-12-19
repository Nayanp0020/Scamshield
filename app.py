"""ScamShield web app (Streamlit).

Run locally:
    streamlit run app.py

HTML and CSS templates live separately in ./templates/ so layout and styling
stay cleanly separated from the Python code.
"""
import html
import json
import math
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
GITHUB_URL = ""  # optional: paste your GitHub repo URL here to show a button in About

st.set_page_config(
    page_title="ScamShield | Scam & phishing triage",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

EXAMPLES = {
    "Choose an example ...": "",
    "KYC scam (SMS with link)": "Dear SBI customer, your YONO account will be blocked today. Update your KYC immediately: http://sbi-kyc-update.xyz/login",
    "Hinglish lottery scam": "Badhai ho! Aapne Rs 50 lakh ki lottery jeeti hai. Prize paane ke liye abhi WhatsApp kare 98XXXXXX04",
    "UPI refund trick": "You have received a payment request of Rs 4,999 from Swiggy Refund. Enter your UPI PIN to receive the money.",
    "Evasion: spaced + look-alike letters": "Your account will be bl0cked! Update your K Y C now, call 98XXXXXX02 or visit раytm-kyc.top/verify",
    "Genuine bank debit alert": "Rs 1,250.00 debited from A/c XX4521 on 12-Dec-26 at AMAZON PAY. Avl Bal Rs 18,430.55. If not you, call 1800-XXX-XXXX. -SBI",
    "Genuine OTP": "482913 is your OTP for login to Paytm. Never share your OTP with anyone. Valid for 10 minutes.",
    "Look-alike link only": "http://sbi.co.in.kyc-verify.xyz/login",
    "Real bank website": "https://www.hdfcbank.com/personal/pay/cards",
}

QUICK_PICKS = [
    ("KYC scam", "KYC scam (SMS with link)"),
    ("Hinglish lottery", "Hinglish lottery scam"),
    ("Evasion trick", "Evasion: spaced + look-alike letters"),
    ("Real bank alert", "Genuine bank debit alert"),
]

LEVEL = {  # accent colour, soft background, icon, plain summary
    "HIGH": ("#ef4444", "rgba(239,68,68,0.12)", "⛔", "Strong scam signals found. Do not click links, pay, or share codes."),
    "SUSPICIOUS": ("#f59e0b", "rgba(245,158,11,0.12)", "⚠️", "Some warning signs showed up. Check with the official app or website first."),
    "LOW": ("#22c55e", "rgba(34,197,94,0.12)", "✅", "No strong scam signs found — still double-check unexpected requests."),
}

GAUGE_RADIUS = 46
GAUGE_CIRC = 2 * math.pi * GAUGE_RADIUS


# ------------------------------------------------------------------ helpers
def read(name, default=""):
    p = ROOT / name
    return p.read_text(encoding="utf-8") if p.exists() else default


def load_template(filename):
    p = TEMPLATES / filename
    return p.read_text(encoding="utf-8") if p.exists() else ""


def inject_css():
    css = load_template("styles.css")
    if css:
        st.markdown(f"<style>\n{css}\n</style>", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading ScamShield models ...")
def load_engine():
    from scamshield.analyze import ScamShield
    return ScamShield()


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def level_color(score):
    if score is None:
        return "#64748b"
    if score >= 0.80:
        return "#ef4444"
    if score >= 0.40:
        return "#f59e0b"
    return "#22c55e"


def tags_html(items, kind):
    icon = "🚩" if kind == "flag" else "✔"
    return "".join(f"<span class='ss-tag {kind}'>{icon} {html.escape(i)}</span>" for i in items)


def bars_html(rows, max_val=1.0, suffix=""):
    """Simple, theme-safe HTML comparison bars for evaluation metrics."""
    out = ["<div class='ss-bars'>"]
    for label, val, color in rows:
        width = max(2.0, min(100.0, (val / max_val) * 100.0)) if max_val > 0 else 0.0
        val_txt = f"{100 * val:.1f}%" if suffix == "%" else f"{val:.3f}{suffix}"
        out.append(
            "<div class='ss-bar-row'>"
            f"<div class='ss-bar-head'><span>{html.escape(label)}</span><span>{html.escape(val_txt)}</span></div>"
            f"<div class='ss-bar-track'><div class='ss-bar-fill' style='width:{width:.1f}%;background:{color}'></div></div>"
            "</div>"
        )
    out.append("</div>")
    return "".join(out)


def results_table(rows, cols=("pr_auc", "fpr_at_95recall", "recall@thr", "fpr@thr")):
    names = {
        "pr_auc": "PR-AUC",
        "fpr_at_95recall": "FPR @95% recall",
        "recall@thr": "Recall @0.5",
        "fpr@thr": "FPR @0.5",
    }
    return pd.DataFrame([{"Model": r["model"], **{names[c]: round(r[c], 3) for c in cols}} for r in rows])


def show_table(df):
    st.dataframe(df, hide_index=True, use_container_width=True)


BADGE = {"HIGH": ("scam", "Scam"), "SUSPICIOUS": ("susp", "Suspicious"), "LOW": ("safe", "Safe")}


def trend_svg(history):
    pts = [h["RiskVal"] for h in reversed(history[:12])]
    if len(pts) < 2:
        return "<div class='ss-chart-empty'>Run two or more checks<br>to see the risk trend</div>"
    W, H, P = 300.0, 74.0, 6.0
    xs = [P + i * (W - 2 * P) / (len(pts) - 1) for i in range(len(pts))]
    y = lambda v: P + (1 - v) * (H - 2 * P)
    red = " ".join(f"{x:.1f},{y(v):.1f}" for x, v in zip(xs, pts))
    green = " ".join(f"{x:.1f},{y(1 - v):.1f}" for x, v in zip(xs, pts))
    area = f"{xs[0]:.1f},{H - P:.1f} {red} {xs[-1]:.1f},{H - P:.1f}"
    grid = "".join(f"<line x1='0' x2='{W:.0f}' y1='{g:.1f}' y2='{g:.1f}' stroke='rgba(148,163,184,.18)'/>" for g in (P, H / 2, H - P))
    return (
        f"<svg viewBox='0 0 {W:.0f} {H:.0f}' preserveAspectRatio='none'>{grid}"
        f"<polygon points='{area}' fill='rgba(239,68,68,.16)'/>"
        f"<polyline points='{green}' fill='none' stroke='#22c55e' stroke-width='2.2' stroke-linejoin='round'/>"
        f"<polyline points='{red}' fill='none' stroke='#ef4444' stroke-width='2.2' stroke-linejoin='round'/></svg>"
    )


def stats_html(history):
    n = lambda lv: sum(1 for h in history if h["Level"] == lv)
    return load_template("stats.html").format(
        scams=n("HIGH"), suspicious=n("SUSPICIOUS"), safe=n("LOW"), chart=trend_svg(history)
    )


def threats_html(history):
    rows = []
    for h in history[:5]:
        cls, label = BADGE[h["Level"]]
        rows.append(
            "<div class='ss-trow'><div class='ss-cb'>&#10003;</div>"
            f"<div class='ss-tinput' title='{html.escape(h['Input'])}'>{html.escape(h['Input'])}</div>"
            f"<div><span class='ss-badge {cls}'>{label}</span></div>"
            f"<div class='ss-ttime'>{html.escape(h.get('Date', ''))}</div></div>"
        )
    body = (
        "<div class='ss-thead'><div></div><div>Message / link</div><div>Result</div><div>Date</div></div>" + "".join(rows)
        if rows
        else "<div class='ss-empty'>No checks yet. Pick an example or paste a message to start.</div>"
    )
    return f"<div class='ss-panel ss-light'><div class='ss-panel-title'>Recent Threats<small>this session</small></div>{body}</div>"


def scan_panel_html(r, raw_input=""):
    flags = r.get("red_flags") or []
    rows = "".join(f"<div class='ss-scan-row'><span class='ss-check bad'>&#10003;</span>{html.escape(f)}</div>" for f in flags)
    if not flags:
        rows = "<div class='ss-scan-row'><span class='ss-check ok'>&#10003;</span>No classic scam red flags found</div>"
    cls, _ = BADGE[r["level"]]
    band = {"scam": "Scam Detected", "susp": "Suspicious: Verify First", "safe": "No Scam Detected"}[cls]
    snippet = html.escape(" ".join(raw_input.split())[:90]) or "(link)"
    kind = "Link" if r["mode"] == "url" else "Message"
    cat = f"<div class='ss-scan-meta'><b>Type:</b> {html.escape(r['category_label'])}</div>" if r.get("category_label") else ""
    urls = [u for u in r.get("urls", []) if u.get("valid")]
    link = f"<small>&#10003; {html.escape(urls[0]['registered_domain'])}</small>" if urls else ""
    return (
        f"<div class='ss-scan'><div class='ss-scan-title'>{kind} Scan</div>"
        f"<div class='ss-scan-meta'><b>Input:</b> {snippet}</div>{cat}"
        f"<div class='ss-scan-band {cls}'><span>{band}</span><span>&#8250;</span></div>{rows}"
        f"<div class='ss-scan-foot'><span>Probability of scam: <b>{pct(r['risk'], 0)}</b></span>{link}</div></div>"
    )


def alert_html(r, summary):
    urls = [u for u in r.get("urls", []) if u.get("valid")]
    what = (r.get("category_label") or "Scam signals") + " discovered"
    target = f" The link <b>{html.escape(urls[0]['registered_domain'])}</b> is flagged." if urls else ""
    return (
        "<div class='ss-popup'><div class='ss-popup-bar'><span>&#8212;</span><span>&#9633;</span><span>&#10005;</span></div>"
        "<div class='ss-popup-body'><div class='ss-popup-icon'>&#9888;</div><div>"
        "<div class='ss-popup-kicker'>Warning:</div><div class='ss-popup-title'>Threat Detected</div></div></div>"
        f"<div class='ss-popup-h'>{html.escape(what)}</div>"
        f"<div class='ss-popup-text'>{html.escape(summary)}{target}</div>"
        "<div class='ss-popup-btn'>Do not click or reply</div></div>"
    )


def set_example_text(example_key):
    st.session_state["input_text"] = EXAMPLES.get(example_key, "")
    st.session_state["example_choice"] = example_key
    st.session_state["auto_run"] = True


def on_select_example():
    chosen = st.session_state["example_choice"]
    if chosen and chosen != "Choose an example ...":
        st.session_state["input_text"] = EXAMPLES[chosen]
        st.session_state["auto_run"] = True


def clear_input():
    st.session_state["input_text"] = ""
    st.session_state["example_choice"] = "Choose an example ..."
    st.session_state["last_result"] = None


def build_report(raw_input, r):
    return json.dumps(
        {
            "checked_at": datetime.now().isoformat(timespec="seconds"),
            "input_preview": raw_input[:160],
            "mode": r.get("mode"),
            "risk_score": round(float(r.get("risk", 0.0)), 4),
            "level": r.get("level"),
            "headline": r.get("headline"),
            "category": r.get("category_label"),
            "red_flags": r.get("red_flags", []),
            "reassuring_signs": r.get("reassuring", []),
            "safe_action_tip": r.get("tip"),
            "urls": [
                {
                    "url": u.get("url"),
                    "registered_domain": u.get("registered_domain"),
                    "risk": round(float(u.get("risk", 0.0)), 4),
                    "level": u.get("level"),
                    "notes": u.get("notes", []),
                }
                for u in r.get("urls", [])
            ],
            "note": "Generated locally in memory by ScamShield. Second opinion only, not a guarantee.",
        },
        indent=2,
    )


def record_history(raw_input, r):
    hist = st.session_state.setdefault("history", [])
    snippet = " ".join(raw_input.split())[:72]
    entry = {
        "Time": datetime.now().strftime("%H:%M:%S"),
        "Level": r["level"],
        "Risk": pct(r["risk"], 0),
        "Date": datetime.now().strftime("%b %d, %Y"),
        "RiskVal": float(r["risk"]),
        "Type": r.get("category_label") or ("Link check" if r["mode"] == "url" else "—"),
        "Input": snippet + ("…" if len(raw_input) > 72 else ""),
    }
    if not hist or hist[0]["Input"] != entry["Input"]:
        hist.insert(0, entry)
        del hist[8:]


# ------------------------------------------------------------------ render result (compact)
BAND = {"HIGH": ("scam", "⚠ Threat detected"), "SUSPICIOUS": ("susp", "● Suspicious"), "LOW": ("safe", "✓ Looks safe")}


def compact_result_html(raw_input, r):
    color = LEVEL[r["level"]][0]
    cls, band = BAND[r["level"]]
    risk = min(max(float(r["risk"]), 0.0), 1.0)
    rad = 41
    circ = 2 * math.pi * rad
    gauge = (
        f"<div class='ss-gauge-sm'><svg width='100' height='100' viewBox='0 0 100 100'>"
        f"<circle cx='50' cy='50' r='{rad}' stroke='rgba(148,163,184,.25)' stroke-width='8' fill='none'/>"
        f"<circle cx='50' cy='50' r='{rad}' stroke='{color}' stroke-width='8' fill='none' stroke-linecap='round' "
        f"stroke-dasharray='{circ:.1f}' stroke-dashoffset='{circ * (1 - risk):.1f}'/></svg>"
        f"<div class='num' style='color:{color}'>{int(round(risk * 100))}%</div></div>"
    )
    pill = f"<span class='ss-pill'>{html.escape(r['category_label'])}</span>" if r.get("category_label") else ""
    flags = r.get("red_flags") or []
    rows = "".join(f"<div class='ss-scan-row'><span class='ss-check bad'>&#10003;</span>{html.escape(f)}</div>" for f in flags[:5])
    if len(flags) > 5:
        rows += f"<div class='ss-scan-row' style='color:#94a3b8'>+{len(flags) - 5} more red flags in details</div>"
    if not flags:
        rows = "<div class='ss-scan-row'><span class='ss-check ok'>&#10003;</span>No classic scam red flags found</div>"
    if r["level"] == "LOW":
        rows += "".join(f"<div class='ss-scan-row'><span class='ss-check ok'>&#10003;</span>{html.escape(f)}</div>" for f in (r.get("reassuring") or [])[:2])
    urls = [u for u in r.get("urls", []) if u.get("valid")]
    t = r.get("text_risk")
    foot = [f"Text score {pct(t, 0)}" if t is not None else "Link-only input",
            (f"Worst link {pct(max(u['risk'] for u in urls), 0)} ({html.escape(urls[0]['registered_domain'])})" if urls else "No links found")]
    if r.get("evasion_note"):
        foot.append("Hidden or look-alike characters were cleaned")
    return (
        f"<div class='ss-res {cls}'><div class='ss-res-top'>{gauge}<div>"
        f"<div class='ss-res-kicker' style='color:{color}'>{band}</div>"
        f"<div class='ss-res-title'>{html.escape(r['headline'])}</div>{pill}</div></div>"
        f"<div class='ss-meter'><div class='ss-meter-dot' style='left:{risk * 100:.1f}%'></div></div>"
        f"<div class='ss-scale'><span>0% Low</span><span>40% Suspicious</span><span>80% Very likely scam</span></div>"
        f"<div class='ss-res-sec'>{'Red flags' if flags else 'Scan'}</div>{rows}"
        f"<div class='ss-res-tip'><b>What to do:</b> {html.escape(r['tip'])}</div>"
        f"<div class='ss-res-foot'>{''.join(f'<span>{x}</span>' for x in foot)}</div></div>"
    )


def render_result(raw_input, r):
    st.markdown(compact_result_html(raw_input, r), unsafe_allow_html=True)
    with st.expander("Why this score · details"):
        if r["level"] != "LOW":
            st.caption("📞 " + r["report_tip"])
        if r["mode"] == "message":
            st.markdown("<div class='ss-sec'>Words that raised or lowered the score</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='ss-msgbox'>{r['highlight_html']}</div>", unsafe_allow_html=True)
            if r["triggers_pos"]:
                st.caption("Raised risk: " + ", ".join(f"“{w}”" for w, _ in r["triggers_pos"][:6]))
            if r["triggers_neg"]:
                st.caption("Lowered risk: " + ", ".join(f"“{w}”" for w, _ in r["triggers_neg"][:4]))
            st.caption("Final score = the higher of the message-text score and the worst link score.")
        if r.get("reassuring"):
            st.markdown("<div class='ss-sec'>Reassuring signs (not proof)</div>" + tags_html(r["reassuring"], "ok"), unsafe_allow_html=True)
        for u in r.get("urls", []):
            st.markdown(f"<div class='ss-sec'>Link: {html.escape(u['url'][:60])} · {u['level']} ({pct(u['risk'], 0)})</div>", unsafe_allow_html=True)
            if not u.get("valid"):
                st.write(u["notes"][0])
                continue
            st.markdown(f"Real website name: `{u['registered_domain']}` · raw model score {pct(u.get('model_risk', u['risk']))}")
            for n in u["notes"]:
                st.markdown(f"- {n}")
            if u["reasons"]:
                show_table(pd.DataFrame(u["reasons"]).rename(columns={"reason": "Reason", "value": "Value", "impact": "Score impact"}))
        c1, c2 = st.columns(2)
        with c1:
            st.caption("Original input")
            st.code(raw_input)
        with c2:
            st.caption("What the text model saw")
            st.code(r.get("normalised") or "(link only: scored by the URL model)")
        st.download_button("Download result summary (.json)", data=build_report(raw_input, r),
                           file_name="scamshield_report.json", mime="application/json")


# ------------------------------------------------------------------ bootstrap
inject_css()
st.markdown(load_template("hero.html"), unsafe_allow_html=True)

st.session_state.setdefault("input_text", "")
st.session_state.setdefault("example_choice", "Choose an example ...")
st.session_state.setdefault("last_result", None)
st.session_state.setdefault("last_input", "")
st.session_state.setdefault("auto_run", False)
st.session_state.setdefault("history", [])


# ------------------------------------------------------------------ SCANNER (one screen)
try:
    engine = load_engine()
except Exception as e:
    st.error("Models not found. Run `python run_all.py` once, then restart the app.")
    st.code(str(e))
    engine = None

stats_slot = st.container()  # filled at the end so the numbers include the check just run
col_in, col_res = st.columns([1, 1.12], gap="large")

with col_in:
    st.markdown("<div class='ss-col-title'>Scan a message or link</div>", unsafe_allow_html=True)
    st.selectbox("Try an example", list(EXAMPLES.keys()), key="example_choice", on_change=on_select_example, label_visibility="collapsed")
    st.text_area(
        "Message or link",
        height=150,
        max_chars=5000,
        placeholder="Paste a suspicious SMS, WhatsApp message, or web link here ...",
        key="input_text",
        label_visibility="collapsed",
    )
    b1, b2 = st.columns([3, 1])
    go = b1.button("Check for scam", type="primary", use_container_width=True)
    b2.button("Clear", on_click=clear_input, use_container_width=True)
    st.caption("🔒 Checked in memory, never saved. Don't paste real OTPs, UPI PINs or card numbers.")

    should_run = (go or st.session_state["auto_run"]) and engine is not None
    
    if should_run:
        st.session_state["auto_run"] = False
        raw_text = st.session_state["input_text"]

        if not raw_text.strip():
            st.info("Please paste a message or link first.")
        else:
            try:
                res = engine.analyze(raw_text)

            except Exception as e:
                import traceback

                st.error("Sorry, something went wrong while checking this text.")
                st.exception(e)
                traceback.print_exc()
                res = None

            if res and not res.get("empty"):
                st.session_state["last_result"] = res
                st.session_state["last_input"] = raw_text
                record_history(raw_text, res)


    st.markdown("<div class='ss-col-title' style='margin-top:10px'>Recent checks</div>", unsafe_allow_html=True)
    st.markdown(threats_html(st.session_state["history"]), unsafe_allow_html=True)
    if st.session_state["history"]:
        if st.button("Clear history", key="clear_hist", use_container_width=True):
            st.session_state["history"] = []
            st.session_state["last_result"] = None
            st.rerun()

with col_res:
    st.markdown("<div class='ss-col-title'>Result</div>", unsafe_allow_html=True)
    if st.session_state["last_result"] is not None:
        render_result(st.session_state["last_input"], st.session_state["last_result"])
    else:
        st.markdown(
            "<div class='ss-panel'><div class='ss-empty'>Pick an example or paste a message, then press <b>Check for scam</b>.<br>"
            "You get a risk score, red flags, the scam type and what to do.</div>"
            "<ul class='ss-list'><li>Message wording (English + Hinglish)</li><li>Links, without opening them</li>"
            "<li>Look-alike letters and hidden characters</li><li>Brand impersonation in web addresses</li></ul></div>",
            unsafe_allow_html=True,
        )

with stats_slot:
    st.markdown(stats_html(st.session_state["history"]), unsafe_allow_html=True)

# ------------------------------------------------------------------ PROJECT INFO (below the fold)
st.markdown("<div class='ss-more'>&#9660; &nbsp;PROJECT INFO &middot; EVALUATION &middot; MODEL CARD &middot; ABOUT &nbsp;&#9660;</div>", unsafe_allow_html=True)
tab_eval, tab_card, tab_about = st.tabs(["📊 Evaluation", "⚠️ Model card & limits", "ℹ️ About the project"])

# ------------------------------------------------------------------ EVALUATION TAB
with tab_eval:
    rp = ROOT / "results" / "results.json"
    if not rp.exists():
        st.info("No results file yet. Run `python run_all.py`.")
    else:
        R = json.loads(rp.read_text(encoding="utf-8"))
        st.markdown("#### Why a 99% score alone can be misleading")
        st.markdown(
            "<div class='ss-banner'>Both the SMS model and the shortcut URL model looked almost perfect on their own "
            "datasets. When tested on realistic Indian-style messages and URLs, both dropped sharply. "
            "Fixing those traps made the scores lower on paper—but far more honest in real life.</div>",
            unsafe_allow_html=True,
        )

        sms_only = [x for x in R["india_text"] if "SMS only" in x["model"] and "TF-IDF" in x["model"]][0]
        adapted = [x for x in R["india_text"] if "adapted" in x["model"]][0]
        clean_row = [x for x in R["sms_clean_test"] if x["model"].startswith("ScamShield")][0]
        u_test = [x for x in R["url_test_group_split"] if x["model"].startswith("Ablation: + path-shape features")][0]
        u_ind = [x for x in R["url_india"] if x["model"].startswith("Ablation: + path-shape features")][0]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("SMS own test", f"{clean_row['pr_auc']:.3f}", help="PR-AUC after removing duplicates")
        c2.metric("SMS → India shift", f"{sms_only['pr_auc']:.3f}", delta=f"{sms_only['pr_auc'] - clean_row['pr_auc']:.3f}")
        c3.metric("URL shortcut test", f"{u_test['pr_auc']:.3f}", help="With path-shape shortcut features")
        c4.metric("Shortcut → India", f"{u_ind['pr_auc']:.3f}", delta=f"{u_ind['pr_auc'] - u_test['pr_auc']:.3f}")

        t1, t2, t3, t4 = st.tabs(["SMS", "Indian messages", "URLs", "Evasion & leak"])

        with t1:
            sz = R["sms_clean_test_size"]
            st.caption(
                f"Duplicates and near-duplicates removed before splitting. "
                f"Train {sz['train']:,}, test {sz['test']:,} ({sz['test_spam']} spam)."
            )
            st.markdown(
                bars_html(
                    [
                        (
                            r["model"],
                            r["pr_auc"],
                            "#1d4ed8" if r["model"].startswith("ScamShield") else "#64748b",
                        )
                        for r in R["sms_clean_test"]
                    ]
                ),
                unsafe_allow_html=True,
            )
            show_table(results_table(R["sms_clean_test"]))
            nv = R["sms_naive_split"]
            st.caption(
                f"A naive split of the raw file leaks {nv['test_rows_also_in_train']} of {nv['test_rows']:,} "
                "test messages straight into training."
            )

        with t2:
            isz = R["india_size"]
            st.caption(
                f"{isz['total']} synthetic messages: {isz['scam']} scam, {isz['genuine']} genuine "
                f"({isz['genuine_bank_otp']} bank/OTP). The adapted model uses grouped 5-fold cross-validation "
                "so a scam template never appears in both train and test."
            )
            st.markdown("**PR-AUC on Indian-style messages**")
            st.markdown(
                bars_html(
                    [
                        (
                            r["model"].replace("  [", " ["),
                            r["pr_auc"],
                            "#16a34a" if "adapted" in r["model"] else ("#dc2626" if "TF-IDF" in r["model"] else "#64748b"),
                        )
                        for r in R["india_text"]
                    ]
                ),
                unsafe_allow_html=True,
            )
            show_table(results_table(R["india_text"]))

            st.markdown("**Threshold trade-off: real bank/OTP false alarms vs. scams caught**")
            thr_choice = st.radio(
                "Choose alert threshold",
                ["0.50 (default)", "0.80 (stricter — 'Very likely a scam')"],
                horizontal=True,
            )
            t8 = R.get("india_adapted_thr08")
            if thr_choice.startswith("0.80") and t8:
                tc1, tc2 = st.columns(2)
                tc1.metric("Bank/OTP wrongly flagged", f"{t8['fpr_bank_otp']['fp']} / {t8['fpr_bank_otp']['n']}", delta=f"{pct(t8['fpr_bank_otp']['fpr'], 0)} FPR", delta_color="inverse")
                tc2.metric("Scams caught (recall)", pct(t8["recall"], 1))
            else:
                tc1, tc2 = st.columns(2)
                tc1.metric("Bank/OTP wrongly flagged", f"{adapted['fpr_bank_otp']['fp']} / {adapted['fpr_bank_otp']['n']}", delta=f"{pct(adapted['fpr_bank_otp']['fpr'], 0)} FPR", delta_color="inverse")
                tc2.metric("Scams caught (recall)", pct(adapted["recall@thr"], 1))

            show_table(
                pd.DataFrame(
                    [
                        {
                            "Model": x["model"],
                            "Flagged": f"{x['fpr_bank_otp']['fp']} / {x['fpr_bank_otp']['n']}",
                            "FPR": round(x["fpr_bank_otp"]["fpr"], 3),
                            "95% CI": f"{x['fpr_bank_otp']['ci95'][0]:.2f} – {x['fpr_bank_otp']['ci95'][1]:.2f}",
                        }
                        for x in R["india_text"]
                    ]
                )
            )
            lang = R["india_by_language"]
            st.caption(
                "Scam recall by language (adapted model): "
                + ", ".join(f"{k} {pct(v['adapted_recall'], 0)}" for k, v in lang.items())
            )
            ca = R["category_accuracy"]
            st.caption(
                f"Scam-category rules: {pct(ca['accuracy'], 0)} on {ca['n']} scam messages "
                "(optimistic: rules were written while looking at these examples)."
            )

        with t3:
            ud = R["url_data"]
            st.caption(
                f"{ud['train']:,} training URLs, {ud['test']:,} test URLs from {ud['test_domains']:,} websites. "
                f"Website overlap between train and test: {ud['domain_overlap_train_test']}."
            )
            st.markdown("**Held-out websites (PR-AUC)**")
            st.markdown(
                bars_html(
                    [
                        (
                            r["model"],
                            r["pr_auc"],
                            "#1d4ed8" if r["model"].startswith("ScamShield") else ("#d97706" if "Ablation" in r["model"] else "#64748b"),
                        )
                        for r in R["url_test_group_split"]
                    ]
                ),
                unsafe_allow_html=True,
            )
            show_table(results_table(R["url_test_group_split"]))

            st.markdown("**Indian-style URL set (60 links)**")
            st.caption("Notice how the shortcut model crashes from 0.997 to 0.537 here. The final row is a smoke test only.")
            st.markdown(
                bars_html(
                    [
                        (
                            r["model"].replace("  [uses saved models]", ""),
                            r["pr_auc"],
                            "#dc2626" if "Ablation" in r["model"] else ("#16a34a" if r["model"].startswith("Full") else "#1d4ed8"),
                        )
                        for r in R["url_india"]
                    ]
                ),
                unsafe_allow_html=True,
            )
            show_table(results_table(R["url_india"]))

        with t4:
            st.markdown("**Recall under evasion tricks** (threshold 0.5, adapted model CV)")
            show_clean = st.toggle("Compare with cleaning turned OFF", value=True)
            ev_rows = []
            for row_item in R["adversarial_text_recall"]:
                ev_rows.append((f"{row_item['perturbation']} — with cleaning", row_item["adapted_with_normalisation_cv"], "#16a34a"))
                if show_clean:
                    ev_rows.append((f"{row_item['perturbation']} — no cleaning", row_item["adapted_no_normalisation_cv"], "#94a3b8"))
            st.markdown(bars_html(ev_rows, suffix="%"), unsafe_allow_html=True)

            adv = pd.DataFrame(R["adversarial_text_recall"]).rename(
                columns={
                    "perturbation": "Trick",
                    "keyword_rules": "Keyword rules",
                    "sms_only_no_normalisation": "SMS-only, no clean",
                    "sms_only_with_normalisation": "SMS-only + clean",
                    "adapted_no_normalisation_cv": "Adapted, no clean",
                    "adapted_with_normalisation_cv": "Adapted + clean (final)",
                }
            )
            show_table(adv.round(2))

            st.markdown("**Data leak demonstration**")
            st.caption("Page-content columns score ~1.000 PR-AUC, but they do not exist before someone clicks a link.")
            show_table(results_table(R["url_leak_demo"]))
            a = R["phiusiil_artefacts"]
            st.caption(
                f"Format shortcut in PhiUSIIL: {pct(a['legit_https_www_share'], 0)} of 'legitimate' URLs are "
                f"`https://www…` and {pct(a['legit_with_path_share'], 0)} have any path, versus "
                f"{pct(a['phish_https_www_share'], 1)} and {pct(a['phish_with_path_share'], 1)} of phishing URLs."
            )

# ------------------------------------------------------------------ MODEL CARD TAB
with tab_card:
    st.markdown(read("MODEL_CARD.md", "MODEL_CARD.md not found."))

# ------------------------------------------------------------------ ABOUT TAB
with tab_about:
    st.markdown(read("ABOUT.md", "ABOUT.md not found."))
    if GITHUB_URL:
        st.link_button("View source code on GitHub", GITHUB_URL)

st.markdown(
    "<div class='ss-foot'>ScamShield &middot; Student ML project &amp; research demo &middot; "
    "Second opinion only, not legal or financial advice</div>",
    unsafe_allow_html=True,
)