"""Small, dependency-free terminal presentation shared by dotfiles commands."""
from datetime import datetime
import os
import shutil
import sys
import textwrap


class Terminal:
    def __init__(self, stream=None):
        self.stream = stream if stream is not None else sys.stdout
        self.width = max(20, min(88, shutil.get_terminal_size((80, 24)).columns))
        self.color = (self.stream.isatty() and os.environ.get('TERM', 'dumb') != 'dumb'
                      and 'NO_COLOR' not in os.environ)

    def paint(self, text, style):
        codes = {'heading': '1', 'label': '36', 'muted': '2',
                 'success': '1;32', 'warning': '1;33', 'error': '1;31'}
        return f'\033[{codes[style]}m{text}\033[0m' if self.color else text

    def blank(self):
        print(file=self.stream)

    def text(self, message, *, indent=2, style=None, prefix=''):
        continuation = ' ' * (indent + len(prefix))
        lines = textwrap.wrap(str(message), width=self.width,
                              initial_indent=' ' * indent + prefix,
                              subsequent_indent=continuation, break_on_hyphens=False)
        for line in lines:
            print(self.paint(line, style) if style else line, file=self.stream, flush=True)

    def title(self, name):
        self.blank()
        self.text(f'DOTFILES / {name}', style='heading')
        self.text('─' * (self.width - 4), style='muted')

    def section(self, name):
        self.blank()
        self.text(name, style='heading')

    def row(self, label, value):
        if self.width < 60 or len(label) > 16:
            self.text(label, style='label')
            self.text(value, indent=4)
        else:
            lines = textwrap.wrap(str(value), width=self.width - 20,
                                  break_on_hyphens=False) or ['']
            print('  ' + self.paint(f'{label:<16}', 'label') + '  ' + lines[0], file=self.stream)
            for line in lines[1:]:
                print(' ' * 20 + line, file=self.stream)

    def result(self, message, kind='success'):
        self.blank()
        self.text(message, style=kind)

    def note(self, message):
        self.text(message, style='muted')


def readable_time(value):
    """Keep stored timestamps precise; show them in the computer's local zone."""
    try:
        date = datetime.fromisoformat(value).astimezone()
    except ValueError:
        return value
    hour = date.strftime('%I:%M %p').lstrip('0')
    return f'{date:%b} {date.day}, {date.year} at {hour} {date:%Z}'


def mode_summary(mode, name, email, notice, ready, repository):
    ui = Terminal()
    ui.title('Computer mode')
    if notice:
        ui.result(notice)
    ui.section('This computer')
    ui.row('Mode', mode)
    if mode in ('personal', 'work'):
        ui.row('Notes', '~/org' if mode == 'personal' else '~/org-work')
        ui.row('Personal startup', 'Enabled' if mode == 'personal' else 'Disabled')
    else:
        ui.note('Choose a mode: dotfiles mode personal OR dotfiles mode work')
    ui.section('Git identity')
    ui.row('Name', name or 'Not set')
    ui.row('Email', email or 'Not set')
    if not name or not email:
        ui.note('Set it with: dotfiles identity "Your Name" "your@email.example"')
    if ready != 'yes':
        ui.result('Finish setup with dotfiles pull.', 'warning')
    ui.section('Reference')
    ui.row('Guide', repository + '/docs/guide.md')
    ui.blank()


if __name__ == '__main__':
    mode_summary(*sys.argv[1:])
