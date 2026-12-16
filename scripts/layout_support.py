"""Shared input, text and output contracts for the HTML publishers."""

import hashlib
import json
import os
import re
import shutil
from contextlib import ExitStack
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory


# Keep decimals and numeric series such as 2025、2026 intact at line start.
ORDERED_PREFIX = re.compile(r"^(\d+)(?:\)|[.、](?!\d))\s*")
_LINK_OR_CODE = re.compile(
    r"`[^`\n]+`|(?<!!)\[([^\]\n]+)\]\((https?://(?:[^()\s<>\x00]|\([^()\s<>\x00]*\))+)\)",
    re.I,
)


def render_links(text, render_text, render_link):
    """Keep URLs out of emphasis and punctuation processing, including in tables."""
    if "](" not in text:
        return render_text(text)
    links = []

    def protect(match):
        if match[1] is None:
            return match[0]  # Literal Markdown in code.
        links.append(render_link(render_text(match[1]), match[2]))
        return f"\x00url{len(links) - 1}\x00"

    rendered = render_text(_LINK_OR_CODE.sub(protect, text))
    return re.sub(r"\x00url(\d+)\x00", lambda match: links[int(match[1])], rendered)


def render_with_code(text, render_text, render_code):
    """Protect literals from Markdown and punctuation while formatting around them."""
    if "`" not in text:
        return render_text(text)
    parts = re.split(r"`([^`]+)`", text)
    # NUL is not valid manuscript text. Numbered markers survive HTML escaping.
    masked = "".join(f"\x00{i}\x00" if i % 2 else part for i, part in enumerate(parts))
    return re.sub(r"\x00(\d+)\x00", lambda m: render_code(parts[int(m[1])]), render_text(masked))


def render_template(template, **values):
    """Expand template slots once. Manuscript text can itself contain field names."""
    return re.sub(r"__([A-Z0-9_]+?)__", lambda m: values[m[1]], template)


def split_table_row(line):
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith(r"\|"):
        text = text[:-1]
    return [cell.strip().replace(r"\|", "|") for cell in re.split(r"(?<!\\)\|", text)]


def confirmed_value(task_state, key):
    """Read a field only after validate_task_intake has accepted the file."""
    state = json.loads(Path(task_state).read_text(encoding="utf-8"))
    return str(state[key]["value"]).strip()


def source_digest(text):
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def read_manuscript(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    if not re.sub(r"\A\s*#[ \t]+[^\n]*", "", text).strip() or "\x00" in text:
        raise ValueError("请提供含正文的 UTF-8 文本")
    return text


def write_layout(inputs, outputs):
    """Check every destination and stage the entire pair before replacing either file."""
    protected = [Path(path) for path in inputs]
    staged = []
    with ExitStack() as stack:
        for path, text in outputs:
            dest = Path(path)
            if dest.is_symlink() or (dest.exists() and not dest.is_file()):
                raise ValueError(f"输出路径必须是普通文件：{dest}")
            for other in protected:
                if dest.resolve() == other.resolve() or (dest.exists() and other.exists() and dest.samefile(other)):
                    raise ValueError(f"排版输出不能覆盖原稿、任务状态或另一份输出：{dest}")
            protected.append(dest)
            directory = stack.enter_context(TemporaryDirectory(dir=dest.parent))
            tmp = Path(directory) / dest.name
            tmp.write_text(text, encoding="utf-8")
            if dest.exists():
                tmp.chmod(dest.stat().st_mode & 0o777)
            staged.append((tmp, dest))
        # Preserve each replaced file until its partner has also been installed.
        # Backups live outside the staging directories so a failed rollback can
        # leave a recoverable copy. The last rename needs no backup of its own.
        installed = []
        backups = set()
        try:
            for index, (tmp, dest) in enumerate(staged):
                backup = None
                if index < len(staged) - 1 and dest.exists():
                    with NamedTemporaryFile(dir=dest.parent, prefix=".layout-", delete=False) as saved:
                        backup = Path(saved.name)
                    backups.add(backup)
                    shutil.copy2(dest, backup)
                tmp.replace(dest)
                installed.append((dest, backup))
        except OSError:
            for dest, backup in reversed(installed):
                if backup is None:
                    dest.unlink(missing_ok=True)
                else:
                    backups.remove(backup)
                    try:
                        os.replace(backup, dest)
                    except OSError as error:
                        raise OSError(f"无法恢复 {dest}，原件保存在 {backup}") from error
            raise
        finally:
            for backup in backups:
                backup.unlink(missing_ok=True)
