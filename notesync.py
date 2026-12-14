import os
import time
from pathlib import Path
from datetime import datetime
import subprocess
import yaml
from logger import Logger
HERE = Path(__file__).parent

with open(HERE / "config.yaml", "r") as f:
    cfg = yaml.safe_load(f)

NOTES_PATH = Path(cfg["NOTES_PATH"])
LOOP_DELAY_S = cfg["LOOP_DELAY_S"]
LOG_FILENAME = cfg["LOG_FILENAME"]

# Setup logging
LOG_PATH = Path(os.getenv("TEMP")) / LOG_FILENAME
log = Logger(log_path=LOG_PATH, log_filename=LOG_FILENAME)

class ConflictError(Exception): pass

def delay(): time.sleep(LOOP_DELAY_S)

def move_file(from_path, to_path):
    raise NotImplementedError()


def git(*args, check: bool = True, cwd: str = NOTES_PATH):
    r = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) # 0 as fallback for Linux
    )
    if check and r.returncode != 0:
        log.info(f"Return code: {r.returncode}")
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r


def sync(loop_count: int, status_nloops: int):
    if loop_count == status_nloops - 1:
        log.info("Notesync status: still running")

    status = git("status", "--porcelain").stdout.strip()
    if not status:
        # Git status is empty if no changes, when using --porcelain
        return

    log.info("Adding commit")
    git("add", "-A")
    git("commit", "-m", f"auto {datetime.now():%Y-%m-%dT%H:%M:%S}")
    log.info("Commit successful")

    pull = git("pull", "--rebase", check=False)
    if pull.returncode != 0: # Pull failed
        if (NOTES_PATH / ".git" / "rebase-merge").exists() or (NOTES_PATH / ".git" / "rebase-apply").exists():
            # Pull began but failed because of a conflict
            git("rebase", "--abort", check=False)
            raise ConflictError("Pull failed, needs manual resolution")

        raise RuntimeError(f"Pull failed {pull.stderr.strip()}")

    git("push")


def main():
    loop_count = 0
    status_nloops = 10 # Update log with alive status for every nth pass through the loop
    while True:
        loop_count = loop_count % status_nloops
        try:
            sync(loop_count, status_nloops)
            loop_count += 1
        except ConflictError as e:
            log.error(f"Stopping due to error - {e}")
            break
        except RuntimeError as e:
            log.warning(f"Sync failed and will be retried. Error - {e}")
        delay()


if __name__ == "__main__":
    main()
