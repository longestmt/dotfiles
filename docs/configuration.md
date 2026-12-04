# Configuration reference

[← README](../README.md) · [Everyday guide](guide.md)

Use this page when changing the shared configuration. For setup, updates,
conflicts, and personal/work use, follow the everyday guide. The rules that
keep this public repository safe are collected in `AGENTS.md`.

## File ownership

| Location | Purpose |
| --- | --- |
| `platforms/mac`, `platforms/arch`, `platforms/debian` | Lists of Stow packages; blank lines and comments allowed |
| `modes/personal`, `modes/work` | Defaults for each computer mode |
| `Brewfile`, `dependencies/arch`, `dependencies/debian` | Platform software dependencies |
| `dependencies/debian-optional` | Debian software installed when the release offers it |
| `stow/PACKAGE` | Authored settings; paths mirror your home folder |
| `~/.config/dotfiles/current` | Local symlink selecting this computer's mode |

| Stow package | Managed paths |
| --- | --- |
| `dotfiles` | `~/.config/dotfiles/shell.sh` (mode detection shared by shells and Emacs), `~/.local/share/man/man1/dotfiles.1` |
| `shell` | `~/.bash_profile`, `~/.bashrc`, `~/.inputrc` |
| `zsh` | `~/.zprofile`, `~/.zshrc`, authored `~/.config/zsh` files |
| `git` | `~/.gitconfig`, `~/.config/git/ignore` |
| `emacs` | Authored `~/.config/emacs` files |

Stow uses `--no-folding`: individual files are linked, keeping real parent
folders for application state.

The `dotfiles` command itself is **not** deployed by Stow. The shell configs
define it as a shell function pointing at the checkout
(`DOTFILES_DIR`, default `~/dotfiles`), with `.files` as an alias, so there is
exactly one copy of the tool and no installation step to break.

## Privacy model

The repository is public. The line is simple: tracked files contain nothing
identifying beyond the `longestmt` handle and its GitHub noreply address.
Everything personal lives in machine-local files that are ignored by Git and
never deployed by Stow:

| File | Purpose |
| --- | --- |
| `~/.zprofile.local`, `~/.zshrc.local` | Zsh login and interactive preferences |
| `~/.bash_profile.local`, `~/.bashrc.local` | Bash equivalents |
| `~/.gitconfig.local` | Common Git preferences after a mode is selected |
| `~/.gitconfig.personal`, `~/.gitconfig.work` | Mode-specific Git identity and final overrides |
| `~/.config/emacs/custom.el` | What Emacs Customize writes |
| `~/.config/emacs/local.el` | Emacs preferences, including this machine's IRC nickname/channel |
| `~/.authinfo` (or `.gpg`) | Credentials read at runtime via auth-source |
| `~/.config/dotfiles/current` | The local mode selection symlink |

With no mode selected, the shared `~/.gitconfig` leaves the identity empty and
refuses ordinary commits (`useConfigOnly`). Personal mode applies its handle
identity, then common preferences, then personal overrides. Work mode applies
common preferences, clears any inherited identity, then reads work overrides —
a work commit never carries the personal identity by default.

`.gitignore` covers every override file, the credential stores
(`**/.authinfo*`, `**/.netrc`), and the work-note folders `org-work/` and
`roam-work/`, so even a file accidentally copied into the checkout stays
untracked. `dotfiles push` adds a second net: a gitleaks scan of everything
staged before any commit is made.

## Shell

Emacs keys are the default regardless of `$EDITOR`. `zsh-keymap vi` switches
the current terminal; add it to `~/.zshrc.local` to keep it. `zsh-hints` shows
the short guide, `zsh-help` the full reference. `ZSH_SHOW_HINTS=0` hides
startup hints. Configure Option to send Meta/Escape on macOS for Alt shortcuts.

| Controls | Purpose |
| --- | --- |
| Ctrl+R / Ctrl+T / Alt+C | Search history / choose a file / enter a directory |
| Up/Down / Right | Search matching history / accept a suggestion |
| `z NAME` / `zi` | Jump to a remembered directory / choose one |
| `ll` / `la` / `lt` | Detailed files / hidden files too / directory tree |
| Ctrl+A/E, Alt+B/F | Beginning/end of line, previous/next word |

Shell startup never downloads anything. Plugins load from system package
locations or `$XDG_DATA_HOME/zsh/plugins`; missing optional tools are skipped.
History stays in `$HISTFILE` (normally `~/.zsh_history`), outside Git. The
default editor is `nvim`, falling back to `vi`. NVM and Homebrew OpenJDK
activate when installed. Starship's shared prompt is
`stow/zsh/.config/zsh/starship.toml`.

New terminals print `dotfiles: N update(s) waiting` when the checkout is behind
its upstream. The check compares against the last fetched upstream ref only —
no network access, no installation, no freshness claims.

## Emacs

Emacs 29+ starts from `init.el`, which tangles `config.org` and the enabled
`extras/` modules; generated `.el` files are excluded from Git and Stow.
Packages, backups, history, and local preferences live outside the repository.
Personal startup workspaces (Inbox, optional IRC) and personal integrations are
gated on the computer's mode; an unconfigured machine uses conservative work
defaults. IRC connects only on machines that set the nickname and channel in
`local.el`, and reads its password from auth-source.

`dotfiles pull` validates the configuration in batch Emacs without downloading
or connecting to anything; a failure tells you to run `dotfiles deps --emacs`.
Only `dotfiles deps --emacs` installs or upgrades packages.

## Advanced deployment and validation

`./manage-stow check|install|restow|remove PACKAGE...` (run by path from the
checkout) is the lower-level link tool. Package removal deletes links while
retaining local state; it never installs software or moves documents.

Run `scripts/test` for the offline suites: real-Stow deployment and the
user-facing CLI. They use isolated homes, real Git/Stow, and simulated package
managers, Emacs, and gitleaks. They do not perform an Arch system upgrade or
install anything.

Debian is the server platform. It deploys the `dotfiles`, `shell`, `zsh`, and
`git` packages without Emacs, and it is the only platform where `dotfiles` runs
as root. Debian names fd and bat `fdfind` and `batcat`; the Zsh configuration
aliases the familiar names and falls back to the packaged fzf key bindings
when fzf predates `fzf --zsh`.
