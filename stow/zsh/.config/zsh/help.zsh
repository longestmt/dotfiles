# Shared renderer: terminal colors, aligned labels, and word-wrapped descriptions.
# All formatting uses Zsh builtins; redirected output and NO_COLOR stay plain.
_zsh_guide_wrap() {
    local text=$1 prefix=$2 continuation=$3 word line=''
    local -i width=$4
    local -a words=("${(@s: :)text}")
    for word in "${words[@]}"; do
        if [[ -n $line ]] && (( ${#line} + ${#word} + 1 > width )); then
            print -r -- "$prefix$line"
            prefix=$continuation
            line=''
        fi
        # Also handle a single command/path longer than the available space.
        while (( ${#word} > width )); do
            print -r -- "$prefix${word[1,width]}"
            prefix=$continuation
            word=${word[width+1,-1]}
        done
        [[ -z $line ]] || line+=' '
        line+=$word
    done
    [[ -z $line ]] || print -r -- "$prefix$line"
    return 0
}

_zsh_guide_section() {
    print
    _zsh_guide_wrap "$1" "  $guide_bold" '  ' $((guide_width - 2))
    printf '%s' "$guide_reset"
}

_zsh_guide_row() {
    local label=$1 description=$2 prefix
    if (( guide_width >= 64 && ${#label} <= 20 )); then
        printf -v prefix '  %s%-20s%s  ' "$guide_accent" "$label" "$guide_reset"
        _zsh_guide_wrap "$description" "$prefix" "${(l:24:: :)}" $((guide_width - 24))
    else
        # Stack the label and explanation in narrow terminals.
        _zsh_guide_wrap "$label" "  $guide_accent" "  " $((guide_width - 2))
        printf '%s' "$guide_reset"
        _zsh_guide_wrap "$description" '    ' '    ' $((guide_width - 4))
    fi
}

_zsh_guide_note() {
    _zsh_guide_wrap "$1" '  ' '  ' $((guide_width - 2))
}

_zsh_guide() {
    local variant=$1 guide_bold='' guide_accent='' guide_reset='' title
    local -i guide_width=${COLUMNS:-80}
    (( guide_width > 88 )) && guide_width=88
    (( guide_width < 20 )) && guide_width=20
    if [[ -t 1 && ${TERM:-dumb} != dumb && -z ${NO_COLOR:-} ]]; then
        guide_bold=$'\e[1m'
        guide_accent=$'\e[36m'
        guide_reset=$'\e[0m'
    fi
    if [[ $variant == hints ]]; then
        title="Zsh quick guide (${ZSH_KEYMAP:-emacs} bindings)"
    else
        title="Zsh command reference (${ZSH_KEYMAP:-emacs} bindings)"
    fi
    print
    _zsh_guide_wrap "$title" "  $guide_bold" '  ' $((guide_width - 2))
    print -r -- "${guide_reset}  ${guide_accent}${(pl:$((guide_width - 4))::─:)}${guide_reset}"

    if [[ $variant == hints ]]; then
        _zsh_guide_section 'Search & recall'
        _zsh_guide_row 'Ctrl+R' 'Search command history'
        _zsh_guide_row 'Ctrl+T' 'Find a file, with a preview'
        _zsh_guide_row 'Alt+C' 'Find a directory and enter it'
        _zsh_guide_row 'Up / Down' 'Search history for what you typed'
        _zsh_guide_section 'Navigate & inspect'
        _zsh_guide_row 'z NAME / zi' 'Jump to a known directory / choose one'
        _zsh_guide_row 'll / la / lt' 'List details / hidden files / tree'
        _zsh_guide_row 'Tab / Right' 'Complete a path / accept a suggestion'
        print
        _zsh_guide_row 'zsh-help' 'Full reference, examples, and editing modes'
        _zsh_guide_row 'dotfiles help' 'Setup, status, updates, and personal/work mode'
        _zsh_guide_row 'ZSH_SHOW_HINTS=0' 'Add to ~/.zshrc.local to hide this guide'
        print
        return
    fi

    _zsh_guide_section 'Search & navigation'
    _zsh_guide_row 'Ctrl+R' 'Search history; Enter selects a command to edit'
    _zsh_guide_row 'Ctrl+T' 'Find a file; Enter inserts its quoted path'
    _zsh_guide_row 'Alt+C' 'Find a directory and change to it'
    _zsh_guide_row 'Tab' 'Complete a command or path; repeat to cycle the menu'
    _zsh_guide_row 'Up / Down' 'Find history containing what you have typed'
    _zsh_guide_row 'Right arrow' 'At the end of a command, accept the suggestion'
    _zsh_guide_row 'z dotfiles' 'Jump to a visited directory matching "dotfiles"'
    _zsh_guide_row 'zi' 'Choose from remembered directories'
    _zsh_guide_row 'cd -' 'Return to the previous directory'
    print
    _zsh_guide_note 'In a fuzzy picker: type to filter, arrows to choose, Enter to select, Esc to cancel.'
    if [[ $OSTYPE == darwin* ]]; then
        _zsh_guide_note 'On macOS, set Option to send Meta/Escape for Alt shortcuts.'
    fi

    _zsh_guide_section 'Files & contents'
    _zsh_guide_row 'll' 'Detailed listing with Git status when available'
    _zsh_guide_row 'la' 'Detailed listing including hidden files'
    _zsh_guide_row 'lt' 'Two-level directory tree (requires eza)'
    _zsh_guide_row 'bat README.md' 'Read with syntax highlighting; q exits the pager'
    _zsh_guide_row 'fd config' 'Find filenames containing "config" below here'
    _zsh_guide_row "rg 'TODO'" 'Search file contents below this directory'
    _zsh_guide_row 'git branch | fzf' 'Filter a list interactively'
    print
    _zsh_guide_note 'fd and rg respect Git ignores and skip hidden files. Add --hidden to include hidden files; Ctrl+T already includes them.'

    _zsh_guide_section 'Tools behind the scenes'
    _zsh_guide_row 'eza' 'File listings used by ll, la, and lt'
    _zsh_guide_row 'zoxide' 'Remembers visited directories for z and zi'
    _zsh_guide_row 'starship' 'Directory, Git, and language info in the prompt'

    _zsh_guide_section 'Emacs editing (default)'
    _zsh_guide_row 'Ctrl+A / Ctrl+E' 'Beginning / end of line'
    _zsh_guide_row 'Ctrl+B / Ctrl+F' 'Backward / forward one character'
    _zsh_guide_row 'Alt+B / Alt+F' 'Backward / forward one word'
    _zsh_guide_row 'Ctrl+K / Ctrl+Y' 'Cut to end of line / paste cut text'
    _zsh_guide_row 'Ctrl+P / Ctrl+N' 'Previous / next command in history'
    _zsh_guide_row 'Ctrl+_' 'Undo the last edit'

    _zsh_guide_section 'Switch editing modes'
    _zsh_guide_row 'zsh-keymap vi' 'Use Vi editing: Esc for command mode, i for insert'
    _zsh_guide_row 'zsh-keymap emacs' 'Return to Emacs editing'
    print
    _zsh_guide_note 'Vi command mode supports w, b, 0, $, dw, and u. Search shortcuts work in either editing mode.'

    _zsh_guide_section 'Make it yours'
    _zsh_guide_note 'Add preferences to ~/.zshrc.local, then open a new terminal:'
    print
    _zsh_guide_row 'ZSH_SHOW_HINTS=0' 'Hide the startup guide; set to 1 to restore it'
    _zsh_guide_row 'zsh-keymap vi' 'Keep Vi editing as your default'
    print
    _zsh_guide_row 'zsh-hints' 'Show the short guide anytime'
    _zsh_guide_row 'zsh-help' 'Show this full reference anytime'
    print
    _zsh_guide_note 'Missing a tool? Install dependencies with dotfiles deps.'
    print
}

zsh-hints() { _zsh_guide hints; }
zsh-help() { _zsh_guide help; }
