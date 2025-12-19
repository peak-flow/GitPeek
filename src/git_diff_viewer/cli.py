"""CLI entry point for git-diff-viewer."""

import argparse
import sys
import webbrowser
import tempfile
from pathlib import Path

from .diff_parser import get_diff, get_current_branch, get_default_branch
from .html_generator import generate_html


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Generate a Bitbucket-style HTML diff view for git branches",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  git-diff-view                    # Compare current branch to main/master
  git-diff-view -b develop         # Compare current branch to develop
  git-diff-view -b main -h feature # Compare feature branch to main
  git-diff-view -o diff.html       # Save to specific file
        """,
    )
    parser.add_argument(
        "-b", "--base",
        help="Base branch to compare against (default: main or master)",
        default=None,
    )
    parser.add_argument(
        "-t", "--target",
        help="Target branch/ref to compare (default: HEAD)",
        default="HEAD",
    )
    parser.add_argument(
        "-o", "--output",
        help="Output HTML file path (default: temp file)",
        default=None,
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Don't open the browser automatically",
    )
    parser.add_argument(
        "-d", "--directory",
        help="Git repository directory (default: current directory)",
        default=None,
    )

    args = parser.parse_args()

    # Determine working directory
    cwd = Path(args.directory) if args.directory else Path.cwd()

    try:
        # Get branch info
        current = get_current_branch(cwd)
        base = args.base or get_default_branch(cwd)
        target = args.target

        print(f"Comparing {base}...{target if target != 'HEAD' else current}")

        # Get diff
        diff = get_diff(base, target, cwd)

        # Generate HTML
        title = f"Diff: {base}...{current if target == 'HEAD' else target}"
        html_content = generate_html(diff, title)

        # Write to file
        if args.output:
            output_path = Path(args.output)
        else:
            # Use temp file
            temp_dir = Path(tempfile.gettempdir())
            output_path = temp_dir / "git-diff-view.html"

        output_path.write_text(html_content)
        print(f"Generated: {output_path}")

        # Summary
        if diff.files:
            print(f"Files changed: {len(diff.files)}")
            print(f"Additions: +{diff.total_additions}")
            print(f"Deletions: -{diff.total_deletions}")
        else:
            print("No changes found between branches.")

        # Open in browser
        if not args.no_open:
            webbrowser.open(f"file://{output_path.absolute()}")

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
