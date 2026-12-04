#!/usr/bin/env python3
"""Exercise real Stow against a clean source snapshot and isolated home."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='dotfiles-test-') as temp:
    base = Path(temp)
    repo = base / 'checkout with spaces'
    home = base / 'home'
    home.mkdir()
    names = subprocess.check_output(
        ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
        cwd=root).decode().split('\0')
    for name in filter(None, names):
        source = root / name
        if source.is_file() or source.is_symlink():
            destination = repo / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination, follow_symlinks=False)
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / '.config'))
    packages = (repo / 'platforms/mac').read_text().split()
    def stow(action, *selected, ok=True):
        result = subprocess.run([str(repo / 'manage-stow'), action,
                                 *(selected or packages)], env=env,
                                text=True, capture_output=True)
        assert (result.returncode == 0) == ok, result.stdout + result.stderr
        return result
    stow('check')
    assert not list(home.iterdir()), 'Dry run modified home'
    stow('install')
    for path in ['.zshrc', '.zprofile', '.bashrc', '.inputrc', '.gitconfig',
                 '.config/git/ignore', '.config/emacs/init.el',
                 '.config/dotfiles/shell.sh',
                 '.local/share/man/man1/dotfiles.1']:
        assert (home / path).is_symlink(), path
    assert not (home / '.config/emacs').is_symlink(), 'Directory was folded'
    # The man page is discoverable through ~/.local/bin on PATH, which the
    # deployed shell configs always include (created here as other tools would).
    (home / '.local/bin').mkdir(exist_ok=True)
    command_env = dict(env, PATH=str(home / '.local/bin') + os.pathsep + env['PATH'])
    if shutil.which('man'):
        manual_env = dict(command_env)
        manual_env.pop('MANPATH', None)
        result = subprocess.run(['man', '-w', 'dotfiles'], cwd=base,
                                env=manual_env, capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        assert Path(result.stdout.strip()).resolve() == (repo / 'stow/dotfiles/.local/share/man/man1/dotfiles.1').resolve()
    # manage-stow runs by path from a checkout whose name contains spaces.
    result = subprocess.run([str(repo / 'manage-stow'), 'check', 'shell'], cwd=base,
                            env=command_env, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    state = home / '.config/emacs/custom.el'
    state.write_text('; local state\n')
    stow('install')
    stow('restow')
    stow('check')
    assert state.read_text() == '; local state\n'
    # Generated Elisp is excluded even after Emacs has tangled it.
    (repo / 'stow/emacs/.config/emacs/config.el').write_text('; generated\n')
    stow('restow')
    assert not (home / '.config/emacs/config.el').exists()
    subprocess.run([str(repo / 'dotfiles'), 'mode', 'personal'], env=env, check=True, capture_output=True)
    assert (home / '.config/dotfiles/current').is_symlink()
    (home / '.gitconfig.local').write_text('[user]\n name = Test Override\n')
    assert subprocess.check_output(['git', 'config', '--global', '--includes', 'user.name'], env=env, text=True).strip() == 'Test Override'
    # Missing optional commands are harmless; local overrides load last.
    minimal = dict(env, PATH='/usr/bin:/bin:/usr/sbin:/sbin')
    (home / '.zshrc.local').write_text('export EDITOR=local-editor\n')
    result = subprocess.run(['/bin/zsh', '-ic', '[[ $EDITOR == local-editor ]]'], env=minimal, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    expected_editor = 'nvim' if shutil.which('nvim', path=minimal['PATH']) else 'vi'
    result = subprocess.run(['/bin/bash', '--noprofile', '--rcfile', str(home / '.bashrc'), '-ic', f'test "$EDITOR" = {expected_editor}'], env=minimal, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    (home / '.bashrc.local').write_text('export BASHRC_TEST=loaded\n')
    (home / '.bash_profile.local').write_text('export LOGIN_TEST=loaded\n')
    result = subprocess.run(['/bin/bash', '--login', '-ic',
                             'test "$LOGIN_TEST" = loaded && test "$BASHRC_TEST" = loaded'],
                            env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    obsolete = repo / 'stow/zsh/.obsolete-test'
    obsolete.write_text('old configuration\n')
    stow('restow')
    assert (home / '.obsolete-test').is_symlink()
    obsolete.unlink()
    stow('restow')
    assert not (home / '.obsolete-test').is_symlink(), 'Restow left a removed source linked'
    stow('remove')
    assert not (home / '.zshrc').is_symlink()
    assert not (home / '.local/share/man/man1/dotfiles.1').exists()
    assert state.exists(), 'Removal deleted runtime state'
    conflict = home / '.zshrc'
    conflict.write_text('keep this\n')
    stow('check', ok=False)
    stow('install', ok=False)
    assert conflict.read_text() == 'keep this\n'
    assert not (home / '.bashrc').exists(), 'Conflict allowed a partial install'
    stow('check', '--adopt', ok=False)
    stow('check', '../emacs', ok=False)
    stow('check', 'missing-package', ok=False)
print('PASS: clean deployment, repeat install/restow, overrides, state preservation, removal, conflicts, argument validation')
