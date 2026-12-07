"""Safe local file system read/write helpers for CSV and JSON files."""

from __future__ import annotations

from pathlib import Path


class FileOperationError(OSError):
    """Raised with a clear user-facing message when file open/save fails."""


def read_text_file(raw_path: str, kind: str) -> str:
    """Read a UTF-8 (or UTF-8-BOM) text file from the local file system.

    Args:
        raw_path: File path entered by the user.
        kind: Human label such as ``"CSV"`` or ``"JSON"``.
    """
    cleaned = raw_path.strip()
    if not cleaned:
        raise FileOperationError(f"Please enter a {kind} file path before opening.")

    path = Path(cleaned).expanduser()
    if not path.exists():
        raise FileOperationError(f"{kind} file not found: {path}")
    if path.is_dir():
        raise FileOperationError(f"Path is a directory, expected a {kind} file: {path}")

    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise FileOperationError(f"Could not decode {kind} file as UTF-8: {path}") from exc
    except OSError as exc:
        raise FileOperationError(f"Failed to read {kind} file ({path}): {exc}") from exc


def write_text_file(raw_path: str, content: str, kind: str) -> Path:
    """Save non-empty text content to a local file path.

    Args:
        raw_path: Target file path entered by the user.
        content: Text content from the editor box.
        kind: Human label such as ``"CSV"`` or ``"JSON"``.
    """
    if not content or not content.strip():
        raise FileOperationError(f"Cannot save: the {kind} text box is empty.")

    cleaned = raw_path.strip()
    if not cleaned:
        raise FileOperationError(f"Please enter a {kind} file path before saving.")

    path = Path(cleaned).expanduser()
    if path.exists() and path.is_dir():
        raise FileOperationError(f"Cannot overwrite a directory: {path}")

    try:
        if path.parent and not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path
    except OSError as exc:
        raise FileOperationError(f"Failed to save {kind} file ({path}): {exc}") from exc
