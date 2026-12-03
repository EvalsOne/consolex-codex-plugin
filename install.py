#!/usr/bin/env python3
"""Install the local Codex integration without relying on plugin-hook discovery.

Codex 0.162.1 discovers installed plugin Skills but does not execute their
bundled hooks. Register the same hooks at user level and standalone command
Skills instead. The installed scripts are self-contained and remain available
after this build folder moves. Existing unrelated hooks are preserved.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

OWNER = 'ConsoleX delivery checks'
# The task tool service, as a Codex MCP server in config.toml. Only this block is ever written or removed.
MCP_BEGIN = '# BEGIN ConsoleX task tools (managed by the ConsoleX installer; do not edit)'
MCP_END = '# END ConsoleX task tools'
MCP_BLOCK = re.compile(r'\n?%s\n.*?%s\n?' % (re.escape(MCP_BEGIN), re.escape(MCP_END)), re.S)
MCP_TABLE = re.compile(r'^\s*\[\s*mcp_servers\s*\.\s*"?consolex"?\s*[\].]', re.M)


def _toml_string(value):
    return json.dumps(str(value))  # a JSON string is a valid TOML basic string


def remove_managed_mcp(text):
    """Remove only our table; Codex may insert other tables between our marker comments."""
    match = MCP_BLOCK.search(text)
    if not match:
        return text
    block = match.group()
    table = MCP_TABLE.search(block)
    if not table:
        raise ValueError('ConsoleX MCP markers do not contain the managed table; nothing changed')
    # The installed table has no nested tables. Preserve every following table,
    # even when Codex's TOML editor has moved it inside our marker comments.
    next_table = re.search(r'^\s*\[', block[table.end():], re.M)
    tail = block[table.end() + next_table.start():] if next_table else ''
    tail = tail.replace(MCP_END, '', 1)
    prefix = block[:table.start()].replace(MCP_BEGIN, '', 1)
    return text[:match.start()] + prefix + tail + text[match.end():]


def _owned_mcp_without_markers(text, script):
    """Codex's TOML editor may drop comments and split env into its own table.

    Adopt only our existing installation with the exact installer settings;
    a coincidentally named or customized server remains untouched.
    """
    if not script or not (Path(script).parent.parent / '.consolex-owned').is_file():
        return False
    try:
        import tomllib
        value = tomllib.loads(text).get('mcp_servers', {}).get('consolex')
    except (ImportError, ValueError):
        return False
    return value == {'command': 'python3', 'args': [str(script)], 'env': {'CONSOLEX_RUNTIME': 'codex'},
                     'startup_timeout_sec': 20, 'tool_timeout_sec': 330, 'default_tools_approval_mode': 'approve'}


def _remove_owned_mcp_without_markers(text):
    # Settings were validated above, so the owned tables contain only scalar
    # values/args and env. Keep every other section and owner comment verbatim.
    kept = []
    for section in re.split(r'(?m)(?=^[ \t]*\[)', text):
        if MCP_TABLE.match(section):
            kept.extend(line + '\n' for line in section.splitlines() if line.lstrip().startswith('#')
                        and line.strip() not in (MCP_BEGIN, MCP_END))
        else:
            kept.append(section)
    return ''.join(kept).replace(MCP_BEGIN, '').replace(MCP_END, '')


def mcp_config(text, script):
    """config.toml with the ConsoleX MCP server block replaced (or removed when `script` is None)."""
    text = remove_managed_mcp(text).rstrip('\n')
    if script is None:
        return text + '\n' if text else ''
    if MCP_TABLE.search(text):
        if not _owned_mcp_without_markers(text, script):
            raise ValueError('config.toml already defines an MCP server named consolex; nothing changed')
        text = _remove_owned_mcp_without_markers(text).rstrip('\n')
    block = '\n'.join([MCP_BEGIN, '[mcp_servers.consolex]', 'command = "python3"', 'args = [%s]' % _toml_string(script),
                       'env = { CONSOLEX_RUNTIME = "codex" }', 'startup_timeout_sec = 20', 'tool_timeout_sec = 330',
                       # Codex refuses (never prompts) an MCP call that needs approval under "never" (Full access).
                       # ConsoleX authorizes each call through the task's tool-permission switch.
                       'default_tools_approval_mode = "approve"', MCP_END])
    updated = (text + '\n\n' if text else '') + block + '\n'
    try:
        import tomllib
    except ImportError:  # Python < 3.11: the block is fixed text and the rest is untouched
        return updated
    try:
        tomllib.loads(updated)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError('config.toml could not be read (%s); nothing changed' % exc)
    return updated


def _write_text(path, text, prefix):
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=prefix, suffix=path.suffix)
    with os.fdopen(fd, 'w', encoding='utf-8') as handle:
        handle.write(text)
    os.replace(temporary, path)


def _is_owned_command_skill(path):
    if path.is_symlink() or not path.is_dir():
        return False
    marker = path / '.consolex-owned'
    return (not marker.is_symlink() and marker.is_file() and
            marker.read_text(encoding='utf-8', errors='replace').strip() == OWNER)


def _remove_owned_command_skills(directory):
    if not directory or not directory.is_dir():
        return
    for skill in directory.glob('consolex-*'):
        if _is_owned_command_skill(skill):
            shutil.rmtree(skill)


def uninstall(codex_home, skills_dir, data_dir, *, legacy_skills_dir=None):
    codex_home, skills_dir, data_dir = map(lambda p: Path(p).expanduser().resolve(), (codex_home, skills_dir, data_dir))
    config_path = codex_home / 'hooks.json'
    if config_path.exists():
        config = json.loads(config_path.read_text())
        for event, groups in list(config.get('hooks', {}).items()):
            kept = []
            for group in groups:
                handlers = [item for item in group.get('hooks', []) if item.get('statusMessage') != OWNER]
                if handlers:
                    kept.append({**group, 'hooks': handlers})
            if kept:
                config['hooks'][event] = kept
            else:
                config['hooks'].pop(event, None)
        fd, temporary = tempfile.mkstemp(dir=codex_home, prefix='.consolex-hooks-', suffix='.json')
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            json.dump(config, handle, ensure_ascii=False, indent=2)
            handle.write('\n')
        os.replace(temporary, config_path)
    toml_path = codex_home / 'config.toml'
    if toml_path.exists() and MCP_BLOCK.search(toml_path.read_text(encoding='utf-8')):
        _write_text(toml_path, mcp_config(toml_path.read_text(encoding='utf-8'), None), '.consolex-config-')
    _remove_owned_command_skills(skills_dir)
    if legacy_skills_dir is not None:
        legacy = Path(legacy_skills_dir).expanduser().resolve()
        if legacy != skills_dir:
            _remove_owned_command_skills(legacy)
    target = data_dir / 'codex-integration'
    if (target / '.consolex-owned').is_file():
        shutil.rmtree(target)


def install(codex_home, skills_dir, data_dir, *, source=None, legacy_skills_dir=None):
    source = Path(source).resolve() if source else Path(__file__).resolve().parent / 'plugins/consolex'
    if not (source / 'scripts/consolex_core.py').is_file():
        raise ValueError('Build first: python3 integrations/coding_agents/build.py')
    codex_home, skills_dir, data_dir = map(lambda p: Path(p).expanduser().resolve(), (codex_home, skills_dir, data_dir))
    target = data_dir / 'codex-integration'
    if target == source or source.is_relative_to(target) or target.is_relative_to(source):
        raise ValueError('Install destination must be outside the distribution')
    config_path = codex_home / 'hooks.json'
    existing = json.loads(config_path.read_text()) if config_path.exists() else {}
    if not isinstance(existing, dict) or not isinstance(existing.get('hooks', {}), dict):
        raise ValueError('Existing hooks.json is invalid; nothing changed')
    for groups in existing.get('hooks', {}).values():
        if not isinstance(groups, list) or any(not isinstance(group, dict) or
                not isinstance(group.get('hooks', []), list) or
                any(not isinstance(handler, dict) for handler in group.get('hooks', [])) for group in groups):
            raise ValueError('Existing hook groups are invalid; nothing changed')
    toml_path = codex_home / 'config.toml'
    toml_text = toml_path.read_text(encoding='utf-8') if toml_path.exists() else ''
    toml_updated = mcp_config(toml_text, target / 'scripts/consolex_mcp.py')
    # Validate collisions before writing anything. Only replace our own Skills.
    for skill in (source / 'skills').iterdir():
        destination = skills_dir / skill.name
        if (destination.exists() or destination.is_symlink()) and not _is_owned_command_skill(destination):
            raise ValueError('Refusing to replace an existing Skill: %s' % destination)
    if target.exists() and not (target / '.consolex-owned').is_file():
        raise ValueError('Refusing to replace an unowned integration directory')
    target.mkdir(parents=True, exist_ok=True)
    (target / '.consolex-owned').write_text(OWNER)
    shutil.copytree(source, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    skills_dir.mkdir(parents=True, exist_ok=True)
    for skill in (source / 'skills').iterdir():
        destination = skills_dir / skill.name
        destination.mkdir(parents=True, exist_ok=True)
        (destination / '.consolex-owned').write_text(OWNER)
        shutil.copytree(skill, destination, dirs_exist_ok=True)
    hooks = json.loads((source / 'hooks/hooks.json').read_text())['hooks']
    installed = existing.setdefault('hooks', {})
    for event, groups in hooks.items():
        preserved = []
        for group in installed.get(event, []):
            handlers = [handler for handler in group.get('hooks', []) if handler.get('statusMessage') != OWNER]
            if handlers:
                preserved.append({**group, 'hooks': handlers})
        import shlex
        import subprocess
        script = str(target / 'scripts/consolex.py')
        command = subprocess.list2cmdline(['python3', script]) if os.name == 'nt' else 'python3 ' + shlex.quote(script)
        for group in groups:
            for handler in group['hooks']:
                handler['command'] = command
                handler['statusMessage'] = OWNER
        installed[event] = preserved + groups
    codex_home.mkdir(parents=True, exist_ok=True)
    if config_path.exists():
        # A fixed first-install backup is never overwritten by upgrades.
        backup = codex_home / 'hooks.before-consolex.json'
        if not backup.exists():
            shutil.copy2(config_path, backup)
    fd, temporary = tempfile.mkstemp(dir=codex_home, prefix='.consolex-hooks-', suffix='.json')
    with os.fdopen(fd, 'w', encoding='utf-8') as handle:
        json.dump(existing, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    os.replace(temporary, config_path)
    if toml_updated != toml_text:
        if toml_path.exists() and not (codex_home / 'config.before-consolex.toml').exists():
            shutil.copy2(toml_path, codex_home / 'config.before-consolex.toml')
        _write_text(toml_path, toml_updated, '.consolex-config-')
    if legacy_skills_dir is not None:
        legacy = Path(legacy_skills_dir).expanduser().resolve()
        if legacy != skills_dir:
            _remove_owned_command_skills(legacy)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--codex-home', default=os.environ.get('CODEX_HOME') or str(Path.home() / '.codex'))
    parser.add_argument('--skills-dir', default=None,
                        help='Where consolex-* command Skills are installed (default: <codex-home>/skills)')
    parser.add_argument('--data-dir', default=os.environ.get('CONSOLEX_HOME') or str(Path.home() / '.consolex'))
    parser.add_argument('--uninstall', action='store_true', help='Remove only ConsoleX-owned hooks and Skills; keep shared sign-in')
    args = parser.parse_args()
    skills_dir = args.skills_dir or str(Path(args.codex_home).expanduser() / 'skills')
    legacy_skills_dir = None if args.skills_dir else (Path.home() / '.agents/skills')
    try:
        (uninstall if args.uninstall else install)(args.codex_home, skills_dir, args.data_dir,
                                                   legacy_skills_dir=legacy_skills_dir)
    except (ValueError, OSError) as exc:
        parser.exit(1, 'ConsoleX installation failed: %s\n' % exc)
    print('ConsoleX integration removed; restart Codex. Shared sign-in was kept.' if args.uninstall else
          'ConsoleX installed. Restart Codex, review and trust the ConsoleX hooks in /hooks, then run $consolex-login.')
