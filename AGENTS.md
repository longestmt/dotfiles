# Working in this repository

This is a personal GNU Stow dotfiles repository, public on GitHub, maintained
by its owner with help from coding agents. This page is the shared operating
manual for both.

## Architecture

- `stow/<package>/` — the configuration itself. Each package mirrors paths
  below `$HOME` (`stow/zsh/.zshrc` → `~/.zshrc`). Deployment always uses
  `--no-folding`: files become symlinks, directories stay real so application
  state is never swallowed into the repository.
- `platforms/{mac,arch,debian}` — the Stow packages each OS deploys. Debian is
  the server platform: no Emacs, and the only one where root may run `dotfiles`.
- `modes/{personal,work}/` — per-computer defaults: `name` is the label,
  `gitconfig` the identity include chain. The local choice is a symlink at
  `~/.config/dotfiles/current` into `modes/`; it is local state, never tracked.
- `dotfiles` (repo root) — the user-facing command. It dispatches `mode` and
  `identity` to `scripts/mode-tool`, `deps` to `scripts/platform-tools`, and
  everything else to `scripts/dotfiles.py`. The deployed shell configs define
  a `dotfiles` shell function (plus alias `.files`) that points at this script;
  nothing is installed onto PATH, so the checkout is the only copy.
- `manage-stow` (repo root) — the lower-level link tool; `dotfiles pull` runs it
  as the final step, and it can be run by path for surgical work.
- `Brewfile` / `dependencies/{arch,debian,debian-optional}` — platform software installed by
  `dotfiles deps` (the only command that may install anything).
- `scripts/dotfiles_ui.py` — shared terminal presentation. `scripts/test`
  runs the two test suites in isolated homes with real Git/Stow; system tools
  (brew, apt, uname, id, emacs, gitleaks) are simulated inside `test-cli.py`.

## Invariants that keep the repository public-safe

1. **No identifiers beyond the `longestmt` handle in tracked files.** No real
   names, real emails, IRC nicknames or channels, hostnames, or machine paths.
   Commits use `1509654+longestmt@users.noreply.github.com`. Machine-local
   values belong to the documented local files: `~/.gitconfig.local`,
   `~/.gitconfig.{personal,work}`, `~/.{zshrc,zprofile,bashrc,bash_profile}.local`,
   `~/.config/emacs/{custom,local}.el`, `~/.authinfo`.
2. **No credentials, ever.** Secrets are read at runtime (auth-source, OS
   keychain). `.gitignore` blocks credential stores (`**/.authinfo*`,
   `**/.netrc`) and work-note folders; `dotfiles push` scans staged content
   with gitleaks before committing.
3. **Push is review-first.** It lists every pending change and asks for
   confirmation before committing; `--yes` accepts a reviewed list, and the
   secret scan always runs. Do not weaken this without the owner's approval.
4. **Pull never publishes and never installs.** It requires a clean tracked
   tree, fast-forwards or rebases saved local commits onto the upstream, stops
   on conflicts with an abort path, and only then refreshes links, mode
   defaults, and the batch Emacs check.
5. **Local state is never destroyed.** Stow stops on file conflicts (never
   `--adopt`); package removal keeps runtime files; work-note folders get real
   `.gitignore` files from `scripts/protect-work-notes`.
6. **Git refuses ordinary commits without a selected mode and identity**
   (`useConfigOnly` in `stow/git/.gitconfig`), so no identity is ever committed
   by accident.

## When changing things

- Command behavior or vocabulary → update `README.md`, `docs/guide.md`, and the
  man page (`stow/dotfiles/.local/share/man/man1/dotfiles.1`); run
  `scripts/test` before handoff.
- Deployment or link behavior → run `python3 scripts/test-deployment.py` at
  minimum. Tests must never touch the owner's live home; they run in temporary
  HOME directories with stubbed system tools.
- Emacs configuration → edit the Org sources in `stow/emacs`, never the
  generated `.el` files; those are excluded from Git and Stow.
- User-facing wording is asserted in `scripts/test-cli.py`; change messages and
  tests together.

## Documentation map

- `README.md` — orientation and quickstart.
- `docs/guide.md` — everyday use: commands, statuses, conflicts, preferences.
- `docs/configuration.md` — ownership, privacy model, shell and Emacs detail.
- `AGENTS.md` — this file: structure and rules for whoever edits the repo.
