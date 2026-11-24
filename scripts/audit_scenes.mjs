#!/usr/bin/env node
// Real-Chrome geometry auditor for baked & packed <ex-scene> explainer cards.
// Usage: node scripts/audit_scenes.mjs <packed-card-or-dir> [...]
// Checks every frame of every scene (normal + Cinema mode) for text overflow, text collision,
// node overlap, edge-label overlap, and Cinema mode SVG clipping.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const args = process.argv.slice(2);
if (!args.length) {
  console.error('Usage: node scripts/audit_scenes.mjs <packed-html-or-dir> [...]');
  process.exit(2);
}

const files = [];
function collect(dir, depth = 0) {
  if (depth > 3) return;
  const idx = path.join(dir, 'index.html');
  if (fs.existsSync(idx)) { files.push(idx); return; }
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) collect(path.join(dir, entry.name), depth + 1);
  }
}
for (const a of args) {
  const p = path.resolve(a);
  if (fs.statSync(p).isFile()) files.push(p);
  else collect(p, 0);
}

const candidates = [
  process.env.CHROME_PATH,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
];
const chrome = candidates.find(p => p && fs.existsSync(p));
if (!chrome) { console.error('No Chrome/Edge found'); process.exit(2); }

const port = 9300 + Math.floor(Math.random() * 500);
const udd = fs.mkdtempSync(path.join(os.tmpdir(), 'scene-audit-'));
const proc = spawn(chrome, [
  '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
  '--disable-extensions', '--disable-background-networking',
  '--remote-debugging-port=' + port, '--user-data-dir=' + udd,
  '--window-size=1600,900', 'about:blank',
], { stdio: 'ignore' });

const sleep = ms => new Promise(r => setTimeout(r, ms));
let ws, nextId = 1;
const pending = new Map();
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}

