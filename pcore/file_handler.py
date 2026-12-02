"""
File handling: reading .pcore files, watching for changes, and output.

Uses watchdog for efficient file monitoring when available.
Falls back to polling if watchdog is not installed.
"""

import os
import re
import time
from dataclasses import dataclass, field
from enum import Enum

from pcore.context import Context
from pcore.errors import PcoreError

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    _HAS_WATCHDOG = True
except ImportError:
    _HAS_WATCHDOG = False


@dataclass
class PcoreFile:
    """Metadata for a registered .pcore file."""
    name: str
    path: str
    last_mod: float = 0.0


class UpdateMode(Enum):
    MANUAL = "manual"
    AUTO = "auto"
    ON_SAVE = "on_save"


class OutputMode(Enum):
    FILE = "file"
    PRINT = "print"


class _ChangeHandler(FileSystemEventHandler):
    """watchdog handler that triggers reload on file modification."""

    def __init__(self, handler: "FileHandler"):
        self._handler = handler

    def on_modified(self, event):
        if not event.is_directory:
            self._handler._on_file_changed(event.src_path)


class FileHandler:
    """
    Manages pcore files, watches for changes, and produces output.

    Usage:
        fh = FileHandler(output_path="output.txt")
        fh.register_file("./examples/test.pcore")
        fh.display_node = "out"
        fh.output_mode = OutputMode.PRINT
        fh.start()
    """

    def __init__(
        self,
        output_path: str = "pcore_output.txt",
        output_mode: OutputMode = OutputMode.FILE,
        update_mode: UpdateMode = UpdateMode.ON_SAVE,
    ):
        self.files: dict[str, PcoreFile] = {}
        self.ctx = Context()
        self.display_node: str | None = None
        self.output_mode = output_mode
        self.update_mode = update_mode
        self.output_path = output_path

    def register_file(self, path: str) -> None:
        """Register a .pcore file for parsing and watching."""
        if not os.path.isfile(path):
            raise FileNotFoundError(f"pcore file not found: {path}")
        file_name = os.path.basename(path)
        self.files[file_name] = PcoreFile(
            name=file_name,
            path=os.path.abspath(path),
            last_mod=os.path.getmtime(path),
        )

    def start(self, block: bool = True) -> None:
        """
        Parse all registered files, produce output, and watch for changes.

        Args:
            block: If True, run forever (with file watching).
                   If False, do a single parse+output and return.
        """
        self._parse_all()
        self._output()

        if not block:
            return

        if _HAS_WATCHDOG:
            self._start_watchdog()
        else:
            self._start_polling()

    def _on_file_changed(self, path: str) -> None:
        """Handle a file change event (from watchdog or polling)."""
        abs_path = os.path.abspath(path)
        pfile = self._find_file_by_path(abs_path)
        if pfile is None:
            return
        if self.update_mode == UpdateMode.MANUAL:
            return
        pfile.last_mod = os.path.getmtime(abs_path)
        self._reload()

    def _reload(self) -> None:
        """Re-parse all files and re-emit output."""
        try:
            self._parse_all()
            self.ctx.invalidate_cache()
            self._output()
        except PcoreError as e:
            self._output(str(e))
        except Exception as e:
            self._output(f"[pcore error] {type(e).__name__}: {e}")

    def _parse_all(self) -> None:
        """Parse all registered files into the context."""
        for pfile in self.files.values():
            pfile.last_mod = os.path.getmtime(pfile.path)
            with open(pfile.path, "r", encoding="utf-8") as f:
                self._parse_file(f.read())

    def _parse_file(self, text: str) -> None:
        """
        Parse a .pcore file's text content.

        Format:
            $$node_id$$
            content here $ref$ @var func(args)
            $$other_node$$
            more content
        """
        current_name: str | None = None
        current_lines: list[str] = []

        for line in text.splitlines():
            match = re.match(r"^\$\$(\w+)\$\$\s*$", line)
            if match:
                if current_name is not None:
                    self._register_parsed_node(current_name, current_lines)
                current_name = match.group(1)
                current_lines = []
            else:
                if current_name is not None:
                    # Unescape $$ to $
                    current_lines.append(line.replace("$$", "$"))

        if current_name is not None:
            self._register_parsed_node(current_name, current_lines)

    def _register_parsed_node(self, name: str, lines: list[str]) -> None:
        """Join lines and register as a node in the context."""
        content = "\n".join(lines).strip()
        if content:
            self.ctx.register_node(name, content)

    def _output(self, msg: str | None = None) -> None:
        """Write output to file or stdout."""
        if msg is not None:
            out = msg
        else:
            if self.display_node is None:
                raise PcoreError("No display node set. Use fh.display_node = 'node_id'")
            out = self.ctx.get_node_output(self.display_node)

        if self.output_mode == OutputMode.FILE:
            with open(self.output_path, "w", encoding="utf-8") as f:
                f.write(out)
        elif self.output_mode == OutputMode.PRINT:
            print(out)

    def _find_file_by_path(self, abs_path: str) -> PcoreFile | None:
        for pfile in self.files.values():
            if pfile.path == abs_path:
                return pfile
        return None

    def _start_watchdog(self) -> None:
        """Start watching files using watchdog."""
        observer = Observer()
        handler = _ChangeHandler(self)

        watched_dirs = set()
        for pfile in self.files.values():
            dir_path = os.path.dirname(pfile.path)
            if dir_path not in watched_dirs:
                observer.schedule(handler, dir_path, recursive=False)
                watched_dirs.add(dir_path)

        observer.start()
        print(f"[pcore] Watching {len(self.files)} file(s). Press Ctrl+C to stop.")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            observer.stop()
            observer.join()

    def _start_polling(self) -> None:
        """Fallback: poll file modification times every 500ms."""
        print(f"[pcore] Watching {len(self.files)} file(s) (polling mode). Press Ctrl+C to stop.")

        try:
            while True:
                for pfile in self.files.values():
                    current_mod = os.path.getmtime(pfile.path)
                    if current_mod != pfile.last_mod:
                        if self.update_mode != UpdateMode.MANUAL:
                            pfile.last_mod = current_mod
                            self._reload()
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass