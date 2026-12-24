"""Find the project files a shell command is about to write, so the hook can refuse them before they change.

Deliberately lexical: it reads redirections, a short list of writer commands and the literal path of an
inline-code file write. It never runs anything. A write it cannot see is still caught after the fact by the
boundary check; this module only moves the common cases from "caught later" to "refused now" (P5 F6).
"""
from __future__ import annotations

from pathlib import Path
import re
import shlex

REDIRECT = {">", ">>", ">|", "&>", "1>", "2>", "1>>", "2>>"}  # shlex yields ">" after a file-descriptor digit
# command -> index rules: every non-option argument is a target, or only the last one
EVERY_ARGUMENT = {"tee", "touch", "truncate"}
LAST_ARGUMENT = {"cp", "mv", "install", "ln", "rsync"}
INLINE_WRITE = re.compile(
    r"""(?:open\(\s*|Path\(\s*|write_text\(|writeFileSync\(\s*|appendFileSync\(\s*|File\.write\(\s*)
        (?:f|r|b)?['"]([^'"\n]+)['"]""", re.X)
INLINE_MODE = re.compile(r"""open\([^)]*['"][wax+]b?['"]|write_text|write_bytes|writeFileSync|appendFileSync|File\.write""")
NULL_DEVICES = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty"}


def _words(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    return list(lexer)


def targets(command):
    """Literal paths a shell command writes (redirections, writer commands, in-place edits, inline file writes)."""
    if not isinstance(command, str):
        return []
    try:
        words = _words(command)
    except ValueError:
        return []
    found = []
    segment = []
    segments = []
    for word in words:
        if word and set(word) <= set(";&|()"):
            segments.append(segment)
            segment = []
        else:
            segment.append(word)
    segments.append(segment)
    for part in segments:
        for index, word in enumerate(part):
            if word in REDIRECT and index + 1 < len(part):
                found.append(part[index + 1])
        words_only = [w for i, w in enumerate(part)
                      if not (w in REDIRECT or (i and part[i - 1] in REDIRECT)
                              or (w.isdigit() and i + 1 < len(part) and part[i + 1] in REDIRECT))]
        if not words_only:
            continue
        name = Path(words_only[0]).name
        args = [w for w in words_only[1:] if not w.startswith("-")]
        if name in EVERY_ARGUMENT:
            found.extend(args)
        elif name in LAST_ARGUMENT and args:
            found.append(args[-1])
        elif name == "sed" and any(w == "-i" or w.startswith(("-i", "--in-place")) for w in words_only[1:]):
            found.extend(args[1:] if args else [])  # first non-option is the script
        elif name == "dd":
            found.extend(w[3:] for w in words_only[1:] if w.startswith("of="))
    if INLINE_MODE.search(command):
        found.extend(INLINE_WRITE.findall(command))
    return [t for t in found if t and t not in NULL_DEVICES]


def project_paths(command, root, cwd=None):
    """The written targets that resolve inside the project, as project-relative POSIX paths."""
    base = Path(cwd) if cwd else Path(root)
    result = []
    for target in targets(command):
        path = Path(target).expanduser()
        resolved = (path if path.is_absolute() else base / path).resolve()
        if resolved.is_relative_to(Path(root).resolve()):
            result.append(resolved.relative_to(Path(root).resolve()).as_posix())
    return result
