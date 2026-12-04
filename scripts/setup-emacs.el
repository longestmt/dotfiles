;;; setup-emacs.el --- Install and validate Emacs packages -*- lexical-binding: t; -*-
(setq user-emacs-directory (expand-file-name "~/.config/emacs/"))
(defvar dotfiles-config-directory
  (expand-file-name "../stow/emacs/.config/emacs/"
                    (file-name-directory (file-truename load-file-name))))
(make-directory user-emacs-directory t)
;; use-package reports errors and continues; setup must fail instead.
(defvar dotfiles/setup-errors nil)
(advice-add 'display-warning :before
            (lambda (type message &optional level &rest _)
              (when (and (memq level '(:error :emergency))
                         (or (eq type 'use-package)
                             (and (listp type) (memq 'use-package type))))
                (push message dotfiles/setup-errors))))
(load (expand-file-name "early-init.el" dotfiles-config-directory) nil nil t)
(load (expand-file-name "init.el" dotfiles-config-directory) nil nil t)
(when dotfiles/setup-errors
  (error "Emacs setup failed: %S" dotfiles/setup-errors))
(message "Emacs configuration and packages loaded successfully")
