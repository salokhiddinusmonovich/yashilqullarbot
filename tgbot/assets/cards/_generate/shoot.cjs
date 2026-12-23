// node shoot.cjs <куда> [сцена,сцена] [сезон,сезон] — сайт должен быть запущен: npx vite --port 5199
const { chromium } = require("playwright");
const out = process.argv[2], pick = (i, all) => (process.argv[i] ? process.argv[i].split(",") : all);
const scenes = pick(3, ["hello", "shot", "points", "invite", "events", "about", "profile", "qr"]);
const days = { newyear: "2026-12-25", winter: "2027-01-20", spring: "2027-04-10", summer: "2027-07-10", autumn: "2027-10-10" };
(async () => {
  const b = await chromium.launch();
  for (const s of pick(4, Object.keys(days))) for (const sc of scenes) {
    const p = await b.newPage({ viewport: { width: sc === "qr" ? 1080 : 1280, height: sc === "qr" ? 1350 : 960 }, reducedMotion: "reduce" });
    p.on("pageerror", (e) => console.log("ошибка", sc, e.message));
    await p.clock.install({ time: new Date(days[s] + "T09:00:00Z") });
    await p.goto(`http://localhost:5199/botart.html?scene=${sc}`, { waitUntil: "networkidle" });
    await p.clock.runFor(1500);
    await p.screenshot({ path: `${out}/${sc}-${s}.png` });
    await p.close();
  }
  await b.close();
})();
