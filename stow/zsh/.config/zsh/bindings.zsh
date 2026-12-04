# Select a keymap without resetting the fzf/plugin bindings in either map.
# Persist a preference with `zsh-keymap vi` in ~/.zshrc.local.
zsh-keymap() {
    if (( $# != 1 )); then
        print -u2 'Usage: zsh-keymap emacs|vi'
        return 2
    fi
    case $1 in
        emacs) bindkey -e ;;
        vi) bindkey -v ;;
        *) print -u2 'Usage: zsh-keymap emacs|vi'; return 2 ;;
    esac
    typeset -g ZSH_KEYMAP=$1
}
zsh-keymap "${ZSH_KEYMAP:-emacs}" || zsh-keymap emacs
# Hundredths of a second: keep Escape responsive while allowing key sequences.
KEYTIMEOUT=20

() {
    local keymap up=up-line-or-beginning-search down=down-line-or-beginning-search
    if (( $+widgets[history-substring-search-up] )); then
        up=history-substring-search-up
        down=history-substring-search-down
    else
        autoload -Uz up-line-or-beginning-search down-line-or-beginning-search
        zle -N up-line-or-beginning-search
        zle -N down-line-or-beginning-search
    fi
    zmodload zsh/terminfo
    for keymap in emacs viins vicmd; do
        bindkey -M "$keymap" '^[[A' "$up"
        bindkey -M "$keymap" '^[[B' "$down"
        bindkey -M "$keymap" '^[OA' "$up"
        bindkey -M "$keymap" '^[OB' "$down"
        [[ -z ${terminfo[kcuu1]} ]] || bindkey -M "$keymap" "$terminfo[kcuu1]" "$up"
        [[ -z ${terminfo[kcud1]} ]] || bindkey -M "$keymap" "$terminfo[kcud1]" "$down"
    done
}
# Ctrl+F/B retain Emacs character motion; Alt+F/B move by word.
# Right arrow accepts an autosuggestion; Ctrl+P/N retain ordinary history motion.
