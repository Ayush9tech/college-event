/* ADHIGAM - Scroll-driven experience for UPTTI Kanpur landing page
 * Modular chapter architecture:
 *   Step 1: initSmoothScroll(), initGoldenThread(), initProgressSpool()
 *   Steps 2-9 will attach each chapter function here.
 */
(function () {
    "use strict";

    var prefersReducedMotion =
        window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var isMobile = function () {
        return window.innerWidth < 768;
    };

    /* ------------------------------------------------------------------
     * initSmoothScroll()
     * Connects Lenis smooth scrolling to GSAP ScrollTrigger so scroll
     * animations feel silky at 60fps. Skips automatically if Lenis
     * failed to load or the user prefers reduced motion.
     * ------------------------------------------------------------------ */
    function initSmoothScroll() {
        if (prefersReducedMotion || typeof window.Lenis === "undefined") {
            return null;
        }
        var lenis = new window.Lenis({
            duration: 1.05,
            smoothWheel: true,
            touchMultiplier: 1.2,
        });

        lenis.on("scroll", window.ScrollTrigger.update);
        window.gsap.ticker.add(function (time) {
            lenis.raf(time * 1000);
        });
        window.gsap.ticker.lagSmoothing(0);
        return lenis;
    }

    /* ------------------------------------------------------------------
     * initGoldenThread()
     * Measures the vertical length of the landing page, builds a smooth
     * wavy SVG path down the page, and scrubs stroke-dashoffset from
     * hidden to drawn as the user scrolls from hero to footer.
     * ------------------------------------------------------------------ */
    function initGoldenThread() {
        var container = document.getElementById("adhigam-story");
        var svg = document.getElementById("golden-thread-svg");
        var track = document.getElementById("golden-thread-track");
        var path = document.getElementById("golden-thread-path");
        if (!container || !svg || !track || !path) {
            return;
        }

        var threadTrigger = null;

        function buildAndBind() {
            var w = container.clientWidth || window.innerWidth;
            var h = container.scrollHeight;
            if (h < 200) {
                return;
            }

            svg.setAttribute("viewBox", "0 0 " + w + " " + h);
            svg.setAttribute("width", String(w));
            svg.setAttribute("height", String(h));

            // Create a gentle woven sine-like curve that swings across the page
            var segments = Math.max(6, Math.round(h / 420));
            var stepY = h / segments;
            var amp = Math.min(w * 0.34, isMobile() ? 90 : 320);
            var midX = w / 2;

            var d = "M " + (midX - amp * 0.25).toFixed(1) + " 0";
            for (var i = 0; i < segments; i++) {
                var y1 = (i + 0.5) * stepY;
                var y2 = (i + 1) * stepY;
                var dir = i % 2 === 0 ? 1 : -1;
                var endX = midX + dir * amp * 0.35;
                var ctrlX = midX + dir * amp;
                d +=
                    " Q " +
                    ctrlX.toFixed(1) +
                    " " +
                    y1.toFixed(1) +
                    ", " +
                    endX.toFixed(1) +
                    " " +
                    y2.toFixed(1);
            }

            track.setAttribute("d", d);
            path.setAttribute("d", d);

            var length = path.getTotalLength();
            path.style.strokeDasharray = String(length);

            if (prefersReducedMotion) {
                path.style.strokeDashoffset = "0";
                return;
            }

            if (threadTrigger) {
                threadTrigger.kill();
            }

            path.style.strokeDashoffset = String(length);
            threadTrigger = window.gsap.to(path, {
                strokeDashoffset: 0,
                ease: "none",
                scrollTrigger: {
                    trigger: container,
                    start: "top top",
                    end: "bottom bottom",
                    scrub: 0.6,
                },
            }).scrollTrigger;
        }

        buildAndBind();

        var resizeTimer = null;
        window.addEventListener("resize", function () {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(function () {
                buildAndBind();
                window.ScrollTrigger.refresh();
            }, 220);
        });
    }

    /* ------------------------------------------------------------------
     * initProgressSpool()
     * Updates the vertical thread/spool progress bar on the right edge
     * of the screen and shows the current scroll percentage (0% - 100%).
     * Uses only transform: scaleY() for smooth 60fps rendering.
     * ------------------------------------------------------------------ */
    function initProgressSpool() {
        var fill = document.getElementById("spool-fill");
        var label = document.getElementById("spool-percent");
        if (!fill || !label || prefersReducedMotion) {
            return;
        }

        window.ScrollTrigger.create({
            trigger: document.documentElement,
            start: "top top",
            end: "bottom bottom",
            scrub: true,
            onUpdate: function (self) {
                var p = Math.max(0, Math.min(1, self.progress));
                fill.style.transform = "scaleY(" + p.toFixed(4) + ")";
                label.textContent = Math.round(p * 100) + "%";
            },
        });
    }

    /* ------------------------------------------------------------------
     * initLoader() - Chapter 0
     * Shows a ~3s navy intro screen once per browser session (or whenever
     * ?intro=1 is in the URL). A golden thread draws itself, traces
     * "ADHIGAM" with stroke-dashoffset, fills it with a gradient, fades
     * in "अधिगम", and splits two curtains open. Supports Skip button,
     * Esc key, and clicking anywhere to finish immediately.
     * ------------------------------------------------------------------ */
    function initLoader() {
        var loader = document.getElementById("adhigam-loader");
        if (!loader || prefersReducedMotion) {
            return;
        }

        var params = new URLSearchParams(window.location.search);
        var forceReplay = params.get("intro") === "1";
        var seenKey = "adhigam-intro-seen";
        if (!forceReplay && window.sessionStorage && sessionStorage.getItem(seenKey) === "1") {
            return;
        }

        if (window.sessionStorage) {
            sessionStorage.setItem(seenKey, "1");
        }

        var leftCurtain = loader.querySelector(".loader-curtain-left");
        var rightCurtain = loader.querySelector(".loader-curtain-right");
        var threadLine = document.getElementById("loader-thread-line");
        var wordStroke = document.getElementById("loader-word-stroke");
        var wordFill = document.getElementById("loader-word-fill");
        var devanagari = document.getElementById("loader-devanagari");
        var skipBtn = document.getElementById("loader-skip");
        var center = loader.querySelector(".loader-center");

        var closed = false;
        loader.hidden = false;
        document.body.style.overflow = "hidden";

        var lineLen = threadLine ? threadLine.getTotalLength() : 900;
        if (threadLine) {
            threadLine.style.strokeDasharray = String(lineLen);
            threadLine.style.strokeDashoffset = String(lineLen);
        }

        var tl = window.gsap.timeline({
            onComplete: finish,
        });

        function finish() {
            if (closed) {
                return;
            }
            closed = true;
            loader.hidden = true;
            document.body.style.overflow = "";
            document.removeEventListener("keydown", onKeyDown);
            window.ScrollTrigger.refresh();
        }

        function skipNow() {
            if (closed) {
                return;
            }
            tl.kill();
            window.gsap.to(center, { opacity: 0, duration: 0.15 });
            window.gsap.to(skipBtn, { opacity: 0, duration: 0.15 });
            window.gsap.to(leftCurtain, { xPercent: -102, duration: 0.45, ease: "power3.inOut" });
            window.gsap.to(rightCurtain, {
                xPercent: 102,
                duration: 0.45,
                ease: "power3.inOut",
                onComplete: finish,
            });
        }

        function onKeyDown(event) {
            if (event.key === "Escape") {
                skipNow();
            }
        }

        if (skipBtn) {
            skipBtn.addEventListener("click", function (event) {
                event.stopPropagation();
                skipNow();
            });
        }
        loader.addEventListener("click", skipNow);
        document.addEventListener("keydown", onKeyDown);

        tl.to(threadLine, { strokeDashoffset: 0, duration: 0.9, ease: "power2.inOut" })
            .to(wordStroke, { strokeDashoffset: 0, duration: 1.15, ease: "power2.inOut" }, "-=0.55")
            .to(wordFill, { opacity: 1, duration: 0.45, ease: "power1.out" }, "-=0.25")
            .fromTo(
                devanagari,
                { opacity: 0, y: 12 },
                { opacity: 1, y: 0, duration: 0.45, ease: "power2.out" },
                "-=0.2"
            )
            .to([center, skipBtn], { opacity: 0, duration: 0.3, ease: "power1.in" }, "+=0.25")
            .to(leftCurtain, { xPercent: -102, duration: 0.65, ease: "power3.inOut" }, "-=0.05")
            .to(rightCurtain, { xPercent: 102, duration: 0.65, ease: "power3.inOut" }, "<");
    }

    /* ------------------------------------------------------------------
     * initHero() - Chapter 1
     * Animates the hero on scroll: each letter of "ADHIGAM" drifts,
     * rotates apart, and fades into glowing SVG threads flowing downward
     * into the next chapter. Also adds subtle parallax + zoom on the
     * hero image and mouse parallax on floating icons (desktop only).
     * ------------------------------------------------------------------ */
    function initHero() {
        var hero = document.getElementById("chapter-hero");
        if (!hero || prefersReducedMotion) {
            return;
        }

        var letters = hero.querySelectorAll(".adhigam-letter");
        var heroImg = document.getElementById("hero-bg-img");
        var strands = hero.querySelectorAll(".scatter-strand");

        // Prepare dissolving thread strands hidden until scroll starts
        strands.forEach(function (strand) {
            var len = strand.getTotalLength();
            strand.style.strokeDasharray = String(len);
            strand.style.strokeDashoffset = String(len);
        });

        var tl = window.gsap.timeline({
            scrollTrigger: {
                trigger: hero,
                start: "top top",
                end: "bottom top",
                scrub: 0.6,
            },
        });

        // Parallax + gentle zoom on hero artwork
        if (heroImg) {
            tl.to(heroImg, { yPercent: 14, scale: 1.08, ease: "none" }, 0);
        }

        // Scatter each letter outward with rotation and fade
        var offsets = [
            { x: -70, y: -32, r: -18 },
            { x: -45, y: 28, r: 14 },
            { x: -18, y: -44, r: -12 },
            { x: 0, y: 36, r: 16 },
            { x: 24, y: -36, r: 18 },
            { x: 52, y: 26, r: -16 },
            { x: 78, y: -28, r: 22 },
        ];
        letters.forEach(function (letter, i) {
            var cfg = offsets[i % offsets.length];
            var mult = isMobile() ? 0.45 : 1;
            tl.to(
                letter,
                {
                    x: cfg.x * mult,
                    y: cfg.y * mult,
                    rotation: cfg.r * mult,
                    opacity: 0.12,
                    ease: "none",
                },
                0
            );
        });

        // Draw thread strands downward as letters scatter
        if (strands.length) {
            tl.to(strands, { strokeDashoffset: 0, stagger: 0.04, ease: "none" }, 0.05);
        }

        // Subtle mouse parallax for floating icons on desktop only
        if (!isMobile() && window.matchMedia("(pointer: fine)").matches) {
            var floaters = hero.querySelectorAll(".floater");
            hero.addEventListener("mousemove", function (event) {
                var rect = hero.getBoundingClientRect();
                var nx = (event.clientX - rect.left) / rect.width - 0.5;
                var ny = (event.clientY - rect.top) / rect.height - 0.5;
                floaters.forEach(function (el) {
                    var depth = Number(el.dataset.depth || 20);
                    window.gsap.to(el, {
                        x: nx * depth,
                        y: ny * depth,
                        duration: 0.6,
                        ease: "power2.out",
                        overwrite: "auto",
                    });
                });
            });
        }
    }

    /* ------------------------------------------------------------------
     * initLearn() - Chapter 2
     * Pins the LEARN section (~150vh on desktop, shorter on mobile) and
     * scrubs three things together: reveals "Seekho. Banao. Jeeto." word
     * by word, weaves warp & weft loom thread lines in, then morphs
     * them into glowing circuit traces with pulsing nodes.
     * ------------------------------------------------------------------ */
    function initLearn() {
        var section = document.getElementById("chapter-learn");
        if (!section || prefersReducedMotion) {
            return;
        }

        var words = section.querySelectorAll(".learn-word");
        var meaning = section.querySelector(".learn-meaning");
        var loomSvg = document.getElementById("loom-svg");
        var circuitSvg = document.getElementById("circuit-svg");
        var loomLines = section.querySelectorAll(".loom-line");
        var circuitTraces = section.querySelectorAll(".circuit-trace");
        var phaseLoom = document.getElementById("learn-phase-loom");
        var phaseCircuit = document.getElementById("learn-phase-circuit");

        // Prepare SVG stroke dashes for draw animations
        loomLines.forEach(function (line) {
            var len = line.getTotalLength ? line.getTotalLength() : 1200;
            line.style.strokeDasharray = String(len);
            line.style.strokeDashoffset = String(len);
        });
        circuitTraces.forEach(function (trace) {
            var len = trace.getTotalLength ? trace.getTotalLength() : 1400;
            trace.style.strokeDasharray = String(len);
            trace.style.strokeDashoffset = String(len);
        });

        window.gsap.set(words, { opacity: 0.15, y: 40 });
        window.gsap.set(meaning, { opacity: 0.25, y: 20 });
        window.gsap.set(circuitSvg, { opacity: 0 });

        var scrollLen = isMobile() ? "+=95%" : "+=150%";

        var tl = window.gsap.timeline({
            scrollTrigger: {
                trigger: section,
                start: "top top",
                end: scrollLen,
                pin: true,
                scrub: 0.6,
                anticipatePin: 1,
                onUpdate: function (self) {
                    var isCircuitPhase = self.progress >= 0.52;
                    if (phaseLoom) phaseLoom.classList.toggle("is-active", !isCircuitPhase);
                    if (phaseCircuit) phaseCircuit.classList.toggle("is-active", isCircuitPhase);
                },
            },
        });

        tl.to(loomLines, { strokeDashoffset: 0, stagger: 0.03, ease: "none", duration: 0.9 }, 0)
            .to(words[0], { opacity: 1, y: 0, ease: "power2.out", duration: 0.4 }, 0.1)
            .to(words[1], { opacity: 1, y: 0, ease: "power2.out", duration: 0.4 }, 0.45)
            .to(words[2], { opacity: 1, y: 0, ease: "power2.out", duration: 0.4 }, 0.8)
            .to(meaning, { opacity: 1, y: 0, ease: "power2.out", duration: 0.45 }, 1.0)
            // Morph loom -> glowing circuit traces
            .to(loomSvg, { opacity: 0.12, ease: "none", duration: 0.7 }, 1.15)
            .to(circuitSvg, { opacity: 0.95, ease: "none", duration: 0.7 }, 1.15)
            .to(circuitTraces, { strokeDashoffset: 0, stagger: 0.08, ease: "none", duration: 0.9 }, 1.15);
    }

    /* ------------------------------------------------------------------
     * initEventsHorizontal() - Chapter 3
     * On desktop (>= 768px), pins the Events chapter and converts
     * vertical scroll into horizontal movement across all 10 category
     * cards while filling the progress bar. On mobile, leaves it as a
     * native swipe carousel. Also adds lightweight 3D tilt on hover.
     * ------------------------------------------------------------------ */
    function initEventsHorizontal() {
        var section = document.getElementById("chapter-events");
        var viewport = document.getElementById("events-track-viewport");
        var track = document.getElementById("events-track");
        var fill = document.getElementById("events-scroll-fill");
        if (!section || !viewport || !track) {
            return;
        }

        // Update progress bar on native mobile swipe
        viewport.addEventListener("scroll", function () {
            if (!fill || !isMobile()) {
                return;
            }
            var max = viewport.scrollWidth - viewport.clientWidth;
            var pct = max > 0 ? viewport.scrollLeft / max : 0;
            fill.style.transform = "scaleX(" + pct.toFixed(3) + ")";
        });

        if (prefersReducedMotion || isMobile()) {
            return;
        }

        function getScrollDistance() {
            return Math.max(0, track.scrollWidth - viewport.clientWidth + 48);
        }

        window.gsap.to(track, {
            x: function () {
                return -getScrollDistance();
            },
            ease: "none",
            scrollTrigger: {
                trigger: section,
                start: "top top",
                end: function () {
                    return "+=" + Math.max(600, getScrollDistance());
                },
                pin: true,
                scrub: 0.65,
                invalidateOnRefresh: true,
                anticipatePin: 1,
                onUpdate: function (self) {
                    if (fill) {
                        fill.style.transform = "scaleX(" + self.progress.toFixed(4) + ")";
                    }
                },
            },
        });

        // Subtle 3D tilt on desktop hover
        if (window.matchMedia("(pointer: fine)").matches) {
            section.querySelectorAll("[data-tilt-card]").forEach(function (card) {
                card.addEventListener("mousemove", function (event) {
                    var rect = card.getBoundingClientRect();
                    var px = (event.clientX - rect.left) / rect.width - 0.5;
                    var py = (event.clientY - rect.top) / rect.height - 0.5;
                    window.gsap.to(card, {
                        rotationY: px * 10,
                        rotationX: -py * 8,
                        transformPerspective: 700,
                        duration: 0.25,
                        ease: "power2.out",
                        overwrite: "auto",
                    });
                });
                card.addEventListener("mouseleave", function () {
                    window.gsap.to(card, {
                        rotationY: 0,
                        rotationX: 0,
                        duration: 0.4,
                        ease: "power2.out",
                        overwrite: "auto",
                    });
                });
            });
        }
    }

    /* ------------------------------------------------------------------
     * initRegisterTicket() - Chapter 4
     * Drops the SVG event pass in with a slight 3D fold, tears off the
     * perforated stub, fires a small confetti burst at the tear seam,
     * and slides in the confirmed success card using success.webp.
     * ------------------------------------------------------------------ */
    function initRegisterTicket() {
        var section = document.getElementById("chapter-register");
        var assembly = document.getElementById("ticket-assembly");
        var stub = document.getElementById("ticket-stub");
        var successCard = document.getElementById("ticket-success-card");
        var confetti = section ? section.querySelectorAll(".conf") : [];
        if (!section || !assembly || !stub || !successCard || prefersReducedMotion) {
            return;
        }

        window.gsap.set(assembly, { y: -42, rotationX: 22, opacity: 0.2 });
        window.gsap.set(stub, { x: 0, y: 0, rotation: 0 });
        window.gsap.set(successCard, { y: 20, opacity: 0.25, scale: 0.94 });

        var tl = window.gsap.timeline({
            scrollTrigger: {
                trigger: section,
                start: "top 68%",
                once: true,
            },
        });

        tl.to(assembly, {
            y: 0,
            rotationX: 0,
            opacity: 1,
            duration: 0.65,
            ease: "back.out(1.4)",
        })
            // Tear off stub cleanly
            .to(stub, {
                x: 28,
                y: 26,
                rotation: 18,
                opacity: 0.92,
                duration: 0.5,
                ease: "power2.out",
            }, "+=0.2");

        // Confetti burst at the tear seam
        var burstVectors = [
            { x: -34, y: -58, r: 90 },
            { x: 26, y: -64, r: -110 },
            { x: 56, y: -26, r: 140 },
            { x: 48, y: 34, r: -80 },
            { x: -16, y: 52, r: 120 },
            { x: -48, y: -12, r: -130 },
            { x: 10, y: -76, r: 75 },
            { x: 64, y: 6, r: -60 },
        ];
        confetti.forEach(function (piece, i) {
            var vec = burstVectors[i % burstVectors.length];
            tl.fromTo(
                piece,
                { x: 0, y: 0, opacity: 1, scale: 0.4 },
                {
                    x: vec.x,
                    y: vec.y,
                    rotation: vec.r,
                    opacity: 0,
                    scale: 1.15,
                    duration: 0.75,
                    ease: "power3.out",
                },
                "<0.05"
            );
        });

        tl.to(
            successCard,
            { y: 0, opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.5)" },
            "-=0.45"
        );
    }

    /* ------------------------------------------------------------------
     * initStageSpotlights() - Chapter 5
     * Rotates the three CSS conic-gradient spotlight beams across the
     * dark stage section as the user scrolls, and smoothly counts up
     * the live database stats (events, students, certificates) when the
     * section enters the viewport.
     * ------------------------------------------------------------------ */
    function initStageSpotlights() {
        var section = document.getElementById("chapter-stage");
        if (!section) {
            return;
        }

        if (prefersReducedMotion) {
            return;
        }

        var left = document.getElementById("spotlight-left");
        var center = document.getElementById("spotlight-center");
        var right = document.getElementById("spotlight-right");

        var spotTl = window.gsap.timeline({
            scrollTrigger: {
                trigger: section,
                start: "top bottom",
                end: "bottom top",
                scrub: 0.6,
            },
        });

        if (left) spotTl.fromTo(left, { rotation: -24 }, { rotation: 10, ease: "none" }, 0);
        if (center) spotTl.fromTo(center, { rotation: 12 }, { rotation: -12, ease: "none" }, 0);
        if (right) spotTl.fromTo(right, { rotation: 24 }, { rotation: -10, ease: "none" }, 0);

        // Count-up live DB numbers once when cards become visible
        var counters = section.querySelectorAll("[data-count-up]");
        if (counters.length) {
            window.ScrollTrigger.create({
                trigger: section,
                start: "top 72%",
                once: true,
                onEnter: function () {
                    counters.forEach(function (el) {
                        var target = Number(el.getAttribute("data-count-up")) || 0;
                        var obj = { val: 0 };
                        window.gsap.to(obj, {
                            val: target,
                            duration: target > 0 ? 1.15 : 0.1,
                            ease: "power2.out",
                            onUpdate: function () {
                                el.textContent = String(Math.round(obj.val));
                            },
                            onComplete: function () {
                                el.textContent = String(target);
                            },
                        });
                    });
                },
            });
        }
    }

    /* ------------------------------------------------------------------
     * initCertificateWeave() - Chapter 6
     * Plays a 4-beat showcase when the certificate enters view:
     *   1) Golden border thread-stitches around cert-template
     *   2) Demo name "Sample Student" types in letter by letter
     *   3) Gold star seal stamps in with a quick subtle shake
     *   4) Teal laser scans across the QR code and flips badge to Verified
     * ------------------------------------------------------------------ */
    function initCertificateWeave() {
        var section = document.getElementById("chapter-certificate");
        var frame = document.getElementById("cert-frame-wrap");
        var rect = document.getElementById("cert-stitch-rect");
        var nameEl = document.getElementById("cert-demo-name");
        var seal = document.getElementById("cert-ov-seal");
        var scanline = document.getElementById("cert-qr-scanline");
        var badge = document.getElementById("cert-verified-badge");
        var badgeText = document.getElementById("cert-verified-text");
        if (!section || !frame || !rect || !nameEl || !seal || !scanline) {
            return;
        }

        if (prefersReducedMotion) {
            if (badge) badge.classList.add("is-verified");
            if (badgeText) badgeText.textContent = "Verified sample certificate";
            return;
        }

        var fullName = nameEl.getAttribute("data-full-name") || "Sample Student";
        var perimeter = rect.getTotalLength();
        rect.style.strokeDasharray = String(perimeter);
        rect.style.strokeDashoffset = String(perimeter);

        window.gsap.set(seal, { scale: 2.2, opacity: 0, rotation: -18 });

        var typeState = { count: 0 };
        var tl = window.gsap.timeline({
            scrollTrigger: {
                trigger: section,
                start: "top 68%",
                once: true,
            },
        });

        tl.to(rect, { strokeDashoffset: 0, duration: 1.0, ease: "power2.inOut" })
            .to(
                typeState,
                {
                    count: fullName.length,
                    duration: 0.75,
                    ease: "none",
                    onStart: function () {
                        nameEl.textContent = "";
                    },
                    onUpdate: function () {
                        nameEl.textContent = fullName.slice(0, Math.round(typeState.count));
                    },
                },
                "-=0.25"
            )
            // Seal stamps onto bottom-center circle
            .to(
                seal,
                { scale: 1, opacity: 1, rotation: 0, duration: 0.34, ease: "power4.in" },
                "+=0.1"
            )
            // Quick subtle impact shake
            .to(frame, { x: -5, y: 3, duration: 0.05 })
            .to(frame, { x: 5, y: -2, duration: 0.05 })
            .to(frame, { x: -3, y: 1, duration: 0.05 })
            .to(frame, { x: 0, y: 0, duration: 0.06 })
            // QR scan sweep
            .to(scanline, { opacity: 1, duration: 0.08 }, "+=0.12")
            .fromTo(
                scanline,
                { y: 0 },
                { y: 46, duration: 0.65, ease: "power1.inOut", repeat: 1, yoyo: true }
            )
            .to(scanline, { opacity: 0, duration: 0.12 })
            .call(function () {
                if (badge) badge.classList.add("is-verified");
                if (badgeText) badgeText.textContent = "Verified sample certificate";
            });
    }

    /* ------------------------------------------------------------------
     * initFinaleSpool() - Chapter 7
     * Rotates the SVG spool bobbin as the user scrolls through the
     * finale section so the golden thread feels like it winds up neatly.
     * ------------------------------------------------------------------ */
    function initFinaleSpool() {
        var section = document.getElementById("chapter-finale");
        var bobbin = document.getElementById("spool-bobbin");
        if (!section || !bobbin || prefersReducedMotion) {
            return;
        }

        window.gsap.to(bobbin, {
            rotation: 360,
            ease: "none",
            scrollTrigger: {
                trigger: section,
                start: "top bottom",
                end: "bottom bottom",
                scrub: 0.5,
            },
        });
    }

    /* ------------------------------------------------------------------
     * initMagneticButtons()
     * Gives buttons marked with .magnetic a soft pull toward the mouse
     * pointer on desktop devices and springs them back on mouseleave.
     * ------------------------------------------------------------------ */
    function initMagneticButtons() {
        if (prefersReducedMotion || isMobile() || !window.matchMedia("(pointer: fine)").matches) {
            return;
        }

        document.querySelectorAll(".magnetic").forEach(function (btn) {
            btn.addEventListener("mousemove", function (event) {
                var rect = btn.getBoundingClientRect();
                var dx = (event.clientX - (rect.left + rect.width / 2)) * 0.22;
                var dy = (event.clientY - (rect.top + rect.height / 2)) * 0.28;
                window.gsap.to(btn, {
                    x: dx,
                    y: dy,
                    duration: 0.25,
                    ease: "power2.out",
                    overwrite: "auto",
                });
            });
            btn.addEventListener("mouseleave", function () {
                window.gsap.to(btn, {
                    x: 0,
                    y: 0,
                    duration: 0.45,
                    ease: "elastic.out(1, 0.5)",
                    overwrite: "auto",
                });
            });
        });
    }

    /* ------------------------------------------------------------------
     * initThreadCursor()
     * Desktop-only custom saffron dot with a glowing thread ribbon trail
     * rendered on a lightweight canvas. Disabled on touch devices and
     * whenever prefers-reduced-motion is active.
     * ------------------------------------------------------------------ */
    function initThreadCursor() {
        if (prefersReducedMotion || isMobile() || !window.matchMedia("(pointer: fine)").matches) {
            return;
        }

        var canvas = document.getElementById("thread-cursor-canvas");
        var dot = document.getElementById("thread-cursor-dot");
        if (!canvas || !dot) {
            return;
        }

        var ctx = canvas.getContext("2d");
        var points = [];
        var maxPoints = 14;
        var mouseX = -100;
        var mouseY = -100;

        function resizeCanvas() {
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
        }
        resizeCanvas();
        window.addEventListener("resize", resizeCanvas);

        window.addEventListener("mousemove", function (event) {
            mouseX = event.clientX;
            mouseY = event.clientY;
            dot.style.opacity = "1";
            dot.style.transform = "translate(" + mouseX + "px, " + mouseY + "px) translate(-50%, -50%)";
            points.push({ x: mouseX, y: mouseY });
            if (points.length > maxPoints) {
                points.shift();
            }
        });

        function render() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            if (points.length > 1) {
                ctx.beginPath();
                ctx.moveTo(points[0].x, points[0].y);
                for (var i = 1; i < points.length; i++) {
                    ctx.lineTo(points[i].x, points[i].y);
                }
                var grad = ctx.createLinearGradient(
                    points[0].x,
                    points[0].y,
                    points[points.length - 1].x,
                    points[points.length - 1].y
                );
                grad.addColorStop(0, "rgba(20, 184, 166, 0)");
                grad.addColorStop(1, "rgba(245, 158, 11, 0.7)");
                ctx.strokeStyle = grad;
                ctx.lineWidth = 2.5;
                ctx.lineCap = "round";
                ctx.lineJoin = "round";
                ctx.stroke();

                // Gently shrink trail when mouse stops
                points.shift();
            }
            window.requestAnimationFrame(render);
        }
        window.requestAnimationFrame(render);
    }

    /* ------------------------------------------------------------------
     * initEasterEgg()
     * Listens for the user typing "adhigam" or the classic Konami code
     * (Up Up Down Down Left Right Left Right B A). Triggers a festive
     * canvas confetti rain and shows "You found the loose thread!".
     * ------------------------------------------------------------------ */
    function initEasterEgg() {
        var toast = document.getElementById("loose-thread-toast");
        var canvas = document.getElementById("easter-confetti-canvas");
        if (!toast || !canvas) {
            return;
        }

        var wordBuffer = "";
        var konami = [
            "ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown",
            "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a",
        ];
        var konamiIdx = 0;

        function launchConfetti() {
            toast.hidden = false;
            setTimeout(function () {
                toast.hidden = true;
            }, 4500);

            if (prefersReducedMotion) {
                return;
            }

            var ctx = canvas.getContext("2d");
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
            var colors = ["#F59E0B", "#14B8A6", "#4F46E5", "#F8FAFC", "#22C55E"];
            var particles = [];
            for (var i = 0; i < 110; i++) {
                particles.push({
                    x: Math.random() * canvas.width,
                    y: -20 - Math.random() * 200,
                    vx: (Math.random() - 0.5) * 3.5,
                    vy: 2.5 + Math.random() * 4.5,
                    size: 5 + Math.random() * 6,
                    color: colors[i % colors.length],
                    rot: Math.random() * Math.PI * 2,
                });
            }

            var frame = 0;
            function step() {
                frame += 1;
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                particles.forEach(function (p) {
                    p.x += p.vx;
                    p.y += p.vy;
                    p.rot += 0.08;
                    ctx.save();
                    ctx.translate(p.x, p.y);
                    ctx.rotate(p.rot);
                    ctx.fillStyle = p.color;
                    ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 0.6);
                    ctx.restore();
                });
                if (frame < 190) {
                    window.requestAnimationFrame(step);
                } else {
                    ctx.clearRect(0, 0, canvas.width, canvas.height);
                }
            }
            window.requestAnimationFrame(step);
        }

        document.addEventListener("keydown", function (event) {
            // Ignore typing inside form inputs
            var tag = event.target && event.target.tagName;
            if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") {
                return;
            }

            var key = event.key;
            if (key.length === 1) {
                wordBuffer = (wordBuffer + key.toLowerCase()).slice(-7);
                if (wordBuffer === "adhigam") {
                    wordBuffer = "";
                    launchConfetti();
                }
            }

            var expected = konami[konamiIdx];
            if (key === expected || key.toLowerCase() === expected) {
                konamiIdx += 1;
                if (konamiIdx === konami.length) {
                    konamiIdx = 0;
                    launchConfetti();
                }
            } else {
                konamiIdx = 0;
            }
        });
    }

    /* ------------------------------------------------------------------
     * Bootstrap on DOMContentLoaded
     * Safely checks that GSAP and ScrollTrigger loaded before running.
     * ------------------------------------------------------------------ */
    document.addEventListener("DOMContentLoaded", function () {
        if (typeof window.gsap === "undefined" || typeof window.ScrollTrigger === "undefined") {
            return;
        }

        window.gsap.registerPlugin(window.ScrollTrigger);
        initLoader();
        initSmoothScroll();
        initHero();
        initLearn();
        initEventsHorizontal();
        initRegisterTicket();
        initStageSpotlights();
        initCertificateWeave();
        initFinaleSpool();
        initMagneticButtons();
        initThreadCursor();
        initEasterEgg();
        initGoldenThread();
        initProgressSpool();

        // Refresh measurements once images finish loading
        window.addEventListener("load", function () {
            window.ScrollTrigger.refresh();
        });
    });
})();
