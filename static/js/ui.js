// Shared UI helpers: mobile nav, dismissible toasts, confirm modal, button loading, password toggle
(function () {
    // Clear any stuck loading buttons when navigating back via bfcache
    window.addEventListener("pageshow", function () {
        document.querySelectorAll(".btn.is-loading").forEach(function (btn) {
            btn.classList.remove("is-loading");
            btn.removeAttribute("aria-busy");
        });
    });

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
                if (event.defaultPrevented) {
                    return;
                }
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

        // 6. Events list search, category chip, and date filtering + "Closing soon" badge
        var eventsGrid = document.getElementById("events-grid");
        if (eventsGrid) {
            var searchInput = document.getElementById("event-search");
            var dateSelect = document.getElementById("event-date-filter");
            var resetBtn = document.getElementById("event-filter-reset");
            var emptyResetBtn = document.getElementById("event-empty-reset");
            var emptyFilterBox = document.getElementById("events-empty-filter");
            var cards = Array.from(eventsGrid.querySelectorAll("[data-event-card]"));
            var chips = Array.from(document.querySelectorAll("[data-category-chip]"));
            var activeCategory = "all";
            var todayStr = eventsGrid.getAttribute("data-today");
            var todayDate = todayStr ? new Date(todayStr + "T00:00:00") : new Date();

            // Reveal "Closing soon" badge when deadline is 0-3 days away
            eventsGrid.querySelectorAll("[data-closing-soon]").forEach(function (badge) {
                var dl = new Date(badge.getAttribute("data-closing-soon") + "T23:59:59");
                var diffDays = Math.ceil((dl.getTime() - todayDate.getTime()) / (1000 * 60 * 60 * 24));
                if (diffDays >= 0 && diffDays <= 3) {
                    badge.hidden = false;
                }
            });

            function applyEventFilters() {
                var query = searchInput ? searchInput.value.trim().toLowerCase() : "";
                var dateWindow = dateSelect ? dateSelect.value : "all";
                var visibleCount = 0;

                cards.forEach(function (card) {
                    var haystack = (
                        card.dataset.title + " " + card.dataset.desc + " " + card.dataset.venue + " " + card.dataset.category
                    );
                    var matchesQuery = !query || haystack.indexOf(query) !== -1;
                    var matchesCat = activeCategory === "all" || card.dataset.category === activeCategory;
                    var matchesDate = true;

                    if (dateWindow !== "all") {
                        var eventDate = new Date(card.dataset.date + "T00:00:00");
                        var diff = Math.floor((eventDate.getTime() - todayDate.getTime()) / (1000 * 60 * 60 * 24));
                        matchesDate = diff >= 0 && diff <= Number(dateWindow);
                    }

                    var show = matchesQuery && matchesCat && matchesDate;
                    card.hidden = !show;
                    if (show) {
                        visibleCount += 1;
                    }
                });

                if (emptyFilterBox) {
                    emptyFilterBox.hidden = visibleCount > 0;
                }
            }

            function resetFilters() {
                if (searchInput) searchInput.value = "";
                if (dateSelect) dateSelect.value = "all";
                activeCategory = "all";
                chips.forEach(function (chip) {
                    var isAll = chip.dataset.categoryChip === "all";
                    chip.classList.toggle("is-active", isAll);
                    chip.setAttribute("aria-pressed", String(isAll));
                });
                applyEventFilters();
            }

            chips.forEach(function (chip) {
                chip.addEventListener("click", function () {
                    activeCategory = chip.dataset.categoryChip;
                    chips.forEach(function (other) {
                        var active = other === chip;
                        other.classList.toggle("is-active", active);
                        other.setAttribute("aria-pressed", String(active));
                    });
                    applyEventFilters();
                });
            });

            if (searchInput) searchInput.addEventListener("input", applyEventFilters);
            if (dateSelect) dateSelect.addEventListener("change", applyEventFilters);
            if (resetBtn) resetBtn.addEventListener("click", resetFilters);
            if (emptyResetBtn) emptyResetBtn.addEventListener("click", resetFilters);

            // Apply initial ?q= value on page load
            applyEventFilters();
        }

        // 7. Live deadline countdown on Event Detail page
        document.querySelectorAll("[data-countdown-deadline]").forEach(function (box) {
            var valueEl = box.querySelector(".countdown-value");
            var deadlineStr = box.getAttribute("data-countdown-deadline");
            if (!valueEl || !deadlineStr) return;

            var endMs = new Date(deadlineStr + "T23:59:59").getTime();

            function tick() {
                var remaining = endMs - Date.now();
                if (remaining <= 0) {
                    box.classList.add("is-closed");
                    valueEl.textContent = "Deadline passed";
                    return;
                }
                var days = Math.floor(remaining / (1000 * 60 * 60 * 24));
                var hours = Math.floor((remaining / (1000 * 60 * 60)) % 24);
                var mins = Math.floor((remaining / (1000 * 60)) % 60);
                valueEl.textContent = days + "d " + hours + "h " + mins + "m";
            }

            tick();
            setInterval(tick, 30000);
        });

        // 8. Inline validation feedback on login/register forms
        var emailPattern = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

        function validateField(input, form) {
            var errorEl = form.querySelector('[data-error-for="' + input.id + '"]');
            var val = input.value.trim();
            var message = "";

            if (input.hasAttribute("required") && !val) {
                message = "This field is required.";
            } else if (input.type === "email" && val && !emailPattern.test(val)) {
                message = "Enter a valid email address.";
            } else if (input.hasAttribute("minlength") && val.length < Number(input.getAttribute("minlength"))) {
                message = "Must be at least " + input.getAttribute("minlength") + " characters.";
            } else if (input.id === "confirm_password") {
                var pw = form.querySelector("#password");
                if (pw && input.value !== pw.value) {
                    message = "Passwords do not match.";
                }
            }

            input.classList.toggle("is-invalid", Boolean(message));
            if (errorEl) {
                errorEl.textContent = message;
            }
            return !message;
        }

        document.querySelectorAll("form[data-inline-validate]").forEach(function (form) {
            var inputs = Array.from(form.querySelectorAll("input"));

            inputs.forEach(function (input) {
                input.addEventListener("blur", function () {
                    validateField(input, form);
                });
                input.addEventListener("input", function () {
                    if (input.classList.contains("is-invalid")) {
                        validateField(input, form);
                    }
                });
            });

            form.addEventListener("submit", function (event) {
                var allValid = true;
                inputs.forEach(function (input) {
                    if (!validateField(input, form)) {
                        allValid = false;
                    }
                });
                if (!allValid) {
                    event.preventDefault();
                    var submitBtn = form.querySelector('button[type="submit"]');
                    if (submitBtn) {
                        submitBtn.classList.remove("is-loading");
                        submitBtn.removeAttribute("aria-busy");
                    }
                }
            });
        });

        // 9. Student dashboard tabs (All / Upcoming / Attended)
        var tabButtons = Array.from(document.querySelectorAll("[data-tab-filter]"));
        var regRows = Array.from(document.querySelectorAll("[data-reg-row]"));
        if (tabButtons.length && regRows.length) {
            var tableWrap = document.getElementById("my-events-table-wrap");
            var emptyUpcoming = document.getElementById("tab-empty-upcoming");
            var emptyAttended = document.getElementById("tab-empty-attended");

            function activateTab(filter) {
                var visible = 0;
                regRows.forEach(function (row) {
                    var show = filter === "all" || row.dataset.status === filter;
                    row.hidden = !show;
                    if (show) visible += 1;
                });

                tabButtons.forEach(function (btn) {
                    var active = btn.dataset.tabFilter === filter;
                    btn.classList.toggle("is-active", active);
                    btn.setAttribute("aria-selected", String(active));
                });

                if (tableWrap) tableWrap.hidden = visible === 0;
                if (emptyUpcoming) emptyUpcoming.hidden = !(filter === "upcoming" && visible === 0);
                if (emptyAttended) emptyAttended.hidden = !(filter === "attended" && visible === 0);
            }

            tabButtons.forEach(function (btn) {
                btn.addEventListener("click", function () {
                    activateTab(btn.dataset.tabFilter);
                });
            });
        }

        // 10. Show registration-success banner with success.png right after registering
        var successBanner = document.getElementById("registration-success-banner");
        if (successBanner) {
            var successToast = Array.from(document.querySelectorAll(".toast-success span")).find(function (el) {
                return el.textContent.trim().indexOf("Successfully registered") === 0;
            });
            if (successToast) {
                var bannerText = document.getElementById("registration-success-text");
                if (bannerText) {
                    bannerText.textContent = successToast.textContent.trim() + " Attend the event to unlock your QR-verified certificate.";
                }
                successBanner.hidden = false;
            }
            var bannerClose = document.getElementById("success-banner-close");
            if (bannerClose) {
                bannerClose.addEventListener("click", function () {
                    successBanner.hidden = true;
                });
            }
        }
    });
})();
