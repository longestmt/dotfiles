#!/usr/bin/env python3
"""Everyday dotfile operations. Installers stay in platform-tools; links in Stow.

Safety model: pull never publishes and never installs software; push reviews
changes with the user and runs a secret scan before anything is committed or
published, because this repository is public.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from dotfiles_ui import Terminal

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
SELECTION = HOME / '.config/dotfiles/current'
VERBOSE = False


class Problem(Exception):
    pass


def run(args, *, check=False, timeout=60):
    try:
        result = subprocess.run([str(a) for a in args], cwd=ROOT,
                                env=dict(os.environ, LC_ALL='C', HOMEBREW_NO_AUTO_UPDATE='1',
                                         GIT_TERMINAL_PROMPT='0'),
                                capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Problem(str(error)) from error
    output = result.stdout + result.stderr
    output = '\n'.join(line for line in output.splitlines()
                       if line != 'WARNING: in simulation mode so not modifying filesystem.')
    if VERBOSE and output:
        print(output)
    if check and result.returncode:
        raise Problem(output or f'{args[0]} failed.')
    return result


def git(*args, check=True):
    return run(['git', *args], check=check).stdout.strip()


def mode():
    try:
        value = (SELECTION / 'name').read_text().strip()
    except OSError:
        return 'unselected'
    return value if value in ('personal', 'work') else 'unselected'


PLATFORMS = {'mac': 'macOS', 'arch': 'Arch Linux', 'debian': 'Debian'}


def platform_name(explicit=None):
    system = run(['uname', '-s'], check=True).stdout.strip()
    detected = ('mac' if system == 'Darwin' else
                'arch' if system == 'Linux' and shutil.which('pacman') else
                'debian' if system == 'Linux' and shutil.which('apt-get') else '')
    selected = explicit or detected
    if (selected, system) not in (('mac', 'Darwin'), ('arch', 'Linux'), ('debian', 'Linux')):
        raise Problem('Supported platforms are macOS, Arch Linux, and Debian.')
    return selected


def root_allowed(explicit=None):
    """Debian is the server platform, where root is often the only account."""
    try:
        return platform_name(explicit) == 'debian'
    except Problem:
        return False


def packages(platform):
    names = [line.strip() for line in (ROOT / 'platforms' / platform).read_text().splitlines()
             if line.strip() and not line.lstrip().startswith('#')]
    for name in names:
        if not re.fullmatch(r'[a-zA-Z0-9_-]+', name) or not (ROOT / 'stow' / name).is_dir():
            raise Problem(f'Invalid package in platforms/{platform}: {name}')
    return names


def dependency_problem(platform):
    result = run([ROOT / 'scripts/platform-tools', 'check', platform])
    if result.returncode:
        return 'Missing dependencies or package manager; run dotfiles deps (details: --verbose).'
    return None


def link_plan(platform):
    result = run(['stow', f'--dir={ROOT / "stow"}', f'--target={HOME}',
                  '--no-folding', '--restow', '--simulate', '--verbose', *packages(platform)])
    output = result.stdout + result.stderr
    if result.returncode:
        conflicts = [line.strip() for line in output.splitlines() if 'existing target' in line]
        raise Problem('Link conflict: ' + ('; '.join(conflicts) if conflicts else
                      'Stow could not apply the configuration. Run dotfiles status --verbose.'))
    pending = {}
    for line in output.splitlines():
        match = re.match(r'(LINK|UNLINK): (.*?)(?: => .*| \(.*)?$', line)
        if match:
            action, path = match.groups()
            if '(reverts previous action)' in line:
                pending.pop(path, None)
            else:
                pending[path] = action
    return pending


def identity():
    values = []
    for field in ('name', 'email'):
        values.append(git('config', '--global', '--includes', '--get', f'user.{field}', check=False))
    return values


def validate_emacs(platform):
    result = run([ROOT / 'scripts/platform-tools', 'emacs-check', platform], timeout=900)
    if result.returncode:
        raise Problem('Emacs configuration failed its check. If packages are missing, run '
                      'dotfiles deps --emacs, then retry. Add --verbose for details.')


def repository():
    value = git('rev-parse', '--show-toplevel', check=False)
    if not value or Path(value).resolve() != ROOT:
        raise Problem('This is an archive, not a Git checkout. Use dotfiles pull --local.')


def require_finished_git_operation():
    for name in ('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply'):
        path = Path(git('rev-parse', '--git-path', name))
        if (ROOT / path).exists():
            raise Problem('A Git operation is unfinished. Run git -C ~/dotfiles status and finish or abort it before continuing.')


def upstream():
    """The update source is the current branch's upstream, e.g. origin/main."""
    branch = git('symbolic-ref', '--quiet', '--short', 'HEAD', check=False)
    if not branch:
        raise Problem('Detached checkout: check out a branch before pulling or pushing.')
    ref = git('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}', check=False)
    if not ref:
        raise Problem('No update source is selected. Clone the repository per the README, or run '
                      f'git branch --set-upstream-to origin/{branch} from the checkout.')
    remote = ref.split('/', 1)[0]
    return remote, ref, branch


