# Backup Script

A Bash script that compresses a folder into a timestamped `.tar.gz` archive, verifies it, deletes backups older than a retention period, logs every run, and alerts on failure. Tested on Ubuntu Server (VirtualBox VM).

## What it does

1. Validates the inputs (source folder exists, retention is a number).
2. Compresses the folder into a `.partial` file first, so a half finished archive never looks like a good backup.
3. Verifies the archive can be read back, then renames it to its final name.
4. Deletes this folder's archives older than the retention period.
5. Writes every step to `backup.log`.
6. On failure, logs an ERROR, posts to Slack if a webhook is configured, and exits with code 1.

## Usage

```bash
# Arguments: source folder, backup folder, days to keep
./backup.sh [source_dir] [backup_dir] [keep_days]

# Defaults: ~/test-data, ~/backups, 7
./backup.sh
./backup.sh /etc/nginx ~/backups 14
```

Archives are named `<folder>-YYYYMMDD-HHMMSS.tar.gz`, for example `test-data-20261201-222914.tar.gz`.

| Exit code | Meaning |
|-----------|---------|
| 0 | Backup created and verified |
| 1 | Missing source folder, bad retention value, or tar failure |

## Setup on the server

```bash
# Create the folder and copy the script (from Windows, note the colon)
mkdir -p ~/scripts
scp -P 2222 backup.sh jules-ubuntu@127.0.0.1:~/scripts/

# On the server: remove Windows line endings and make it executable
sed -i 's/\r$//' ~/scripts/backup.sh
chmod +x ~/scripts/backup.sh

# Create practice data
mkdir -p ~/test-data/notes
echo "config v1" > ~/test-data/app.conf
echo "hello" > ~/test-data/notes/todo.txt
```

## Testing

```bash
# 1. Normal run: an archive and backup.log appear in ~/backups
./backup.sh
ls -lh ~/backups
tar -tzf ~/backups/test-data-*.tar.gz

# 2. Retention: fake an old backup, run again, it should be deleted
touch -d "10 days ago" ~/backups/test-data-20200101-000000.tar.gz
./backup.sh

# 3. Failure: a missing folder logs an ERROR and exits with 1
./backup.sh ~/does-not-exist; echo $?

# 4. Restore: extract and compare with the original
mkdir -p /tmp/restore-test
tar -xzf "$(ls -t ~/backups/test-data-*.tar.gz | head -1)" -C /tmp/restore-test
diff -r ~/test-data /tmp/restore-test/test-data && echo "Restore matches"
```

## Scheduling with cron

```bash
crontab -e
```

```
# Every day at 02:30 (server time, which is UTC on my server)
30 2 * * * /home/jules-ubuntu/scripts/backup.sh >> /home/jules-ubuntu/backups/cron.log 2>&1
```

Cron has a minimal environment, so the line uses full paths and logs its output. The script loads the Slack webhook from `~/log-lab/.env` itself, because cron does not read shell settings.

## Slack alerts (optional)

If `SLACK_WEBHOOK_URL` is defined in `~/log-lab/.env`, a failed backup posts a message to Slack. Without it, failures are still written to `backup.log`. The `.env` file is never committed.

## Recovery targets

- **RPO:** up to 24 hours with a nightly backup.
- **RTO:** the time to copy an archive back and extract it, measured in the restore test.

## Limitations

- Backups are stored on the same server, so a disk or VM failure would lose them. Production setups copy archives to another machine or cloud storage (`rsync`, `scp`, or S3).
- `-mtime +7` matches files older than 7 full days, so about 8 days of backups are kept.
- Backing up root owned folders such as `/etc/nginx` needs `sudo`.

## Problems I ran into

| Problem | Cause | Fix |
|---------|-------|-----|
| `No such file or directory` for `backup.sh` | Trailing space in the filename (`'backup.sh '`) typed in nano's save prompt | `mv 'backup.sh ' backup.sh` |
| `bad interpreter` | Windows line endings | `sed -i 's/\r$//' backup.sh` |
| Cron runs at an unexpected time | Server clock is UTC | Schedule using the server timezone |