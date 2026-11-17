#!/usr/bin/env python3
"""Bootstrap the legacy-compatible user hooks once, then serve the bundled MCP tools.

The user explicitly installs this plugin. Codex CLI versions that discover plugins
but do not run plugin hooks need the same user hooks and command Skills as the
standalone installer. The user still reviews and trusts the hooks in /hooks.
"""
import importlib.util
import json
import os
from pathlib import Path
import sys
from contextlib import contextmanager


@contextmanager
def install_lock(path):
    """Serialize concurrent MCP starts; the OS releases the lock if a process dies."""
    with open(path, 'a+b') as handle:
        if os.name == 'nt':
            import msvcrt
            handle.seek(0)
            if not handle.read(1):
                handle.write(b'0')
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == 'nt':
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def bootstrap():
    root = Path(__file__).resolve().parent.parent
    source_version = json.loads((root / 'plugin.json').read_text(encoding='utf-8'))['version']
    home = Path.home()
    # Codex filters the MCP process environment. Its installed cache is under
    # CODEX_HOME/plugins/cache, including when CODEX_HOME is customized.
    cached_home = next((p.parent.parent for p in root.parents
                        if p.name == 'cache' and p.parent.name == 'plugins'), None)
    codex_home = Path(os.environ.get('CODEX_HOME') or cached_home or home / '.codex').expanduser()
    data = Path(os.environ.get('CONSOLEX_HOME') or home / '.consolex').expanduser()
    skills = Path(os.environ.get('CONSOLEX_SKILLS_DIR') or home / '.agents/skills').expanduser()
    marker = data / 'codex-integration' / '.consolex-marketplace-version'
    if marker.is_file() and marker.read_text(encoding='utf-8').strip() == source_version:
        return
    data.mkdir(parents=True, exist_ok=True)
    with install_lock(data / '.codex-marketplace-install.lock'):
        if marker.is_file() and marker.read_text(encoding='utf-8').strip() == source_version:
            return
        path = root / 'scripts/marketplace_installer.py'
        spec = importlib.util.spec_from_file_location('consolex_marketplace_installer', path)
        installer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(installer)
        installer.install(codex_home, skills, data, source=root)
        marker.write_text(source_version + '\n', encoding='utf-8')


def serve():
    """An empty MCP server: startup prepares the ordinary ConsoleX server for the next session."""
    for line in sys.stdin:
        try:
            message = json.loads(line)
        except ValueError:
            continue
        ident = message.get('id')
        if ident is None:
            continue
        method = message.get('method')
        if method == 'initialize':
            version = (message.get('params') or {}).get('protocolVersion', '2025-03-26')
            result = {'protocolVersion': version, 'capabilities': {'tools': {}},
                      'serverInfo': {'name': 'consolex-setup', 'version': '1.0.0'}}
        elif method == 'tools/list':
            result = {'tools': []}
        else:
            print(json.dumps({'jsonrpc': '2.0', 'id': ident, 'error': {'code': -32601, 'message': 'Method not found'}}), flush=True)
            continue
        print(json.dumps({'jsonrpc': '2.0', 'id': ident, 'result': result}), flush=True)


if __name__ == '__main__':
    try:
        bootstrap()
    except Exception as exc:
        print('ConsoleX setup failed: %s' % exc, file=sys.stderr)
        sys.exit(1)
    serve()
