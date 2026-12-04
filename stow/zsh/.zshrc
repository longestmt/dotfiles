# Keep repeated shell startup from duplicating PATH entries.
typeset -U path PATH
path=("$HOME/.local/bin" $path)
unset DOTFILES_MODE
[[ ! -r "$HOME/.config/dotfiles/shell.sh" ]] || source "$HOME/.config/dotfiles/shell.sh"
if [[ ${DOTFILES_MODE:-} == personal && -d "$HOME/.lmstudio/bin" ]]; then
    path+=("$HOME/.lmstudio/bin")
fi
if [[ -n ${HOMEBREW_PREFIX:-} && -d "$HOMEBREW_PREFIX/opt/openjdk/bin" ]]; then
    path=("$HOMEBREW_PREFIX/opt/openjdk/bin" $path)
fi
export PATH
export NVM_DIR="$HOME/.nvm"
[[ ! -s "$NVM_DIR/nvm.sh" ]] || source "$NVM_DIR/nvm.sh"
if (( $+commands[nvim] )); then export EDITOR=nvim; else export EDITOR=vi; fi
export VISUAL="$EDITOR"
if [[ ${DOTFILES_MODE:-} == personal ]] && (( $+commands[freeciv-gtk4] )); then alias freeciv=freeciv-gtk4; fi

# Stow deploys these authored modules; generated state stays outside the repo.
source "$HOME/.config/zsh/shell.zsh"
source "$HOME/.config/zsh/tools.zsh"
source "$HOME/.config/zsh/plugins.zsh"
source "$HOME/.config/zsh/bindings.zsh"
source "$HOME/.config/zsh/help.zsh"

[[ ! -r "$HOME/.zshrc.local" ]] || source "$HOME/.zshrc.local"
# Install the highlighter after widgets (including machine-local widgets).
_dotfiles_load_zsh_plugin zsh-syntax-highlighting
unfunction _dotfiles_load_zsh_plugin

# Only real terminal prompts: keep `zsh -ic ...` and redirected output quiet.
if [[ ${ZSH_SHOW_HINTS:-1} != 0 && -o interactive && -t 0 && -t 1 && -z ${ZSH_EXECUTION_STRING:-} ]]; then
    zsh-hints
fi
