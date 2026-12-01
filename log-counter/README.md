# Linux Scripts

A collection of small Python and Bash scripts for working with logs on a Linux server. I built and tested them on an Ubuntu server running nginx in a VirtualBox VM, and I wrote them to learn how log analysis, alerting, rotation, and reporting work.

## Repo layout

```
linux-scripts/
  README.md
  backup/                 backup script (work in progress)
  log-counter/
    count_errors.py       simple ERROR line counter
    sample.log            8 line practice log with exactly 3 ERROR lines
    log_lab/
      generate_logs.py    creates fake nginx style log lines
      log_analyze.py      summarizes a log
      log_watch.py        follows a log and alerts on error bursts
      rotate_logs.sh      archives and empties a log
      daily_report.sh     saves a daily summary report
      .gitignore          keeps .env out of git
```

The secrets file `.env` is never committed.

## Requirements

- Python 3.6 or newer (standard library only, no `pip install` needed)
- Bash (Ubuntu or Git Bash)
- Optional: a Slack incoming webhook for alerts

## 1. Log counter

`log-counter/count_errors.py` counts lines containing `ERROR` in a log file. It reads one line at a time, so it works on very large files.

```bash
cd log-counter
python count_errors.py sample.log
# 3 ERROR line(s) found in sample.log
```

| Exit code | Meaning |
|-----------|---------|
| 0 | No ERROR lines |
| 1 | At least one ERROR line |
| 2 | Wrong usage, or the file is missing or unreadable |

The match is case sensitive.

## 2. Log lab

The scripts in `log-counter/log_lab/` work on nginx style error log lines:

```
2026/11/29 10:01:12 [error] 1234#1234: *5 connect() failed (111: Connection refused) while connecting to upstream
```

My real nginx error log only contained `[notice]` lines, so I generate fake errors instead. The lab scripts only ever touch a practice file such as `fake_error.log`, never `/var/log/nginx/`.

### generate_logs.py

Appends fake info, warn, error, and crit lines to a file.

```bash
# Arguments: file, number of lines, seconds between lines
python3 generate_logs.py fake_error.log 20
python3 generate_logs.py fake_error.log 30 1   # one line per second, for testing the watcher
```

### log_analyze.py

Prints lines per level and the most common error messages.

```bash
python3 log_analyze.py fake_error.log
python3 log_analyze.py fake_error.log --since 1h --top 3
```

`--since` accepts a number plus `m`, `h`, or `d`. The exit code is 1 when any `error` or `crit` line is found, otherwise 0.

### log_watch.py

Follows a log like `tail -f` and raises an alert when errors pass a threshold inside a time window.

```bash
# Terminal 1: start the watcher
python3 log_watch.py fake_error.log --threshold 3 --window 30

# Terminal 2: feed it lines
python3 generate_logs.py fake_error.log 30 1
```

| Option | Default | Meaning |
|--------|---------|---------|
| `--threshold` | 3 | Errors needed to alert |
| `--window` | 60 | Seconds in which errors are counted |
| `--cooldown` | 120 | Minimum seconds between alerts |

Every alert is printed, saved to `alerts.log`, and posted to Slack if `SLACK_WEBHOOK_URL` is set.

### daily_report.sh

Runs the analyzer over the last 24 hours and saves a dated report in `reports/`.

```bash
./daily_report.sh fake_error.log
cat reports/report-*.txt
```

### rotate_logs.sh

Compresses the log into `archive/` with a timestamp, empties the original, and deletes archives older than the retention period.

```bash
./rotate_logs.sh fake_error.log 7
```

The report must run before the rotation, because rotation empties the log. If the watcher is running during a rotation, restart it. On production servers I would use `logrotate` instead.

### How the scripts fit together

| Script | When it runs |
|--------|--------------|
| `generate_logs.py` | Lab only, stands in for nginx |
| `log_analyze.py` | On demand |
| `log_watch.py` | Continuously in the background |
| `daily_report.sh` | Scheduled, once a day |
| `rotate_logs.sh` | Scheduled, after the report |

