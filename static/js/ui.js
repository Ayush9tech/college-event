// Shared UI helpers: mobile nav, dismissible toasts, confirm modal, button loading, password toggle
(function () {
    document.addEventListener("DOMContentLoaded", function () {
        // 1. Mobile navigation menu toggle
        var menuBtn = document.getElementById("menu-toggle");
        var navMenu = document.getElementById("nav-menu");
        if (menuBtn && navMenu) {
            menuBtn.addEventListener("click", function () {
                var isOpen = navMenu.classList.toggle("is-open");
                menuBtn.setAttribute("aria-expanded", String(isOpen));
            });

            document.addEventListener("keydown", function (event) {
                if (event.key === "Escape" && navMenu.classList.contains("is-open")) {
                    navMenu.classList.remove("is-open");
                    menuBtn.setAttribute("aria-expanded", "false");
                    menuBtn.focus();
                }
            });
        }

        // 2. Dismissible toast notifications (auto-hide after 5 seconds)
        function dismissToast(toast) {
            if (!toast || toast.classList.contains("is-hiding")) {
                return;
            }
            toast.classList.add("is-hiding");
            setTimeout(function () {
                toast.remove();
            }, 220);
        }

        document.querySelectorAll(".toast").forEach(function (toast) {
            var closeBtn = toast.querySelector(".toast-close");
            if (closeBtn) {
                closeBtn.addEventListener("click", function () {
                    dismissToast(toast);
                });
            }
            setTimeout(function () {
                dismissToast(toast);
            }, 5000);
        });

        // 3. Reusable confirmation modal for destructive forms (data-confirm="...")
        var modal = document.getElementById("confirm-modal");
        var modalMessage = document.getElementById("confirm-modal-message");
        var modalCancel = document.getElementById("confirm-modal-cancel");
        var modalOk = document.getElementById("confirm-modal-ok");
        var pendingForm = null;

        function closeModal() {
            if (!modal) {
                return;
            }
            modal.hidden = true;
            pendingForm = null;
        }

        if (modal && modalMessage && modalCancel && modalOk) {
            document.addEventListener("submit", function (event) {
                var form = event.target;
                if (!(form instanceof HTMLFormElement)) {
                    return;
                }
                var confirmText = form.getAttribute("data-confirm");
                if (confirmText && !form.dataset.confirmed) {
                    event.preventDefault();
                    pendingForm = form;
                    modalMessage.textContent = confirmText;
                    modal.hidden = false;
                    modalOk.focus();
                    return;
                }

                // 4. Button loading state on submit
                var submitBtn = form.querySelector('button[type="submit"]:not([data-no-loading])');
                if (submitBtn && !submitBtn.classList.contains("is-loading")) {
                    submitBtn.classList.add("is-loading");
                    submitBtn.setAttribute("aria-busy", "true");
                }
            });

            modalCancel.addEventListener("click", closeModal);
            modal.addEventListener("click", function (event) {
                if (event.target === modal) {
                    closeModal();
                }
            });
            document.addEventListener("keydown", function (event) {
                if (event.key === "Escape" && !modal.hidden) {
                    closeModal();
                }
            });
            modalOk.addEventListener("click", function () {
                if (!pendingForm) {
                    return;
                }
                var formToSubmit = pendingForm;
                formToSubmit.dataset.confirmed = "true";
                closeModal();
                formToSubmit.submit();
            });
        }

        // 5. Show/hide password buttons
        document.querySelectorAll("[data-toggle-password]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                var targetId = btn.getAttribute("data-toggle-password");
                var input = document.getElementById(targetId);
                if (!input) {
                    return;
                }
                var showing = input.type === "text";
                input.type = showing ? "password" : "text";
                btn.setAttribute("aria-label", showing ? "Show password" : "Hide password");
                btn.setAttribute("aria-pressed", String(!showing));
                btn.textContent = showing ? "Show" : "Hide";
            });
        });
    });
})();
