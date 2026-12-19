"""Builds data/india/india_messages.csv and data/india/india_urls.csv.

100% SYNTHETIC. Written by hand to imitate Indian SMS/WhatsApp scams and genuine bank/OTP messages.
No real personal data: phone numbers are masked (98XXXXXX02), account numbers are masked (XX4521).
Each message belongs to a `family` (a scenario). Families are used as GROUPS in cross-validation so
that near-identical templates never sit in both train and test.
"""
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "india"

# (family, label, category_or_subtype, lang, [messages])
MSGS = [
 ("kyc_bank", 1, "kyc", "en", [
  "Dear SBI customer, your YONO account will be blocked today. Update your KYC immediately: http://sbi-kyc-update.xyz/login",
  "HDFC Bank: Your KYC has expired. Your account will be suspended in 24 hrs. Click here to update PAN: bit.ly/3kYcHd",
  "ICICI Alert! Your net banking is deactivated due to incomplete KYC. Call 98XXXXXX01 now to avoid penalty.",
  "Dear user your Axis Bank account is temporarily locked. Verify Aadhaar and PAN at axis-verify-secure.top to unlock."]),
 ("kyc_hinglish", 1, "kyc", "hinglish", [
  "Priya aapka SBI account aaj raat block ho jayega. KYC update karne ke liye abhi link par click kare: sbi-yono-kyc.cc",
  "Dear customer aapka PAN card update nahi hai, account band ho jayega. Turant is number par call karein 98XXXXXX02",
  "Aapka HDFC KYC expire ho gaya hai. 2 ghante me update nahi kiya to account freeze. Link: hdfc-kyc.online/verify"]),
 ("lottery_en", 1, "lottery", "en", [
  "Congratulations! You have won Rs 25,00,000 in KBC Lucky Draw. Contact Mr. Sharma on WhatsApp 98XXXXXX03 to claim your prize.",
  "You are the lucky winner of an iPhone 15 in Flipkart Big Billion lottery. Pay Rs 499 processing fee to claim: flipkart-winner.top",
  "Jio Lucky Draw: Your number won Rs 10 lakh! Send your name and Aadhaar to claim. Offer ends today."]),
 ("lottery_hinglish", 1, "lottery", "hinglish", [
  "Badhai ho! Aapne Rs 50 lakh ki lottery jeeti hai. Prize paane ke liye abhi WhatsApp kare 98XXXXXX04",
  "Aapka mobile number lucky draw me select hua hai. Claim karne ke liye Rs 999 fees bhejein is UPI par."]),
 ("job_en", 1, "job", "en", [
  "Part time job offer! Earn Rs 5000-8000 daily by liking YouTube videos. No experience needed. Join Telegram: t.me/earnfast_jobs",
  "Work from home. Amazon hiring 500 people. Salary 40000 per month. Pay Rs 1500 registration fee. WhatsApp HR 98XXXXXX05",
  "Hello, we got your resume on Naukri. Task based job, earn Rs 3000 per day. Reply YES to start.",
  "Hiring data entry operators from home, daily payment guaranteed. Deposit Rs 2000 security to begin."]),
 ("job_hinglish", 1, "job", "hinglish", [
  "Ghar baithe paise kamaye! Roz ke 3000 se 5000. Sirf mobile chahiye. Abhi join kare: wa.me/91XXXXXXXX06",
  "Aapki profile select hui hai. Task complete karo aur daily income pao. Pehle Rs 500 deposit karna hoga."]),
 ("refund_en", 1, "refund", "en", [
  "Your Income Tax refund of Rs 15,490 is approved. Verify your bank account details here: incometax-refund.info/claim",
  "Amazon: Your order is cancelled and refund of Rs 2,899 is pending. Share your card details at amzn-refund-help.cc to receive it.",
  "Dear customer, GST refund pending. Click to verify and claim: gst-refund-india.online",
  "Paytm refund of Rs 1,200 failed. Update your bank info within 1 hour: paytm-refund-support.top"]),
 ("refund_hinglish", 1, "refund", "hinglish", [
  "Aapka Income Tax refund approve ho gaya hai. Paise paane ke liye bank details update kare: itr-refund.site/login",
  "Aapke Flipkart order ka refund atka hua hai. Abhi link kholkar UPI PIN dalein: flipkrt-refund.xyz"]),
 ("refund_remote", 1, "refund", "en", [
  "Amazon support: To process your refund, install the AnyDesk app and share the 9 digit code with our executive."]),
 ("upi_request_en", 1, "upi_request", "en", [
  "You have received a payment request of Rs 4,999 from Swiggy Refund. Enter your UPI PIN to receive the money.",
  "PhonePe: Rs 2000 cashback credited. Accept the collect request on your app and enter PIN to get it.",
  "Sir I sent you Rs 10,000 by mistake. Please return it urgently to this UPI id: payment.help@oksbi",
  "Google Pay reward: Scan this QR code to receive Rs 500 cashback."]),
 ("upi_request_hinglish", 1, "upi_request", "hinglish", [
  "Mujhe galti se aapke number par Rs 5000 chale gaye. Plz wapas kar do, UPI id: help.desk77@ybl",
  "Aapko Rs 1500 ka cashback mila hai. Collect request accept karke PIN daalein."]),
 ("utility_en", 1, "utility", "en", [
  "Dear consumer, your electricity will be disconnected tonight 9:30 PM as previous bill is not updated. Contact officer 98XXXXXX07 immediately.",
  "MSEDCL: Bill payment pending. Power supply will be cut today. Pay now through link: mseb-bill-pay.cc",
  "Your gas connection will be stopped. Update KYC with the agency executive at 98XXXXXX08."]),
 ("utility_hinglish", 1, "utility", "hinglish", [
  "Aapka bijli ka bill update nahi hua hai, aaj raat 9:30 baje connection kat jayega. Officer se baat kare 98XXXXXX09.",
  "Aapka FASTag block ho gaya hai. Recharge ke liye link: fastag-kyc-update.top"]),
 ("courier_en", 1, "courier", "en", [
  "India Post: Your parcel is held due to incomplete address. Update within 12 hours: indiapost-redelivery.xyz/track",
  "Delhivery: Package could not be delivered. Pay Rs 25 redelivery fee: delhivery-fee.cc/pay",
  "FedEx customs: Your parcel contains restricted items. Call 98XXXXXX10 immediately to avoid legal action.",
  "Your DTDC order is stuck at hub. Reschedule delivery here: dtdc-track-india.top"]),
 ("courier_hinglish", 1, "courier", "hinglish", [
  "Aapka parcel customs me ruka hai. Rs 50 fees ke liye link: speedpost-hold.cc",
  "Aapka Amazon order deliver nahi ho paya. Address update kare: amzn-delivery-fix.top"]),
 ("loan_en", 1, "loan", "en", [
  "Instant personal loan up to Rs 5 lakh. No documents, no CIBIL check. Apply now: quickcash-loan.cc/apply",
  "Pre-approved loan of Rs 2,00,000 for you! Pay Rs 1,999 processing fee to get funds in 5 minutes.",
  "Loan overdue notice: pay today or we will inform all the contacts in your phone about your default."]),
 ("loan_hinglish", 1, "loan", "hinglish", [
  "Turant loan paye bina document ke. 10 minute me Rs 50000 account me. Abhi apply kare loan-fast.online",
  "Aapka loan repayment overdue hai. Aaj nahi bhara to sabhi contacts ko message jayega."]),
 ("invest_en", 1, "investment", "en", [
  "Join our VIP stock tips group. 300% guaranteed returns in 7 days. Free demat, WhatsApp: wa.me/91XXXXXXXX11",
  "Bitcoin investment: double your money in 24 hours. Minimum Rs 10,000. Trusted by 5000 Indians. Register: crypto-double.online",
  "Sir IPO allotment guaranteed with our group. Pay Rs 5000 and get 10x profit in 3 days."]),
 ("invest_hinglish", 1, "investment", "hinglish", [
  "Share market tips ka VIP group join kare, 100% profit guarantee. Sirf Rs 2000 fees.",
  "Bitcoin me paisa double kare 24 ghante me. Abhi register kare crypto-profit.top"]),
 ("otp_card_en", 1, "otp_card", "en", [
  "This is SBI Bank customer care. We detected a failed transaction. Please share the OTP sent to your phone to reverse it.",
  "Your debit card is blocked. To reactivate, send your card number, expiry and CVV and the OTP you receive.",
  "Dear customer, your credit card reward points of Rs 8,640 will expire today. Redeem now: hdfc-rewardz.top"]),
 ("otp_card_hinglish", 1, "otp_card", "hinglish", [
  "Aapka card deactivate ho gaya hai. Active karne ke liye OTP share kare ya is number par call kare 98XXXXXX12."]),
 ("sim_telecom", 1, "kyc", "en", [
  "Your SIM will be blocked in 2 hours. Complete re-verification with Aadhaar at the link: airtel-kyc-verify.cc",
  "Dear Jio user, your number will be deactivated today. Update KYC by calling 98XXXXXX13."]),
 ("impersonation_en", 1, "impersonation", "en", [
  "TRAI: Your mobile number is linked to illegal activity. Press 1 to talk to cyber cell officer.",
  "CBI notice: A parcel in your name contains drugs. Join the video call now or you will be arrested."]),
 ("impersonation_hinglish", 1, "impersonation", "hinglish", [
  "Aapke Aadhaar se illegal paise ka transaction hua hai. Police ko jawab nahi diya to arrest ho jayega. Turant 98XXXXXX14 par call kare."]),
 ("govt_scheme", 1, "govt_scheme", "en", [
  "PM Kisan: Rs 6000 installment pending. Download PM-Kisan.apk and update your details to receive it.",
  "RTO challan of Rs 500 issued against your vehicle. Pay online or get the court notice: parivahan-challan.top/pay"]),

 # ------------------------- GENUINE -------------------------
 ("bank_debit", 0, "genuine_bank", "en", [
  "Rs 1,250.00 debited from A/c XX4521 on 12-Dec-26 at AMAZON PAY. Avl Bal Rs 18,430.55. If not you, call 1800-XXX-XXXX. -SBI",
  "Your a/c XXXX8890 is debited by INR 540.00 on 14/12/2026 via UPI to SWIGGY. Ref no 434455667788. - HDFC Bank",
  "ICICI Bank Acct XX771 debited for Rs 2,000.00 on 10-Dec-26; ATM withdrawal. Avl Bal: Rs 9,876.12.",
  "Rs.350.00 spent on your Axis Bank Card ending 3302 at BIGBAZAAR on 09-12-2026. Not you? Call 1800 XXX.",
  "Dear Customer, INR 3,000.00 has been debited from your Kotak account XX6612 towards EMI on 05-Dec-2026.",
  "UPI: Rs 120.00 paid to Chai Point from A/c XX4521. UPI Ref 4388211156. Not you? Report at your bank.",
  "Aapke account XX4521 se Rs 800 debit hue hain UPI se. Agar aapne nahi kiya to bank ko call kare."]),
 ("bank_credit", 0, "genuine_bank", "en", [
  "Rs 45,000.00 credited to A/c XX4521 on 01-Dec-26 by NEFT from ACME PVT LTD SALARY. Avl Bal Rs 62,430.55. -SBI",
  "INR 5,000.00 is credited in your a/c XXXX8890 on 12/12/2026 through UPI from RAHUL. Ref 4399001122. HDFC Bank",
  "Your ICICI Bank Acct XX771 has been credited with Rs 1,250.00 on 11-Dec-26. Info: UPI/refund. Avl bal 11,126.12",
  "Interest of Rs 312.00 credited to your Savings A/c XX6612 for the quarter ended 30-Sep-2026. - Kotak Bank",
  "Dear Customer, your fixed deposit FD No XX2231 has matured. Rs 1,05,300 credited to your account. Thank you for banking with us."]),
 ("bank_info", 0, "genuine_bank", "en", [
  "Your SBI credit card statement for Nov-26 is generated. Total due Rs 8,420, min due Rs 420, due date 25-Dec-26. Pay via official app.",
  "HDFC Bank NetBanking: Your password was changed successfully. If this was not you, call the number on the back of your card.",
  "Dear Customer, your cheque no 004521 for Rs 7,500 has been cleared. Thanks, Axis Bank.",
  "Your debit card ending 3302 has been dispatched and will be delivered in 5-7 working days. Track in the bank app. - Axis Bank",
  "Reminder: your loan EMI of Rs 6,740 is due on 05-Jan-2027. Please keep sufficient balance in your account. - Bajaj Finserv",
  "Your KYC details are successfully updated. No further action is needed. - SBI",
  "Visit your nearest HDFC Bank branch with Aadhaar and PAN for periodic KYC update. Do not share documents on calls or links."]),
 ("otp_login", 0, "genuine_otp", "en", [
  "123456 is your OTP for login to Swiggy. Do not share it with anyone. Valid for 10 minutes.",
  "Use OTP 482913 to log in to your Paytm account. Never share your OTP with anyone.",
  "Your Amazon OTP is 561209. Don't share your OTP with anyone. Amazon will never call you to ask for it.",
  "<#> 7743 is your Zomato verification code. Do not share it with anyone.",
  "Your one time password for IRCTC login is 390421. It is valid for 10 minutes. IRCTC never asks for your password.",
  "Your Google verification code is G-884210",
  "WhatsApp code 553-901. You can also tap this link to verify your phone: v.whatsapp.com/553901"]),
 ("otp_txn", 0, "genuine_otp", "en", [
  "OTP for txn of Rs 1,499.00 at FLIPKART on your HDFC Bank Card ending 3302 is 774201. Valid for 5 min. Do not share with anyone.",
  "SBI: Your OTP for online transaction of INR 2,300 is 938112. Do not disclose it to anyone, including bank staff.",
  "ICICI Bank: OTP for adding beneficiary is 221904. If you did not request this, call customer care immediately.",
  "Kotak: Use 810234 as OTP for UPI registration. Do not share it. Valid for 3 min.",
  "Hdfc Bank OTP is 119384 for Rs 12,000 NEFT. Not requested by you? Call 1800 XXX."]),
 ("otp_other", 0, "genuine_otp", "en", [
  "UIDAI: Your OTP for Aadhaar authentication is 628301. Valid for 10 minutes. Do not share.",
  "Use 6401 as your Ola login OTP. Share only with the driver at pickup.",
  "Your Jio OTP is 905512. Valid for 5 minutes.",
  "Dear user, 331872 is the OTP for your Airtel Thanks app login. Do not share this with anyone.",
  "Your Myntra order delivery OTP is 4421. Share it with the delivery partner only.",
  "Your PhonePe verification code is 672105. Don't share it.",
  "Aapka OTP 559201 hai. Ise kisi ke saath share na kare."]),
 ("telecom_genuine", 0, "genuine_other", "en", [
  "Your Airtel prepaid recharge of Rs 299 is successful. Validity 28 days, 1.5GB/day. Thank you.",
  "Your Jio plan expires on 20-Dec. Recharge from MyJio app to continue services."]),
 ("delivery_genuine", 0, "genuine_other", "en", [
  "Your Swiggy order #44112 is out for delivery. Delivery partner Ramesh will reach in 10 mins.",
  "Your Amazon package will be delivered today by 8 PM. Track in the Amazon app.",
  "Your gas cylinder booking is confirmed. Delivery expected on 18-Dec. Indane."]),
 ("bills_travel_genuine", 0, "genuine_other", "en", [
  "Your electricity bill of Rs 1,420 for Nov is generated. Due date 28-Dec. Pay on the official MSEDCL website or app.",
  "Your IRCTC ticket PNR 4521369870 is confirmed. Train 12123, Dec 22, Coach B2, Seat 34.",
  "Your LIC premium of Rs 5,200 is due on 30-Dec. Pay via the LIC Digital app or at your branch.",
  "Dear Student, your exam hall ticket is available on the college portal. Exam starts 3 January."]),
 ("personal_en", 0, "genuine_other", "en", [
  "Hi, are we meeting at 7 for dinner? Mom is also coming.",
  "Mom, I reached the hostel safely. Will call you after dinner.",
  "Happy Birthday Rohan! Wishing you a great year ahead. Party at my place on Saturday.",
  "Team standup moved to 11 AM. Please join the Google Meet link shared in the calendar invite.",
  "Meeting at 4 pm cancelled. Will reschedule tomorrow.",
  "Appointment reminder: you have an appointment with Dr. Mehta tomorrow at 5:30 PM at City Clinic.",
  "Please pay the society maintenance of Rs 1,500 by 31st. Use the society GPay number we shared earlier."]),
 ("personal_hinglish", 0, "genuine_other", "hinglish", [
  "Bhai kal ka match dekhna hai kya? Main 8 baje aata hu tere ghar.",
  "Aaj office late tak rukna padega, khana mat banana. Main bahar se kha lunga.",
  "Kya tum meeting ke notes bhej sakte ho? Kal subah submit karna hai.",
  "Aapki Zomato delivery 5 minute me pahunch jayegi."]),
]

