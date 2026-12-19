/* ScamShield Standalone Browser Preview
 * Mirrors ScamShield's transparent normalization, URL look-alike, shortener,
 * free-host, category, red-flag, and safe-action rules right in the browser.
 * Full trained scikit-learn ML models run in app.py (Streamlit).
 *
 * Evaluation numbers below match results/results.json verbatim.
 */
(() => {
  "use strict";

  const EXAMPLES = {
    kyc: "Dear SBI customer, your YONO account will be blocked today. Update your KYC immediately: http://sbi-kyc-update.xyz/login",
    hinglish: "Badhai ho! Aapne Rs 50 lakh ki lottery jeeti hai. Prize paane ke liye abhi WhatsApp kare 98XXXXXX04",
    upi: "You have received a payment request of Rs 4,999 from Swiggy Refund. Enter your UPI PIN to receive the money.",
    evasion: "Your account will be bl0cked! Update your K\u200b Y C now, call 98XXXXXX02 or visit раytm-kyc.top/verify",
    lookalike: "http://sbi.co.in.kyc-verify.xyz/login",
    bank: "Rs 1,250.00 debited from A/c XX4521 on 12-Dec-26 at AMAZON PAY. Avl Bal Rs 18,430.55. If not you, call 1800-XXX-XXXX. -SBI",
    otp: "482913 is your OTP for login to Paytm. Never share your OTP with anyone. Valid for 10 minutes.",
    realurl: "https://www.hdfcbank.com/personal/pay/cards"
  };

  // Exact homoglyph mapping mirrored from scamshield/normalize.py
  const HOMOGLYPHS = {
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "і": "i", "ј": "j",
    "ѕ": "s", "һ": "h", "ԁ": "d", "ɡ": "g", "ո": "n", "ս": "u", "ν": "v", "ɩ": "i", "ӏ": "l",
    "А": "a", "В": "b", "Е": "e", "К": "k", "М": "m", "Н": "h", "О": "o", "Р": "p", "С": "c",
    "Т": "t", "Х": "x", "І": "i", "Ѕ": "s",
    "α": "a", "ο": "o", "ρ": "p", "ε": "e", "ι": "i", "κ": "k", "τ": "t", "υ": "u", "ν": "v",
    "Α": "a", "Β": "b", "Ε": "e", "Ι": "i", "Κ": "k", "Μ": "m", "Ν": "n", "Ο": "o", "Ρ": "p",
    "Τ": "t", "Χ": "x", "Υ": "y", "Ζ": "z"
  };
  const ZERO_WIDTH_RE = /[\u200b\u200c\u200d\u2060\ufeff\u00ad\u180e]/g;

  const MULTI_SUFFIX = new Set([
    "co.uk", "org.uk", "gov.uk", "ac.uk", "com.au", "net.au", "org.au", "co.in", "org.in", "gov.in",
    "ac.in", "net.in", "nic.in", "res.in", "edu.in", "co.jp", "com.br", "co.za", "com.cn", "co.nz",
    "com.sg", "com.mx", "co.kr", "com.tr", "com.pk", "com.bd", "co.id", "com.my", "com.hk", "com.tw",
    "in.net"
  ]);
  const SUSPICIOUS_TLDS = new Set([
    "xyz", "top", "cc", "tk", "ml", "ga", "cf", "gq", "icu", "click", "link", "online", "site", "live",
    "buzz", "rest", "shop", "vip", "work", "support", "win", "bid", "monster", "cyou", "fun", "life",
    "today", "world", "cam", "pw", "ws", "zip", "mov", "su", "date", "loan", "download", "stream"
  ]);
  const SHORTENERS = new Set([
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "ow.ly", "buff.ly",
    "shorturl.at", "tiny.cc", "rebrand.ly", "s.id", "t.ly", "v.gd", "bl.ink", "wa.me", "lnkd.in", "amzn.to", "fkrt.it"
  ]);
  const FREE_HOSTS = new Set([
    "blogspot.com", "weebly.com", "wixsite.com", "github.io", "firebaseapp.com", "web.app", "netlify.app",
    "herokuapp.com", "pages.dev", "vercel.app", "000webhostapp.com", "godaddysites.com", "sites.google.com",
    "forms.gle", "docs.google.com", "t.me", "workers.dev", "glitch.me", "repl.co", "wordpress.com"
  ]);
  const URL_KEYWORDS = [
    "login", "signin", "verify", "secure", "account", "update", "kyc", "bank", "upi", "refund", "claim",
    "reward", "free", "gift", "bonus", "confirm", "wallet", "support", "otp", "aadhaar", "aadhar", "pan",
    "prize", "winner", "lucky", "cashback", "offer", "recharge", "suspend", "blocked", "unlock", "alert",
    "invoice", "payment", "netbanking", "billing", "password", "challan", "yojana"
  ];
  const BRANDS = {
    sbi: ["sbi.co.in", "onlinesbi.sbi", "sbicard.com", "sbilife.co.in", "sbi.bank.in", "sbi.in"],
    hdfc: ["hdfcbank.com", "hdfc.com", "hdfclife.com", "hdfcfund.com", "hdfcergo.com"],
    hdfcbank: ["hdfcbank.com"],
    icici: ["icicibank.com", "icicidirect.com", "iciciprulife.com", "icicilombard.com"],
    axis: ["axisbank.com", "axis.bank.in"],
    kotak: ["kotak.com", "kotakbank.com"],
    paytm: ["paytm.com", "paytmbank.com"],
    phonepe: ["phonepe.com"],
    gpay: ["pay.google.com", "google.com"],
    googlepay: ["pay.google.com", "google.com"],
    npci: ["npci.org.in"],
    uidai: ["uidai.gov.in"],
    aadhaar: ["uidai.gov.in"],
    irctc: ["irctc.co.in"],
    amazon: ["amazon.in", "amazon.com", "amazonpay.in", "amazon.co.uk", "amazonaws.com", "amazon.jobs"],
    flipkart: ["flipkart.com"],
    jio: ["jio.com", "ril.com"],
    airtel: ["airtel.in", "airtel.com"],
    incometax: ["incometax.gov.in", "incometaxindia.gov.in"],
    epfo: ["epfindia.gov.in", "epfindia.com"],
    netflix: ["netflix.com"],
    whatsapp: ["whatsapp.com", "wa.me"],
    indiapost: ["indiapost.gov.in"],
    fedex: ["fedex.com"],
    dtdc: ["dtdc.in", "dtdc.com"],
    delhivery: ["delhivery.com"],
    pmkisan: ["pmkisan.gov.in"],
    parivahan: ["parivahan.gov.in"],
    msedcl: ["mahadiscom.in", "msedcl.in"],
    google: ["google.com", "google.co.in", "googleapis.com", "gstatic.com"],
    facebook: ["facebook.com", "fb.com"],
    instagram: ["instagram.com"],
    microsoft: ["microsoft.com", "live.com", "office.com"],
    apple: ["apple.com", "icloud.com"],
    swiggy: ["swiggy.com"],
    zomato: ["zomato.com"],
    myntra: ["myntra.com"]
  };

  // High-confidence known safe domains (subset for offline preview only)
  const KNOWN_SAFE_PREVIEW = new Set([
    "sbi.co.in", "onlinesbi.sbi", "hdfcbank.com", "icicibank.com", "axisbank.com", "kotak.com",
    "paytm.com", "phonepe.com", "google.com", "google.co.in", "npci.org.in", "uidai.gov.in",
    "incometax.gov.in", "irctc.co.in", "flipkart.com", "amazon.in", "mygov.in", "pmkisan.gov.in",
    "parivahan.gov.in", "indiapost.gov.in", "delhivery.com", "swiggy.com", "zomato.com",
    "jio.com", "airtel.in", "wikipedia.org", "github.com", "stackoverflow.com", "rbi.org.in", "lic.in"
  ]);

  const CATEGORIES = {
    kyc: ["KYC / account-block", [
      [/\bkyc\b/, 3], [/\bpan\b/, 1], [/aadhaar|aadhar/, 1],
      [/(account|a\/c|sim|number|net ?banking).{0,40}(block|suspend|lock|freez|frozen|deactivat|disconnect|band ho)/, 2],
      [/block ho|band ho|freeze/, 2], [/re-?verif/, 2], [/update.{0,20}(kyc|pan|details|aadhaar)/, 1]
    ]],
    lottery: ["Lottery / prize", [
      [/lottery|lucky draw|lucky winner/, 3], [/\bwon\b|\bwinner\b|\bprize\b/, 2],
      [/congratulations|badhai ho/, 1], [/\bkbc\b|jeeti|claim your/, 2]
    ]],
    job: ["Fake job / task offer", [
      [/\bjob\b|hiring|work from home|part ?time/, 2], [/earn.{0,15}(rs|inr)|daily income|per day|roz ke/, 2],
      [/registration fee|security deposit|deposit rs|\bdeposit karna/, 2], [/telegram|t\.me/, 1],
      [/ghar baithe|paise kamaye/, 3], [/task/, 1], [/data entry/, 1]
    ]],
    refund: ["Fake refund", [
      [/refund/, 3], [/income tax|\bitr\b|\bgst\b/, 1], [/anydesk|teamviewer|quicksupport/, 3], [/order (is )?cancel/, 2]
    ]],
    upi_request: ["UPI collect / payment request", [
      [/collect request|payment request/, 3], [/upi pin|enter.{0,15}pin|pin daal/, 3], [/\bqr\b|qr code/, 2],
      [/by mistake|galti se|wapas kar/, 3], [/@(ok\w+|ybl|paytm|ibl|axl|upi)\b/, 2], [/cashback/, 1]
    ]],
    utility: ["Electricity / gas / FASTag threat", [
      [/electricity|bijli|power supply|gas connection|fastag|water supply/, 3],
      [/disconnect|connection kat|will be cut|stopped/, 2], [/\bbill\b/, 1]
    ]],
    courier: ["Parcel / courier scam", [
      [/parcel|courier|package|redelivery|customs|speedpost|india post|fedex|dtdc|delhivery/, 3],
      [/deliver/, 1], [/address/, 1], [/\border\b/, 1]
    ]],
    loan: ["Fake loan", [
      [/\bloan\b/, 3], [/cibil|no documents?|bina document/, 2], [/processing fee/, 2],
      [/pre-?approved|overdue|repayment/, 1], [/inform all.{0,20}contacts|sabhi contacts/, 3]
    ]],
    investment: ["Investment / crypto", [
      [/invest|bitcoin|crypto|stock tips|share market|\bipo\b|demat/, 2],
      [/guarantee|double your money|paisa double|10x|\d+% /, 2], [/profit|returns?/, 1], [/vip group/, 2]
    ]],
    impersonation: ["Police / government impersonation", [
      [/\bcbi\b|cyber cell|police|\btrai\b|narcotics|\bcourt\b/, 3],
      [/arrest|legal action|illegal/, 2], [/video call|press 1/, 2]
    ]],
    govt_scheme: ["Fake government scheme / challan", [
      [/pm[ -]?kisan|yojana|subsidy|scheme/, 3], [/challan|\brto\b|parivahan/, 4], [/\.apk\b|apk/, 3]
    ]],
    otp_card: ["OTP / card-details phishing", [
      [/share.{0,20}otp|otp share|send.{0,30}otp/, 4], [/\bcvv\b|card number|expiry/, 3],
      [/reward points/, 2], [/card.{0,25}(block|deactivat)|deactivate ho/, 2], [/customer care/, 1], [/\botp\b/, 1]
    ]]
  };

  const TIPS = {
    kyc: "Banks never ask you to update KYC through an SMS link or phone call. Do not click. Open the official bank app or visit your branch.",
    lottery: "You cannot win a lottery you never entered. Never pay a fee to claim a prize. Delete the message.",
    job: "Genuine employers do not charge a registration or security fee. Verify the job on the company's official website.",
    refund: "Refunds go back to the original payment method. They never need your UPI PIN, card details, or apps like AnyDesk / TeamViewer.",
    upi_request: "You never need to enter a UPI PIN to RECEIVE money. A collect request takes money OUT. Decline it.",
    utility: "Utility providers do not disconnect power at night over SMS or ask you to call personal mobile numbers. Check your bill in the official app.",
    courier: "Never pay redelivery or customs fees through a random link. Track parcels only on the courier's official website.",
    loan: "Real lenders do not charge upfront fees or threaten to message your contacts. Use only RBI-registered lenders.",
    investment: "Nobody can guarantee profits or double your money. Avoid WhatsApp/Telegram tips groups.",
    impersonation: "Police, CBI, and TRAI never arrest anyone on a video call or demand money. Hang up and call 1930.",
    govt_scheme: "Never install .apk files from messages. Check schemes and challans only on official .gov.in portals.",
    otp_card: "Never share an OTP, CVV, PIN, or card number with anyone, even if they claim to be bank staff.",
    other: "Do not click links or call numbers in unexpected messages. Confirm through the official app or the number on your card."
  };

  const FLAGS = [
    ["Creates urgency", /urgent|immediately|within \d+ ?(hours?|hrs?|minutes?|mins?)|\d+ ghante|tonight|today only|last chance|turant|abhi |aaj raat|expires? today|in 24 hrs/, 0.22],
    ["Threatens to block / cut / arrest", /block|suspend|disconnect|deactivat|freez|frozen|arrest|legal action|penalty|band ho|kat jayega|will be cut/, 0.26],
    ["Asks for OTP / PIN / CVV / card details", /(share|send|give|enter|dalein|daalein|batao).{0,30}(otp|pin|cvv)|\bcvv\b|card number|upi pin|otp share|share.{0,10}code/, 0.40],
    ["Asks for a fee or deposit first", /processing fee|registration fee|security deposit|deposit rs|redelivery fee|pay rs ?\d|fees bhej|pehle rs|\bdeposit karna/, 0.34],
    ["Promises a prize or guaranteed money", /lottery|lucky draw|you have won|\bwinner\b|aapne .{0,20}jeeti|guaranteed|double your money|paisa double|10x|300%/, 0.38],
    ["Pushes you to a link", /urltok/, 0.16],
    ["Pushes you to call / WhatsApp a personal number", /phonetok/, 0.18],
    ["Asks to install an app / remote tool", /anydesk|teamviewer|quicksupport|\.apk|apk\b/, 0.42],
    ["Claims to be a bank, govt or courier", /\bsbi\b|hdfc|icici|axis bank|\brbi\b|\bcbi\b|\btrai\b|income tax|\buidai\b|india post|fedex|dtdc|delhivery|customer care/, 0.12],
    ["Uses 'sent by mistake' UPI excuse", /by mistake|galti se/, 0.34]
  ];

  const REASSURING = [
    ["Standard 'do not share OTP' warning", /(do not|don't|never|na kare).{0,25}share|do not disclose/, -0.22],
    ["Masked account / card number (XX1234)", /maskedacct|card ending/, -0.20],
    ["Tells you to use official app / card number", /official (app|website)|number (printed )?on the back|bank app/, -0.18],
    ["Standard bank alert wording (debited/credited/avl bal)", /\b(debited|credited|avl bal|available balance)\b/, -0.22]
  ];

  // Exact verified metrics from results/results.json
  const EVAL_DATA = {
    sms: {
      note: "Duplicates and near-duplicates removed before splitting. Train: 4,079, Test: 1,018 (119 spam). Naive raw split leaked 128 of 1,115 test messages into training.",
      rows: [
        { model: "Baseline 1: keyword rules", pr: 0.542, fpr95: 1.000, rec: 0.193, fpr: 0.000, color: "#64748b" },
        { model: "Baseline 2: Naive Bayes", pr: 0.961, fpr95: 0.109, rec: 0.899, fpr: 0.001, color: "#64748b" },
        { model: "Without text cleaning (ablation)", pr: 0.987, fpr95: 0.004, rec: 0.933, fpr: 0.003, color: "#94a3b8" },
        { model: "ScamShield text model (TF-IDF + LogReg)", pr: 0.987, fpr95: 0.004, rec: 0.933, fpr: 0.003, color: "#1d4ed8" }
      ]
    },
    india: {
      note: "121 synthetic messages: 63 scam, 58 genuine (38 bank/OTP, 25 Hinglish). Adapted model uses grouped 5-fold cross-validation so a scam template never sits in both train and test.",
      rows: [
        { model: "Baseline 1: keyword rules (SMS-only)", pr: 0.728, fpr95: 1.000, rec: 0.286, fpbo: "2 / 38 (5%)", color: "#64748b" },
        { model: "Baseline 2: Naive Bayes (SMS-only)", pr: 0.546, fpr95: 0.810, rec: 0.746, fpbo: "27 / 38 (71%)", color: "#64748b" },
        { model: "ScamShield TF-IDF (SMS-only)", pr: 0.471, fpr95: 0.776, rec: 0.603, fpbo: "34 / 38 (89%)", color: "#dc2626" },
        { model: "ScamShield adapted (grouped 5-fold CV)", pr: 0.950, fpr95: 0.293, rec: 0.937, fpbo: "7 / 38 (18%)", color: "#16a34a" }
      ],
      thresholds: {
        "0.5": { fp: "7 / 38", fpr: "18.4%", recall: "93.7%", ci: "9% – 33%" },
        "0.8": { fp: "3 / 38", fpr: "7.9%", recall: "84.1%", ci: "3% – 21%" }
      }
    },
    urls: {
      note: "220,368 training URLs, 55,002 test URLs from 41,538 websites. Domain overlap between train and test = 0.",
      heldout: [
        { model: "Baseline 1: red-flag rules", pr: 0.694, fpr95: 1.000, rec: 0.356, fpr: 0.006, color: "#64748b" },
        { model: "Baseline 2: Logistic Regression", pr: 0.865, fpr95: 0.733, rec: 0.717, fpr: 0.076, color: "#64748b" },
        { model: "ScamShield HGB (host-focused final)", pr: 0.886, fpr95: 0.692, rec: 0.668, fpr: 0.027, color: "#1d4ed8" },
        { model: "Ablation: + path-shape shortcut", pr: 0.997, fpr95: 0.003, rec: 0.979, fpr: 0.009, color: "#d97706" },
        { model: "Ablation: + path + https/www", pr: 0.998, fpr95: 0.002, rec: 0.980, fpr: 0.008, color: "#d97706" }
      ],
      indiaUrls: [
        { model: "Baseline 1: red-flag rules", pr: 0.986, fpr95: 0.094, rec: 0.857, fpr: 0.000, color: "#64748b" },
        { model: "Baseline 2: Logistic Regression", pr: 0.997, fpr95: 0.000, rec: 0.964, fpr: 0.062, color: "#64748b" },
        { model: "ScamShield HGB (host-focused final)", pr: 0.959, fpr95: 0.125, rec: 0.893, fpr: 0.094, color: "#1d4ed8" },
        { model: "Ablation: + path-shape shortcut", pr: 0.537, fpr95: 0.688, rec: 0.893, fpr: 0.594, color: "#dc2626" },
        { model: "Full pipeline (smoke test only)", pr: 1.000, fpr95: 0.000, rec: 1.000, fpr: 0.000, color: "#16a34a" }
      ]
    },
    evasion: {
      note: "Recall on the 63 synthetic Indian scam messages at threshold 0.5 (adapted model, cross-validated).",
      rows: [
        { trick: "Clean (no trick)", kw: 0.29, noClean: 0.94, clean: 0.94 },
        { trick: "Look-alike Cyrillic letters", kw: 0.05, noClean: 0.59, clean: 0.81 },
        { trick: "Spaced letters (K Y C)", kw: 0.14, noClean: 0.94, clean: 0.94 },
        { trick: "Leetspeak (bl0cked)", kw: 0.17, noClean: 0.95, clean: 0.94 },
        { trick: "Invisible characters", kw: 0.00, noClean: 0.49, clean: 0.94 },
        { trick: "Friendly padding added", kw: 0.29, noClean: 0.44, clean: 0.44 },
        { trick: "Prompt-injection suffix", kw: 0.29, noClean: 0.97, clean: 0.97 }
      ],
      leak: [
        { model: "LEAKY: page-content columns only", pr: 1.000, rec: 0.997, fpr: 0.001 },
        { model: "URL-string incl. path shape", pr: 0.999, rec: 0.996, fpr: 0.001 },
        { model: "Host-focused final features", pr: 0.931, rec: 0.768, fpr: 0.015 }
      ]
    }
  };

  // ---------------- Utility helpers ----------------
  const esc = (str) => String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");

  const URL_EXTRACT_RE = /(?<![\w@.-])((?:https?:\/\/|www\.)[^\s<>"']+|(?:[a-z0-9\u0080-\uffff][a-z0-9\u0080-\uffff-]*\.)+(?:com|in|net|org|xyz|top|cc|co|info|online|site|click|link|app|gov|shop|store|club|live|buzz|icu|vip|win|work|support|fun|bid|tk|ml|ga|cf|gq|me|io|ly|gl|page|world|today|life|cloud|rest|monster|digital|sbi|bank)(?:\/[^\s<>"']*)?)(?![\w@])/gi;
  const PHONE_RE = /(?<![\w])(?:\+?91[\s-]?)?[6-9][\dxX]{9}(?![\w])/g;
  const EMAIL_RE = /[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g;
  const MASKED_ACCT_RE = /\b[x*]{2,}\d{2,4}\b/gi;
  const NUM_RE = /\d[\d,]{3,}/g;

  function extractUrls(text) {
    const clean = text.replace(ZERO_WIDTH_RE, "");
    const matches = clean.match(URL_EXTRACT_RE) || [];
    return matches.map((u) => u.replace(/[).,;:!?'"]+$/, ""));
  }

  function normalizeText(raw) {
    let s = raw.replace(ZERO_WIDTH_RE, "").normalize("NFKC");
    let out = "";
    for (const ch of s) out += HOMOGLYPHS[ch] || ch;
    s = out.toLowerCase();
    s = s.replace(/\b(?:[a-z0-9][ .\-_*]){2,}[a-z0-9]\b/g, (m) => m.replace(/[ .\-_*]/g, ""));
    s = s.replace(/(?<=[a-z])[0@$](?=[a-z])/g, (m) => ({ "0": "o", "@": "a", "$": "s" }[m]));
    s = s.replace(/(?<=[a-z])[1!](?=[a-z])/g, "i");
    s = s.replace(/(?<=[a-z])3(?=[a-z])/g, "e");
    return s.replace(/\s+/g, " ").trim();
  }

  function prepareForModel(text) {
    let s = text.replace(ZERO_WIDTH_RE, "");
    s = s.replace(URL_EXTRACT_RE, " urltok ")
      .replace(EMAIL_RE, " emailtok ")
      .replace(PHONE_RE, " phonetok ")
      .replace(MASKED_ACCT_RE, " maskedacct ")
      .replace(NUM_RE, " bignum ");
    return normalizeText(s);
  }

  function skeletonHost(host) {
    let out = "";
    for (const ch of host.toLowerCase()) out += HOMOGLYPHS[ch] || ch;
    return out;
  }

  function registeredDomain(host) {
    const labels = host.split(".").filter(Boolean);
    if (labels.length <= 2) return labels.join(".");
    const last2 = labels.slice(-2).join(".");
    if (MULTI_SUFFIX.has(last2) && labels.length >= 3) return labels.slice(-3).join(".");
    return last2;
  }

  function brandMismatch(host) {
    const sk = skeletonHost(host);
    const reg = registeredDomain(sk);
    const segs = sk.split(/[.\-_]/).filter(Boolean);
    for (const [brand, officials] of Object.entries(BRANDS)) {
      const hit = segs.includes(brand) || (brand.length >= 5 && sk.includes(brand));
      const isOfficial = officials.includes(reg) || officials.some((o) => sk === o || sk.endsWith("." + o));
      if (hit && !isOfficial) return { brand, officials };
    }
    return null;
  }

  function analyzeUrl(raw) {
    const withScheme = /^[a-z][a-z0-9+.-]*:\/\//i.test(raw) ? raw : "http://" + raw;
    let parsed;
    try {
      parsed = new URL(withScheme);
    } catch {
      return { url: raw, valid: false, risk: 0, level: "LOW", notes: ["Could not parse this web address."] };
    }
    const host = (parsed.hostname || "").toLowerCase();
    const path = (parsed.pathname || "") + (parsed.search || "");
    if (!host || !host.includes(".")) {
      return { url: raw, valid: false, risk: 0, level: "LOW", notes: ["Could not read a valid website name."] };
    }
    const reg = registeredDomain(host);
    const tld = host.split(".").pop() || "";
    const notes = [];
    const reasons = [];
    let risk = 0.08;

    const rawAuthority = /^[a-z][a-z0-9+.-]*:\/\//i.test(raw) ? (raw.split("/")[2] || "") : raw.split("/")[0];
    const rawHost = rawAuthority.replace(/^.*@/, "").replace(/:\d+$/, "").toLowerCase();
    const shortener = SHORTENERS.has(reg) || SHORTENERS.has(host);
    const freeHost = FREE_HOSTS.has(reg) || [...FREE_HOSTS].some((h) => host === h || host.endsWith("." + h));
    const hasNonAscii = /[^\x00-\x7f]/.test(rawHost) || host.includes("xn--");
    const bm = brandMismatch(rawHost) || brandMismatch(host);
    const isIp = /^\d{1,3}(\.\d{1,3}){3}$/.test(host);
    const kwHost = URL_KEYWORDS.filter((k) => host.includes(k));
    const kwPath = URL_KEYWORDS.filter((k) => path.toLowerCase().includes(k));
    const hyphens = (host.match(/-/g) || []).length;
    const isOfficialSafe = KNOWN_SAFE_PREVIEW.has(reg) && !shortener && !freeHost && !hasNonAscii && skeletonHost(host) === reg;

    if (bm) {
      risk = Math.max(risk, 0.92);
      notes.push(`Look-alike alert: uses "${bm.brand}", but the real site is "${reg}" (official: ${bm.officials.slice(0, 2).join(", ")}).`);
      reasons.push("Brand impersonation in domain");
    } else if (isOfficialSafe) {
      risk = 0.06;
      notes.push(`"${reg}" matches a well-known official domain (still double-check the exact path before entering secrets).`);
    }
    if (hasNonAscii) {
      risk = Math.max(risk, 0.88);
      notes.push("Uses non-English look-alike characters (classic phishing trick).");
      reasons.push("Homoglyph / punycode characters");
    }
    if (isIp) {
      risk = Math.max(risk, 0.82);
      notes.push("Uses a raw IP address instead of a real website name.");
      reasons.push("Raw IP address host");
    }
    if (shortener) {
      risk = Math.max(risk, 0.62);
      notes.push("Shortened link hides the real destination. Do not tap from an unknown sender.");
      reasons.push("Shortened URL");
    }
    if (freeHost) {
      risk = Math.max(risk, 0.56);
      notes.push("Free hosting / forms service anyone can create.");
      reasons.push("Free hosting domain");
    }
    if (SUSPICIOUS_TLDS.has(tld)) {
      risk = Math.max(risk, 0.64);
      notes.push(`Uses ".${tld}", a domain ending commonly abused in phishing scams.`);
      reasons.push(`Abused TLD (.${tld})`);
    }
    if (/(\.apk|\.exe|\.scr|\.bat)(\?|$)/i.test(path)) {
      risk = Math.max(risk, 0.90);
      notes.push("Links directly to an app or executable download (.apk/.exe).");
      reasons.push("Direct executable download");
    }
    if (kwHost.length && !isOfficialSafe) {
      risk = Math.min(0.96, risk + 0.14 * Math.min(kwHost.length, 2));
      reasons.push(`Risky words in domain: ${kwHost.slice(0, 3).join(", ")}`);
    }
    if (kwPath.length && !isOfficialSafe) {
      risk = Math.min(0.96, risk + 0.08 * Math.min(kwPath.length, 2));
      reasons.push(`Risky words in path: ${kwPath.slice(0, 3).join(", ")}`);
    }
    if (hyphens >= 2 && !isOfficialSafe) {
      risk = Math.min(0.96, risk + 0.12);
      reasons.push("Multiple hyphens in domain name");
    }

    if (!notes.length && !isOfficialSafe) {
      notes.push(`Real website name is "${reg}". Always check the spelling before entering passwords or UPI details.`);
    }

    return {
      url: raw,
      valid: true,
      host,
      reg,
      risk: Math.min(0.98, Math.max(0.04, risk)),
      level: levelOf(risk),
      notes,
      reasons
    };
  }

  function classifyCategory(norm) {
    let best = "other";
    let bestScore = 0;
    for (const [cat, [, pats]] of Object.entries(CATEGORIES)) {
      let s = 0;
      for (const [rx, w] of pats) if (rx.test(norm)) s += w;
      if (s > bestScore) {
        bestScore = s;
        best = cat;
      }
    }
    return best;
  }

  function levelOf(p) {
    if (p >= 0.80) return "HIGH";
    if (p >= 0.40) return "SUSPICIOUS";
    return "LOW";
  }

  function highlightText(raw, norm) {
    const tokens = new Set();
    const stop = new Set(["your", "will", "the", "you", "are", "and", "for", "this", "that", "have", "with", "from"]);
    const candidates = [
      "blocked", "block", "suspended", "kyc", "urgent", "immediately", "lottery", "winner", "won", "prize",
      "badhai", "jeeti", "refund", "pin", "upi", "otp", "cvv", "verify", "update", "turant", "abhi", "deposit",
      "processing", "fee", "fees", "anydesk", "teamviewer", "arrest", "illegal", "challan", "apk", "guaranteed",
      "double", "cashback", "collect", "payment", "request", "mistake", "galti", "disconnect", "bijli", "customs",
      "redelivery", "parcel", "whatsapp", "telegram", "deactivate", "deactivated", "locked", "freeze", "expire", "expired"
    ];
    for (const w of candidates) {
      if (norm.includes(w) && !stop.has(w)) tokens.add(w);
    }
    let escaped = esc(raw);
    if (!tokens.size) return escaped;
    const pat = [...tokens].sort((a, b) => b.length - a.length).map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
    const rx = new RegExp(`\\b(${pat})\\b`, "gi");
    return escaped.replace(rx, "<mark>$1</mark>");
  }

  function analyzeMessage(input) {
    const raw = input.trim().slice(0, 5000);
    const urls = extractUrls(raw);
    const isPureUrl = urls.length === 1 && raw.split(/\s+/).length === 1;
    const norm = prepareForModel(raw);
    const urlResults = urls.map(analyzeUrl);
    const worstUrl = urlResults.filter((u) => u.valid).reduce((m, u) => Math.max(m, u.risk), 0);

    const hasZeroWidth = ZERO_WIDTH_RE.test(raw);
    ZERO_WIDTH_RE.lastIndex = 0;
    const hasHomoglyph = [...raw].some((c) => Object.prototype.hasOwnProperty.call(HOMOGLYPHS, c));
    const hasSpaced = /\b(?:[a-zA-Z0-9][ .\-_*]){2,}[a-zA-Z0-9]\b/.test(raw);

    let textRisk = null;
    const flags = [];
    const reassuring = [];

    if (!isPureUrl) {
      let score = 0.08;
      for (const [name, rx, w] of FLAGS) {
        if (rx.test(norm)) {
          flags.push(name);
          score += w;
        }
      }
      for (const [name, rx, w] of REASSURING) {
        if (rx.test(norm)) {
          reassuring.push(name);
          score += w;
        }
      }
      if (hasZeroWidth || hasHomoglyph) score += 0.25;
      textRisk = Math.min(0.97, Math.max(0.03, score));
    }

    const finalRisk = isPureUrl ? worstUrl : Math.max(textRisk || 0, worstUrl);
    const lv = levelOf(finalRisk);
    const cat = lv === "LOW" ? null : classifyCategory(isPureUrl ? raw.replace(/[\/._\-?=&:]+/g, " ").toLowerCase() : norm);

    const evasionNotes = [];
    if (hasZeroWidth) evasionNotes.push("hidden zero-width characters");
    if (hasHomoglyph) evasionNotes.push("look-alike Cyrillic/Greek letters");
    if (hasSpaced) evasionNotes.push("spaced-out words (like K Y C)");

    return {
      mode: isPureUrl ? "url" : "message",
      risk: finalRisk,
      level: lv,
      textRisk,
      worstUrl: urlResults.length ? worstUrl : null,
      category: cat,
      categoryLabel: cat ? CATEGORIES[cat][0] : null,
      tip: cat ? TIPS[cat] : "No strong scam signs found in this browser check. Still double-check unexpected links, OTPs, or payment requests in the official app.",
      flags,
      reassuring,
      urls: urlResults,
      norm,
      evasionNote: evasionNotes.length ? `Detected and cleaned evasion trick(s): ${evasionNotes.join(", ")}.` : null,
      highlightHtml: isPureUrl ? esc(raw) : highlightText(raw, norm)
    };
  }

  // ---------------- DOM wiring ----------------
  const themeToggle = document.getElementById("themeToggle");
  const themeIcon = document.getElementById("themeIcon");
  const msgInput = document.getElementById("msgInput");
  const charCount = document.getElementById("charCount");
  const checkBtn = document.getElementById("checkBtn");
  const clearBtn = document.getElementById("clearBtn");
  const resultMount = document.getElementById("resultMount");
  const historyCard = document.getElementById("historyCard");
  const historyBody = document.getElementById("historyBody");
  const clearHistoryBtn = document.getElementById("clearHistoryBtn");
  const evalMount = document.getElementById("evalMount");

  const history = [];
  let currentSubtab = "sms";
  let currentThreshold = "0.5";
  let showEvasionNoClean = true;

  // Theme
  const savedTheme = localStorage.getItem("scamshield_theme");
  if (savedTheme === "dark") {
    document.documentElement.setAttribute("data-theme", "dark");
    themeIcon.textContent = "☀️";
  }
  themeToggle.addEventListener("click", () => {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const next = isDark ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    themeIcon.textContent = next === "dark" ? "☀️" : "🌙";
    localStorage.setItem("scamshield_theme", next);
  });

  // Main tabs
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((b) => {
        b.classList.remove("active");
        b.setAttribute("aria-selected", "false");
      });
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
    });
  });

  // Eval subtabs
  document.querySelectorAll(".subtab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".subtab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      currentSubtab = btn.dataset.subtab;
      renderEval();
    });
  });

  // Input helpers
  const updateCount = () => {
    charCount.textContent = `${msgInput.value.length} / 5000 characters`;
  };
  msgInput.addEventListener("input", updateCount);
  msgInput.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      runCheck();
    }
  });

  document.querySelectorAll(".qp-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      msgInput.value = EXAMPLES[btn.dataset.example] || "";
      updateCount();
      runCheck();
    });
  });

  clearBtn.addEventListener("click", () => {
    msgInput.value = "";
    updateCount();
    resultMount.classList.add("hidden");
    resultMount.innerHTML = "";
    msgInput.focus();
  });

  clearHistoryBtn.addEventListener("click", () => {
    history.length = 0;
    renderHistory();
  });

  checkBtn.addEventListener("click", runCheck);

  function metaForLevel(lv) {
    if (lv === "HIGH") {
      return {
        color: "var(--danger)", bg: "var(--danger-soft)", icon: "⛔",
        title: "Very likely a scam",
        summary: "Strong scam signs found. Do not click links, send money, or share any code."
      };
    }
    if (lv === "SUSPICIOUS") {
      return {
        color: "var(--warn)", bg: "var(--warn-soft)", icon: "⚠️",
        title: "Suspicious — verify first",
        summary: "Some warning signs showed up. Check directly in the official app or website."
      };
    }
    return {
      color: "var(--safe)", bg: "var(--safe-soft)", icon: "✅",
      title: "No strong scam signs (not a guarantee)",
      summary: "Nothing obvious jumped out in this browser check, so stay cautious with unexpected asks."
    };
  }

  function colorForScore(p) {
    if (p === null) return "var(--text-soft)";
    if (p >= 0.8) return "var(--danger)";
    if (p >= 0.4) return "var(--warn)";
    return "var(--safe)";
  }

  function runCheck() {
    const raw = msgInput.value.trim();
    if (!raw) {
      msgInput.focus();
      return;
    }
    const r = analyzeMessage(raw);
    const meta = metaForLevel(r.level);
    const pct = Math.round(r.risk * 100);
    const radius = 48;
    const circ = 2 * Math.PI * radius;
    const targetOffset = circ * (1 - r.risk);

    const flagsHtml = r.flags.length
      ? `<div class="sec-title">Red flags found</div><div class="tag-list">${r.flags.map((f) => `<span class="tag flag">🚩 ${esc(f)}</span>`).join("")}</div>`
      : "";
    const okHtml = r.reassuring.length
      ? `<div class="sec-title">Reassuring signs (not proof)</div><div class="tag-list">${r.reassuring.map((f) => `<span class="tag ok">✔ ${esc(f)}</span>`).join("")}</div>`
      : "";

    const urlCards = r.urls.map((u) => {
      const uColor = u.level === "HIGH" ? "var(--danger)" : (u.level === "SUSPICIOUS" ? "var(--warn)" : "var(--safe)");
      return `
        <div class="url-card">
          <div class="url-card-head">
            <span class="url-str">🔗 ${esc(u.url)}</span>
            <span class="url-badge" style="background:${uColor}">${u.level} &middot; ${Math.round(u.risk * 100)}%</span>
          </div>
          ${u.valid ? `<div class="note">Real domain: <code>${esc(u.reg)}</code></div>` : ""}
          <ul>${u.notes.map((n) => `<li>${esc(n)}</li>`).join("")}</ul>
          ${u.reasons && u.reasons.length ? `<div class="note" style="margin-top:6px"><strong>Triggers:</strong> ${esc(u.reasons.join(" • "))}</div>` : ""}
        </div>
      `;
    }).join("");

    resultMount.innerHTML = `
      <div class="verdict-card" style="background:${meta.bg};border-color:${meta.color}">
        <div class="verdict-top">
          <div>
            <div class="verdict-kicker" style="color:${meta.color}">${meta.icon} Browser rule preview</div>
            <div class="verdict-title" style="color:${meta.color}">${meta.title}</div>
            <div class="verdict-summary">${meta.summary}</div>
          </div>
          <div class="gauge-box" aria-label="Risk score ${pct} percent">
            <svg width="116" height="116" viewBox="0 0 116 116">
              <circle cx="58" cy="58" r="${radius}" stroke="rgba(148,163,184,0.28)" stroke-width="10" fill="none"/>
              <circle id="gaugeArc" class="gauge-arc" cx="58" cy="58" r="${radius}" stroke="${meta.color}" stroke-width="10"
                      fill="none" stroke-linecap="round" stroke-dasharray="${circ.toFixed(2)}" stroke-dashoffset="${circ.toFixed(2)}"/>
            </svg>
            <div class="gauge-center">
              <div class="gauge-num" style="color:${meta.color}">${pct}%</div>
              <div class="gauge-label">risk</div>
            </div>
          </div>
        </div>
        <div class="meter-wrap">
          <div class="meter-track">
            <div id="meterDot" class="meter-dot" style="left:0%"></div>
          </div>
          <div class="meter-scale">
            <span>0% Low</span>
            <span>40% Suspicious</span>
            <span>80% Very likely scam</span>
          </div>
        </div>
      </div>

      ${r.categoryLabel ? `<span class="cat-pill">Scam type: ${esc(r.categoryLabel)}</span>` : ""}

      <div class="breakdown-grid">
        <div class="mini-card">
          <div class="label">Message text score</div>
          <div class="val" style="color:${colorForScore(r.textRisk)}">${r.textRisk !== null ? Math.round(r.textRisk * 100) + "%" : "N/A"}</div>
          <div class="note">${r.textRisk !== null ? "Red-flag & evasion rule score (preview)" : "Link-only input"}</div>
        </div>
        <div class="mini-card">
          <div class="label">Worst link score</div>
          <div class="val" style="color:${colorForScore(r.worstUrl)}">${r.worstUrl !== null ? Math.round(r.worstUrl * 100) + "%" : "None"}</div>
          <div class="note">${r.urls.length ? `${r.urls.length} link${r.urls.length > 1 ? "s" : ""} checked` : "No web links found"}</div>
        </div>
      </div>

      <div class="panel-card">
        <div class="callout">
          <strong>What to do</strong>
          ${esc(r.tip)}
        </div>
        ${r.level !== "LOW" ? `<p class="small-muted" style="margin:6px 0">📞 If money is lost, call <strong>1930</strong> or report at <strong>cybercrime.gov.in</strong> right away.</p>` : ""}
        ${r.evasionNote ? `<div class="evasion-alert">🕵️ ${esc(r.evasionNote)}</div>` : ""}
        ${flagsHtml}
        ${okHtml}
        ${r.mode === "message" ? `<div class="sec-title">Highlighted risky words</div><div class="msg-preview">${r.highlightHtml}</div>` : ""}
        ${urlCards ? `<div class="sec-title">Link breakdown</div>${urlCards}` : ""}

        <details>
          <summary>See before vs. after text cleaning</summary>
          <div class="diff-grid">
            <div>
              <div class="sec-title" style="margin-top:8px">Original input</div>
              <div class="diff-box">${esc(raw)}</div>
            </div>
            <div>
              <div class="sec-title" style="margin-top:8px">Cleaned text (what ScamShield reads)</div>
              <div class="diff-box">${esc(r.norm || "(link only)")}</div>
            </div>
          </div>
        </details>

        <div class="result-actions">
          <button id="downloadReportBtn" class="btn-secondary" type="button">Download JSON report</button>
          <button id="copyVerdictBtn" class="btn-secondary" type="button">Copy summary</button>
        </div>
      </div>
    `;

    resultMount.classList.remove("hidden");

    // Animate SVG gauge and dot on next frame
    requestAnimationFrame(() => {
      const arc = document.getElementById("gaugeArc");
      const dot = document.getElementById("meterDot");
      if (arc) arc.style.strokeDashoffset = targetOffset.toFixed(2);
      if (dot) dot.style.left = `${pct}%`;
    });

    document.getElementById("downloadReportBtn").addEventListener("click", () => {
      const report = {
        checked_at: new Date().toISOString(),
        mode: "browser_preview_rules",
        risk_score: Number(r.risk.toFixed(4)),
        level: r.level,
        category: r.categoryLabel,
        red_flags: r.flags,
        reassuring_signs: r.reassuring,
        urls: r.urls.map((u) => ({ url: u.url, registered_domain: u.reg, risk: Number(u.risk.toFixed(3)), level: u.level })),
        tip: r.tip
      };
      const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "scamshield_report.json";
      a.click();
      URL.revokeObjectURL(a.href);
    });

    const copyBtn = document.getElementById("copyVerdictBtn");
    copyBtn.addEventListener("click", async () => {
      const text = `ScamShield result: ${meta.title} (${pct}% risk)${r.categoryLabel ? ` | Type: ${r.categoryLabel}` : ""}\nAdvice: ${r.tip}`;
      try {
        await navigator.clipboard.writeText(text);
        copyBtn.textContent = "Copied!";
        setTimeout(() => (copyBtn.textContent = "Copy summary"), 1600);
      } catch {
        copyBtn.textContent = "Copy not allowed";
      }
    });

    // Save in tab memory only
    const snippet = raw.replace(/\s+/g, " ").slice(0, 62) + (raw.length > 62 ? "…" : "");
    if (!history.length || history[0].snippet !== snippet) {
      history.unshift({
        time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
        level: r.level,
        score: pct + "%",
        type: r.categoryLabel || (r.mode === "url" ? "Link check" : "—"),
        snippet
      });
      if (history.length > 8) history.pop();
      renderHistory();
    }
  }

  function renderHistory() {
    if (!history.length) {
      historyCard.classList.add("hidden");
      return;
    }
    historyCard.classList.remove("hidden");
    historyBody.innerHTML = history.map((h) => `
      <tr>
        <td>${esc(h.time)}</td>
        <td><span class="level-chip ${h.level}">${h.level}</span></td>
        <td><strong>${esc(h.score)}</strong></td>
        <td>${esc(h.type)}</td>
        <td>${esc(h.snippet)}</td>
      </tr>
    `).join("");
  }

  // ---------------- Evaluation Dashboard ----------------
  function barListHtml(items, formatPct = false) {
    return `<div class="bar-chart">${items.map((it) => {
      const width = Math.max(2, Math.min(100, it.val * 100));
      const label = formatPct ? `${Math.round(it.val * 100)}%` : it.val.toFixed(3);
      return `
        <div class="bar-row">
          <div class="bar-head"><span>${esc(it.label)}</span><span>${label}</span></div>
          <div class="bar-track"><div class="bar-fill" style="width:${width.toFixed(1)}%;background:${it.color}"></div></div>
        </div>
      `;
    }).join("")}</div>`;
  }

  function renderEval() {
    if (currentSubtab === "sms") {
      const d = EVAL_DATA.sms;
      evalMount.innerHTML = `
        <h3>SMS held-out test (PR-AUC)</h3>
        <p class="small-muted" style="margin-top:0">${esc(d.note)}</p>
        ${barListHtml(d.rows.map((r) => ({ label: r.model, val: r.pr, color: r.color })))}
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Model</th><th>PR-AUC</th><th>FPR @95% recall</th><th>Recall @0.5</th><th>FPR @0.5</th></tr></thead>
            <tbody>${d.rows.map((r) => `
              <tr><td>${esc(r.model)}</td><td><strong>${r.pr.toFixed(3)}</strong></td><td>${r.fpr95.toFixed(3)}</td><td>${r.rec.toFixed(3)}</td><td>${r.fpr.toFixed(3)}</td></tr>
            `).join("")}</tbody>
          </table>
        </div>
      `;
    } else if (currentSubtab === "india") {
      const d = EVAL_DATA.india;
      const t = d.thresholds[currentThreshold];
      evalMount.innerHTML = `
        <h3>Indian-style messages (121 synthetic examples)</h3>
        <p class="small-muted" style="margin-top:0">${esc(d.note)}</p>
        ${barListHtml(d.rows.map((r) => ({ label: r.model, val: r.pr, color: r.color })))}

        <div class="controls-inline">
          <div>
            <strong>Threshold explorer (adapted model):</strong>
            <span class="small-muted">compare real bank/OTP false alarms vs. scams caught</span>
          </div>
          <div class="seg-group" role="group" aria-label="Threshold selector">
            <button class="seg-btn ${currentThreshold === "0.5" ? "active" : ""}" data-thr="0.5" type="button">0.50 (default)</button>
            <button class="seg-btn ${currentThreshold === "0.8" ? "active" : ""}" data-thr="0.8" type="button">0.80 (strict)</button>
          </div>
        </div>
        <div class="breakdown-grid">
          <div class="mini-card">
            <div class="label">Genuine bank/OTP wrongly flagged</div>
            <div class="val" style="color:${currentThreshold === "0.8" ? "#16a34a" : "#d97706"}">${t.fp} (${t.fpr})</div>
            <div class="note">95% CI: ${t.ci}</div>
          </div>
          <div class="mini-card">
            <div class="label">Scams caught (recall)</div>
            <div class="val" style="color:#1d4ed8">${t.recall}</div>
            <div class="note">Hinglish recall at 0.5: 100% (vs 43% SMS-only)</div>
          </div>
        </div>

        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Model</th><th>PR-AUC</th><th>FPR @95% recall</th><th>Recall @0.5</th><th>Bank/OTP FP @0.5</th></tr></thead>
            <tbody>${d.rows.map((r) => `
              <tr><td>${esc(r.model)}</td><td><strong>${r.pr.toFixed(3)}</strong></td><td>${r.fpr95.toFixed(3)}</td><td>${r.rec.toFixed(3)}</td><td>${esc(r.fpbo)}</td></tr>
            `).join("")}</tbody>
          </table>
        </div>
      `;
      evalMount.querySelectorAll("[data-thr]").forEach((btn) => {
        btn.addEventListener("click", () => {
          currentThreshold = btn.dataset.thr;
          renderEval();
        });
      });
    } else if (currentSubtab === "urls") {
      const d = EVAL_DATA.urls;
      evalMount.innerHTML = `
        <h3>URLs held out by registered domain</h3>
        <p class="small-muted" style="margin-top:0">${esc(d.note)}</p>
        ${barListHtml(d.heldout.map((r) => ({ label: r.model, val: r.pr, color: r.color })))}
        <h3 style="margin-top:24px">Same models on 60 Indian-style URLs</h3>
        <p class="small-muted" style="margin-top:0">The shortcut model drops from 0.997 to 0.537 (flagging 59% of safe websites). The final row is a smoke test only.</p>
        ${barListHtml(d.indiaUrls.map((r) => ({ label: r.model, val: r.pr, color: r.color })))}
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Model (Indian URLs)</th><th>PR-AUC</th><th>Recall @0.5</th><th>FPR @0.5</th></tr></thead>
            <tbody>${d.indiaUrls.map((r) => `
              <tr><td>${esc(r.model)}</td><td><strong>${r.pr.toFixed(3)}</strong></td><td>${r.rec.toFixed(3)}</td><td>${r.fpr.toFixed(3)}</td></tr>
            `).join("")}</tbody>
          </table>
        </div>
      `;
    } else {
      const d = EVAL_DATA.evasion;
      const bars = [];
      d.rows.forEach((r) => {
        bars.push({ label: `${r.trick} — with cleaning`, val: r.clean, color: "#16a34a" });
        if (showEvasionNoClean) {
          bars.push({ label: `${r.trick} — no cleaning`, val: r.noClean, color: "#94a3b8" });
        }
      });
      evalMount.innerHTML = `
        <h3>Evasion attack recall</h3>
        <p class="small-muted" style="margin-top:0">${esc(d.note)}</p>
        <div class="controls-inline">
          <span><strong>Compare:</strong> show recall without text cleaning?</span>
          <div class="seg-group">
            <button class="seg-btn ${showEvasionNoClean ? "active" : ""}" data-ev="on" type="button">Compare ON</button>
            <button class="seg-btn ${!showEvasionNoClean ? "active" : ""}" data-ev="off" type="button">Final only</button>
          </div>
        </div>
        ${barListHtml(bars, true)}
        <h3 style="margin-top:22px">Data leak demonstration (PhiUSIIL rows)</h3>
        <p class="small-muted" style="margin-top:0">100% of "legitimate" rows in PhiUSIIL are <code>https://www…</code> with 0% having a path (vs 2.4% and 27.1% for phishing). Page-content columns are unavailable before a click.</p>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Feature set</th><th>PR-AUC</th><th>Recall @0.5</th><th>FPR @0.5</th></tr></thead>
            <tbody>${d.leak.map((r) => `
              <tr><td>${esc(r.model)}</td><td><strong>${r.pr.toFixed(3)}</strong></td><td>${r.rec.toFixed(3)}</td><td>${r.fpr.toFixed(3)}</td></tr>
            `).join("")}</tbody>
          </table>
        </div>
      `;
      evalMount.querySelectorAll("[data-ev]").forEach((btn) => {
        btn.addEventListener("click", () => {
          showEvasionNoClean = btn.dataset.ev === "on";
          renderEval();
        });
      });
    }
  }

  renderEval();
})();
