"""One command: get data -> train final models -> run all experiments."""
import subprocess
import sys

for cmd in ([sys.executable, "scripts/build_india_set.py"], [sys.executable, "scripts/download_data.py"],
            [sys.executable, "-m", "scamshield.train"], [sys.executable, "-m", "scamshield.evaluate"]):
    print("\n>>>", " ".join(cmd))
    if subprocess.call(cmd) != 0:
        sys.exit("step failed: " + " ".join(cmd))
print("\nDone. Now run:  streamlit run app.py")
