(() => {
  "use strict";

  // 1. Mobile Drawer Navigation
  const openBtn = document.querySelector("[data-menu-open]");
  const closeBtn = document.querySelector("[data-menu-close]");
  const drawer = document.querySelector("[data-mobile-drawer]");

  const toggleMenu = (open) => {
    if (!drawer || !openBtn) return;
    drawer.classList.toggle("is-open", open);
    drawer.setAttribute("aria-hidden", String(!open));
    openBtn.setAttribute("aria-expanded", String(open));
    document.body.style.overflow = open ? "hidden" : "";
    if (open && closeBtn) {
      closeBtn.focus();
    } else if (!open) {
      openBtn.focus();
    }
  };

  if (openBtn && drawer) {
    openBtn.addEventListener("click", () => toggleMenu(true));
  }
  if (closeBtn && drawer) {
    closeBtn.addEventListener("click", () => toggleMenu(false));
  }
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && drawer?.classList.contains("is-open")) {
      toggleMenu(false);
    }
  });

  // 2. Photo Lightbox
  const lightbox = document.querySelector("[data-lightbox]");
  const lightboxImg = document.querySelector("[data-lightbox-img]");
  const lightboxCaption = document.querySelector("[data-lightbox-caption]");
  const lightboxClose = document.querySelector("[data-lightbox-close]");

  const closeLightbox = () => {
    if (!lightbox) return;
    lightbox.classList.remove("is-open");
    lightbox.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
  };

  document.querySelectorAll("[data-lightbox-trigger]").forEach((trigger) => {
    trigger.addEventListener("click", (e) => {
      if (!lightbox || !lightboxImg) return;
      e.preventDefault();
      const src = trigger.getAttribute("href") || trigger.dataset.src;
      const caption = trigger.dataset.caption || "";
      if (!src) return;
      lightboxImg.src = src;
      lightboxImg.alt = caption;
      if (lightboxCaption) lightboxCaption.textContent = caption;
      lightbox.classList.add("is-open");
      lightbox.setAttribute("aria-hidden", "false");
      document.body.style.overflow = "hidden";
      if (lightboxClose) lightboxClose.focus();
    });
  });

  if (lightboxClose) {
    lightboxClose.addEventListener("click", closeLightbox);
  }
  if (lightbox) {
    lightbox.addEventListener("click", (e) => {
      if (e.target === lightbox) closeLightbox();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && lightbox.classList.contains("is-open")) {
        closeLightbox();
      }
    });
  }

  // 3. Dynamic Photo Slider
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.querySelectorAll("[data-slider]").forEach((slider) => {
    const track = slider.querySelector("[data-slider-track]");
    const slides = slider.querySelectorAll("[data-slide]");
    const prevBtn = slider.querySelector("[data-slider-prev]");
    const nextBtn = slider.querySelector("[data-slider-next]");
    const dots = slider.querySelectorAll("[data-slider-dot]");

    if (!track || slides.length <= 1) return;

    let current = 0;
    let isPaused = false;
    let touchStartX = 0;
    const intervalMs = Math.max(2000, Number(slider.dataset.interval) || 4000);

    const goTo = (nextIndex) => {
      current = (nextIndex + slides.length) % slides.length;
      track.style.transform = `translateX(-${current * 100}%)`;
      dots.forEach((dot, idx) => {
        const active = idx === current;
        dot.classList.toggle("is-active", active);
        dot.setAttribute("aria-pressed", String(active));
      });
    };

    if (prevBtn) prevBtn.addEventListener("click", () => goTo(current - 1));
    if (nextBtn) nextBtn.addEventListener("click", () => goTo(current + 1));

    dots.forEach((dot) => {
      dot.addEventListener("click", () => {
        const target = Number(dot.dataset.sliderDot);
        if (!Number.isNaN(target)) goTo(target);
      });
    });

    slider.addEventListener("mouseenter", () => { isPaused = true; });
    slider.addEventListener("mouseleave", () => { isPaused = false; });
    slider.addEventListener("focusin", () => { isPaused = true; });
    slider.addEventListener("focusout", () => { isPaused = false; });

    slider.addEventListener("touchstart", (e) => {
      touchStartX = e.changedTouches[0]?.clientX ?? 0;
    }, { passive: true });

    slider.addEventListener("touchend", (e) => {
      const endX = e.changedTouches[0]?.clientX ?? 0;
      const diff = touchStartX - endX;
      if (Math.abs(diff) > 40) {
        goTo(diff > 0 ? current + 1 : current - 1);
      }
    }, { passive: true });

    if (!prefersReducedMotion) {
      window.setInterval(() => {
        if (!isPaused) goTo(current + 1);
      }, intervalMs);
    }
  });

  // 4. Result Area Filter
  const filterButtons = document.querySelectorAll("[data-filter]");
  const resultCards = document.querySelectorAll(".result-card");
  if (filterButtons.length && resultCards.length) {
    filterButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const area = btn.dataset.filter;
        filterButtons.forEach((b) => {
          const active = b === btn;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-pressed", String(active));
        });
        resultCards.forEach((card) => {
          card.hidden = area !== "all" && card.dataset.area !== area;
        });
      });
    });
  }

  // 5. Contact Form Confirmation & Unconfigured Guard
  const contactForm = document.querySelector("[data-contact-form]");
  if (contactForm) {
    const inputStep = contactForm.querySelector("[data-form-input]");
    const confirmStep = contactForm.querySelector("[data-form-confirm]");
    const previewBtn = contactForm.querySelector("[data-form-preview]");
    const backBtn = contactForm.querySelector("[data-form-back]");
    const confirmTable = contactForm.querySelector("[data-confirm-list]");
    const notice = contactForm.querySelector("[data-form-notice]");

    if (previewBtn && inputStep && confirmStep && confirmTable) {
      previewBtn.addEventListener("click", () => {
        if (!contactForm.reportValidity()) return;

        const fields = [
          { name: "name", label: "お名前" },
          { name: "kana", label: "ふりがな" },
          { name: "company", label: "法人様名" },
          { name: "tel", label: "お電話番号" },
          { name: "fax", label: "FAX番号" },
          { name: "email", label: "メールアドレス" },
          { name: "zip", label: "郵便番号" },
          { name: "address", label: "住所詳細" },
          { name: "message", label: "お問い合わせ内容" }
        ];

        confirmTable.innerHTML = "";
        fields.forEach(({ name, label }) => {
          const input = contactForm.elements.namedItem(name);
          const tr = document.createElement("tr");
          const th = document.createElement("th");
          const td = document.createElement("td");
          th.textContent = label;
          td.textContent = input && input.value.trim() ? input.value : "（未入力）";
          tr.append(th, td);
          confirmTable.appendChild(tr);
        });

        inputStep.hidden = true;
        confirmStep.hidden = false;
        confirmStep.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }

    if (backBtn && inputStep && confirmStep) {
      backBtn.addEventListener("click", () => {
        confirmStep.hidden = true;
        inputStep.hidden = false;
      });
    }

    contactForm.addEventListener("submit", (e) => {
      if (!contactForm.getAttribute("action")) {
        e.preventDefault();
        if (notice) notice.classList.add("is-visible");
      }
    });
  }
})();
