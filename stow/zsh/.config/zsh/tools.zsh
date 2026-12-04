# Debian installs fd and bat as fdfind and batcat; use the familiar names.
if (( ! $+commands[fd] && $+commands[fdfind] )); then alias fd=fdfind; fi
if (( ! $+commands[bat] && $+commands[batcat] )); then alias bat=batcat; fi
# fzf 0.48+ supplies bindings for both Emacs and Vi keymaps.
if (( $+commands[fzf] )); then
    # FZF_* commands run outside zsh, so they need the real executable names.
    _dotfiles_fd=${${commands[fd]:+fd}:-${commands[fdfind]:+fdfind}}
    _dotfiles_bat=${${commands[bat]:+bat}:-${commands[batcat]:+batcat}}
    if [[ -n $_dotfiles_fd ]]; then
        export FZF_DEFAULT_COMMAND="$_dotfiles_fd --type f --hidden --exclude .git --strip-cwd-prefix"
        export FZF_CTRL_T_COMMAND="$FZF_DEFAULT_COMMAND"
        export FZF_ALT_C_COMMAND="$_dotfiles_fd --type d --hidden --exclude .git --strip-cwd-prefix"
    fi
    export FZF_DEFAULT_OPTS='--height=60% --layout=reverse --border=rounded'
    if [[ -n $_dotfiles_bat ]]; then
        export FZF_CTRL_T_OPTS="--preview '$_dotfiles_bat --color=always --style=numbers --line-range=:300 -- {}'"
    fi
    # Older fzf (Debian 12) lacks --zsh; its package ships the bindings instead.
    if _dotfiles_fzf=$(fzf --zsh 2>/dev/null); then
        eval "$_dotfiles_fzf"
    elif [[ -r /usr/share/doc/fzf/examples/key-bindings.zsh ]]; then
        source /usr/share/doc/fzf/examples/key-bindings.zsh
        [[ ! -r /usr/share/doc/fzf/examples/completion.zsh ]] || source /usr/share/doc/fzf/examples/completion.zsh
    fi
    unset _dotfiles_fd _dotfiles_bat _dotfiles_fzf
fi

if (( $+commands[zoxide] )); then eval "$(zoxide init zsh)"; fi
if (( $+commands[eza] )); then
    alias ll='eza --long --header --git'
    alias la='eza --long --all --header --git'
    alias lt='eza --tree --level=2'
else
    alias ll='ls -lh'
    alias la='ls -lah'
fi

if (( $+commands[starship] )) && [[ ${TERM:-dumb} != dumb ]]; then
    export STARSHIP_CONFIG="${STARSHIP_CONFIG:-$HOME/.config/zsh/starship.toml}"
    eval "$(starship init zsh)"
fi

# The dotfiles command runs from its checkout; nothing is installed onto PATH.
# Point DOTFILES_DIR elsewhere in ~/.zshrc.local if the checkout moves.
dotfiles() { "${DOTFILES_DIR:-$HOME/dotfiles}/dotfiles" "$@"; }
alias .files=dotfiles

# Mention waiting updates in new terminals without contacting the network:
# compare against the upstream ref fetched by the last pull or status.
_dotfiles_update_nudge() {
    emulate -L zsh
    (( $+commands[git] )) || return 0
    local repo=${DOTFILES_DIR:-$HOME/dotfiles}
    [[ -d $repo/.git ]] || return 0
    local behind
    behind=$(command git -C "$repo" rev-list --count 'HEAD..@{u}' 2>/dev/null) || return 0
    (( behind )) && print -r -- "dotfiles: $behind update(s) waiting — run dotfiles pull"
    return 0
}
if [[ -o interactive && -t 0 && -t 1 && -z ${ZSH_EXECUTION_STRING:-} ]]; then
    _dotfiles_update_nudge
fi
unfunction _dotfiles_update_nudge