def fetch(remote):
    return run(['git', 'fetch', '--no-tags', '--', remote]).returncode == 0


def ahead_behind(ref):
    ahead, behind = map(int, git('rev-list', '--left-right', '--count', f'HEAD...{ref}').split())
    return ahead, behind


def source_issues(remote, ref, fetched, offline):
    issues = []
    if offline:
        issues.append('Update source not checked (offline).')
    elif not fetched:
        issues.append('Update source unavailable; the comparison below may be stale.')
    if git('rev-parse', '--verify', ref, check=False):
        ahead, behind = ahead_behind(ref)
        if ahead and behind:
            issues.append(f'Local and source histories diverged ({ahead} local, {behind} source commits); run dotfiles pull to integrate saved commits, then dotfiles push.')
        elif ahead:
            issues.append(f'{ahead} local commit(s) are not in the selected source; run dotfiles push to publish them.')
        elif behind:
            issues.append(f'{behind} update(s) waiting in the selected source; run dotfiles pull.')
    return issues


def status(args):
    ui = Terminal()
    ui.title('Status')
    ui.section('This computer')
    issues = []
    selected = mode()
    ui.row('Mode', selected)
    if selected == 'unselected':
        issues.append('Choose a mode: dotfiles mode personal OR dotfiles mode work.')
    name, email = identity()
    if not name or not email:
        issues.append('Set an identity: dotfiles identity "Your Name" "your@email.example".')
    try:
        platform = platform_name(args.platform)
        ui.row('Platform', PLATFORMS[platform])
        missing = dependency_problem(platform)
        if missing:
            issues.append(missing)
        if not shutil.which('stow'):
            issues.append('Links not checked: Stow is missing.')
        else:
            changes = link_plan(platform)
            for path, action in changes.items():
                issues.append(f'{"Missing link" if action == "LINK" else "Obsolete link"}: ~/{path}; run dotfiles pull.')
    except Problem as error:
        issues.append(str(error))
    ui.section('Global Git identity')
    ui.row('Name', name or 'Not set')
    ui.row('Email', email or 'Not set')
    ui.section('Update source')
    try:
        repository()
        if git('status', '--porcelain', '--untracked-files=no'):
            issues.append('Uncommitted changes: review git diff, then run dotfiles push to save and publish your edits.')
        if git('ls-files', '--others', '--exclude-standard'):
            issues.append('New files: dotfiles push will include them unless ignored by Git.')
        remote, ref, branch = upstream()
        ui.row('Source', ref)
        fetched = not args.offline and fetch(remote)
        ui.row('Branch', branch)
        issues += source_issues(remote, ref, fetched, args.offline)
    except Problem as error:
        ui.row('Source', 'Not verified')
        issues.append(str(error))
    if issues:
        ui.section('What needs attention')
        for issue in issues:
            ui.text(issue, prefix='- ')
        ui.result('Needs attention.', 'warning')
        ui.blank()
        return 1
    ui.result('In sync with selected source.')
    ui.blank()
    return 0