SCAM_URLS = [
 "http://sbi-kyc-update.xyz/login", "https://hdfc-netbanking.verify-secure.top/account/update",
 "http://103.45.221.9/sbi/login.php", "https://paytm-refund-support.top/claim?id=88213", "https://bit.ly/3kYcHd",
 "http://tinyurl.com/kyc-sbi-now", "https://uidai-aadhaar-link.in.net/verify", "https://incometax-refund.info/claim",
 "http://amzn-refund-help.cc/card", "https://icici-secure-login.online/netbanking", "http://axis-bank-kyc.site/update-pan",
 "https://phonepe-cashback-reward.click/collect", "http://pm-kisan-yojana.apk-download.top/PM-Kisan.apk",
 "https://parivahan-challan.top/pay", "https://flipkart-winner.top/claim-prize", "http://sbi.co.in.kyc-verify.xyz/login",
 "https://secure-hdfcbank.com.verify-account.ml/login", "https://mseb-bill-pay.cc/pay", "http://airtel-kyc-verify.cc/sim",
 "https://gpay-india-rewards.buzz/scan", "https://www.irctc-tatkal-booking.shop/login", "http://jio-lucky-draw.win/winner",
 "https://amazon-india.account-verify.xyz/signin", "https://netflix-india-free.top/offer",
 "http://login.paytm.com.secure-update.work/", "https://epfo-claim-status.online/uan",
 "https://india-post-redelivery.xyz/track?id=IN3342", "https://quickcash-loan.cc/apply",
]
BENIGN_URLS = [
 "https://www.sbi.co.in/web/personal-banking", "https://onlinesbi.sbi/", "https://www.hdfcbank.com/personal/pay/cards",
 "https://www.icicibank.com/personal-banking/insurance", "https://www.axisbank.com/",
 "https://www.npci.org.in/what-we-do/upi/product-overview", "https://uidai.gov.in/en/my-aadhaar",
 "https://www.incometax.gov.in/iec/foportal/", "https://www.irctc.co.in/nget/train-search",
 "https://www.flipkart.com/mobiles", "https://www.amazon.in/gp/help/customer/display.html", "https://paytm.com/recharge",
 "https://www.phonepe.com/", "https://www.mygov.in/", "https://pmkisan.gov.in/", "https://parivahan.gov.in/parivahan/",
 "https://www.indiapost.gov.in/", "https://www.delhivery.com/track", "https://www.swiggy.com/restaurants",
 "https://www.zomato.com/pune", "https://www.jio.com/selfcare/recharge/", "https://www.airtel.in/recharge-online",
 "https://en.wikipedia.org/wiki/Unified_Payments_Interface", "https://www.google.com/search?q=sbi+branch+near+me",
 "https://github.com/pallets/flask", "https://stackoverflow.com/questions/11227809", "https://www.naukri.com/data-scientist-jobs",
 "https://www.rbi.org.in/Scripts/FAQView.aspx?Id=140", "https://www.msedcl.in/", "https://www.lic.in/",
 "https://www.bseindia.com/", "https://www.nseindia.com/market-data/live-equity-market",
]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for fam, label, cat, lang, msgs in MSGS:
        for m in msgs:
            rows.append({"text": m, "label": label, "category": cat, "lang": lang, "family": fam})
    with open(OUT / "india_messages.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "category", "lang", "family"])
        w.writeheader(); w.writerows(rows)
    with open(OUT / "india_urls.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["url", "label"])
        for u in SCAM_URLS: w.writerow([u, 1])
        for u in BENIGN_URLS: w.writerow([u, 0])
    n1 = sum(r["label"] for r in rows)
    print(f"messages: {len(rows)} (scam {n1}, genuine {len(rows)-n1}); urls: {len(SCAM_URLS)+len(BENIGN_URLS)}")

if __name__ == "__main__":
    main()
