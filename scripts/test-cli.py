#!/usr/bin/env python3
"""Exercise the user interface with real Git/Stow and simulated system tools."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


class Fixture:
    def __init__(self, base, clone=True):
        self.base = base
        self.home = base / 'home'
        self.home.mkdir()
        self.source = base / 'source'
        shutil.copytree(ROOT, self.source, symlinks=True,
                        ignore=shutil.ignore_patterns('.git', '__pycache__'))
        self.repo = base / 'checkout with spaces'
        self.tools = base / 'tools/bin'
        self.tools.mkdir(parents=True)
        self.log = base / 'operations.log'
        self.missing = base / 'missing'
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'DOTFILES_'))}
        self.env.update(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / '.config'),
                        XDG_CACHE_HOME=str(self.home / '.cache'), GIT_CONFIG_NOSYSTEM='1',
                        PATH=str(self.tools) + os.pathsep + os.environ['PATH'],
                        TEST_LOG=str(self.log), TEST_MISSING=str(self.missing))
        stub = r'''
import os, sys
from pathlib import Path
name = Path(sys.argv[0]).name
args = sys.argv[1:]
def log(line):
    with open(os.environ['TEST_LOG'], 'a') as f: f.write(line + '\n')
if name == 'uname': print(os.environ.get('TEST_UNAME', 'Darwin'))
elif name == 'id': print(os.environ.get('TEST_UID', '1000'))
elif name == 'sudo': log('sudo ' + ' '.join(args)); sys.exit(1)
elif name == 'apt-get':
    log('apt-get ' + ' '.join(args))
    if args[:1] == ['install']:
        log('system-install')
        Path(os.environ['TEST_MISSING']).unlink(missing_ok=True)
elif name == 'apt-cache':
    sys.exit(int(args[-1] in os.environ.get('TEST_UNOFFERED', '').split()))
elif name == 'dpkg-query':
    if Path(os.environ['TEST_MISSING']).exists() and args[-1] == 'stow': sys.exit(1)
    print('install ok installed', end='')
elif name == 'brew':
    if args == ['--prefix', 'emacs']: print(Path(sys.argv[0]).parent.parent)
    elif args[:2] == ['bundle', 'check']: sys.exit(int(Path(os.environ['TEST_MISSING']).exists()))
    elif args[:2] == ['bundle', 'install']:
        with open(os.environ['TEST_LOG'], 'a') as f: f.write('system-install\n')
        Path(os.environ['TEST_MISSING']).unlink(missing_ok=True)
    else: sys.exit('Unexpected brew args: ' + repr(args))
elif name == 'emacs':
    with open(os.environ['TEST_LOG'], 'a') as f:
        f.write('emacs-install\n' if os.environ.get('DOTFILES_EMACS_ALLOW_INSTALL') == '1' else 'emacs-check\n')
    if os.environ.get('TEST_EMACS_FAIL'): sys.exit(1)
elif name == 'gitleaks':
    with open(os.environ['TEST_LOG'], 'a') as f: f.write('secret-scan\n')
    if os.environ.get('TEST_SCAN_FAIL'): sys.exit(1)
else: sys.exit('Unexpected tool: ' + name)
'''
        for name in ('uname', 'id', 'brew', 'emacs', 'gitleaks', 'sudo', 'apt-get', 'apt-cache', 'dpkg-query'):
            path = self.tools / name
            path.write_text(f'#!{sys.executable}\n' + stub)
            path.chmod(0o755)
        self.git(self.source, 'init', '-b', 'main')
        self.git(self.source, 'add', '.')
        self.commit(self.source, 'initial')
        if clone:
            self.git(base, 'clone', str(self.source), str(self.repo))

    def execute(self, args, *, cwd=None, ok=True, env=None):
        result = subprocess.run([str(a) for a in args], cwd=cwd or self.base,
                                env=self.env | (env or {}), capture_output=True,
                                text=True, timeout=60, stdin=subprocess.DEVNULL)
        assert (result.returncode == 0) == ok, result.stdout + result.stderr
        return result

    def git(self, cwd, *args, ok=True):
        return self.execute(['git', '-C', cwd, *args], ok=ok).stdout.strip()

    def commit(self, cwd, message):
        return self.git(cwd, '-c', 'user.name=Test', '-c', 'user.email=test@example.test',
                        'commit', '-am', message)

    def cli(self, *args, ok=True, env=None):
        return self.execute([self.repo / 'dotfiles', *args], ok=ok, env=env)

    def setup(self):
        self.cli('mode', 'work')
        self.cli('identity', 'Work Tester', 'work@example.test')
        self.cli('deps')
        self.log.write_text('')
        self.cli('pull')


def test_cli():
    with tempfile.TemporaryDirectory(prefix='dotfiles-cli-') as temp:
        f = Fixture(Path(temp))
        f.setup()
        result = f.cli('status')
        assert result.stdout.strip().endswith('In sync with selected source.'), result.stdout
        assert 'simulation' not in result.stdout + result.stderr
        # The checkout path with spaces works when invoked by path.
        result = f.execute([f.repo / 'dotfiles', 'help'])
        assert 'dotfiles pull' in result.stdout and 'dotfiles push' in result.stdout
        # The deployed shell configs carry the command alias and the mnemonic.
        tools = (f.repo / 'stow/zsh/.config/zsh/tools.zsh').read_text()
        assert 'alias .files=dotfiles' in tools and 'dotfiles()' in tools
        assert (f.home / '.config/zsh/tools.zsh').is_symlink()
        # Removed commands and flags use normal argument validation.
        removed = f.cli('sync', ok=False)
        assert removed.returncode == 2 and 'invalid choice' in removed.stderr
        # Removed flags are rejected with exit 2; argparse phrases the reason
        # differently across Python versions, so assert the rejection, not the text.
        removed = f.cli('push', '--source', 'x', ok=False)
        assert removed.returncode == 2 and 'error' in removed.stderr

        edited = f.repo / 'stow/zsh/.zshrc'
        original = edited.read_text()
        edited.write_text(original + '\n# local edit\n')
        assert 'Uncommitted changes' in f.cli('status', ok=False).stdout
        assert 'Uncommitted changes' in f.cli('pull', ok=False).stderr
        assert edited.read_text().endswith('# local edit\n')
        edited.write_text(original)

        (f.source / 'README.md').write_text('An upstream documentation update\n')
        f.commit(f.source, 'upstream documentation')
        assert 'update(s) waiting' in f.cli('status', ok=False).stdout
        f.log.write_text('')
        f.cli('pull')
        assert f.git(f.repo, 'rev-parse', 'HEAD') == f.git(f.source, 'rev-parse', 'HEAD')
        operations = f.log.read_text()
        assert 'emacs-check' in operations, 'Pull did not validate Emacs'
        assert 'install' not in operations, 'Pull ran an installer'

        # An update to the tool itself invites one re-run instead of reloading mid-flight.
        tool = f.source / 'scripts/dotfiles_ui.py'
        tool.write_text(tool.read_text() + '\n# upstream tool change\n')
        f.commit(f.source, 'update the tool')
        result = f.cli('pull')
        assert 'tool itself was updated' in result.stdout

        link = f.home / '.zshrc'
        link.unlink()
        assert 'Missing link: ~/.zshrc' in f.cli('status', ok=False).stdout
        f.cli('pull')
        assert link.is_symlink()
        link.unlink()
        link.write_text('keep me\n')
        assert 'Link conflict' in f.cli('status', ok=False).stdout
        f.cli('pull', ok=False)
        assert link.read_text() == 'keep me\n'
        link.unlink()
        f.cli('pull')

        f.missing.touch()
        assert 'Missing dependencies' in f.cli('status', ok=False).stdout
        assert 'dotfiles deps' in f.cli('pull', ok=False).stderr
        assert 'install' not in f.log.read_text(), 'Pull ran an installer'
        f.cli('deps')
        assert 'system-install' in f.log.read_text()
        f.log.write_text('')

        changed = f.source / 'stow/emacs/.config/emacs/config.org'
        changed.write_text(changed.read_text() + '\nAn upstream Emacs edit.\n')
        f.commit(f.source, 'change emacs')
        f.cli('pull', ok=False, env={'TEST_EMACS_FAIL': '1'})
        assert 'emacs-check' in f.log.read_text() and 'install' not in f.log.read_text()
        f.cli('pull')
        assert f.cli('status').stdout.strip().endswith('In sync with selected source.')

        selection = f.home / '.config/dotfiles/current'
        local_override = f.home / '.zshrc.local'
        local_override.write_text('# Keep this computer preference\n')
        for selected in ('personal', 'work'):
            f.cli('mode', selected)
            expected_email = f.git(f.base, 'config', '--global', '--includes', 'user.email')
            assert str(selection.readlink()).endswith('/modes/' + selected)
            f.cli('pull')
            assert f.git(f.base, 'config', '--global', '--includes', 'user.email') == expected_email
            assert local_override.read_text() == '# Keep this computer preference\n'

        work_identity = f.home / '.gitconfig.work'
        saved_identity = work_identity.read_text()
        work_identity.unlink()
        assert 'Set an identity' in f.cli('status', ok=False).stdout
        assert 'Git identity is missing' in f.cli('pull', ok=False).stderr
        work_identity.write_text(saved_identity)
        selection.unlink()
        assert 'Choose a mode' in f.cli('status', ok=False).stdout
        f.cli('mode', 'work')

        result = f.cli('status', '--offline', ok=False)
        assert 'Update source not checked' in result.stdout and 'In sync' not in result.stdout
        f.git(f.repo, 'remote', 'set-url', 'origin', str(f.base / 'unavailable'))
        assert 'Update source unavailable' in f.cli('status', ok=False).stdout
        f.cli('pull', ok=False)
        f.cli('pull', '--local')
        f.git(f.repo, 'remote', 'set-url', 'origin', str(f.source))

        (f.repo / 'README.md').write_text('An unpublished change\n')
        f.commit(f.repo, 'local commit')
        assert 'not in the selected source' in f.cli('status', ok=False).stdout
        assert 'Local commits are ready to publish' in f.cli('pull').stdout
        (f.source / 'README.md').write_text('A different source change\n')
        f.commit(f.source, 'diverge')
        assert 'diverged' in f.cli('status', ok=False).stdout
        assert 'Could not rebase local commits' in f.cli('pull', ok=False).stderr
        f.git(f.repo, 'rebase', '--abort')
        assert (f.repo / 'README.md').read_text() == 'An unpublished change\n'
        assert 'install' not in f.log.read_text()
        print('PASS: CLI status, safe pull, source freshness, dirty/ahead/behind/diverged states, links, dependencies, Emacs validation and tool self-update')


def test_pull_push():
    with tempfile.TemporaryDirectory(prefix='dotfiles-publish-') as temp:
        f = Fixture(Path(temp))
        f.setup()
        remote = f.base / 'shared.git'
        f.git(f.base, 'clone', '--bare', str(f.source), str(remote))
        f.git(f.repo, 'remote', 'set-url', 'origin', str(remote))
        edited = f.repo / 'stow/zsh/.zshrc'
        edited.write_text(edited.read_text() + '\n# shared preference\n')
        new_file = f.repo / 'new-preference'
        new_file.write_text('automatically included\n')
        (f.repo / '.zshrc.local').write_text('leave this ignored\n')
        (f.repo / 'org-work').mkdir()
        (f.repo / 'org-work/private-note').write_text('leave this ignored too\n')
        assert 'dotfiles push' in f.cli('pull', ok=False).stderr

        # Without a terminal, push refuses rather than committing unreviewed.
        head_before = f.git(f.repo, 'rev-parse', 'HEAD')
        refusal = f.cli('push', ok=False)
        assert 'confirms changes before committing' in refusal.stderr
        assert f.git(f.repo, 'rev-parse', 'HEAD') == head_before, 'Refused push still committed'

        result = f.cli('push', '--yes', '-m', 'Share preferences')
        assert 'New files' in result.stdout and 'new-preference' in result.stdout
        assert 'secret-scan' in f.log.read_text()
        assert 'Changes published' in result.stdout
        assert not f.git(f.repo, 'status', '--porcelain')
        assert f.git(remote, 'rev-parse', 'main') == f.git(f.repo, 'rev-parse', 'HEAD')
        assert f.git(remote, 'log', '-1', '--format=%s') == 'Share preferences'
        assert f.git(remote, 'log', '-1', '--format=%ae') == 'work@example.test'
        assert f.git(remote, 'show', 'main:new-preference') == 'automatically included'
        published = f.git(remote, 'ls-tree', '-r', '--name-only', 'main').splitlines()
        assert '.zshrc.local' not in published and 'org-work/private-note' not in published
        assert (f.repo / '.zshrc.local').read_text() == 'leave this ignored\n'
        assert 'No commits to publish' in f.cli('push', '--yes').stdout

        # The secret scan blocks publication and leaves changes recoverable.
        leaked = f.repo / 'maybe-a-secret'
        leaked.write_text('pretend this is a token\n')
        saved = f.git(f.repo, 'rev-parse', 'HEAD')
        result = f.cli('push', '--yes', ok=False, env={'TEST_SCAN_FAIL': '1'})
        assert 'secret scan' in result.stderr
        assert f.git(f.repo, 'rev-parse', 'HEAD') == saved, 'Blocked scan still committed'
        assert f.git(f.repo, 'status', '--porcelain').startswith('A '), 'Blocked scan lost the change'
        f.git(f.repo, 'restore', '--staged', '.')
        leaked.unlink()
        f.cli('pull')

        # A new file alone must trigger a commit, including nested hidden paths
        # and spaces, as with the previously omitted manual page.
        new_only = f.repo / '.new-config/only new.conf'
        new_only.parent.mkdir()
        new_only.write_text('new file without any tracked edits\n')
        f.cli('push', '--yes')
        assert f.git(remote, 'show', 'main:.new-config/only new.conf') == 'new file without any tracked edits'
        new_only.unlink()
        f.cli('push', '--yes')
        assert '.new-config/only new.conf' not in f.git(remote, 'ls-tree', '-r', '--name-only', 'main')

        # A second machine publishes first; save edits before asking for a pull.
        other = f.base / 'other-machine'
        f.git(f.base, 'clone', str(remote), str(other))
        (other / 'README.md').write_text('Update from another computer\n')
        f.commit(other, 'other computer')
        f.git(other, 'push')
        edited.write_text(edited.read_text() + '\n# second preference\n')
        result = f.cli('push', '--yes', ok=False)
        assert 'dotfiles pull' in result.stderr
        assert not f.git(f.repo, 'diff', 'HEAD'), 'Push did not save and stop'
        assert f.git(f.repo, 'rev-parse', 'HEAD') != f.git(remote, 'rev-parse', 'main')
        assert 'Local commits are ready' in f.cli('pull').stdout
        assert (f.repo / 'README.md').read_text() == 'Update from another computer\n'
        assert '# second preference' in edited.read_text()
        f.cli('push', '--yes')
        f.git(other, 'pull', '--ff-only')
        assert '# second preference' in (other / 'stow/zsh/.zshrc').read_text()

        # Conflicting edits stop before deployment and preserve an abort path.
        (other / 'README.md').write_text('Conflicting remote content\n')
        f.commit(other, 'remote conflict')
        f.git(other, 'push')
        (f.repo / 'README.md').write_text('Conflicting local content\n')
        f.cli('push', '--yes', ok=False)
        saved = f.git(f.repo, 'rev-parse', 'HEAD')
        f.log.write_text('')
        result = f.cli('pull', ok=False)
        assert 'git rebase --abort' in result.stderr and 'Nothing deployed' in result.stderr
        assert 'unfinished' in f.cli('push', '--yes', ok=False).stderr
        assert f.log.read_text() == ''
        f.git(f.repo, 'rebase', '--abort')
        assert f.git(f.repo, 'rev-parse', 'HEAD') == saved
        assert (f.repo / 'README.md').read_text() == 'Conflicting local content\n'
        f.cli('pull', ok=False)
        (f.repo / 'README.md').write_text('Resolved local and remote content\n')
        f.git(f.repo, 'add', 'README.md')
        f.git(f.repo, '-c', 'core.editor=true', 'rebase', '--continue')
        f.cli('pull')
        f.cli('push', '--yes')

        # A remote-side rejection never loses the newly saved commit.
        hook = remote / 'hooks/pre-receive'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        edited.write_text(edited.read_text() + '\n# rejected publication\n')
        remote_head = f.git(remote, 'rev-parse', 'main')
        assert 'Push failed' in f.cli('push', '--yes', ok=False).stderr
        assert not f.git(f.repo, 'diff', 'HEAD')
        assert f.git(remote, 'rev-parse', 'main') == remote_head
        hook.unlink()
        f.cli('push', '--yes')

        # Offline publication keeps a recoverable local commit.
        f.git(f.repo, 'remote', 'set-url', 'origin', str(f.base / 'missing.git'))
        edited.write_text(edited.read_text() + '\n# offline preference\n')
        assert 'Local commits are saved' in f.cli('push', '--yes', ok=False).stderr
        assert not f.git(f.repo, 'diff', 'HEAD')
        f.git(f.repo, 'remote', 'set-url', 'origin', str(remote))
        f.cli('push', '--yes')

        # Missing identity stops publication before any commit.
        (f.home / '.gitconfig.work').unlink()
        edited.write_text(edited.read_text() + '\n# still local\n')
        saved = f.git(f.repo, 'rev-parse', 'HEAD')
        assert 'Git identity' in f.cli('push', '--yes', ok=False).stderr
        assert f.git(f.repo, 'rev-parse', 'HEAD') == saved
        assert '# still local' in edited.read_text()
        assert 'install' not in f.log.read_text()
        print('PASS: pull/push publication, review-before-commit, secret scan gate, automatic new files and deletions, ignored files, identity, two-machine updates, rebase conflicts, offline recovery')


def test_debian_root():
    with tempfile.TemporaryDirectory(prefix='dotfiles-debian-') as temp:
        f = Fixture(Path(temp))
        f.env.update(TEST_UNAME='Linux', TEST_UID='0', TEST_UNOFFERED='eza starship')
        f.missing.touch()
        f.cli('mode', 'work')
        f.cli('identity', 'Server Tester', 'server@example.test')
        assert 'Missing dependencies' in f.cli('status', ok=False).stdout
        result = f.cli('deps')
        assert 'Skipping eza' in result.stdout and 'Emacs is not deployed on Debian' in result.stdout
        operations = f.log.read_text()
        assert 'apt-get update' in operations and 'system-install' in operations
        assert 'sudo' not in operations, 'Root used sudo'
        install = next(line for line in operations.splitlines() if line.startswith('apt-get install'))
        assert ' stow ' in install and ' gitleaks' in install and 'eza' not in install, install
        assert 'emacs' not in operations, 'Debian touched Emacs'
        f.log.write_text('')
        f.cli('pull')
        assert (f.home / '.zshrc').is_symlink() and (f.home / '.gitconfig').is_symlink()
        assert not (f.home / '.config/emacs').exists(), 'Debian deployed Emacs'
        assert 'emacs' not in f.log.read_text()
        result = f.cli('status')
        assert 'Debian' in result.stdout and result.stdout.strip().endswith('In sync with selected source.')
        # Root stays refused everywhere except the Debian server platform.
        mac = {'TEST_UNAME': 'Darwin'}
        assert 'regular user' in f.cli('pull', ok=False, env=mac).stderr
        assert 'regular user' in f.cli('deps', ok=False, env=mac).stderr
        # A regular Debian user installs through sudo.
        f.log.write_text('')
        f.cli('deps', ok=False, env={'TEST_UID': '1000'})
        assert f.log.read_text().startswith('sudo apt-get update')
        print('PASS: Debian detection, root on the server platform, apt dependencies with optional packages, no Emacs')


if __name__ == '__main__':
    test_cli()
    test_pull_push()
    test_debian_root()
