/* Фоны картинок бота из настоящих деталей сайта: ладонь из точек, ели, сугроб, гирлянда, надпись. Как собрать: README.md рядом. */
import ReactDOM from "react-dom/client";
import "./tailwind.css";
import "./pages/home/home.css";
import { ThemeProvider } from "./contexts/ThemeContext";
import { HandDots } from "./pages/home/HandDots";
import { Drift } from "./components/effects/Drift";
import { Forest, type Fir } from "./components/effects/Forest";
import { NavGarland } from "./components/effects/NavGarland";
import { Wordmark } from "./components/Wordmark";
import { getSeason } from "./components/effects/season";

const q = new URLSearchParams(location.search), scene = q.get("scene")!, winter = getSeason() === "winter";
document.documentElement.dataset.season = getSeason();
document.documentElement.dataset.theme = scene === "points" ? "dark" : "light";

const FIRS: Record<string, Fir[]> = {
  hello: [{ x: .03, h: .4, near: .3 }, { x: .1, h: .26, near: .05 }, { x: .2, h: .2, near: 0 }, { x: .93, h: .74, near: .6 }, { x: 1.0, h: .98, near: .95 }],
  shot: [{ x: .02, h: .5, near: .5 }, { x: .09, h: .3, near: .15 }, { x: .42, h: .3, near: .1 }, { x: .5, h: .44, near: .35 }, { x: .97, h: .8, near: .8 }],
  points: [{ x: .02, h: .56, near: .55 }, { x: .1, h: .36, near: .2 }, { x: .2, h: .24, near: 0 }, { x: .94, h: .74, near: .5 }, { x: 1.0, h: .98, near: .95 }],
  invite: [{ x: .02, h: .62, near: .6 }, { x: .1, h: .4, near: .2 }, { x: .97, h: .8, near: .8 }],
  profile: [{ x: .74, h: .28, near: .05 }, { x: .8, h: .44, near: .3 }, { x: .88, h: .66, near: .55 }, { x: .97, h: .95, near: .95 }],
  qr: [{ x: .02, h: .8, near: .8 }, { x: .1, h: .5, near: .3 }, { x: .2, h: .32, near: .05 }, { x: .82, h: .36, near: .05 }, { x: .9, h: .6, near: .4 }, { x: .99, h: .95, near: .95 }],
};
const firs = () => FIRS[scene];

const FLAKES = [[1216, 300, 5], [240, 96, 4], [30, 470, 3], [650, 98, 5], [682, 620, 4], [700, 300, 4], [860, 420, 4], [980, 130, 5], [716, 150, 4], [1180, 210, 6], [1230, 520, 4], [36, 640, 4], [52, 260, 5], [610, 100, 4], [40, 150, 4], [900, 690, 5], [420, 84, 5], [1010, 620, 4]];
const Flakes = () => (
  <svg style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
    {FLAKES.map(([x, y, r], i) => i % 4 ? <circle key={i} cx={x} cy={y} r={r} fill="var(--yq-flake)" opacity=".7" />
      : <g key={i} stroke="var(--yq-flake)" strokeWidth="2.4" strokeLinecap="round" fill="none" transform={`translate(${x} ${y})`}>
        {[0, 60, 120, 180, 240, 300].map((a) => <path key={a} transform={`rotate(${a})`} d="M0 0V-17M-5-15 0-10 5-15M-3-8 0-5 3-8" />)}</g>)}
  </svg>
);
const Hand = ({ x, h, dim }: { x: number; h: number; dim?: boolean }) => (
  <div className="art-hand hm" style={{ position: "absolute", left: x, bottom: winter ? 30 : 0, height: h, width: h * 626 / 894, opacity: dim ? .5 : 1 }}><HandDots count={4100} label="" /></div>
);
const W = scene === "qr" ? 1080 : 1280, H = scene === "qr" ? 1350 : 960;
/** Снег лежит на верхней кромке фото, как на сайте. */
const Photo = ({ src, y, pos }: { src: string; y: number; pos: string }) => (
  <div style={{ position: "absolute", left: 0, right: 0, top: y, bottom: 0 }}>
    <img src={src} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: pos }} />
    {winter && <div style={{ position: "absolute", left: 0, right: 0, top: -44 }}><Drift cap className="art-cap" /></div>}
  </div>
);
const Mark = ({ x, y, w }: { x: number; y: number; w: number }) => <div style={{ position: "absolute", left: x, top: y, width: w }}><Wordmark id="wm-art" /></div>;

