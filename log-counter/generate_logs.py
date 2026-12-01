import random
import sys
import time
from datetime import datetime

# Example messages for each nginx log level
MESSAGES = {
    "info": ["client closed connection while waiting for request"],
    "warn": [
        "upstream server temporarily disabled",
        "an upstream response is buffered to a temporary file",
    ],
    "error": [
        "connect() failed (111: Connection refused) while connecting to upstream",
        "upstream timed out (110: Connection timed out) while reading response header",
        'open() "/var/www/html/missing.png" failed (2: No such file or directory)',
    ],
    "crit": ["SSL_do_handshake() failed"],
}

# Repeating a level makes it more likely to be picked
LEVELS = ["info"] * 5 + ["warn"] * 3 + ["error"] * 4 + ["crit"]


def make_line():
    """Build one fake line in the nginx error log format."""
    level = random.choice(LEVELS)
    message = random.choice(MESSAGES[level])
    stamp = datetime.now().strftime("%Y/%m/%d %H:%M:%S")
    # 1234#1234 is process id#thread id, *N is the connection number
    return f"{stamp} [{level}] 1234#1234: *{random.randint(1, 999)} {message}"


def main():
    # Optional arguments: file path, number of lines, seconds between lines
    path = sys.argv[1] if len(sys.argv) > 1 else "error.log"
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    delay = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0

    # "a" appends, so running it again adds to the file instead of replacing it
    with open(path, "a", encoding="utf-8") as log_file:
        for _ in range(count):
            log_file.write(make_line() + "\n")
            log_file.flush()  # write to disk immediately so a watcher sees it
            time.sleep(delay)

    print(f"Wrote {count} line(s) to {path}")


if __name__ == "__main__":
    main()
