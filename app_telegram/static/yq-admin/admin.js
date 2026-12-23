/* Поведение каркаса админки: меню на телефоне, тема, фильтры, подписи ячеек для карточек на телефоне. */
(() => {
  const root = document.documentElement, body = document.body;

  // меню на телефоне
  document.querySelectorAll("[data-menu]").forEach((b) => b.addEventListener("click", () => body.classList.toggle("menu")));
  addEventListener("keydown", (e) => { if (e.key === "Escape") body.classList.remove("menu"); });

  // тема: светлая ↔ тёмная, запоминаем; новая открывается кругом от кнопки, как на сайте
  document.querySelectorAll("[data-mode]").forEach((b) => b.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    const set = () => {
      root.dataset.theme = next;
      try { localStorage.setItem("theme", next); } catch { /* частный режим */ }
      dispatchEvent(new Event("yq-theme"));
    };
    if (!document.startViewTransition || matchMedia("(prefers-reduced-motion: reduce)").matches) return set();
    const r = b.getBoundingClientRect(), at = `${r.x + r.width / 2}px ${r.y + r.height / 2}px`;
    document.startViewTransition(set).ready.then(() => root.animate(
      { clipPath: [`circle(0 at ${at})`, `circle(${Math.hypot(innerWidth, innerHeight)}px at ${at})`] },
      { duration: 420, easing: "cubic-bezier(.2,.8,.2,1)", pseudoElement: "::view-transition-new(root)" })).catch(() => {});
  }));

  // фильтры-списки: открыт один, клик мимо и Esc закрывают
  const filters = [...document.querySelectorAll(".flt")];
  document.addEventListener("click", (e) => filters.forEach((f) => { if (!f.contains(e.target)) f.open = false; }));
  addEventListener("keydown", (e) => { if (e.key === "Escape") filters.forEach((f) => { f.open = false; }); });

  // на телефоне строка таблицы становится карточкой: у каждой ячейки своя подпись из шапки
  document.querySelectorAll("#result_list, .cards").forEach((t) => {
    const names = [...t.querySelectorAll("thead th")].map((h) => (h.querySelector(".text") || h).textContent.trim());
    t.querySelectorAll("tbody tr").forEach((r) => [...r.children].forEach((c, i) => { if (names[i]) c.dataset.label = names[i]; }));
  });

  // панель действий нужна, только когда что-то отмечено
  const list = document.getElementById("changelist-form");
  if (list) {
    const sync = () => list.classList.toggle("picked", !!list.querySelector(".action-select:checked"));
    list.addEventListener("change", sync);
    list.addEventListener("click", () => setTimeout(sync));
    addEventListener("pageshow", sync);
    sync();
  }
})();
