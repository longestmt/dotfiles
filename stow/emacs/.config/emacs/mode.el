;;; mode.el --- Choose computer-specific defaults -*- lexical-binding: t; -*-

;; Read the saved choice directly: GUI Emacs need not inherit a shell environment.
(defconst dotfiles-mode
  (let ((file (expand-file-name "~/.config/dotfiles/current/name")))
    (if (and (file-readable-p file)
             (equal (with-temp-buffer
                      (insert-file-contents file)
                      (string-trim (buffer-string)))
                    "personal"))
        'personal
      'work))
  "Computer mode; an unconfigured computer uses conservative work defaults.")

(defconst dotfiles-org-directory
  (expand-file-name (if (eq dotfiles-mode 'personal) "~/org/" "~/org-work/")))

(defconst dotfiles-roam-directory
  (expand-file-name (if (eq dotfiles-mode 'personal) "~/roam/" "~/roam-work/")))

(provide 'dotfiles-mode)
;;; mode.el ends here
