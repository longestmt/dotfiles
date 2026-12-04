;;; init.el --- Bootstrap the literate Emacs configuration -*- lexical-binding: t; -*-

;; The configuration itself lives in config.org.  Stow deploys that file as a
;; symlink, so resolve it before tangling: `org-babel-load-file' writes the
;; generated Elisp beside the real Org file and must load it from there too.
(require 'ob-tangle)
(require 'subr-x)
(defvar dotfiles-config-directory
  (file-name-directory (file-truename load-file-name)))
;; Downloads belong to `dotfiles deps`, never to validation or normal startup.
(unless (equal (getenv "DOTFILES_EMACS_ALLOW_INSTALL") "1")
  (defun dotfiles-no-package-install (&rest _)
    (error "Missing Emacs packages: run dotfiles deps --emacs"))
  (dolist (operation '(package-install package-refresh-contents package-vc-install))
    (advice-add operation :before #'dotfiles-no-package-install)))
;; Resolve beside init.el so an existing Stow deployment can load this helper
;; immediately after pulling, even before its new link has been restowed.
(load (expand-file-name "mode.el"
                        (file-name-directory (file-truename load-file-name)))
      nil 'nomessage)

(defun lakemacs/org-babel-load-file (file)
  "Tangle and load the real file referenced by FILE.
Resolving Stow symlinks keeps generated Elisp out of the deployed tree and
allows a newly installed configuration to bootstrap on its first start."
  (org-babel-load-file (file-truename file)))

(lakemacs/org-babel-load-file
 (expand-file-name "config.org" dotfiles-config-directory))

;;; init.el ends here
