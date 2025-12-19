"""Parse git diff output into structured data."""

import subprocess
import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class DiffLine:
    """A single line in a diff."""
    type: str  # 'context', 'added', 'removed', 'header'
    content: str
    old_line_no: int | None = None
    new_line_no: int | None = None


@dataclass
class DiffHunk:
    """A hunk (section) of changes in a file."""
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: list[DiffLine] = field(default_factory=list)


@dataclass
class FileDiff:
    """Diff for a single file."""
    path: str
    old_path: str | None = None
    status: str = "modified"  # 'added', 'modified', 'deleted', 'renamed'
    hunks: list[DiffHunk] = field(default_factory=list)
    is_binary: bool = False
    additions: int = 0
    deletions: int = 0


@dataclass
class DiffResult:
    """Complete diff result between two refs."""
    base_ref: str
    head_ref: str
    files: list[FileDiff] = field(default_factory=list)
    total_additions: int = 0
    total_deletions: int = 0


def run_git_command(args: list[str], cwd: Path | None = None) -> str:
    """Run a git command and return output."""
    result = subprocess.run(
        ["git"] + args,
        capture_output=True,
        text=True,
        cwd=cwd,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Git command failed: {result.stderr}")
    return result.stdout


def get_current_branch(cwd: Path | None = None) -> str:
    """Get the current branch name."""
    return run_git_command(["rev-parse", "--abbrev-ref", "HEAD"], cwd).strip()


def get_default_branch(cwd: Path | None = None) -> str:
    """Get the default branch (main or master)."""
    try:
        run_git_command(["rev-parse", "--verify", "main"], cwd)
        return "main"
    except RuntimeError:
        try:
            run_git_command(["rev-parse", "--verify", "master"], cwd)
            return "master"
        except RuntimeError:
            return "HEAD~1"


def get_merge_base(ref1: str, ref2: str, cwd: Path | None = None) -> str:
    """Get the merge base between two refs."""
    try:
        return run_git_command(["merge-base", ref1, ref2], cwd).strip()
    except RuntimeError:
        return ref1


def parse_hunk_header(line: str) -> tuple[int, int, int, int]:
    """Parse a @@ -old_start,old_count +new_start,new_count @@ line."""
    match = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
    if not match:
        return 1, 0, 1, 0

    old_start = int(match.group(1))
    old_count = int(match.group(2)) if match.group(2) else 1
    new_start = int(match.group(3))
    new_count = int(match.group(4)) if match.group(4) else 1

    return old_start, old_count, new_start, new_count


def parse_diff(diff_text: str, base_ref: str, head_ref: str) -> DiffResult:
    """Parse unified diff text into structured data."""
    result = DiffResult(base_ref=base_ref, head_ref=head_ref)

    if not diff_text.strip():
        return result

    current_file: FileDiff | None = None
    current_hunk: DiffHunk | None = None
    old_line_no = 0
    new_line_no = 0

    lines = diff_text.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i]

        # New file diff starts
        if line.startswith("diff --git"):
            if current_file:
                result.files.append(current_file)

            # Extract file path
            match = re.match(r"diff --git a/(.*) b/(.*)", line)
            if match:
                old_path = match.group(1)
                new_path = match.group(2)
                current_file = FileDiff(path=new_path, old_path=old_path)
            else:
                current_file = FileDiff(path="unknown")
            current_hunk = None
            i += 1
            continue

        # File status indicators
        if line.startswith("new file"):
            if current_file:
                current_file.status = "added"
            i += 1
            continue

        if line.startswith("deleted file"):
            if current_file:
                current_file.status = "deleted"
            i += 1
            continue

        if line.startswith("rename from"):
            if current_file:
                current_file.status = "renamed"
            i += 1
            continue

        if line.startswith("Binary files"):
            if current_file:
                current_file.is_binary = True
            i += 1
            continue

        # Skip index and --- +++ lines
        if line.startswith("index ") or line.startswith("---") or line.startswith("+++"):
            i += 1
            continue

        # Hunk header
        if line.startswith("@@"):
            old_start, old_count, new_start, new_count = parse_hunk_header(line)
            current_hunk = DiffHunk(
                old_start=old_start,
                old_count=old_count,
                new_start=new_start,
                new_count=new_count,
            )
            if current_file:
                current_file.hunks.append(current_hunk)
            old_line_no = old_start
            new_line_no = new_start

            # Add the hunk header as a header line
            current_hunk.lines.append(DiffLine(
                type="header",
                content=line,
            ))
            i += 1
            continue

        # Diff content lines
        if current_hunk and current_file:
            if line.startswith("+") and not line.startswith("+++"):
                current_hunk.lines.append(DiffLine(
                    type="added",
                    content=line[1:],
                    new_line_no=new_line_no,
                ))
                new_line_no += 1
                current_file.additions += 1
            elif line.startswith("-") and not line.startswith("---"):
                current_hunk.lines.append(DiffLine(
                    type="removed",
                    content=line[1:],
                    old_line_no=old_line_no,
                ))
                old_line_no += 1
                current_file.deletions += 1
            elif line.startswith(" ") or line == "":
                content = line[1:] if line.startswith(" ") else ""
                current_hunk.lines.append(DiffLine(
                    type="context",
                    content=content,
                    old_line_no=old_line_no,
                    new_line_no=new_line_no,
                ))
                old_line_no += 1
                new_line_no += 1

        i += 1

    # Add last file
    if current_file:
        result.files.append(current_file)

    # Calculate totals
    for file in result.files:
        result.total_additions += file.additions
        result.total_deletions += file.deletions

    return result


def get_diff(base_ref: str | None = None, head_ref: str = "HEAD", cwd: Path | None = None) -> DiffResult:
    """Get the diff between two refs."""
    if base_ref is None:
        base_ref = get_default_branch(cwd)

    # Get the merge base for accurate diff
    merge_base = get_merge_base(base_ref, head_ref, cwd)

    # Get the diff
    diff_text = run_git_command(["diff", merge_base, head_ref], cwd)

    return parse_diff(diff_text, base_ref, head_ref)
