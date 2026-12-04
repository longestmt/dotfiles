# Everyday guide

[← README](../README.md) · [Configuration reference](configuration.md)

**Settings travel. Documents and credentials stay on each computer. Each
computer remembers its mode.** The `~` in a path means your home folder. Keep
the `dotfiles` folder in place: applications use links into it.

## Remember the commands

| I want to… | Run |
| --- | --- |
| See what needs attention | `dotfiles status` |
| Retrieve and apply shared settings | `dotfiles pull` |
| Save and publish this computer's edits | `dotfiles push` |
| Install missing software | `dotfiles deps` |
| Choose personal or work | `dotfiles mode personal` or `dotfiles mode work` |
| Set this mode's Git name and email | `dotfiles identity "Name" "email"` |
| See a short reminder | `dotfiles help` (or `.files help`) |
| Read the command manual | `man dotfiles` |
| Remember terminal shortcuts | `zsh-help` |

The shell defines `dotfiles` (and the `.files` alias) once settings are linked;
on a brand-new computer, before that first deployment, run
`~/dotfiles/dotfiles` instead.

## Understand status

`dotfiles status` checks your mode, Git identity, links, dependencies, and how
this checkout compares to the shared source. It fetches Git metadata but never
changes files or installs software.

| Message | Next step |
| --- | --- |
| In sync with selected source | Nothing to do |
| Uncommitted changes | Review `git -C ~/dotfiles diff`, then run `dotfiles push` |
| Local commits not in source | Run `dotfiles push` |
| Updates waiting | Run `dotfiles pull` |
| Histories diverged | Run `dotfiles pull` to rebase; resolve conflicts if reported |
| Missing or obsolete link | Run `dotfiles pull` |
| Link conflict | See "Resolve a conflict" below |
| Missing dependencies | Run `dotfiles deps`, then pull again |
| Source unavailable or not checked | Reconnect; `status --offline` checks local state only |

Status cannot see another computer's uncommitted edits. A new terminal prints
`dotfiles: N update(s) waiting` when the checkout is behind the source — that
comparison uses the last fetched state and never contacts the network itself.

## Update settings

`dotfiles pull` fetches the shared source, fast-forwards when possible, and
rebases your saved local commits onto newer source commits when necessary. It
then checks dependencies and link conflicts, validates the Emacs configuration
in batch without downloading anything, and refreshes links. Tracked edits must
be saved first — run push to save and publish them. Pull never publishes and
never installs packages. When the pull updates the dotfiles tool itself, it
asks you to run pull once more so the new version applies the rest.

`dotfiles push` lists every new, changed, and deleted file it is about to
commit and waits for your confirmation. It then scans the staged content for
credentials (gitleaks) and only after that commits and publishes to the public
remote. Describe the change with `dotfiles push -m "Show hostname in prompt"`;
pass `--yes` to accept a reviewed list without the prompt. If another computer
published first, push saves your edits locally and asks you to pull, then push
again. A failed push keeps your saved commits for retrying. Push never
force-pushes.

Without a connection, `dotfiles pull --local` applies the files already on this
computer and reports that the update source was not checked.

## Keep personal and work separate

Work mode uses `~/org-work` for inbox, captures, tasks, archives, and journals;
`~/roam-work` is reserved for Org-roam. Personal mode uses `~/org` and
`~/roam`. Restore personal notes separately; for new work notes, create
`~/org-work/inbox.org` in Emacs.

Work mode skips the personal Inbox/IRC workspaces, personal Emacs integrations,
and personal-only shell settings. The core editor, terminal tools, and
shortcuts stay shared. Changing modes requires an Emacs restart and a new
terminal. Use separate OS user accounts if both activities must share one
computer.

Git refuses ordinary commits until a mode is selected and an identity exists.
Work mode never falls back to the personal identity. Check the effective email
inside any project with `git config user.email`. Git identity is the name on
commits, not a GitHub login.

Both work-note folders get real `.gitignore` files (including hidden files,
including the file itself). `.gitignore` cannot protect files already tracked,
files added with `git add -f`, or anything copied elsewhere — treat it as a
guardrail, not a boundary.

## Change a preference

Machine-local overrides always win over shared defaults and never travel:

| File | Purpose |
| --- | --- |
| `~/.zshrc.local` | Zsh interactive preferences (e.g. `ZSH_SHOW_HINTS=0`, `zsh-keymap vi`, `DOTFILES_DIR` if the checkout is not at `~/dotfiles`) |
| `~/.zprofile.local` | Zsh login environment |
| `~/.bashrc.local`, `~/.bash_profile.local` | Bash equivalents |
| `~/.gitconfig.local` | Git preferences on top of the selected mode |
| `~/.gitconfig.personal`, `~/.gitconfig.work` | The mode's identity and final overrides (written by `dotfiles identity`) |
| `~/.config/emacs/local.el` | Emacs settings, including the machine's IRC details (see below) |

To give one machine its IRC connection:

```elisp
;; ~/.config/emacs/local.el (this computer only)
(setopt startup-workspaces-irc-nick "your-nick")
(setopt startup-workspaces-irc-channel "#your-channel")
```

plus a matching `machine irc.libera.chat login your-nick password …` line in
`~/.authinfo`. Without them, personal-mode Emacs simply opens no IRC tab.

For a change you want on other computers, edit the repository (editing a linked
file such as `~/.zshrc` edits the repository), review `git diff`, then run
`dotfiles push`. On the other computers, run `dotfiles pull`. New files are
included automatically unless ignored by Git. Keep computer-only files outside
the checkout or add ignore rules first. To publish only selected edits, use Git
directly.

## Resolve a conflict

If pull reports a Git rebase conflict, your edits are saved in commits. From
`~/dotfiles`, run `git status`, resolve the marked conflicts, `git add` the
resolved files, and run `git rebase --continue` (repeat if needed). To return
to your saved commits instead, run `git rebase --abort`. After completing the
rebase, run `dotfiles pull` to apply the settings, then `dotfiles push` to
publish. Nothing is deployed while a rebase is unresolved.

A link conflict means an existing file occupies a path Stow needs. Inspect it
and move it aside before retrying; Stow does not overwrite it. For example,
**only if `~/.zshrc` is the reported conflict**:

```sh
mv ~/.zshrc ~/.zshrc.before-dotfiles-$(date +%Y%m%d-%H%M%S)
dotfiles pull
```

Handle each reported path separately and preserve settings you still need.
Avoid `stow --adopt`: it imports existing files into the repository, which could
sweep in private content. To roll back, remove the package's links with
`./manage-stow remove PACKAGE` from the checkout, then restore your backup.

## Software installation

Only `dotfiles deps` installs software. It installs platform tools and Emacs
packages; `dotfiles deps --emacs` handles only Emacs packages. Neither starts
services or changes your login shell. On Arch, the full system upgrade uses
pacman's confirmation prompt; Paru is reused if working or built as your
regular user from the AUR. On Debian, apt refreshes its package lists and asks
before installing; packages in `dependencies/debian-optional` (eza, starship,
and others) are skipped when the running release does not offer them. Emacs is
not part of the Debian platform, so `deps --emacs` has nothing to do there.
Package versions are not pinned.

For Stow alone: `brew install stow` on Mac, `sudo pacman -Syu --needed stow`
on Arch (also a full upgrade), or `apt install stow` on Debian. See the [GNU Stow
manual](https://www.gnu.org/software/stow/manual/stow.html).