const SCENES: Record<string, () => React.ReactNode> = {
  hello: () => <><Mark x={70} y={170} w={600} /><Hand x={730} h={700} /></>,
  points: () => <Hand x={740} h={690} />,
  invite: () => <><Hand x={860} h={420} dim /><Hand x={470} h={560} /></>,
  profile: () => <><Mark x={1010} y={70} w={200} />{!winter && <Hand x={950} h={400} dim />}</>,
  qr: () => <><Mark x={375} y={96} w={330} />
    <div style={{ position: "absolute", left: 210, top: 350, width: 660, height: 660, background: "#fff", borderRadius: 40, boxShadow: "0 24px 60px rgba(20,60,60,.16)" }}>{winter && <Drift cap className="art-panelcap" />}</div></>,
  events: () => <Photo src="/photos/grow-4.webp" y={300} pos="50% 78%" />,
  about: () => <><Photo src="/photos/pano.webp" y={438} pos="50% 60%" /><Mark x={930} y={110} w={270} /></>,
  shot: () => <div style={{ position: "absolute", left: 790, top: 130, width: 370, height: 740, borderRadius: 54, background: "#141414", padding: 13, transform: "rotate(4deg)", boxShadow: "0 30px 70px rgba(20,60,60,.28)" }}>
    <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: 42, overflow: "hidden" }}>
      <img src="/photos/strip-1.webp" style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "47% 50%" }} />
      <div style={{ position: "absolute", left: 16, right: 16, top: 16, display: "flex", gap: 5 }}>{[1, 1, .4].map((o, i) => <i key={i} style={{ flex: 1, height: 4, borderRadius: 2, background: "#fff", opacity: o }} />)}</div>
      <div style={{ position: "absolute", left: 34, bottom: 44, padding: "14px 24px", borderRadius: 16, background: "#fffdf8", font: "650 25px Onest", color: "#1f6b46" }}>@yashilqollar</div>
    </div></div>,
};
const nature = scene in FIRS;

const css = `
html, body, #app { margin: 0; background: transparent !important; overflow: hidden; }
.art { position: relative; width: ${W}px; height: ${H}px; overflow: hidden; background: ${winter ? "linear-gradient(var(--yq-sky0), var(--yq-bg) 78%)" : "var(--yq-bg)"}; }
.art * { animation: none !important; }
.art-hand.hm { min-height: 0; background: none; } .art-hand .hm-stage { position: absolute; inset: 0; } .art-hand .hm-hand { left: 0; bottom: 0; width: 100%; height: 100%; } .art-hand .hm-ring { display: none; }
.art .hm-drift { height: 150px; } .art .hm-firs { bottom: 60px; height: ${scene === "qr" ? 24 : 46}%; }
.art-cap { width: 100%; height: 72px; display: block; } .art-panelcap { position: absolute; left: -14px; top: -26px; width: calc(100% + 28px); height: 54px; border-radius: 27px; }
.art .yqn-garland { position: absolute !important; left: 0; right: 0; top: 0 !important; height: 54px; transform: scale(1.5); transform-origin: 0 0; width: 67% !important; opacity: 1; }
.art .yqn-garland i { position: absolute; inset: 0; background-repeat: repeat-x; opacity: 1 !important; }`;

ReactDOM.createRoot(document.getElementById("app")!).render(<ThemeProvider><style>{css}</style>
  <div className="art">{winter && <Flakes />}{nature && winter && <Forest firs={firs} className="hm-firs" />}{SCENES[scene]()}{nature && winter && <Drift />}<NavGarland /></div></ThemeProvider>);