## Setting up the server

### Reaching the VM from Windows

My server is an Ubuntu VM in VirtualBox using NAT networking. The VM address `10.0.2.15` is only visible inside the VM, so connecting to it from Windows timed out.

The fix was a port forwarding rule in VirtualBox (VM Settings, Network, Adapter 1, Advanced, Port Forwarding):

| Name | Protocol | Host IP | Host Port | Guest IP | Guest Port |
|------|----------|---------|-----------|----------|------------|
| ssh | TCP | 127.0.0.1 | 2222 | 10.0.2.15 | 22 |

Now port 2222 on my laptop leads to SSH inside the VM. The address is `127.0.0.1`, not `10.0.2.15`:

```bash
# Log in (lowercase -p for ssh)
ssh -p 2222 your_username@127.0.0.1

# Copy files (capital -P for scp, and note the colon after the address)
scp -P 2222 generate_logs.py log_analyze.py log_watch.py rotate_logs.sh daily_report.sh your_username@127.0.0.1:~/log-lab/
```

SSH must be running on the server:

```bash
sudo systemctl status ssh --no-pager
```

### Windows line endings

Files written on Windows can carry hidden carriage returns that break shell scripts (`bad interpreter` errors). After copying, run this on the server:

```bash
sed -i 's/\r$//' rotate_logs.sh daily_report.sh
chmod +x rotate_logs.sh daily_report.sh
```

## Slack alerts (optional)

Without Slack, alerts still print to the terminal and are saved to `alerts.log`.

1. Create an app at `https://api.slack.com/apps` and add the `incoming-webhook` scope.
2. Open **Incoming Webhooks**, switch it On, and click **Add New Webhook to Workspace**.
3. Choose a channel and copy the webhook URL from the bottom of that page.
4. Put the URL in a local file named `.env`:

   ```
   export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/XXX/YYY/ZZZ"
   ```

5. Copy it to the server, lock it down, and load it:

   ```bash
   scp -P 2222 .env your_username@127.0.0.1:~/log-lab/
   # then on the server:
   chmod 600 .env
   source .env
   ```

6. Test it:

   ```bash
   curl -s -X POST -H "Content-Type: application/json" \
     --data '{"text": "Test alert from my Ubuntu server"}' \
     "$SLACK_WEBHOOK_URL"
   ```

Security notes:

- `.env` is listed in `.gitignore` and must never be committed.
- The webhook URL is read from an environment variable, never written in the code.
- `source .env` only lasts for the current terminal session. Cron jobs need the variable loaded explicitly.

## Problems I ran into

| Problem | Cause | Fix |
|---------|-------|-----|
| `Connection timed out` to `10.0.2.15` | NAT address is not reachable from Windows | Port forwarding rule, then use `127.0.0.1` with port 2222 |
| `Connection refused` on `127.0.0.1:22` | That is the laptop itself, not the server | Use the forwarded port 2222 |
| `bad interpreter` on `.sh` files | Windows line endings | `sed -i 's/\r$//' file.sh` |
| `.env` not found on the server | Hidden file, or copied to the wrong folder | `ls -la` to see dotfiles, check the `scp` target |
| A file named `user@host` appeared locally | `scp` command had no `:` after the address | Delete it and add the colon |
| `invalid option` from `hostname` and `sed` | `-l` typed instead of `-I`, `-1` instead of `-i` | Copy and paste commands |

## What I learned

- Counting errors is the starting point. Grouping by message, filtering by time, and alerting on thresholds is where logs become useful.
- A monitor or script should handle failures explicitly and return exit codes so cron or CI can react.
- Secrets belong in environment variables or protected files, never in the code or in git.

## Next steps

- Backup script with timestamps and retention, scheduled with cron
- Cron schedule for the daily report and rotation
- Point the analyzer at the real nginx access log