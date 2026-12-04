# Fixed under ~/.config, just like the Git and GUI Emacs readers.
DOTFILES_MODE=work
if [ -r "$HOME/.config/dotfiles/current/name" ]; then
    IFS= read -r DOTFILES_MODE < "$HOME/.config/dotfiles/current/name" || :
fi
case "$DOTFILES_MODE" in personal|work) ;; *) DOTFILES_MODE=work ;; esac
export DOTFILES_MODE
