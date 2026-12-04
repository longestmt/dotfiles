;;; eat-codex.el --- Launch Codex in an Eat terminal -*- lexical-binding: t; -*-

(use-package eat
  :ensure t
  :commands eat)

(defun eat-codex--executable ()
  "Return the Codex executable, including its installer fallback."
  (or (executable-find "codex")
      (let ((fallback (expand-file-name "~/.local/bin/codex")))
        (and (file-executable-p fallback) fallback))
      (user-error "Cannot find Codex; expected it on PATH or at ~/.local/bin/codex")))

;;;###autoload
(defun eat-codex ()
  "Start Codex in a new Eat terminal rooted at the home directory."
  (interactive)
  (let ((default-directory (file-name-as-directory
                            (expand-file-name "~")))
        (eat-buffer-name "*eat-codex*"))
    (eat (shell-quote-argument (eat-codex--executable)) t)))

(provide 'eat-codex)
;;; eat-codex.el ends here
