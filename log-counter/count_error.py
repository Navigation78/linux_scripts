import sys  # gives us access to command line arguments and exit codes


def count_errors(path):
    """Count how many lines in the file contain the word ERROR."""
    count = 0

    # "with" closes the file automatically when we are done
    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        # Reading line by line keeps memory use low, even for huge logs
        for line in log_file:
            if "ERROR" in line:
                count += 1

    return count


def main():
    # sys.argv[0] is the script name, sys.argv[1] is the first argument
    if len(sys.argv) != 2:
        print("Usage: python count_errors.py <logfile>")
        sys.exit(2)  # 2 means the script was used incorrectly

    path = sys.argv[1]

    try:
        total = count_errors(path)
    except FileNotFoundError:
        print(f"File not found: {path}")
        sys.exit(2)
    except PermissionError:
        # Common on a real server, for example reading /var/log without sudo
        print(f"Permission denied: {path}")
        sys.exit(2)

    print(f"{total} ERROR line(s) found in {path}")

    # Exit 1 if errors were found, 0 if the log is clean
    sys.exit(1 if total > 0 else 0)


# Only run main() when the file is executed directly
if __name__ == "__main__":
    main()