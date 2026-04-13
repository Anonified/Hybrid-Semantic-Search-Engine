"""file monitoring using watchdog
"""
from __future__ import annotations
import threading
from pathlib import Path
from typing import Callable, Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.utils import get_logger

logger = get_logger(__name__)


class _ChangeHandler:
    def __init__(self, on_change: Callable[[str, str], None]):
        self.on_change = on_change

    def dispatch(self, event):
        if event.is_directory:
            return
        path = getattr(event, "src_path", None) or getattr(event, "dest_path", None)
        if path:
            self.on_change(event.event_type, path)


class FilesystemWatcher:
    def __init__(self, root_dir: str, on_change: Callable[[str, str], None]):
        self.root_dir = root_dir
        self.on_change = on_change
        self._observer: Optional[object] = None
        self._thread: Optional[threading.Thread] = None

    def start(self):
        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler

            class _Handler(FileSystemEventHandler):
                def __init__(self, cb):
                    self._cb = cb

                def on_created(self, event):
                    if not event.is_directory:
                        self._cb("created", event.src_path)

                def on_modified(self, event):
                    if not event.is_directory:
                        self._cb("modified", event.src_path)

                def on_deleted(self, event):
                    if not event.is_directory:
                        self._cb("deleted", event.src_path)

                def on_moved(self, event):
                    if not event.is_directory:
                        self._cb("deleted", event.src_path)
                        self._cb("created", event.dest_path)

            self._observer = Observer()
            self._observer.schedule(_Handler(self.on_change), self.root_dir, recursive=True)
            self._observer.start()
            logger.info(f"Watching: {self.root_dir}")
        except ImportError:
            logger.warning("watchdog not installed, filesystem monitoring disabled.")

    def stop(self):
        if self._observer:
            self._observer.stop()
            self._observer.join()
            logger.info("Filesystem watcher stopped.")
