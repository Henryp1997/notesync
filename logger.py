import sys
import logging
from pathlib import Path

class Logger():
    def __init__(
        self,
        log_path: str | Path,
        log_filename: str = "notesync",
        log_format: str = "%(asctime)s | %(levelname)s | %(message)s"
    ):
        self.log_path = log_path
        self.log_filename = log_filename
        if not self.log_filename.endswith(".log"):
            self.log_filename += ".log"
        self.log_file = self._create_log_file()
        self.log_format = log_format

        self.log = logging.getLogger(self.log_filename)
        self.log.setLevel(logging.INFO)
        formatter = logging.Formatter(self.log_format)

        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setLevel(logging.INFO)
        stdout_handler.setFormatter(formatter)
        self.log.addHandler(stdout_handler) # Output formatted log to terminal

        file_handler = logging.FileHandler(self.log_file)
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        self.log.addHandler(file_handler) # Output formatted log to file too


    def _create_log_file(self):
        if not self.log_path.exists():
            self.log_path.mkdir(parents=True)
        return Path(self.log_path) / Path(self.log_filename)

    
    def __getattribute__(self, attr, *args):
        log_methods = {"info", "warning", "error"}
        original_getattr = super().__getattribute__
        if attr in log_methods:
            return self.log.__getattribute__(attr, *args)
        if callable(attr):
            return original_getattr(attr)(*args)
        return original_getattr(attr)
