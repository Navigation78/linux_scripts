# Linux Scripts

Small scripts for working on a Linux server.

## Log counter

`log-counter/count_errors.py` counts the lines containing `ERROR` in a log file. It reads the file one line at a time, so it also works on very large logs.

### Requirements

- Python 3.6 or newer
- No extra packages needed

### Usage

```bash
python count_errors.py <logfile>
```

Try it on the practice log included in this repo:

```bash
cd log-counter
python count_errors.py sample.log
```

Expected output:

```
3 ERROR line(s) found in sample.log
```

`sample.log` has 8 lines, and exactly 3 of them are ERROR lines, so you can check the script against a known answer.

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | The log is clean (no ERROR lines) |
| 1 | At least one ERROR line was found |
| 2 | The script was used incorrectly, or the file was missing or unreadable |

This lets cron or a CI pipeline detect problems without reading the output.

### Notes

- The match is case sensitive, so `error` and `Error` are not counted.
- On a real server, some logs need `sudo` to read, for example `/var/log/nginx/error.log`.

