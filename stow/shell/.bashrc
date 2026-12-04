export SHELL
case $- in *i*) ;; *) return ;; esac
[ ! -f /etc/bashrc ] || . /etc/bashrc
case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) export PATH="$HOME/.local/bin:$PATH" ;;
esac
unset DOTFILES_MODE
[ ! -r "$HOME/.config/dotfiles/shell.sh" ] || . "$HOME/.config/dotfiles/shell.sh"
if [ "${DOTFILES_MODE:-}" = personal ] && [ -d "$HOME/.lmstudio/bin" ]; then
    case ":$PATH:" in
        *":$HOME/.lmstudio/bin:"*) ;;
        *) export PATH="$PATH:$HOME/.lmstudio/bin" ;;
    esac
fi
case "$(uname -s)" in
    Darwin) alias ls='ls -pG' ;;
    *) alias ls='ls -p --color=auto' ;;
esac
alias ll='ls -l'
alias grep='grep --color=auto'
if command -v ip >/dev/null 2>&1; then alias ip='ip -color=auto'; fi
if command -v zoxide >/dev/null 2>&1; then eval "$(zoxide init bash)"; fi
if command -v nvim >/dev/null 2>&1; then export EDITOR=nvim; else export EDITOR=vi; fi
export VISUAL="$EDITOR"
[ ! -r "$HOME/.bashrc.local" ] || . "$HOME/.bashrc.local"

# The dotfiles command runs from its checkout; nothing is installed onto PATH.
# Point DOTFILES_DIR elsewhere in ~/.bashrc.local if the checkout moves.
dotfiles() { "${DOTFILES_DIR:-$HOME/dotfiles}/dotfiles" "$@"; }
alias .files=dotfiles

# Mention waiting updates in new terminals without contacting the network:
# compare against the upstream ref fetched by the last pull or status.
_dotfiles_update_nudge() {
    command -v git >/dev/null 2>&1 || return 0
    local repo=${DOTFILES_DIR:-$HOME/dotfiles}
    [ -d "$repo/.git" ] || return 0
    local behind
    behind=$(git -C "$repo" rev-list --count 'HEAD..@{u}' 2>/dev/null) || return 0
    case $behind in ''|*[!0-9]*) return 0 ;; esac
    [ "$behind" -gt 0 ] && printf '%s\n' "dotfiles: $behind update(s) waiting — run dotfiles pull"
    return 0
}
if [ -t 0 ] && [ -t 1 ]; then
    _dotfiles_update_nudge
fi
unset -f _dotfiles_update_nudge
