"""Build downloadable, single-suggestion previews against the analyzed source."""
import ast
import re
import textwrap
from pathlib import Path


def _usable_suggestion(issue):
    """Keep illustrative provider output available for copying only."""
    provider = (getattr(issue, "ai_provider", "") or "").lower()
    if any(label in provider for label in ("offline", "illustrative", "unknown source")):
        return None
    suggestion = (issue.ai_refactored_code or "").strip()
    return re.sub(r"^```(?:python|java)?\s*\n|\n```$", "", suggestion)


def _validate_preview(preview, filename):
    if filename.endswith(".py"):
        try:
            ast.parse(textwrap.dedent(preview))
        except (SyntaxError, ValueError):
            return None
    return preview


def replacement_preview(source, issue, filename):
    """Return a complete preview only when the original range matches exactly."""
    suggestion = _usable_suggestion(issue)
    lines = source.splitlines(keepends=True)
    start, end = issue.start_line - 1, issue.end_line
    if not suggestion or not (0 <= start < end <= len(lines)):
        return None
    original = "".join(lines[start:end])
    if not issue.code_snippet or original.strip().replace("\r\n", "\n") != issue.code_snippet.strip().replace("\r\n", "\n"):
        return None
    newline = "\r\n" if "\r\n" in source else "\n"
    indent = re.match(r"[ \t]*", lines[start]).group()
    replacement = textwrap.indent(textwrap.dedent(suggestion), indent).replace("\r\n", "\n")
    replacement = replacement.replace("\n", newline)
    if original.endswith(("\r", "\n")):
        replacement += newline
    preview = "".join(lines[:start]) + replacement + "".join(lines[end:])
    return _validate_preview(preview, filename)


def attach_file_previews(issues, repo_root):
    root = Path(repo_root).resolve()
    for issue in issues:
        if not issue.ai_refactored_code:
            continue
        target = (root / issue.file_path).resolve()
        if not target.is_relative_to(root) or target.suffix not in {".py", ".java"}:
            continue
        try:
            if target.stat().st_size > 1024 * 1024:
                continue
            with target.open(encoding="utf-8-sig", newline="") as source:
                issue.refactored_file = replacement_preview(source.read(), issue, target.name)
        except (OSError, UnicodeError):
            continue