async function connect() {
  for (let i = 0; i < 40; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/list`);
      const list = await r.json();
      const page = list.find(t => t.type === 'page');
      if (page?.webSocketDebuggerUrl) {
        ws = new WebSocket(page.webSocketDebuggerUrl);
        await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
        ws.onmessage = ev => {
          const msg = JSON.parse(ev.data);
          if (msg.id && pending.has(msg.id)) {
            const { resolve, reject } = pending.get(msg.id);
            pending.delete(msg.id);
            msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result);
          }
        };
        await send('Page.enable');
        await send('Runtime.enable');
        await send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false });
        return;
      }
    } catch {}
    await sleep(150);
  }
  throw new Error('Could not connect to headless Chrome');
}

async function evalJs(expression) {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.text || 'JS error');
  return r.result?.value;
}

const AUDIT_FN = `(() => {
  const issues = [];
  const sc = document.querySelector('ex-scene');
  if (!sc || !sc.__scene) return { frames: 0, issues: ['no ex-scene found'] };
  const total = sc.__scene.count;
  const ov = (a, b, pad = 2) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > pad &&
    Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > pad;

  const checkFrame = (fi, mode) => {
    const svg = sc.querySelector('svg');
    const nodes = [...svg.querySelectorAll('.ex-node:not(.is-hidden)')];
    const nodeBoxes = [];
    for (const g of nodes) {
      const shape = g.querySelector('.ex-shape');
      if (!shape) continue;
      const sb = shape.getBoundingClientRect();
      if (sb.width < 2 || sb.height < 2) continue;
      nodeBoxes.push({ g, sb, title: g.querySelector('.ex-label')?.textContent || '' });
      const texts = [...g.querySelectorAll('text')].filter(t => {
        if (t.closest('.ex-node-badge')) return false;
        if (getComputedStyle(t).display === 'none') return false;
        const r = t.getBoundingClientRect();
        return r.width > 0.5 && r.height > 0.5;
      });
      const tBoxes = texts.map(t => ({ t, r: t.getBoundingClientRect(), txt: t.textContent }));
      for (const tb of tBoxes) {
        if (tb.r.left < sb.left - 3 || tb.r.right > sb.right + 3 || tb.r.top < sb.top - 3 || tb.r.bottom > sb.bottom + 3) {
          issues.push({ mode, frame: fi + 1, type: 'text-overflow', text: tb.txt.slice(0, 48),
            delta: { l: Math.round(sb.left - tb.r.left), r: Math.round(tb.r.right - sb.right),
                     t: Math.round(sb.top - tb.r.top), b: Math.round(tb.r.bottom - sb.bottom) } });
        }
      }
      for (let i = 0; i < tBoxes.length; i++) {
        for (let j = i + 1; j < tBoxes.length; j++) {
          if (ov(tBoxes[i].r, tBoxes[j].r, 2)) {
            issues.push({ mode, frame: fi + 1, type: 'text-overlap', a: tBoxes[i].txt.slice(0, 32), b: tBoxes[j].txt.slice(0, 32) });
          }
        }
      }
    }
    for (let i = 0; i < nodeBoxes.length; i++) {
      for (let j = i + 1; j < nodeBoxes.length; j++) {
        if (ov(nodeBoxes[i].sb, nodeBoxes[j].sb, 3)) {
          issues.push({ mode, frame: fi + 1, type: 'node-overlap', a: nodeBoxes[i].title, b: nodeBoxes[j].title });
        }
      }
    }
    const pills = [...svg.querySelectorAll('.ex-elabel-g:not(.is-hidden)')].map(g => ({
      r: (g.querySelector('.ex-elabel-bg') || g).getBoundingClientRect(),
      txt: g.querySelector('text')?.textContent || '',
    })).filter(p => p.r.width > 1);
    for (let i = 0; i < pills.length; i++) {
      for (let j = i + 1; j < pills.length; j++) {
        if (ov(pills[i].r, pills[j].r, 2)) {
          issues.push({ mode, frame: fi + 1, type: 'edge-label-overlap', a: pills[i].txt.slice(0, 30), b: pills[j].txt.slice(0, 30) });
        }
      }
    }
    // Check edge label text stays inside its own pill rect.
    for (const g of svg.querySelectorAll('.ex-elabel-g:not(.is-hidden)')) {
      const bg = g.querySelector('.ex-elabel-bg')?.getBoundingClientRect();
      const tx = g.querySelector('text')?.getBoundingClientRect();
      if (bg && tx && bg.width > 1 && (tx.left < bg.left - 3 || tx.right > bg.right + 3)) {
        issues.push({ mode, frame: fi + 1, type: 'elabel-pill-overflow', text: g.querySelector('text')?.textContent?.slice(0, 40) });
      }
    }
    if (mode === 'cinema') {
      const stg = document.querySelector('.ex-cinema-stage')?.getBoundingClientRect();
      const capEl = document.querySelector('.ex-cinema-caption');
      const cap = capEl?.getBoundingClientRect();
      const svb = svg.getBoundingClientRect();
      if (stg && (svb.top < stg.top - 2 || svb.bottom > stg.bottom + 2 || svb.left < stg.left - 2 || svb.right > stg.right + 2)) {
        issues.push({ mode, frame: fi + 1, type: 'cinema-clip', svg: [Math.round(svb.top), Math.round(svb.bottom)], stage: [Math.round(stg.top), Math.round(stg.bottom)] });
      }
      if (cap && ov(svb, cap, 1)) {
        issues.push({ mode, frame: fi + 1, type: 'cinema-caption-overlap' });
      }
      if (capEl && capEl.scrollHeight > capEl.clientHeight + 2) {
        issues.push({ mode, frame: fi + 1, type: 'cinema-caption-scroll', sh: capEl.scrollHeight, ch: capEl.clientHeight });
      }
      const vb = svg.viewBox?.baseVal;
      if (vb && vb.width > 0 && vb.height > 0) {
        const scale = Math.min(svb.width / vb.width, svb.height / vb.height);
        if (scale < 0.72) {
          issues.push({ mode, frame: fi + 1, type: 'cinema-tiny-svg', scale: Number(scale.toFixed(2)), vb: [vb.width, vb.height], box: [Math.round(svb.width), Math.round(svb.height)] });
        }
      }
      const rootFs = parseFloat(getComputedStyle(document.documentElement).fontSize);
      if (rootFs > 17) {
        issues.push({ mode, frame: fi + 1, type: 'cinema-scale-leak', rootFs });
      }
    }
  };

  for (let i = 0; i < total; i++) {
    sc.__scene.go(i);
    checkFrame(i, 'normal');
  }
  const btn = document.querySelector('.ex-cinema-launch');
  if (btn) {
    btn.click();
    // Simulate parent ExplainerReader sending scale=2.5 on a large display.
    window.dispatchEvent(new MessageEvent('message', { data: { type: 'atlas:theme', scale: 2.5 } }));
    const stepBtns = [...document.querySelectorAll('.ex-cinema-step')];
    for (let i = 0; i < total; i++) {
      if (stepBtns[i]) stepBtns[i].click();
      else sc.__scene.go(i);
      checkFrame(i, 'cinema');
    }
    document.querySelector('.ex-cinema-exit')?.click();
  }
  return { frames: total, issues };
})()`;

try {
  await connect();
  let totalFrames = 0, totalIssues = 0;
  for (const f of files) {
    await send('Page.navigate', { url: pathToFileURL(f).href });
    await sleep(350);
    const res = await evalJs(AUDIT_FN);
    totalFrames += res.frames;
    totalIssues += res.issues.length;
    const label = path.basename(path.dirname(f));
    console.log(`${res.issues.length === 0 ? 'PASS' : 'FAIL'} ${label} (${res.frames} frames, ${res.issues.length} issues)`);
    for (const iss of res.issues.slice(0, 8)) {
      console.log('  -', JSON.stringify(iss));
    }
  }
  console.log(`\nSUMMARY: ${files.length} cards, ${totalFrames} frames audited, ${totalIssues} issues`);
  process.exitCode = totalIssues === 0 ? 0 : 1;
} finally {
  try { ws?.close(); } catch {}
  try { proc.kill(); } catch {}
  try { fs.rmSync(udd, { recursive: true, force: true }); } catch {}
}
