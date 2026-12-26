"""Conservative, offline upgrades of GAICA-owned project installation files."""
import hashlib
import json
import os
from pathlib import Path
import tempfile

MANIFEST = Path('.hms-state/installer/manifest.json')
END = '<!-- /good-ai-coding-architecture -->'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe(root, path):
    if not path.resolve().is_relative_to(root) or any(p.is_symlink() for p in (path, *path.parents) if p != root and p.is_relative_to(root)):
        raise ValueError('Refusing symlinked installation path: ' + str(path))


def version_tuple(version):
    if not isinstance(version, str):
        raise ValueError("Invalid installation version")
    parts = version.split('.')
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError('Unknown installation version: ' + version)
    return tuple(map(int, parts))


def source_commit(source, environ=None):
    """Best-effort commit SHA of the installer's own source; 'unknown' when it cannot be proven."""
    import os, subprocess
    value = (os.environ if environ is None else environ).get('GAICA_SOURCE_COMMIT', '').strip().lower()
    if len(value) in (7, 40) and all(c in '0123456789abcdef' for c in value):
        return value
    try:
        out = subprocess.run(['git', '-C', str(source), 'rev-parse', 'HEAD'], capture_output=True,
                             text=True, timeout=10)
        value = out.stdout.strip().lower()
        if out.returncode == 0 and len(value) == 40 and all(c in '0123456789abcdef' for c in value):
            return value
    except (OSError, subprocess.SubprocessError):
        pass
    return 'unknown'


def read_manifest(target, version):
    path = target / MANIFEST
    safe(target, path)
    if not path.exists():
        return {}
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict) or value.get('schema') != 1 or not isinstance(value.get('files'), dict) or not isinstance(value.get('instructions'), dict) or not isinstance(value.get('profiles'), dict):
        raise ValueError('Invalid GAICA installation manifest; review before upgrade')
    if version_tuple(value['version']) > version_tuple(version):
        raise ValueError('Refusing GAICA downgrade: installed ' + value['version'] + ', installer ' + version)
    return value


def known_file(target, path, source, old, legacy, manifest, core):
    rel = path.relative_to(target).as_posix()
    if manifest.get('files', {}).get(rel) == digest(old):
        return True
    if source.startswith('.claude/skills/') and path.suffix == '.md':
        references = os.path.relpath(target / core, path.parent).replace(os.sep, '/')
        old = old.decode('utf-8').replace(references + '/', '../../engineering/').encode('utf-8')
    return digest(old) in legacy['files'].get(source, [])


def instruction_update(old, marker, template, skill_path, prior_hash, legacy_templates, possible_paths):
    body = template.replace('.claude/skills/', skill_path + '/')
    block = marker + '\n' + body + '\n' + END
    if marker not in old:
        return old.rstrip() + '\n\n' + block + '\n', digest(block.encode())
    if old.count(marker) != 1:
        raise ValueError('Multiple GAICA instruction markers; review manually')
    start = old.index(marker)
    if END in old[start:]:
        if old.count(END) != 1:
            raise ValueError('Multiple GAICA instruction end markers; review manually')
        stop = old.index(END, start) + len(END)
        previous = old[start:stop]
        if previous != block and digest(previous.encode()) != prior_hash:
            raise ValueError('Locally modified GAICA instruction block; review manually')
    else:
        candidates = [marker + '\n' + t.replace('.claude/skills/', p + '/') + '\n'
                      for t in legacy_templates + [template] for p in possible_paths]
        exact = [v for v in candidates if old.startswith(v, start)]
        if not exact:
            raise ValueError('Unknown legacy GAICA instruction block; review manually')
        stop = start + len(max(exact, key=len))
    # Keep every byte of the user-owned prefix and suffix (including appended content).
    suffix = old[stop:]
    if suffix and not suffix.startswith('\n'):
        suffix = '\n' + suffix
    return old[:start] + block + (suffix or '\n'), digest(block.encode())


def check_active(target, changed):
    if not changed:
        return
    state = target / '.claude/engineering/workflow/state.json'
    lock = state.parent / 'lock'
    safe(target, state)
    safe(target, lock)
    if lock.exists():
        raise ValueError('GAICA workflow command is running; close it before upgrading')
    if state.exists():
        phase = json.loads(state.read_text(encoding='utf-8')).get('phase')
        if phase != 'COMPLETE':
            raise ValueError('Active GAICA workflow (' + str(phase) + '); finish or archive it explicitly before upgrading. No files changed.')


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        if path.exists():
            os.chmod(temp, path.stat().st_mode & 0o777)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def apply(target, changes, action):
    originals = {path: path.read_bytes() if path.exists() else None for path in changes}
    replaced = {path: data for path, data in originals.items() if data is not None}
    if replaced:
        directory = target / '.hms-state/installer/backups'
        safe(target, directory)
        directory.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix='upgrade-', dir=directory))
        for path, data in replaced.items():
            atomic_write(backup / path.relative_to(target), data)
        print('Backup:', backup.relative_to(target))
    written = []
    try:
        for path, data in sorted(changes.items()):
            safe(target, path)
            if (path.read_bytes() if path.exists() else None) != originals[path]:
                raise ValueError('File changed during installation: ' + str(path))
            atomic_write(path, data)
            written.append(path)
        action()
    except Exception:
        for path in reversed(written):
            if originals[path] is None:
                path.unlink()
            else:
                atomic_write(path, originals[path])
        raise
