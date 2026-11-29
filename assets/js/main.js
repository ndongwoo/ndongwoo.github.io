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
})();
