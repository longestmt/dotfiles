# Dependencies are installed explicitly, never downloaded by shell startup.
# Homebrew, common Linux packages, and optional user-installed plugins.
_dotfiles_load_zsh_plugin() {
    local plugin=$1 base
    local -a bases=(
        "${XDG_DATA_HOME:-$HOME/.local/share}/zsh/plugins"
        "${HOMEBREW_PREFIX:-/opt/homebrew}/share"
        /usr/local/share /usr/share /usr/share/zsh/plugins
    )
    for base in "${bases[@]}"; do
        if [[ -r "$base/$plugin/$plugin.zsh" ]]; then
            source "$base/$plugin/$plugin.zsh"
            return
        fi
    done
    # A minimal machine can use the shell without optional packages.
    return 0
}

_dotfiles_load_zsh_plugin zsh-autosuggestions
_dotfiles_load_zsh_plugin zsh-history-substring-search
HISTORY_SUBSTRING_SEARCH_ENSURE_UNIQUE=1
