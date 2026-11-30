/**
 * Site behaviour that the page actually uses (adapted from the iPortfolio template,
 * https://bootstrapmade.com/iportfolio-bootstrap-portfolio-websites-template/):
 * active nav link on scroll, smooth in-page scrolling, back-to-top button.
 * The mobile nav toggle lives in the inline script in <head> (window.siteNav), so it works even
 * if this file fails. No content depends on this file.
 */
(function () {
  "use strict";

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => [...document.querySelectorAll(sel)];
  const body = document.body;

  /* Active nav link on scroll */
  const navLinks = $$("#navbar .scrollto");
  function markActive() {
    const pos = window.scrollY + 200;
    navLinks.forEach((link) => {
      const section = link.hash && document.querySelector(link.hash);
      if (!section) return;
      const inside = pos >= section.offsetTop && pos <= section.offsetTop + section.offsetHeight;
      link.classList.toggle("active", inside);
    });
  }

  /* Back to top */
  const backToTop = $(".back-to-top");
  function toggleBackToTop() {
    if (backToTop) backToTop.classList.toggle("active", window.scrollY > 100);
  }

  function onScroll() {
    markActive();
    toggleBackToTop();
  }
  window.addEventListener("load", onScroll);
  document.addEventListener("scroll", onScroll, { passive: true });

  /* In-page links: smooth scroll (instant under reduced motion), close the mobile nav */
  const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.addEventListener("click", (e) => {
    const link = e.target.closest("a.scrollto");
    if (!link || !link.hash) return;
    const target = document.querySelector(link.hash);
    if (!target) return;
    e.preventDefault();
    if (body.classList.contains("mobile-nav-active") && window.siteNav) window.siteNav(false);
    window.scrollTo({ top: target.offsetTop, behavior: reduceMotion ? "auto" : "smooth" });
    history.replaceState(null, "", link.hash);
  });

  /* Research rows scroll sideways on phones: show which card is in view ("2 / 5"). The row
     itself is a focusable region (arrow keys scroll it); the counter is visual only. */
  document.querySelectorAll(".research .rs-grid").forEach((grid) => {
    const cards = [...grid.querySelectorAll(".rs-item")];
    if (cards.length < 2) return;
    const pos = document.createElement("p");
    pos.className = "rs-pos";
    pos.setAttribute("aria-hidden", "true");
    grid.after(pos);
    const update = () => {
      let i;
      if (grid.scrollLeft + grid.clientWidth >= grid.scrollWidth - 4) i = cards.length - 1;
      else {
        const left = grid.getBoundingClientRect().left;
        i = cards.reduce((best, c, k) =>
          Math.abs(c.getBoundingClientRect().left - left) < Math.abs(cards[best].getBoundingClientRect().left - left) ? k : best, 0);
      }
      pos.textContent = `${i + 1} / ${cards.length}`;
    };
    grid.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  });
})();
