import os
import time
from pathlib import Path
from datetime import datetime
import subprocess
from logger import Logger

NOTES_PATH = Path(r"C:\ALL_WORK\obsidian_notes\Life")
LOOP_DELAY = 5

# Setup logging
LOG_PATH = Path(os.getenv("TEMP")) / "notesync"
log = Logger(log_path=LOG_PATH)

class ConflictError(Exception): pass

def delay(): time.sleep(LOOP_DELAY)

def move_file(from_path, to_path):
    raise NotImplementedError()


def git(*args, check: bool = True, cwd: str = NOTES_PATH):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        log.info(f"Return code: {r.returncode}")
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r


def sync():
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
    while True:
        try:
            sync()
        except ConflictError as e:
            log.error(f"Stopping due to error - {e}")
            break
        except RuntimeError as e:
            log.warning(f"Sync failed and will be retried. Error - {e}")
        delay()


if __name__ == "__main__":
    main()
