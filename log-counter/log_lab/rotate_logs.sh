#!/bin/bash
# Usage: ./rotate_logs.sh <logfile> [keep_days]
# Example: ./rotate_logs.sh fake_error.log 7

# Stop on errors, undefined variables, and failures inside pipes
set -euo pipefail

LOG_FILE="${1:?Usage: $0 <logfile> [keep_days]}"
KEEP_DAYS="${2:-7}"
ARCHIVE_DIR="$(dirname "$LOG_FILE")/archive"
STAMP="$(date +%Y%m%d-%H%M%S)"

# Make sure the log exists before touching anything
if [ ! -f "$LOG_FILE" ]; then
    echo "Log file not found: $LOG_FILE"
    exit 2
fi

mkdir -p "$ARCHIVE_DIR"

# 1. Copy the log into a compressed, timestamped archive
ARCHIVE="$ARCHIVE_DIR/$(basename "$LOG_FILE").$STAMP.gz"
gzip -c "$LOG_FILE" > "$ARCHIVE"

# 2. Empty the original file (the file stays, so writers keep working)
: > "$LOG_FILE"
echo "Rotated $LOG_FILE to $ARCHIVE"

# 3. Delete archives older than KEEP_DAYS days
find "$ARCHIVE_DIR" -name "*.gz" -type f -mtime +"$KEEP_DAYS" -print -delete