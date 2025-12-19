"""Utility functions for git-diff-viewer."""


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def truncate_path(path: str, max_length: int = 50) -> str:
    """Truncate long file paths with ellipsis."""
    if len(path) <= max_length:
        return path
    return "..." + path[-(max_length - 3):]
