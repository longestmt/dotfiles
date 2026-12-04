# Scripted interactive shells have no line editor without a terminal. This also
# lets fzf restore shell options without trying to enable ZLE on a pipe.
[[ -t 0 && -t 1 ]] || unsetopt ZLE

# Keep existing history, including macOS's default history location.
HISTFILE=${HISTFILE:-$HOME/.zsh_history}
HISTSIZE=100000
SAVEHIST=80000
# `zsh -ic ...` does not import history through the prompt loop. Do not let
# tooling that launches such shells rewrite the user's existing history.
[[ -z ${ZSH_EXECUTION_STRING:-} ]] || SAVEHIST=0
setopt APPEND_HISTORY SHARE_HISTORY EXTENDED_HISTORY
setopt HIST_IGNORE_DUPS HIST_IGNORE_SPACE HIST_EXPIRE_DUPS_FIRST HIST_FIND_NO_DUPS
setopt AUTO_CD NO_BEEP INTERACTIVE_COMMENTS

# Completion metadata is generated state, never a Stow source file.
() {
    local cache_dir="${XDG_CACHE_HOME:-$HOME/.cache}/zsh"
    mkdir -p -m 700 "$cache_dir"
    autoload -Uz compinit
    # Ignore insecure completion directories rather than prompting on startup.
    compinit -i -d "$cache_dir/zcompdump-$ZSH_VERSION"
}
zmodload zsh/complist
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'
zstyle ':completion:*' group-name ''
zstyle ':completion:*:descriptions' format '%B%d%b'
