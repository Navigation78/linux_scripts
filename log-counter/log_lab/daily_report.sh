#!/bin/bash
# Usage: ./daily_report.sh <logfile>
# Example: ./daily_report.sh fake_error.log

set -euo pipefail

LOG_FILE="${1:?Usage: $0 <logfile>}"

# Find the folder this script lives in, so cron can run it from anywhere
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPORT_DIR="$SCRIPT_DIR/reports"
REPORT="$REPORT_DIR/report-$(date +%Y-%m-%d).txt"

mkdir -p "$REPORT_DIR"

# Write a header, then the analyzer output
{
    echo "Daily log report for $LOG_FILE"
    echo "Generated: $(date)"
    echo "----------------------------------------"
} > "$REPORT"

# The analyzer exits 1 when it finds errors, which is expected here,
# so "|| true" stops set -e from aborting the script
python3 "$SCRIPT_DIR/log_analyze.py" "$LOG_FILE" --since 24h >> "$REPORT" || true

echo "Report saved to $REPORT"

# Optional: tell Slack the report is ready (only if the webhook is set)
if [ -n "${SLACK_WEBHOOK_URL:-}" ]; then
    curl -s -X POST -H "Content-Type: application/json" \
        --data "{\"text\": \"Daily log report saved: $REPORT\"}" \
        "$SLACK_WEBHOOK_URL" > /dev/null
fi