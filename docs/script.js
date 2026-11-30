(function () {
  "use strict";

  var navWrap = document.querySelector(".nav-wrap");
  if (navWrap) {
    var toggleScrolled = function () {
      navWrap.classList.toggle("scrolled", window.scrollY > 8);
    };
    toggleScrolled();
    window.addEventListener("scroll", toggleScrolled, { passive: true });
  }

  var vinylBtns = Array.prototype.slice.call(document.querySelectorAll(".vinyl-btn, .work-item"));
  var workSlides = Array.prototype.slice.call(document.querySelectorAll(".work-slide"));
  var workCurrent = document.getElementById("workCurrent");

  if (vinylBtns.length && workSlides.length) {
    var setActiveWork = function (index) {
      vinylBtns.forEach(function (btn, i) {
        btn.classList.toggle("is-active", i === index);
        btn.setAttribute("aria-pressed", i === index ? "true" : "false");
      });
      workSlides.forEach(function (slide, i) {
        slide.classList.toggle("is-active", i === index);
      });
      if (workCurrent) {
        workCurrent.textContent = ("0" + (index + 1)).slice(-2);
      }
    };

    vinylBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        setActiveWork(Number(btn.getAttribute("data-index")));
      });
    });
  }

  var screens = Array.prototype.slice.call(document.querySelectorAll(".screen"));
  var dots = Array.prototype.slice.call(document.querySelectorAll(".section-dots a"));
  var deck = document.querySelector(".theme-dark main#main");

  if (screens.length && dots.length) {
    var setActiveDot = function (id) {
      dots.forEach(function (dot) {
        dot.classList.toggle("is-active", dot.getAttribute("data-section") === id);
      });
    };

    var updateActiveSection = function () {
      var canScrollDeck = deck && deck.scrollHeight > deck.clientHeight + 4;
      var containerTop = canScrollDeck ? deck.getBoundingClientRect().top : 0;
      var atEnd = canScrollDeck
        ? deck.scrollTop + deck.clientHeight >= deck.scrollHeight - 2
        : window.innerHeight + window.scrollY >= document.body.scrollHeight - 2;

      if (atEnd) {
        setActiveDot(screens[screens.length - 1].id);
        return;
      }

      var bestId = screens[0].id;
      var bestDist = Infinity;
      screens.forEach(function (screen) {
        var rect = screen.getBoundingClientRect();
        var dist = Math.abs(rect.top - containerTop);
        if (dist < bestDist) {
          bestDist = dist;
          bestId = screen.id;
        }
      });
      setActiveDot(bestId);
    };

    if (deck) {
      deck.addEventListener("scroll", updateActiveSection, { passive: true });
    }
    window.addEventListener("scroll", updateActiveSection, { passive: true });
    window.addEventListener("resize", updateActiveSection);
    updateActiveSection();

    dots.forEach(function (dot) {
      dot.addEventListener("click", function () {
        setActiveDot(dot.getAttribute("data-section"));
      });
    });
  }

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduceMotion || !("IntersectionObserver" in window)) {
    return;
  }

  var observer = new IntersectionObserver(
    function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-in");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
  );

  document.querySelectorAll("[data-reveal]").forEach(function (el) {
    el.classList.add("reveal");
    observer.observe(el);
  });
})();

// 首屏缩略卡：悬停切换背景图与编号
(function () {
  var ghost = document.querySelector(".hud-ghost");
  var idx = document.querySelector(".hud-idx");
  var thumbs = document.querySelectorAll(".hud-thumb");
  if (!ghost || !thumbs.length) return;
  thumbs.forEach(function (t) {
    function activate() {
      var src = t.getAttribute("data-img");
      if (src) ghost.setAttribute("src", src);
      if (idx && t.getAttribute("data-index")) idx.textContent = t.getAttribute("data-index");
      thumbs.forEach(function (o) { o.classList.toggle("is-active", o === t); });
    }
    t.addEventListener("mouseenter", activate);
    t.addEventListener("focus", activate);
  });
})();

// 支持 #work / #experience 之类的深链跳转
(function () {
  if (!location.hash) return;
  var jump = function () {
    var target = document.querySelector(location.hash);
    if (!target) return;
    var deck = document.querySelector(".theme-dark main#main");
    if (deck && deck.scrollHeight > deck.clientHeight + 4) {
      deck.style.scrollSnapType = "none";
      deck.style.scrollBehavior = "auto";
      deck.scrollTop = deck.scrollTop + (target.getBoundingClientRect().top - deck.getBoundingClientRect().top);
    } else {
      window.scrollTo(0, target.getBoundingClientRect().top + window.scrollY);
    }
  };
  jump();
  window.addEventListener("load", jump);
})();

// deck 滚动时同步导航栏状态（窗口本身不滚动）
(function () {
  var nav = document.querySelector(".nav-wrap");
  var deck = document.querySelector(".theme-dark main#main");
  if (!nav || !deck) return;
  deck.addEventListener(
    "scroll",
    function () {
      nav.classList.toggle("scrolled", deck.scrollTop > 8);
    },
    { passive: true }
  );
})();
