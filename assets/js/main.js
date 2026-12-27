(() => {
  const root = document.documentElement;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const revealItems = Array.from(document.querySelectorAll('.reveal'));

  if ('IntersectionObserver' in window && !reducedMotion) {
    const vh = window.innerHeight || 900;
    revealItems.forEach((item) => {
      if (item.getBoundingClientRect().top < vh * 0.96) {
        item.classList.add('is-visible');
      }
    });
  } else {
    revealItems.forEach((item) => item.classList.add('is-visible'));
  }

  root.classList.remove('no-js');
  root.classList.add('js-enabled');

  const year = document.getElementById('year');
  if (year) year.textContent = String(new Date().getFullYear());

  const menuButton = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.nav');

  const closeMenu = (restoreFocus = false) => {
    if (!menuButton || !nav || !nav.classList.contains('is-open')) return;
    const focusInsideNav = nav.contains(document.activeElement);
    nav.classList.remove('is-open');
    menuButton.setAttribute('aria-expanded', 'false');
    menuButton.setAttribute('aria-label', 'メニューを開く');
    if (restoreFocus && focusInsideNav) menuButton.focus();
  };

  if (menuButton && nav) {
    menuButton.addEventListener('click', () => {
      const open = nav.classList.toggle('is-open');
      menuButton.setAttribute('aria-expanded', String(open));
      menuButton.setAttribute('aria-label', open ? 'メニューを閉じる' : 'メニューを開く');
    });
    nav.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => closeMenu(false)));
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') closeMenu(true);
    });
    document.addEventListener('click', (event) => {
      if (event.target instanceof Node && !nav.contains(event.target) && !menuButton.contains(event.target)) {
        closeMenu(false);
      }
    });
    const desktopMedia = window.matchMedia('(min-width: 901px)');
    const handleMediaChange = (e) => {
      if (e.matches) closeMenu(false);
    };
    if (desktopMedia.addEventListener) {
      desktopMedia.addEventListener('change', handleMediaChange);
    } else if (desktopMedia.addListener) {
      desktopMedia.addListener(handleMediaChange);
    }
  }

  if ('IntersectionObserver' in window && !reducedMotion) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.01 });
    revealItems.forEach((item) => {
      if (!item.classList.contains('is-visible')) observer.observe(item);
    });
  }

  const backTop = document.querySelector('.back-top');
  if (backTop) {
    const update = () => backTop.classList.toggle('is-visible', window.scrollY > 500);
    window.addEventListener('scroll', update, { passive: true });
    update();
  }
})();
