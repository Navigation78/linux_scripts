import argparse
import re
import sys
from collections import Counter
from datetime import datetime, timedelta

# Matches nginx error lines such as:
# 2026/11/29 10:01:12 [error] 1234#1234: *5 connect() failed ...
LINE_RE = re.compile(
    r"^(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}) \[(\w+)\] \d+#\d+: (?:\*\d+ )?(.*)$"
)


def parse_since(text):
    """Turn '30m', '2h' or '1d' into a timedelta."""
    units = {"m": "minutes", "h": "hours", "d": "days"}
    try:
        return timedelta(**{units[text[-1]]: int(text[:-1])})
    except (KeyError, ValueError):
        raise argparse.ArgumentTypeError("use a number plus m, h or d, e.g. 30m")


def analyze(path, since):
    """Count lines per level and group error messages."""
    levels = Counter()
    errors = Counter()
    cutoff = datetime.now() - since if since else None

    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            match = LINE_RE.match(line.strip())
            if not match:
                continue  # skip lines in other formats

            stamp, level, message = match.groups()

            # Skip lines older than the cutoff when --since is used
            if cutoff and datetime.strptime(stamp, "%Y/%m/%d %H:%M:%S") < cutoff:
                continue

            levels[level] += 1
            if level in ("error", "crit"):
                errors[message] += 1

    return levels, errors


def main():
    parser = argparse.ArgumentParser(description="Summarize an nginx error log")
    parser.add_argument("logfile")
    parser.add_argument(
        "--since", type=parse_since, help="only look back this far, e.g. 1h"
    )
    parser.add_argument(
        "--top", type=int, default=5, help="how many top errors to show"
    )
    args = parser.parse_args()

    try:
        levels, errors = analyze(args.logfile, args.since)
    except (FileNotFoundError, PermissionError) as problem:
        print(f"Cannot read log: {problem}")
        sys.exit(2)

    print("Lines per level:")
    for level, count in levels.most_common():
        print(f"  {level}: {count}")

    print("Top errors:")
    for message, count in errors.most_common(args.top):
        print(f"  {count}x {message}")

    # Exit 1 if any error or crit line was found, so cron or CI can react
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
