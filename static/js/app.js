/*
 * Интерактивность интерфейса без React: логика компонентов 21st.dev перенесена на ванильный JS.
 * Django-формы, CSRF и серверная валидация работают как обычно — JS только улучшает UX.
 */
(function () {
  "use strict";
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  /* ---- Переключатель темы ---- */
  $$("[data-theme-toggle]").forEach((btn) =>
    btn.addEventListener("click", () => {
      const dark = document.documentElement.classList.toggle("dark");
      try { localStorage.setItem("theme", dark ? "dark" : "light"); } catch (e) { /* ignore */ }
    })
  );

  /* ---- Мобильное меню (Navbar 21st.dev: кнопка-бургер → выпадающая панель) ---- */
  const menuBtn = $("[data-menu-toggle]");
  const menu = $("#mobile-menu");
  if (menuBtn && menu) {
    menuBtn.addEventListener("click", () => {
      const open = menu.classList.toggle("hidden") === false;
      menuBtn.setAttribute("aria-expanded", String(open));
      $$("[data-burger]", menuBtn).forEach((el) => el.classList.toggle("hidden"));
    });
  }

  /* ---- Мобильный sidebar кабинета ---- */
  $$("[data-sidebar-toggle]").forEach((btn) =>
    btn.addEventListener("click", () => $("#dashboard-sidebar")?.classList.toggle("max-lg:hidden"))
  );

  /* ---- Spotlight Card (jahed): подсветка следует за курсором ----
   * Координаты пишутся только в карточки, которые сейчас на экране, и не чаще раза за кадр
   * (requestAnimationFrame). Так перерисовываются только они, а не вся страница. */
  const glowCards = $$("[data-glow]");
  if (glowCards.length && window.matchMedia("(hover: hover)").matches) {
    const visible = new Set();
    const io = new IntersectionObserver((entries) =>
      entries.forEach((en) => (en.isIntersecting ? visible.add(en.target) : visible.delete(en.target)))
    );
    glowCards.forEach((c) => io.observe(c));
    let px = -1e4, py = -1e4, queued = false;
    const paint = () => {
      queued = false;
      const xp = (px / window.innerWidth).toFixed(2);
      visible.forEach((card) => {
        const r = card.getBoundingClientRect();
        const near = px > r.left - 250 && px < r.right + 250 && py > r.top - 250 && py < r.bottom + 250;
        if (near) {
          card.style.setProperty("--x", `${(px - r.left).toFixed(1)}px`);
          card.style.setProperty("--y", `${(py - r.top).toFixed(1)}px`);
          card.style.setProperty("--xp", xp);
          card.lit = true;
        } else if (card.lit) {
          card.style.removeProperty("--x");
          card.style.removeProperty("--y");
          card.lit = false;
        }
      });
    };
    const schedule = () => { if (!queued) { queued = true; requestAnimationFrame(paint); } };
    document.addEventListener("pointermove", (e) => { px = e.clientX; py = e.clientY; schedule(); }, { passive: true });
    window.addEventListener("scroll", schedule, { passive: true });
  }

  /* ---- Background Paths (kokonutd): та же формула кривых, что в оригинале ---- */
  const NS = "http://www.w3.org/2000/svg";
  $$("[data-bg-paths]").forEach((host) => {
    [1, -1].forEach((position) => {
      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("viewBox", "0 0 696 316");
      svg.setAttribute("fill", "none");
      svg.setAttribute("class", "absolute inset-0 h-full w-full text-slate-950 dark:text-white");
      svg.setAttribute("aria-hidden", "true");
      for (let i = 0; i < 36; i++) {
        const p = 5 * i * position;
        const d = `M-${380 - p} -${189 + i * 6}C-${380 - p} -${189 + i * 6} -${312 - p} ${216 - i * 6} ${152 - p} ${343 - i * 6}C${616 - p} ${470 - i * 6} ${684 - p} ${875 - i * 6} ${684 - p} ${875 - i * 6}`;
        const path = document.createElementNS(NS, "path");
        path.setAttribute("d", d);
        path.setAttribute("stroke", "currentColor");
        path.setAttribute("stroke-width", (0.5 + i * 0.03).toFixed(2));
        path.setAttribute("stroke-opacity", (0.1 + i * 0.03).toFixed(2));
        path.setAttribute("pathLength", "1");
        path.setAttribute("class", "bg-path");
        path.style.setProperty("--dur", `${20 + Math.random() * 10}s`);
        path.style.animationDelay = `-${(Math.random() * 20).toFixed(1)}s`;
        svg.appendChild(path);
      }
      host.appendChild(svg);
    });
    // Линии анимируются только пока блок на экране и вкладка активна —
    // иначе браузер впустую перерисовывает страницу каждый кадр.
    let onScreen = true;
    const sync = () => host.classList.toggle("paths-paused", !onScreen || document.hidden);
    new IntersectionObserver(([en]) => { onScreen = en.isIntersecting; sync(); }).observe(host);
    document.addEventListener("visibilitychange", sync);
  });

  /* ---- Анимированный заголовок hero: буквы «выпрыгивают» по очереди (как в Background Paths) ---- */
  $$("[data-animate-letters]").forEach((el) => {
    const words = el.textContent.trim().split(/\s+/);
    el.textContent = "";
    el.setAttribute("aria-label", words.join(" "));
    let n = 0;
    words.forEach((word) => {
      const w = document.createElement("span");
      w.className = "inline-block mr-[0.25em] last:mr-0";
      w.setAttribute("aria-hidden", "true");
      [...word].forEach((ch) => {
        const s = document.createElement("span");
        s.className = "inline-block animate-letter-in text-transparent bg-clip-text bg-gradient-to-r from-neutral-900 to-neutral-700/80 dark:from-white dark:to-white/80";
        s.style.animationDelay = `${(n++ * 0.03).toFixed(2)}s`;
        s.textContent = ch;
        w.appendChild(s);
      });
      el.appendChild(w);
    });
  });

  /* ---- Dialog (shadcn) на нативном <dialog>: подтверждение удаления ---- */
  $$("[data-dialog-open]").forEach((btn) =>
    btn.addEventListener("click", (e) => {
      const dlg = document.getElementById(btn.dataset.dialogOpen);
      if (dlg && typeof dlg.showModal === "function") {
        e.preventDefault(); // без JS ссылка ведёт на отдельную страницу подтверждения
        const form = dlg.querySelector("[data-dialog-form]");
        if (form && btn.dataset.action) form.action = btn.dataset.action;
        dlg.showModal();
      }
    })
  );
  $$("dialog.dialog").forEach((dlg) => {
    dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
    $$("[data-dialog-close]", dlg).forEach((b) => b.addEventListener("click", () => dlg.close()));
  });

  /* ---- Toast-уведомления (django.contrib.messages) ---- */
  $$("[data-toast]").forEach((toast, i) => {
    const close = () => {
      toast.style.transition = "opacity .2s, transform .2s";
      toast.style.opacity = "0";
      toast.style.transform = "translateY(-6px)";
      setTimeout(() => toast.remove(), 200);
    };
    $("[data-toast-close]", toast)?.addEventListener("click", close);
    if (toast.dataset.toast !== "sticky") setTimeout(close, 5000 + i * 600);
  });

  /* ---- Счётчик символов для полей с maxlength ---- */
  $$("textarea[maxlength][data-counter]").forEach((ta) => {
    const out = document.getElementById(ta.dataset.counter);
    const upd = () => { if (out) out.textContent = `${ta.value.length} / ${ta.maxLength}`; };
    ta.addEventListener("input", upd);
    upd();
  });

  /* ---- Показ/скрытие пароля ---- */
  $$("[data-password-toggle]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = document.getElementById(btn.dataset.passwordToggle);
      if (!input) return;
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.setAttribute("aria-pressed", String(show));
      $$("svg", btn).forEach((s) => s.classList.toggle("hidden"));
    });
  });
})();