def apply_configuration(args):
    ui = Terminal()
    if mode() == 'unselected':
        raise Problem('Choose a mode first: dotfiles mode personal OR dotfiles mode work.')
    platform = platform_name(args.platform)
    # Fail before modifying links, mode state or package state.
    problem = dependency_problem(platform)
    if problem:
        raise Problem(problem)
    link_plan(platform)
    if args.command == 'check':
        ui.result('Ready to apply configuration. No changes made.')
        ui.blank()
        return
    if 'emacs' in packages(platform):
        ui.note('Checking the Emacs configuration without installing packages...')
        validate_emacs(platform)
    run([ROOT / 'scripts/mode-tool', mode()], check=True)
    run([ROOT / 'manage-stow', 'restow', *packages(platform)], check=True)
    ui.result('Configuration applied.')
    ui.note('Restart affected applications or open a new terminal.')


def pull(args):
    ui = Terminal()
    ui.title('Pull')
    ui.blank()
    ref = None
    if not args.local:
        ui.note('Checking the update source...')
        repository()
        require_finished_git_operation()
        if git('status', '--porcelain', '--untracked-files=no'):
            raise Problem('Uncommitted changes: review git diff, then run dotfiles push to save and publish your edits, including new files not ignored by Git. Nothing pulled or deployed.')
        remote, ref, branch = upstream()
        before = git('rev-parse', 'HEAD')
        if not fetch(remote):
            raise Problem('Update source unavailable; nothing pulled or deployed.')
        ahead, behind = ahead_behind(ref)
        if behind:
            if ahead:
                result = run(['git', 'rebase', ref])
                if result.returncode:
                    raise Problem('Could not rebase local commits onto the source. Nothing deployed.\n'
                                  'Run git -C ~/dotfiles status. Resolve conflicts, git add the resolved files, then git rebase --continue; or git rebase --abort to return to your saved commits.\n'
                                  'After resolving, run dotfiles pull, then dotfiles push.\n' + result.stdout + result.stderr)
            else:
                git('merge', '--ff-only', ref)
            changed = git('diff', '--name-only', before, 'HEAD', '--',
                          'dotfiles', 'manage-stow', 'scripts', 'stow/dotfiles')
            if changed:
                ui.note('The dotfiles tool itself was updated; run this command again to use the new version.')
    apply_configuration(args)
    if args.local:
        ui.result('Applied local checkout only.', 'warning')
        ui.note('The update source was not checked.')
    else:
        if not all(identity()):
            raise Problem('Configuration applied, but Git identity is missing: run dotfiles identity "Name" "email".')
        ahead = int(git('rev-list', '--count', f'{ref}..HEAD'))
        if ahead:
            ui.result('Source updates applied. Local commits are ready to publish.')
            ui.note('Run dotfiles push to make them available to other computers.')
        else:
            ui.result('In sync with selected source.')
        ui.note('Other computers may still have unpublished edits.')
    ui.blank()


def describe_changes(lines):
    """Turn git status --porcelain lines into plain-language groups."""
    groups = {'New files': [], 'Changed': [], 'Deleted': []}
    for line in lines:
        code, path = line[:2], line[3:]
        if code == '??':
            groups['New files'].append(path)
        elif 'D' in code:
            groups['Deleted'].append(path)
        else:
            groups['Changed'].append(path)
    return {name: paths for name, paths in groups.items() if paths}


