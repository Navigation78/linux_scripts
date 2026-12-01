import argparse
import json
import os
import re
import time
import urllib.request
from collections import deque
from datetime import datetime

# Lines at these levels count toward the alert threshold
BAD_RE = re.compile(r"\[(error|crit|alert|emerg)\]")


def follow(path):
    """Yield new lines as they are added to the file (like tail -f)."""
    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        log_file.seek(0, os.SEEK_END)  # start at the end, ignore old lines
        while True:
            line = log_file.readline()
            if line:
                yield line
            else:
                time.sleep(0.5)  # nothing new yet, wait briefly


def send_alert(message):
    """Print the alert, save it to a file, and post to Slack if configured."""
    stamped = f"{datetime.now():%Y-%m-%d %H:%M:%S} ALERT {message}"
    print(stamped)

    # Always keep a local record, even without Slack
    with open("alerts.log", "a", encoding="utf-8") as alert_file:
        alert_file.write(stamped + "\n")

    # The webhook URL comes from an environment variable, never from the code
    webhook = os.environ.get("SLACK_WEBHOOK_URL")
    if not webhook:
        return

    request = urllib.request.Request(
        webhook,
        data=json.dumps({"text": stamped}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(request, timeout=10)
    except Exception as problem:
        # A failed Slack post must not stop the watcher
        print(f"Slack post failed: {problem}")


def main():
    parser = argparse.ArgumentParser(
        description="Watch a log and alert on error bursts"
    )
    parser.add_argument("logfile")
    parser.add_argument(
        "--threshold", type=int, default=3, help="errors needed to alert"
    )
    parser.add_argument(
        "--window", type=int, default=60, help="seconds to count errors in"
    )
    parser.add_argument(
        "--cooldown", type=int, default=120, help="seconds between alerts"
    )
    args = parser.parse_args()

    recent = deque()  # timestamps of recent bad lines
    last_alert = 0.0  # when we last alerted

    print(f"Watching {args.logfile} (Ctrl+C to stop)")
    try:
        for line in follow(args.logfile):
            if not BAD_RE.search(line):
                continue

            now = time.time()
            recent.append(now)

            # Forget errors that fall outside the time window
            while recent and now - recent[0] > args.window:
                recent.popleft()

            # Alert only if the threshold is met and the cooldown has passed
            if len(recent) >= args.threshold and now - last_alert > args.cooldown:
                send_alert(f"{len(recent)} errors in the last {args.window}s")
                last_alert = now
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
