# longestmt's dotfiles

**Familiar tools on every computer, with personal and work settings kept distinct.**

This repository sets up Zsh, Bash, Git, and Emacs on **macOS and Arch Linux**,
and Zsh, Bash, and Git on **Debian servers**.

[Everyday guide](docs/guide.md) · [Configuration reference](docs/configuration.md)

## How it works

[GNU Stow](https://www.gnu.org/software/stow/manual/stow.html) links application
settings to the files in this folder. Editing a linked setting edits the
repository. Git carries the changes you choose to commit and share.

Each computer remembers its own **mode**:

| | Personal | Work |
| --- | --- | --- |
| Tools and shortcuts | Shared | Shared |
| Git identity | Handle + GitHub noreply address | Any name and email, saved locally |
| Notes and tasks | `~/org` | `~/org-work` |
| IRC and personal Emacs integrations | Enabled, configured per machine | Disabled |

What never travels: passwords (read at runtime through `auth-source` or the OS
keychain), per-machine Git identity overrides, every `*.local` shell and Git
override, the IRC nickname and channel (kept in `~/.config/emacs/local.el`),
and all notes folders. The details live in the
[privacy model](docs/configuration.md#privacy-model).

## First setup

On **Mac**, install Apple's Command Line Tools (`xcode-select --install`) and
[Homebrew](https://brew.sh). On **Arch**, start with Git and sudo available.
`deps` installs Stow and the other tools; on Arch it performs a **full system
upgrade** and installs Paru if needed. On **Debian**, start with Git; `deps`
installs through apt (with sudo, or directly as root). Debian is the server
platform: it may run as root, and it deploys no Emacs.

The repository is public, so cloning needs no account and no SSH keys:

```sh
git clone https://github.com/longestmt/dotfiles.git ~/dotfiles
cd ~/dotfiles
./dotfiles mode personal
./dotfiles deps
./dotfiles pull
```

On a **work computer**, choose `work` instead, and set the identity that goes
on work commits: `./dotfiles identity "Your Name" "you@work.example"`.

Open a new terminal after setup. On Arch or Debian, try `zsh`; use
`chsh -s /usr/bin/zsh` and log in again if you want it as your login shell.

**Publishing your own edits** asks for a GitHub sign-in once per computer —
browser-based, no key management: `gh auth login` (the `gh` tool is part of
`dotfiles deps`). Cloning and pulling never need it.

## Coming back later?

```sh
dotfiles status    # What needs attention on this computer?
dotfiles pull      # Retrieve and apply shared settings
dotfiles push      # Review, scan, save, and publish your configuration edits
dotfiles help      # Remind me how this works
```

`.files` works as an alias everywhere, if that reads more naturally. A new
terminal mentions when updates are waiting.

**"In sync with selected source" means this computer matches the shared Git
source it just checked.** Another computer may still have unpublished edits.

`pull` retrieves settings; `push` lists every change it is about to commit,
waits for confirmation, scans the staged content for credentials, and only then
publishes. Neither installs software. When software is missing, run
`dotfiles deps`. If something needs attention, the
[everyday guide](docs/guide.md) explains the next step. Run `zsh-help` for
terminal shortcuts.
