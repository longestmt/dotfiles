# Preserve the login environment (.profile) before Bash settings.
[ ! -r "$HOME/.profile" ] || . "$HOME/.profile"
[ ! -r "$HOME/.bashrc" ] || . "$HOME/.bashrc"
[ ! -r "$HOME/.bash_profile.local" ] || . "$HOME/.bash_profile.local"