def scan_staged_changes():
    """Publish only after a secret scan of the staged changes; the repo is public."""
    if not shutil.which('gitleaks'):
        raise Problem('Push requires the gitleaks secret scanner, and it is not installed. '
                      'Run dotfiles deps, then retry. '
                      'The changes above are staged but not committed; git restore --staged . unstages them.')
    for command in (['gitleaks', 'git', '--staged', '--redact', '--no-banner'],
                    ['gitleaks', 'protect', '--staged', '--redact', '--no-banner'],
                    ['gitleaks', 'detect', '--staged', '--redact', '--no-banner']):
        result = run(command)
        if result.returncode == 0:
            return
        if 'unknown command' not in (result.stdout + result.stderr).lower():
            raise Problem('The secret scan found something to review. The changes are staged but '
                          'nothing was committed or published. Remove the flagged content '
                          '(git restore --staged . unstages everything), then retry. '
                          'Add --verbose for the scan output.')
    raise Problem('The installed gitleaks is too old to scan staged changes; run dotfiles deps and retry.')


def push(args):
    ui = Terminal()
    ui.title('Push')
    repository()
    require_finished_git_operation()
    remote, ref, branch = upstream()
    if mode() == 'unselected' or not all(identity()):
        raise Problem('Choose a mode and set its Git identity before publishing: dotfiles mode personal OR work; dotfiles identity "Name" "email".')
    ui.row('Remote', remote)
    ui.row('Branch', branch)
    pending = git('status', '--porcelain').splitlines()
    committed = False
    if pending:
        ui.section('Changes to save and publish')
        for name, paths in describe_changes(pending).items():
            ui.text(name + ':', style='label')
            for path in paths:
                ui.text(path, indent=4)
        ui.note('Everything listed is committed and published to the public remote; '
                'Git ignore rules were already applied.')
        if not args.yes:
            if not sys.stdin.isatty():
                raise Problem('Push confirms changes before committing. Run it in an interactive '
                              'terminal, or pass --yes to accept the listed changes.')
            try:
                answer = input('\nSave and publish these changes? [y/N] ')
            except EOFError:
                answer = ''
            if answer.strip().lower() not in ('y', 'yes'):
                ui.result('Nothing was committed or published.')
                ui.blank()
                return
        git('add', '--all', '--', '.')
        scan_staged_changes()
        git('commit', '-m', args.message or 'Update shared dotfiles')
        committed = True
        ui.note('Saved local commit ' + git('rev-parse', '--short', 'HEAD') + '.')
    if not fetch(remote):
        raise Problem(('Local commits are saved; nothing published.\n' if committed else '') +
                      'The update source is unavailable.')
    ahead, behind = ahead_behind(ref)
    if behind:
        raise Problem('The source has newer commits. Your edits are saved locally. Run dotfiles pull to integrate the updates, then dotfiles push again. Nothing published.')
    if not ahead:
        ui.result('No commits to publish.')
        ui.blank()
        return
    result = run(['git', 'push', '--', remote, f'HEAD:{branch}'])
    if result.returncode:
        raise Problem('Push failed; your commits remain saved locally. If the source changed, run dotfiles pull, then dotfiles push again.\n' + result.stdout + result.stderr)
    ui.result('Changes published.')
    ui.note('Run dotfiles pull on your other computers to retrieve and apply them.')
    ui.blank()


