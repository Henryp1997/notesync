# Notesync
Sync notes in a directory automatically during editing. Handles pulling and pushing changes with git. The service can be ran on multiple devices to allow cross-device note syncing

# How to use
Set in `config.yaml`:
- `NOTES_PATH`: directory containing your notes. Must be a valid git repository
- `LOOP_DELAY_S`: delay between attempting to add git changes in seconds
- `LOG_FILENAME`: .log file to be created in `%TEMP%/notesync/` to record errors and warnings

Run `notesync.py`.

At the moment notesync is just a Python script but updates will include the ability to run notesync as a tray application or background process.
