(function () {
  "use strict";

  // Tells the inline safety timer in the page head that this script is running.
  window.epasScriptStarted = true;
  document.documentElement.classList.add("js");

  // ----- Mobile navigation ------------------------------------------------

  var navToggle = document.querySelector("[data-nav-toggle]");
  var nav = document.querySelector("[data-nav]");

  function setNavOpen(isOpen) {
    nav.classList.toggle("is-open", isOpen);
    navToggle.setAttribute("aria-expanded", String(isOpen));
  }

  if (navToggle && nav) {
    navToggle.addEventListener("click", function () {
      setNavOpen(!nav.classList.contains("is-open"));
    });

    nav.addEventListener("click", function (event) {
      if (event.target.closest("a")) {
        setNavOpen(false);
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && nav.classList.contains("is-open")) {
        setNavOpen(false);
        navToggle.focus();
      }
    });
  }

  // ----- Reveal on scroll -------------------------------------------------

  var revealElements = Array.prototype.slice.call(document.querySelectorAll(".reveal"));

  if ("IntersectionObserver" in window) {
    var revealObserver = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            revealObserver.unobserve(entry.target);
          }
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.08 }
    );
    revealElements.forEach(function (element) {
      revealObserver.observe(element);
    });
  } else {
    revealElements.forEach(function (element) {
      element.classList.add("is-visible");
    });
  }

  // ----- Pause artwork animations while they are off screen -----------------

  // .hero-light is animated by SVG itself (pauseAnimations), .wave-art by CSS (.is-paused).
  var animatedArtworks = Array.prototype.slice.call(document.querySelectorAll(".hero-light, .wave-art"));

  function setArtworkPaused(artwork, isPaused) {
    artwork.classList.toggle("is-paused", isPaused);
    if (typeof artwork.pauseAnimations === "function") {
      if (isPaused) {
        artwork.pauseAnimations();
      } else {
        artwork.unpauseAnimations();
      }
    }
  }

  if ("IntersectionObserver" in window) {
    var artworkObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        setArtworkPaused(entry.target, !entry.isIntersecting);
      });
    });
    animatedArtworks.forEach(function (artwork) {
      artworkObserver.observe(artwork);
    });
  }

  // ----- Product filter and search ----------------------------------------

  var productGrid = document.querySelector("[data-product-grid]");

  function normalizeText(text) {
    return String(text)
      .toLowerCase()
      .replace(/ي/g, "ی")
      .replace(/ك/g, "ک")
      .replace(/[۰-۹]/g, function (digit) {
        return String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit));
      })
      .replace(/[\u200c\s]+/g, " ")
      .trim();
  }

  if (productGrid) {
    var productCards = Array.prototype.slice.call(productGrid.querySelectorAll("[data-product]"));
    var filterChips = Array.prototype.slice.call(document.querySelectorAll("[data-filter]"));
    var searchInput = document.querySelector("[data-search]");
    var emptyState = document.querySelector("[data-empty]");
    var resultCount = document.querySelector("[data-count]");
    var activeCategory = "all";

    productCards.forEach(function (card) {
      card.searchText = normalizeText(card.getAttribute("data-search-text") || "");
    });

    var applyFilters = function () {
      var query = searchInput ? normalizeText(searchInput.value) : "";
      var visibleCount = 0;

      productCards.forEach(function (card) {
        var matchesCategory =
          activeCategory === "all" || card.getAttribute("data-category") === activeCategory;
        var matchesQuery = query === "" || card.searchText.indexOf(query) !== -1;
        var isVisible = matchesCategory && matchesQuery;
        card.hidden = !isVisible;
        if (isVisible) {
          visibleCount += 1;
        }
      });

      filterChips.forEach(function (chip) {
        var isActive = chip.getAttribute("data-filter") === activeCategory;
        chip.setAttribute("aria-pressed", String(isActive));
      });

      if (emptyState) {
        emptyState.hidden = visibleCount !== 0;
      }
      if (resultCount) {
        resultCount.textContent = visibleCount.toLocaleString("fa-IR") + " محصول";
      }
    };

    filterChips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        activeCategory = chip.getAttribute("data-filter");
        applyFilters();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", applyFilters);
    }

    // A link such as products/?cat=photonics opens the page already filtered.
    var requestedCategory = new URLSearchParams(window.location.search).get("cat");
    var categoryExists = filterChips.some(function (chip) {
      return chip.getAttribute("data-filter") === requestedCategory;
    });
    if (categoryExists) {
      activeCategory = requestedCategory;
    }

    applyFilters();
  }

  // ----- Product gallery --------------------------------------------------

  var galleryMain = document.querySelector("[data-gallery-main]");
  var galleryThumbs = Array.prototype.slice.call(document.querySelectorAll("[data-gallery-thumb]"));

  if (galleryMain) {
    galleryThumbs.forEach(function (thumb) {
      thumb.addEventListener("click", function () {
        galleryMain.src = thumb.getAttribute("data-src");
        galleryThumbs.forEach(function (other) {
          other.setAttribute("aria-current", String(other === thumb));
        });
      });
    });
  }
})();
