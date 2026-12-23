/* Рисунки админки из точек, та же техника, что на сайте (HandDots, Forest, Drift, UzMap): ладонь, лес, сугроб, карта.
   Всё рисуется один раз и дальше стоит картинкой; точки ладони слетаются только при первом входе за сессию. */
(() => {
  const root = document.documentElement, S = window.YQ_SHAPES;
  const token = (n) => getComputedStyle(root).getPropertyValue(n).trim();
  const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
  const css = (c) => `rgb(${c})`;
  const rnd = (s) => () => (s = (s * 16807) % 2147483647) / 2147483647;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fit = (c) => {
    const d = Math.min(2, devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight, g = c.getContext("2d");
    c.width = Math.round(w * d); c.height = Math.round(h * d); g.setTransform(d, 0, 0, d, 0, 0);
    return { g, w, h };
  };
  // перерисовать при смене темы и ширины
  const jobs = [];
  const keep = (c, paint) => {
    let w = 0;
    const run = () => { if (c.clientWidth) { w = c.clientWidth; paint(); } };
    jobs.push(run); run();
    new ResizeObserver(() => { if (c.clientWidth !== w) run(); }).observe(c);
  };
  addEventListener("yq-theme", () => jobs.forEach((f) => f()));

  // ── лес и сугроб ──
  const half = (t) => { const k = Math.min(3, Math.floor(t * 4)), u = t * 4 - k; return 0.045 * k + (k ? 0.02 : 0.004) + u * (0.115 + 0.03 * k); };
  const noise = (i, a, b) => Math.abs(Math.sin(i * a) * b) % 1;
  const row = (n, f) => Array.from({ length: n }, (_, i) => f(i, noise(i, 12.9898, 43758.5453), noise(i, 78.233, 12543.123)));
  const WOODS = {
    // вход: к краям лес выше, в середине место для ладони
    wide: (w) => { const n = Math.max(5, Math.round(w / 84)); return row(n, (i, a, b) => { const x = (i + 0.2 + a * 0.6) / n, e = Math.abs(x - 0.5) * 2; return { x, h: 0.2 + 0.5 * e * (0.55 + 0.45 * b), near: Math.min(1, e * 0.7 + b * 0.35) }; }); },
    // главная: слева слова, поэтому лес начинается с середины и растёт вправо
    hero: (w) => { const n = Math.max(5, Math.round(w / 95)), from = w < 700 ? 0.05 : 0.5; return row(n, (i, a, b) => { const x = from + (1.02 - from) * (i + a * 0.7) / n, e = (x - from) / (1 - from); return { x, h: 0.2 + 0.62 * e * (0.5 + 0.5 * b), near: Math.min(1, 0.05 + e * 0.8 * (0.6 + b * 0.5)) }; }); },
    side: () => [{ x: 0.1, h: 0.62, near: 0.75 }, { x: 0.3, h: 0.38, near: 0.15 }, { x: 0.52, h: 0.3, near: 0.05 }, { x: 0.7, h: 0.5, near: 0.4 }, { x: 0.93, h: 0.78, near: 1 }],
  };
  const drift = (c, own) => {
    const { g, w, h } = own || fit(c), r = rnd(5), k = own ? 0.3 : 1, base = h * (1 - k);
    const top = (x) => base + h * k * (0.42 - 0.2 * Math.exp(-((x / w - 0.74) ** 2) / 0.03) + 0.12 * Math.sin((x / w) * 8 + 0.6) + 0.035 * Math.sin(x / 47));
    const f = g.createLinearGradient(0, base, 0, h);
    f.addColorStop(0, token("--yq-snow")); f.addColorStop(1, token(own ? "--yq-snow" : "--yq-bg"));
    g.fillStyle = f; g.beginPath();
    for (let x = 0; x <= w + 4; x += 4) g.lineTo(x, top(x));
    g.lineTo(w + 4, h); g.lineTo(0, h); g.fill();
    g.fillStyle = token("--yq-shade"); g.beginPath();
    for (let y = base, j = 0; y < h; y += 5.4, j++) for (let x = (j & 1) * 2.7; x < w; x += 5.4) {
      const X = x + (r() - 0.5) * 3.8, Y = y + (r() - 0.5) * 3.8, a = top(X), lee = Math.min(1, Math.max(0, 0.42 + (top(X + 14) - a) * 0.16));
      if (Y < a + 3) continue;
      const z = (1 - (Y - a) / (h * k * (0.16 + 0.62 * lee))) * (0.7 + lee);
      if (z > 0.28) { g.moveTo(X + z, Y); g.arc(X, Y, z, 0, 7); }
    }
    g.fill();
  };
  document.querySelectorAll("canvas[data-wood]").forEach((c) => keep(c, () => {
    const small = c.dataset.wood === "side", own = fit(c), { g, w, h } = own, r = rnd(7);
    const far = rgb(token("--yq-fir0")), near = rgb(token("--yq-fir1")), snow = token("--yq-firsnow"), back = token(small ? "--yq-paper" : "--yq-bg");
    for (const f of WOODS[c.dataset.wood](w).sort((a, b) => a.near - b.near)) {
      const H = f.h * h, X = f.x * w, top = h - H - (small ? h * 0.12 : 0), step = small ? 2.7 : 4 + 1.5 * f.near, dots = new Path2D(), white = new Path2D(), shape = new Path2D();
      // подложка цвета фона, чтобы дальние ели не просвечивали сквозь ближние
      for (let i = 0; i <= 40; i++) shape.lineTo(X + half(i / 40.01) * H, top + (i / 40) * H);
      for (let i = 40; i >= 0; i--) shape.lineTo(X - half(i / 40.01) * H, top + (i / 40) * H);
      g.fillStyle = back; g.fill(shape);
      for (let y = top; y < top + H; y += step) {
        const t = (y - top) / H, k = Math.min(3, Math.floor(t * 4)), u = t * 4 - k, hw = half(t) * H;
        for (let x = -hw + ((y / step) & 1 ? step / 2 : 0); x < hw; x += step) {
          const px = X + x + (r() - 0.5) * step * 0.6, py = y + (r() - 0.5) * step * 0.6 + (Math.abs(x) / H) * 14;
          const lie = hw - Math.abs(x) < step * (x < 0 ? 1.9 : 0.9) || (k > 0 && u < 0.26 && r() < 0.5 - u);
          const z = (lie ? 1.7 : 1.3 + 0.5 * u) * (small ? 0.62 : 0.8 + 0.35 * f.near), p = lie && !(small && r() < 0.55) ? white : dots;
          p.moveTo(px + z, py); p.arc(px, py, z, 0, 7);
        }
      }
      g.fillStyle = css(mix(far, near, f.near)); g.fill(dots);
      g.fillStyle = snow; g.fill(white);
    }
    if (small) drift(c, own);
  }));
  document.querySelectorAll("canvas[data-drift]").forEach((c) => keep(c, () => drift(c)));
  if (!S) return;

  // ── ладонь: одна точка — один волонтёр, оранжевые — новые за период ──
  const CODE = {};
  [..."0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"].forEach((c, i) => { CODE[c] = i; });
  const BASE = S.hand.length / 3, LEAF = BASE - S.sprout;
  document.querySelectorAll(".palm").forEach((el) => {
    const c = el.querySelector("canvas"), n = Math.max(BASE, Math.min(+el.dataset.count, BASE * 2)), P = [];
    for (let i = 0; i < BASE; i++) {
      const v = CODE[S.hand[i * 3]] * 4096 + CODE[S.hand[i * 3 + 1]] * 64 + CODE[S.hand[i * 3 + 2]];
      P.push([(v >> 9) / 511, (v & 511) / 511, i >= LEAF]);
    }
    for (let i = BASE; i < n; i++) { const p = P[(i * 7919) % LEAF]; P.push([p[0] + 0.006, p[1] + 0.004, false]); }
    // новые разбросаны по всей ладони, росток не трогаем; больше половины не красим, иначе ладонь перестаёт быть знаком
    const fresh = new Set(), want = Math.min(+el.dataset.fresh, LEAF >> 1);
    for (let k = 0; fresh.size < want && k < LEAF * 2; k++) fresh.add((k * 1597 + 311) % LEAF);
    const draw = (T) => {
      const { g, w, h } = fit(c), pad = w * 0.06, W = w - pad * 2, H = h - pad * 2, s = H / 894;
      const [a, b, d, leafs, you] = ["--yq-h0", "--yq-h1", "--yq-h2", "--yq-hleaf", "--yq-you"].map((k) => rgb(token(k)));
      const paths = Array.from({ length: 10 }, () => new Path2D());
      P.forEach(([x, y, leaf], i) => {
        const X0 = pad + x * W, Y0 = pad + y * H, hot = fresh.has(i);
        let X = X0, Y = Y0;
        if (T < 1500) {
          const p = (T - (1 - y) * 700 - ((i * 37) % 200)) / 520;
          if (p <= 0) return;
          if (p < 1) { const q = 1 - p; Y -= q * q * (H * 0.4 + ((i * 53) % 120)); X += Math.sin(p * 5 + i) * q * 18; }
        }
        const r = (leaf ? 2.9 : (1.7 + 2.1 * y) * (hot ? 1.15 : 1)) * s, q = paths[hot ? 9 : leaf ? 8 : Math.min(7, (y * 8) | 0)];
        q.moveTo(X + r, Y); q.arc(X, Y, r, 0, 7);
      });
      paths.forEach((q, i) => { g.fillStyle = css(i === 9 ? you : i === 8 ? leafs : i < 4 ? mix(a, b, i / 4) : mix(b, d, (i - 4) / 3)); g.fill(q); });
    };
    let seen = calm;
    try { seen = seen || !!sessionStorage.getItem("yq-palm"); sessionStorage.setItem("yq-palm", "1"); } catch { /* частный режим */ }
    if (seen) { keep(c, () => draw(Infinity)); return; }
    let t0 = 0;
    const step = (t) => { t0 = t0 || t; if (t - t0 < 1500) { draw(t - t0); requestAnimationFrame(step); } else keep(c, () => draw(Infinity)); };
    requestAnimationFrame(step);
  });

  // ── карта регионов: высота холма — сколько волонтёров ──
  const map = document.querySelector(".map"), data = document.getElementById("yq-map");
  if (!map || !data) return;
  const NUM = JSON.parse(data.textContent), c = map.querySelector("canvas"), W0 = 793, H0 = 517;
  const LETTER = { t: "tashkent_s", r: "tashkent_v", s: "samarkand", b: "bukhara", h: "khorezm", f: "fargona", a: "andijon", q: "qashqadaryo", x: "surkhandaryo", k: "karakalpakstan", n: "namangan", j: "jizzakh", v: "navoi", d: "sirdaryo" };
  // где стоит холм: главный город региона
  const AT = {
    tashkent_s: [613, 266], samarkand: [508, 372], bukhara: [386, 368], khorezm: [216, 252], fargona: [716, 340], andijon: [760, 304], qashqadaryo: [454, 418],
    surkhandaryo: [524, 506], karakalpakstan: [168, 188], namangan: [706, 288], jizzakh: [556, 334], navoi: [430, 330], sirdaryo: [590, 306], tashkent_v: [646, 238],
  };
  const keys = Object.keys(AT), people = (k) => (NUM[k] ? NUM[k][1] : 0), most = Math.max(1, ...keys.map(people));
  const D = [];
  S.grid.forEach((line, j) => {
    for (let i = 0; i < line.length; i++) {
      if (line[i] === " ") continue;
      const x = ((j & 1) * S.step) / 2 + S.step / 2 + i * S.step, y = S.step / 2 + j * S.step * 0.866;
      let near = "", lift = 0;
      for (const k of keys) { const v = Math.exp(-((x - AT[k][0]) ** 2 + (y - AT[k][1]) ** 2) / 420); if (v > lift) { lift = v; near = k; } }
      D.push([x - W0 / 2, y - H0 / 2, LETTER[line[i]] || "", lift > 0.03 ? near : "", lift]);
    }
  });
  const hill = (k) => (people(k) ? 14 + 96 * Math.sqrt(people(k) / most) : 0);
  let pick = "";
  // подписываем пять самых больших, остальные появляются при наведении на строку таблицы
  const tags = keys.filter(people).sort((a, b) => people(b) - people(a)).map((k, i) => {
    const tag = document.createElement("span"), num = document.createElement("i");
    num.textContent = people(k);
    tag.append(NUM[k][0].replace(k === "tashkent_v" ? /$^/ : / (viloyati|shahri|Respublikasi)$/, "") + " ", num);
    if (i > 4) tag.className = "minor";
    map.append(tag);
    return [k, tag];
  });
  const paint = () => {
    const { g, w, h } = fit(c), s = (w / W0) * 0.96, bg = rgb(token("--yq-bg")), ink = rgb(token("--yq-ink")), leaf = rgb(token("--yq-leaf")), you = rgb(token("--yq-you"));
    const at = (x, y, z) => { const p = 1500 / (1500 - y * 0.5 - z * 0.86); return [w / 2 + x * s * p, h * 0.55 + (y * 0.76 - z * 0.62) * s * p, p]; };
    const groups = new Map(), stems = new Path2D(), r = Math.max(1, S.step * 0.27 * s);
    for (const [x, y, reg, near, lift] of D) {
      const z = near ? hill(near) * lift : 0, [X, Y, p] = at(x, y, z), up = z > 3, hot = pick && (up ? near === pick : reg === pick), t = Math.min(7, Math.round((z / 110) * 7)) / 7;
      if (up) { const [a, b] = at(x, y, 0); stems.moveTo(a, b); stems.lineTo(X, Y); }
      const color = css(hot ? mix(bg, you, 0.65 + 0.35 * t) : up ? mix(bg, leaf, 0.5 + 0.5 * t) : people(reg) ? mix(bg, leaf, 0.42) : mix(bg, ink, 0.2));
      let q = groups.get(color);
      if (!q) groups.set(color, (q = new Path2D()));
      const R = r * p * (1 + (up ? lift * 0.45 : 0));
      q.moveTo(X + R, Y); q.arc(X, Y, R, 0, 7);
    }
    g.strokeStyle = css(mix(bg, leaf, 0.3)); g.lineWidth = 0.8; g.stroke(stems);
    groups.forEach((q, color) => { g.fillStyle = color; g.fill(q); });
    const taken = [];                                     // подпись, которая легла бы на соседнюю, прячем
    tags.forEach(([k, el]) => {
      const [x, Y] = at(AT[k][0] - W0 / 2, AT[k][1] - H0 / 2, hill(k)), X = Math.min(x, w - el.offsetWidth / 2);
      el.style.transform = `translate(${X.toFixed(1)}px, ${(Y - 7).toFixed(1)}px) translate(-50%, -100%)`;
      el.classList.toggle("on", k === pick);
      if (el.classList.contains("minor")) return;
      const W = el.offsetWidth / 2 + 4, box = [X - W, X + W, Y - 27, Y - 5];
      const hit = taken.some((o) => box[0] < o[1] && box[1] > o[0] && box[2] < o[3] && box[3] > o[2]);
      el.classList.toggle("hit", hit && k !== pick);
      if (!hit) taken.push(box);
    });
  };
  keep(c, paint);
  document.querySelectorAll("[data-region]").forEach((r) => {
    r.addEventListener("pointerenter", () => { pick = r.dataset.region; paint(); });
    r.addEventListener("pointerleave", () => { pick = ""; paint(); });
  });
})();
