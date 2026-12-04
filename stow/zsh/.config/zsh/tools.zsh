# fzf 0.48+ supplies bindings for both Emacs and Vi keymaps.
if (( $+commands[fzf] )); then
    if (( $+commands[fd] )); then
        export FZF_DEFAULT_COMMAND='fd --type f --hidden --exclude .git --strip-cwd-prefix'
        export FZF_CTRL_T_COMMAND="$FZF_DEFAULT_COMMAND"
        export FZF_ALT_C_COMMAND='fd --type d --hidden --exclude .git --strip-cwd-prefix'
    fi
    export FZF_DEFAULT_OPTS='--height=60% --layout=reverse --border=rounded'
    if (( $+commands[bat] )); then
        export FZF_CTRL_T_OPTS="--preview 'bat --color=always --style=numbers --line-range=:300 -- {}'"
    fi
    source <(fzf --zsh)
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
