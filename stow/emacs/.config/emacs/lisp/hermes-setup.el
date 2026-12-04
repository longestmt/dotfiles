;;; hermes-setup.el --- Local Hermes configuration -*- lexical-binding: t; -*-

(use-package hermes
  :vc (:url "https://git.thanosapollo.org/emacs-hermes" :lisp-dir "lisp")
  :custom (hermes-dashboard-transport-url "http://127.0.0.1:9119"))
;;  :custom (hermes-dashboard-transport-url "http://192.168.1.212:9119"))

(provide 'hermes-setup)
;;; hermes-setup.el ends here
