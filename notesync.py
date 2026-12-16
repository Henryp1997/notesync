import os
import sys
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
STATUS_NLOOPS = cfg["STATUS_NLOOPS"]
LOG_FILENAME = cfg["LOG_FILENAME"]

# Setup logging
temp = os.getenv("TEMP")
if temp is None:
    temp = HERE
LOG_PATH = Path(temp) / LOG_FILENAME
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


def sync(loop_count: int, pull_only: bool = False):
    if not pull_only:
        if loop_count == STATUS_NLOOPS - 1:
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


def main(sync_once: bool, pull_once: bool):
    loop_count = 0
    while True:
        loop_count = loop_count % STATUS_NLOOPS
        try:
            sync(loop_count, pull_only=pull_once)
            if sync_once:
                log.info("Synced once. Exiting program")
                break
            if pull_once:
                log.info("Pulled once. Exiting program")
                break
        except ConflictError as e:
            log.error(f"Stopping due to error - {e}")
            break
        except RuntimeError as e:
            log.warning(f"Sync failed and will be retried. Error - {e}")
        loop_count += 1
        delay()


if __name__ == "__main__":
    sync_once = "--once" in sys.argv or "-o" in sys.argv
    pull_once = "--pull" in sys.argv or "-p" in sys.argv

    main(
        sync_once, pull_once
    )
