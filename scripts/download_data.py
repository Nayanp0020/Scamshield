"""Downloads the three public datasets into data/raw/ (skips files that already exist).
If a download fails (network / site moved), download the files by hand and copy them into data/raw/ :
  SMSSpamCollection                      https://archive.ics.uci.edu/dataset/228/sms+spam+collection
  PhiUSIIL_Phishing_URL_Dataset.csv      https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset
  tranco_Q2ZV4.csv                       https://tranco-list.eu/list/Q2ZV4/1000000  (any Tranco list works: columns rank,domain)
"""
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (ScamShield data downloader)"}


def get(url):
    print("downloading", url)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def from_zip(url, member, out):
    z = zipfile.ZipFile(io.BytesIO(get(url)))
    name = next(n for n in z.namelist() if n.endswith(member))
    (RAW / out).write_bytes(z.read(name))


def main():
    jobs = [
        ("SMSSpamCollection", lambda: from_zip("https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip", "SMSSpamCollection", "SMSSpamCollection")),
        ("PhiUSIIL_Phishing_URL_Dataset.csv", lambda: from_zip("https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip", "PhiUSIIL_Phishing_URL_Dataset.csv", "PhiUSIIL_Phishing_URL_Dataset.csv")),
        ("tranco_Q2ZV4.csv", lambda: (RAW / "tranco_Q2ZV4.csv").write_bytes(get("https://tranco-list.eu/download/Q2ZV4/1000000"))),
    ]
    ok = True
    for name, fn in jobs:
        if (RAW / name).exists():
            print("already have", name); continue
        try:
            fn()
        except Exception as e:  # noqa
            ok = False
            print(f"FAILED {name}: {e}\n  -> download it manually, see the top of this file")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