def help_text():
    ui = Terminal()
    ui.title('Quick guide')
    ui.section('Everyday commands')
    ui.row('dotfiles status', 'Check this computer and its update source')
    ui.row('dotfiles pull', 'Retrieve and apply shared settings')
    ui.row('dotfiles push', 'Review, save, scan, and publish your edits')
    ui.row('dotfiles help', 'Show this reminder')
    ui.row('.files', 'Alias for dotfiles, if that reads more naturally')
    ui.section('Setup & preferences')
    ui.row('dotfiles mode personal|work', 'Choose this computer\'s mode; saved locally')
    ui.row('dotfiles identity "Name" "email"', 'Set the selected mode\'s Git identity')
    ui.row('dotfiles deps', 'Install missing tools and Emacs packages')
    ui.row('dotfiles deps --emacs', 'Install Emacs packages only')
    ui.section('Offline use')
    ui.row('dotfiles status --offline', 'Check local state without contacting the source')
    ui.row('dotfiles pull --local', 'Apply local files without checking for updates')
    ui.section('Good to know')
    ui.note('Push lists every change and asks for confirmation before committing, then scans the staged content for credentials before publishing anything to the public remote. Use -m "description" for a commit message and --yes to accept a reviewed list.')
    ui.note('Status checks the selected source, not another computer\'s unpublished edits.')
    ui.note('Pull rebases saved local commits when needed. It never publishes or installs software.')
    ui.note('For underlying tool output, add --verbose.')
    ui.blank()
    ui.row('Guide', ROOT / 'docs/guide.md')
    ui.row('Manual', 'man dotfiles')
    ui.blank()


def main():
    if any(arg in ('-h', '--help') for arg in sys.argv[1:]):
        sys.argv = [sys.argv[0], 'help']
    parser = argparse.ArgumentParser(description='One command for this computer’s shared settings.',
        epilog='Guide: ' + str(ROOT / 'docs/guide.md'))
    parser.add_argument('command', nargs='?', default='help',
                        choices=['help', 'status', 'pull', 'push', 'check', 'install-emacs'])
    parser.add_argument('platform', nargs='?', choices=list(PLATFORMS))
    parser.add_argument('--verbose', action='store_true', help='show underlying tool output')
    parser.add_argument('--offline', action='store_true', help='status: skip contacting the update source')
    parser.add_argument('--local', action='store_true', help='pull: apply local files without fetching')
    parser.add_argument('-m', '--message', help='push: commit message for local edits')
    parser.add_argument('-y', '--yes', action='store_true',
                        help='push: skip the confirmation prompt (the review list and secret scan still run)')
    args = parser.parse_args()
    global VERBOSE
    VERBOSE = args.verbose
    if args.command == 'help':
        help_text()
        return 0
    if args.offline and args.command != 'status' or args.local and args.command != 'pull':
        raise Problem('--offline is for status; --local is for pull.')
    if args.message is not None and args.command != 'push':
        raise Problem('--message is for push.')
    if args.yes and args.command != 'push':
        raise Problem('--yes is for push.')
    if args.command == 'push' and args.platform:
        raise Problem('Push publishes the shared repository; it does not take a platform.')
    if (args.command in ('pull', 'push', 'check', 'install-emacs')
            and run(['id', '-u'], check=True).stdout.strip() == '0' and not root_allowed(args.platform)):
        raise Problem('Run dotfiles as your regular user.')
    if args.command == 'status':
        return status(args)
    if args.command == 'install-emacs':
        ui = Terminal()
        ui.title('Emacs packages')
        platform = platform_name(args.platform)
        if 'emacs' not in packages(platform):
            ui.result(f'Emacs is not deployed on {PLATFORMS[platform]}; nothing to install.')
            ui.blank()
            return 0
        if mode() == 'unselected':
            raise Problem('Tools installed. Choose a mode, then run dotfiles deps --emacs.')
        result = run([ROOT / 'scripts/platform-tools', 'emacs-install', platform], timeout=900)
        if result.returncode:
            raise Problem('Emacs package installation failed. Add --verbose for details.')
        ui.result('Emacs packages installed and configuration validated.')
        ui.blank()
    elif args.command == 'push':
        push(args)
    elif args.command == 'pull':
        pull(args)
    else:
        apply_configuration(args)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Problem, OSError) as error:
        ui = Terminal(sys.stderr)
        ui.result('Unable to complete this command.', 'error')
        for line in str(error).splitlines():
            ui.text(line)
        ui.blank()
        sys.exit(1)
