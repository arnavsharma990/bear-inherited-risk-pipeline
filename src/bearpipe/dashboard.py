from __future__ import annotations

import json
from html import escape
from typing import Any

from .analysis import CHECK_LABELS

DASHBOARD_TEMPLATE = r"""<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Inherited supply-chain risk observatory: Scorecard, resolved dependency graphs and OSV advisories in one view.">
<title>__BEARPIPE_TITLE__</title>
<style>
:root {
  color-scheme: light;
  --bg: #f5f5f7;
  --mesh-1: rgba(122, 172, 255, .34);
  --mesh-2: rgba(255, 172, 216, .24);
  --mesh-3: rgba(126, 240, 206, .20);
  --text: #1d1d1f;
  --muted: #6e6e73;
  --faint: #75757a;
  --hairline: rgba(15, 23, 42, .08);
  --hairline-strong: rgba(15, 23, 42, .16);
  --glass: rgba(255, 255, 255, .56);
  --glass-strong: rgba(255, 255, 255, .80);
  --glass-soft: rgba(255, 255, 255, .36);
  --glass-border: rgba(255, 255, 255, .92);
  --surface: rgba(255, 255, 255, .72);
  --surface-2: rgba(255, 255, 255, .48);
  --surface-3: rgba(15, 23, 42, .06);
  --border: var(--hairline);
  --border-strong: var(--hairline-strong);
  --node-stroke: #ffffff;
  --accent: #0071e3;
  --accent-2: #5e5ce6;
  --accent-soft: rgba(0, 113, 227, .12);
  --red: #e5484d;
  --orange: #e8590c;
  --amber: #b7791f;
  --green: #2f9e44;
  --blue: #1c7ed6;
  --pink: #d6336c;
  --purple: #7048e8;
  --unknown: #868e96;
  --shadow: 0 1px 2px rgba(16, 24, 40, .04), 0 12px 40px rgba(16, 24, 40, .07);
  --shadow-lift: 0 2px 6px rgba(16, 24, 40, .05), 0 24px 70px rgba(16, 24, 40, .12);
  --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Inter, Roboto, Helvetica, Arial, sans-serif;
  --radius: 24px;
}
[data-theme="dark"] {
  color-scheme: dark;
  --bg: #0b0d12;
  --mesh-1: rgba(70, 120, 255, .18);
  --mesh-2: rgba(255, 90, 170, .10);
  --mesh-3: rgba(60, 220, 180, .10);
  --text: #f5f5f7;
  --muted: #a1a1a6;
  --faint: #7c7c82;
  --hairline: rgba(255, 255, 255, .10);
  --hairline-strong: rgba(255, 255, 255, .20);
  --glass: rgba(22, 24, 31, .58);
  --glass-strong: rgba(30, 33, 42, .78);
  --glass-soft: rgba(255, 255, 255, .04);
  --glass-border: rgba(255, 255, 255, .12);
  --surface: rgba(255, 255, 255, .08);
  --surface-2: rgba(255, 255, 255, .05);
  --surface-3: rgba(255, 255, 255, .09);
  --node-stroke: #1c1e26;
  --accent: #6ea8fe;
  --accent-2: #8b8bf5;
  --accent-soft: rgba(110, 168, 254, .16);
  --red: #ff6b6b;
  --orange: #ff922b;
  --amber: #f2b544;
  --green: #51cf66;
  --blue: #74c0fc;
  --pink: #f06595;
  --purple: #b197fc;
  --unknown: #8d96a0;
  --shadow: 0 1px 2px rgba(0, 0, 0, .3), 0 20px 60px rgba(0, 0, 0, .35);
  --shadow-lift: 0 2px 8px rgba(0, 0, 0, .4), 0 30px 90px rgba(0, 0, 0, .5);
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  min-height: 100vh;
  background:
    radial-gradient(1100px 720px at 8% -8%, var(--mesh-1), transparent 62%),
    radial-gradient(900px 620px at 102% 2%, var(--mesh-2), transparent 58%),
    radial-gradient(1000px 720px at 50% 112%, var(--mesh-3), transparent 62%),
    var(--bg);
  background-attachment: fixed;
  color: var(--text);
  font: 15px/1.55 var(--sans);
  letter-spacing: -.005em;
  -webkit-font-smoothing: antialiased;
  min-height: 100vh;
}
body::before {
  content: "";
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  opacity: .05;
  mix-blend-mode: multiply;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2'/%3E%3C/filter%3E%3Crect width='180' height='180' filter='url(%23n)' opacity='.55'/%3E%3C/svg%3E");
}
[data-theme="dark"] body::before { mix-blend-mode: screen; opacity: .04; }
[hidden] { display: none !important; }
.shell { position: relative; z-index: 1; max-width: 1460px; margin: 0 auto; padding: 0 28px 72px; }

.topbar {
  position: sticky;
  top: 12px;
  z-index: 40;
  display: grid;
  grid-template-columns: 42px minmax(0, 1fr) 42px;
  grid-template-rows: auto auto;
  align-items: center;
  gap: 9px 16px;
  margin: 14px 0 8px;
  padding: 12px 14px 10px;
  border-radius: 28px;
  background: linear-gradient(150deg, color-mix(in srgb, var(--glass-strong) 92%, transparent), var(--glass-soft));
  border: 1px solid var(--glass-border);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .9), 0 1px 2px rgba(16, 24, 40, .04), 0 18px 50px rgba(16, 24, 40, .10);
  backdrop-filter: blur(34px) saturate(180%);
  -webkit-backdrop-filter: blur(34px) saturate(180%);
}
[data-theme="dark"] .topbar { box-shadow: inset 0 1px 0 rgba(255, 255, 255, .08), 0 18px 50px rgba(0, 0, 0, .4); }
.logo {
  grid-column: 1; grid-row: 1;
  width: 40px; height: 40px; border-radius: 13px;
  display: grid; place-items: center; flex: none;
  background: linear-gradient(150deg, var(--glass-strong), var(--glass-soft));
  border: 1px solid var(--glass-border);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .9), 0 6px 18px rgba(16, 24, 40, .08);
}
[data-theme="dark"] .logo { box-shadow: inset 0 1px 0 rgba(255, 255, 255, .08), 0 6px 18px rgba(0, 0, 0, .3); }
.wordmark { grid-column: 2; grid-row: 1; display: flex; align-items: center; justify-content: center; gap: 10px; min-width: 0; }
.wordmark-bear {
  padding: 3px 8px;
  border-radius: 999px;
  border: 1px solid var(--hairline);
  background: var(--glass-strong);
  color: var(--muted);
  font: 650 9.5px var(--mono);
  letter-spacing: .19em;
  text-indent: .19em;
  flex: none;
}
.wordmark-title {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 15.5px;
  font-weight: 620;
  letter-spacing: -.03em;
  background: linear-gradient(100deg, var(--text) 20%, color-mix(in srgb, var(--accent) 62%, var(--text)));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.wordmark-title em { font-style: normal; font-weight: 500; color: var(--muted); -webkit-text-fill-color: var(--muted); }
.topbar .icon-btn { grid-column: 3; grid-row: 1; justify-self: end; }
.tabs {
  grid-column: 1 / -1; grid-row: 2; justify-self: center;
  display: flex;
  gap: 2px;
  padding: 4px;
  border-radius: 15px;
  background: rgba(15, 23, 42, .04);
  border: 1px solid var(--hairline);
}
[data-theme="dark"] .tabs { background: rgba(255, 255, 255, .05); }
.tab {
  appearance: none; border: 0; background: transparent; color: var(--muted);
  padding: 7px 13px; border-radius: 11px; cursor: pointer;
  font: 550 12.5px var(--sans); white-space: nowrap;
  transition: color .18s ease, background .18s ease, box-shadow .18s ease;
}
.tab:hover { color: var(--text); }
.tab[aria-selected="true"] {
  color: var(--text);
  background: var(--glass-strong);
  box-shadow: 0 1px 2px rgba(16, 24, 40, .08), inset 0 1px 0 rgba(255, 255, 255, .9);
}
[data-theme="dark"] .tab[aria-selected="true"] { box-shadow: 0 1px 2px rgba(0, 0, 0, .3), inset 0 1px 0 rgba(255, 255, 255, .06); }
.icon-btn {
  appearance: none;
  width: 36px; height: 36px; flex: none;
  display: grid; place-items: center;
  border-radius: 999px;
  border: 1px solid var(--hairline);
  background: var(--glass-strong);
  color: var(--muted);
  cursor: pointer;
  transition: color .18s ease, transform .18s ease, border-color .18s ease;
}
.icon-btn:hover { color: var(--text); border-color: var(--hairline-strong); transform: translateY(-1px); }

.hero { padding: 52px 6px 34px; }
.eyebrow {
  display: inline-flex; align-items: center; gap: 9px;
  font: 600 10.5px/1 var(--mono); letter-spacing: .18em; text-transform: uppercase; color: var(--faint);
}
.eyebrow::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 0 4px var(--accent-soft); }
.hero h2 {
  margin: 18px 0 16px;
  max-width: 22ch;
  font-size: clamp(32px, 4.4vw, 56px);
  line-height: 1.03;
  letter-spacing: -.04em;
  font-weight: 600;
}
.hero h2 em { font-style: normal; color: var(--accent); }
.hero p.lede { margin: 0; max-width: 68ch; color: var(--muted); font-size: 16px; }
.hero-meta { display: flex; flex-wrap: wrap; gap: 6px 20px; margin-top: 20px; color: var(--faint); font-size: 12px; }
.hero-meta span { display: inline-flex; align-items: baseline; gap: 6px; }
.hero-meta b { color: var(--muted); font: 600 12px var(--mono); }

.kpi-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 14px; margin: 4px 0 30px; }
.kpi {
  position: relative;
  overflow: hidden;
  padding: 18px;
  border-radius: 20px;
  background: linear-gradient(155deg, var(--glass-strong), var(--glass-soft));
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow);
  backdrop-filter: blur(22px) saturate(160%);
  -webkit-backdrop-filter: blur(22px) saturate(160%);
  transition: transform .25s ease, box-shadow .25s ease;
}
.kpi:hover { transform: translateY(-2px); box-shadow: var(--shadow-lift); }
.kpi .label { display: flex; align-items: center; gap: 7px; color: var(--faint); font-size: 10.5px; font-weight: 650; letter-spacing: .08em; text-transform: uppercase; }
.kpi .label::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--accent); opacity: .85; flex: none; }
.kpi.warn .label::before { background: var(--orange); }
.kpi.bad .label::before { background: var(--red); }
.kpi.good .label::before { background: var(--green); }
.kpi .value { margin-top: 10px; font: 600 26px/1 var(--mono); letter-spacing: -.03em; }
.kpi .sub { margin-top: 7px; color: var(--muted); font-size: 11.5px; line-height: 1.4; }

.layout { display: grid; gap: 18px; }
.grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.span-2 { grid-column: span 2; }

.panel {
  position: relative;
  min-width: 0;
  padding: 22px;
  border-radius: var(--radius);
  background: linear-gradient(155deg, var(--glass-strong), var(--glass));
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow);
  backdrop-filter: blur(26px) saturate(150%);
  -webkit-backdrop-filter: blur(26px) saturate(150%);
}
.panel-head { display: flex; align-items: baseline; justify-content: space-between; gap: 14px; margin-bottom: 14px; }
.panel h3 { margin: 0; font-size: 14px; font-weight: 600; letter-spacing: -.015em; }
.hint { color: var(--faint); font-size: 11.5px; }
.note { margin: 12px 0 0; color: var(--muted); font-size: 12px; line-height: 1.5; }

.chart { width: 100%; height: auto; display: block; overflow: visible; }
.chart text { font-family: var(--mono); font-size: 10px; fill: var(--faint); }
.chart text.label { font-family: var(--sans); font-size: 11px; fill: var(--muted); }
.chart .gridline { stroke: var(--hairline); stroke-width: 1; }
.chart .axis { stroke: var(--hairline-strong); stroke-width: 1; }

.legend { display: flex; flex-wrap: wrap; gap: 8px 16px; margin-top: 12px; color: var(--muted); font-size: 11.5px; }
.legend span { display: inline-flex; align-items: center; gap: 6px; }
.swatch { width: 8px; height: 8px; border-radius: 3px; display: inline-block; flex: none; }

table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
th {
  padding: 9px 10px; text-align: left; white-space: nowrap;
  font-size: 10px; font-weight: 650; letter-spacing: .08em; text-transform: uppercase;
  color: var(--faint); border-bottom: 1px solid var(--hairline);
}
td { padding: 10px; border-bottom: 1px solid var(--hairline); vertical-align: middle; }
tbody tr:last-child td { border-bottom: 0; }
tbody tr { transition: background .15s ease; }
tbody tr:hover { background: rgba(15, 23, 42, .03); }
[data-theme="dark"] tbody tr:hover { background: rgba(255, 255, 255, .04); }

.mono { font-family: var(--mono); font-variant-numeric: tabular-nums; }
.muted { color: var(--muted); }
.faint { color: var(--faint); }

.pill {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 2px 8px; border-radius: 999px;
  border: 1px solid var(--hairline);
  background: var(--glass-strong);
  color: var(--muted);
  font: 600 10.5px var(--mono);
  white-space: nowrap;
}
.pill.red { color: var(--red); background: color-mix(in srgb, var(--red) 8%, transparent); border-color: color-mix(in srgb, var(--red) 24%, transparent); }
.pill.orange { color: var(--orange); background: color-mix(in srgb, var(--orange) 8%, transparent); border-color: color-mix(in srgb, var(--orange) 24%, transparent); }
.pill.amber { color: var(--amber); background: color-mix(in srgb, var(--amber) 9%, transparent); border-color: color-mix(in srgb, var(--amber) 26%, transparent); }
.pill.green { color: var(--green); background: color-mix(in srgb, var(--green) 8%, transparent); border-color: color-mix(in srgb, var(--green) 24%, transparent); }
.pill.gray { color: var(--muted); }

.bar-track { position: relative; height: 6px; min-width: 70px; border-radius: 999px; background: var(--surface-3); overflow: hidden; }
.bar-fill { position: absolute; inset: 0 auto 0 0; border-radius: 999px; background: var(--accent); }
.stack { display: flex; min-width: 90px; height: 8px; border-radius: 999px; overflow: hidden; background: var(--surface-3); }
.stack span { display: block; height: 100%; }

.eco { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
.eco i { width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex: none; }

.toolbar { display: flex; flex-wrap: wrap; gap: 9px; align-items: center; margin-bottom: 16px; }
.field {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 7px 11px;
  border-radius: 12px;
  background: var(--glass-strong);
  border: 1px solid var(--hairline);
  color: var(--muted);
  font-size: 12px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .6);
  transition: border-color .15s ease, box-shadow .15s ease;
}
[data-theme="dark"] .field { box-shadow: inset 0 1px 0 rgba(255, 255, 255, .06); }
.field:focus-within { border-color: color-mix(in srgb, var(--accent) 50%, var(--hairline)); box-shadow: 0 0 0 3px var(--accent-soft); }
.field input, .field select {
  appearance: none; border: 0; outline: none; background: transparent;
  color: var(--text); font: 500 12.5px var(--sans); min-width: 100px;
}
.field select { cursor: pointer; }
.field input[type="range"] { accent-color: var(--accent); width: 100px; padding: 0; }
.field output { min-width: 1.2em; text-align: right; font-family: var(--mono); color: var(--text); }
.switch { display: inline-flex; align-items: center; gap: 7px; color: var(--muted); font-size: 12px; cursor: pointer; user-select: none; }
.switch input { accent-color: var(--accent); }
.btn {
  appearance: none;
  padding: 6px 10px;
  border-radius: 10px;
  border: 1px solid var(--hairline);
  background: var(--glass-strong);
  color: var(--muted);
  font: 600 11.5px var(--sans);
  cursor: pointer;
  transition: color .15s ease, border-color .15s ease, background .15s ease;
}
.btn:hover { color: var(--text); border-color: var(--hairline-strong); }

.explorer-grid { display: grid; grid-template-columns: minmax(0, 1.02fr) minmax(0, 1.18fr); gap: 18px; align-items: start; }
.table-wrap {
  max-height: 620px;
  overflow: auto;
  border: 1px solid var(--hairline);
  border-radius: 16px;
  background: var(--glass-soft);
}
.table-scroll { overflow-x: auto; border-radius: 12px; }
.table-scroll table { min-width: 520px; }
.table-wrap table { font-size: 12.5px; }
.table-wrap th { position: sticky; top: 0; z-index: 2; background: var(--glass-strong); backdrop-filter: blur(14px); }
.table-wrap th button {
  appearance: none; border: 0; padding: 0; background: transparent;
  color: inherit; font: inherit; letter-spacing: inherit; text-transform: inherit; cursor: pointer;
}
.table-wrap td { padding: 9px 10px; }
tbody tr.selectable { cursor: pointer; }
tbody tr.selected { background: var(--accent-soft); box-shadow: inset 2px 0 0 var(--accent); }
.pkg { display: flex; align-items: baseline; gap: 4px; min-width: 0; }
.pkg-name { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pkg-ver { color: var(--faint); font: 10.5px var(--mono); white-space: nowrap; }
.purl { max-width: 34ch; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--faint); font: 10px var(--mono); }
.vuln-badge { display: inline-grid; place-items: center; min-width: 19px; height: 19px; padding: 0 5px; border-radius: 999px; background: color-mix(in srgb, var(--red) 12%, transparent); color: var(--red); font: 700 10.5px var(--mono); }
.dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; background: var(--unknown); }
.dot.weak { background: var(--orange); box-shadow: 0 0 0 3px color-mix(in srgb, var(--orange) 16%, transparent); }

.graph-panel { position: relative; }
.graph-wrap {
  position: relative;
  overflow: hidden;
  border: 1px solid var(--hairline);
  border-radius: 20px;
  background:
    radial-gradient(circle at 50% 46%, var(--glass-strong), var(--glass-soft) 66%, transparent 100%),
    radial-gradient(circle at 50% 50%, color-mix(in srgb, var(--accent) 5%, transparent), transparent 58%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .7);
}
[data-theme="dark"] .graph-wrap { box-shadow: inset 0 1px 0 rgba(255, 255, 255, .06); }
.graph-caption { position: absolute; left: 16px; top: 14px; z-index: 2; display: flex; flex-direction: column; gap: 2px; pointer-events: none; }
.graph-caption-title { font-size: 12px; font-weight: 600; letter-spacing: -.01em; }
.graph-caption-sub { color: var(--faint); font: 10px var(--mono); }
#blast { width: 100%; height: auto; display: block; touch-action: none; }
#blast .edge { fill: none; stroke: var(--hairline-strong); stroke-width: 1; stroke-linecap: round; opacity: .5; }
#blast .edge.dim { opacity: .07; }
#blast .edge.path { stroke: var(--accent); stroke-width: 1.6; opacity: .9; }
#blast .ring { fill: none; stroke: var(--hairline); stroke-dasharray: 2 7; }
#blast .ring-label { fill: var(--faint); font: 9px var(--mono); }
#blast .center-ring { fill: none; stroke: var(--accent); stroke-opacity: .16; stroke-dasharray: 2 5; }
#blast .node { cursor: pointer; transform-box: fill-box; transform-origin: center; transition: opacity .15s ease, transform .18s ease; }
#blast .node.dim { opacity: .14; }
#blast .node:hover { transform: scale(1.28); }
#blast .node circle.core { transition: stroke-width .15s ease; }
#blast .node:hover circle.core, #blast .node:focus-visible circle.core { stroke: var(--text); stroke-width: 2; }
#blast .node:focus-visible { outline: none; }
#blast .node.selected circle.core { stroke: var(--accent); stroke-width: 3; }
#blast .node text { pointer-events: none; }
#blast .root-halo { fill: none; stroke: var(--accent); stroke-width: 1; animation: halo 4.5s ease-in-out infinite; }
#blast .node-label {
  fill: var(--text);
  font: 600 10px var(--mono);
  paint-order: stroke;
  stroke: var(--node-stroke);
  stroke-width: 3px;
  stroke-linejoin: round;
  pointer-events: none;
}
@keyframes halo {
  0%, 100% { stroke-opacity: .16; stroke-width: 1; }
  50% { stroke-opacity: .42; stroke-width: 1.6; }
}
.graph-legend { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; color: var(--muted); font-size: 10.5px; }
.graph-legend span { display: inline-flex; align-items: center; gap: 5px; padding: 3px 8px; border-radius: 999px; border: 1px solid var(--hairline); background: var(--glass-strong); }
.graph-legend i { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.graph-tools { position: absolute; right: 14px; top: 14px; z-index: 2; display: flex; flex-direction: column; gap: 6px; }
.graph-tools .btn { width: 30px; height: 30px; padding: 0; display: grid; place-items: center; font-size: 14px; border-radius: 9px; backdrop-filter: blur(12px); }

.tooltip {
  position: absolute; z-index: 5; pointer-events: none;
  max-width: 280px;
  padding: 9px 11px;
  border-radius: 12px;
  background: rgba(29, 29, 31, .84);
  color: #fff;
  border: 1px solid rgba(255, 255, 255, .12);
  box-shadow: 0 16px 40px rgba(0, 0, 0, .22);
  backdrop-filter: blur(18px);
  opacity: 0;
  transform: translate(-50%, -112%);
  transition: opacity .12s ease;
}
.tooltip.show { opacity: 1; }
.tooltip .t-name { font-size: 12px; font-weight: 600; }
.tooltip .t-meta { margin-top: 2px; color: rgba(255, 255, 255, .65); font: 10.5px var(--mono); }
[data-theme="dark"] .tooltip { background: rgba(245, 245, 247, .92); color: #1d1d1f; border-color: rgba(0, 0, 0, .08); }
[data-theme="dark"] .tooltip .t-meta { color: var(--muted); }

.root-summary { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
.stat-chip { padding: 6px 11px; border-radius: 999px; border: 1px solid var(--hairline); background: var(--glass-strong); color: var(--muted); font-size: 11.5px; }
.stat-chip b { margin-left: 5px; color: var(--text); font: 600 11.5px var(--mono); }

.detail { margin-top: 18px; }
.detail-grid { display: grid; grid-template-columns: minmax(0, 1.08fr) minmax(0, .92fr); gap: 22px; }
.detail h4 { margin: 0 0 4px; font-size: 16px; font-weight: 600; letter-spacing: -.02em; }
.detail .sub { color: var(--faint); font: 11px var(--mono); overflow-wrap: anywhere; }
.score-line { display: flex; align-items: center; gap: 10px; margin: 14px 0 8px; }
.score-line .num { font: 600 24px var(--mono); letter-spacing: -.03em; }
.check-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px 18px; margin-top: 12px; }
.check-row { display: grid; grid-template-columns: minmax(0, 1fr) 76px 30px; gap: 8px; align-items: center; font-size: 11px; }
.check-row .name { color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.check-row .bar-track { height: 4px; }
.check-row .val { text-align: right; font-family: var(--mono); color: var(--faint); }
.vuln-list { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.vuln-list a { padding: 3px 7px; border-radius: 7px; border: 1px solid color-mix(in srgb, var(--red) 26%, var(--hairline)); background: color-mix(in srgb, var(--red) 7%, transparent); color: var(--red); font: 11px var(--mono); text-decoration: none; }
.vuln-list a:hover { border-color: var(--red); }
.empty { padding: 22px 0; text-align: center; color: var(--faint); font-size: 12.5px; }

.section-title { margin: 34px 0 16px; }
.section-title h2 { margin: 0; font-size: 20px; font-weight: 600; letter-spacing: -.025em; }
.section-title p { margin: 5px 0 0; max-width: 80ch; color: var(--muted); font-size: 12.5px; }

.card-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.shared-card {
  padding: 16px;
  border-radius: 18px;
  background: linear-gradient(155deg, var(--glass-strong), var(--glass-soft));
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow);
  backdrop-filter: blur(18px);
}
.shared-card .top { display: flex; justify-content: space-between; gap: 8px; align-items: baseline; }
.shared-card .name { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.shared-card .ver { color: var(--faint); font: 11px var(--mono); white-space: nowrap; }
.shared-card .roots { margin-top: 10px; font: 600 26px var(--mono); letter-spacing: -.03em; }
.shared-card .roots span { margin-left: 4px; color: var(--muted); font: 500 11px var(--sans); }
.shared-card .chips { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 10px; }
.shared-card .chips span { padding: 1px 6px; border-radius: 6px; border: 1px solid var(--hairline); background: var(--glass-strong); color: var(--muted); font: 10px var(--mono); }
.search-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 14px; }
.search-row .field { flex: 1 1 240px; }

.claim-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.claim { padding: 15px; border-radius: 16px; background: var(--glass-soft); border: 1px solid var(--hairline); }
.claim h4 { margin: 0 0 5px; font-size: 12.5px; font-weight: 600; }
.claim p { margin: 0; color: var(--muted); font-size: 11.5px; line-height: 1.5; }
.claim.yes { background: color-mix(in srgb, var(--green) 5%, var(--glass-soft)); border-color: color-mix(in srgb, var(--green) 22%, var(--hairline)); }
.claim.no { background: color-mix(in srgb, var(--red) 4%, var(--glass-soft)); border-color: color-mix(in srgb, var(--red) 18%, var(--hairline)); }

.kv { display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 8px 16px; font-size: 12px; }
.kv dt { color: var(--faint); }
.kv dd { margin: 0; font-family: var(--mono); overflow-wrap: anywhere; }
ul.clean { margin: 0; padding-left: 16px; color: var(--muted); font-size: 12.5px; }
ul.clean li { margin: 6px 0; }
ul.clean b { color: var(--text); }

.footer { display: flex; flex-wrap: wrap; gap: 8px 20px; justify-content: space-between; margin-top: 44px; padding-top: 18px; border-top: 1px solid var(--hairline); color: var(--faint); font-size: 11.5px; }
.footer b { color: var(--muted); font-weight: 600; }
.footer a { color: var(--accent); text-decoration: none; }
.footer a:hover { text-decoration: underline; }

.seg { display: inline-flex; overflow: hidden; border: 1px solid var(--hairline); border-radius: 10px; }
.seg button { appearance: none; border: 0; background: transparent; color: var(--muted); padding: 7px 11px; font: 600 12px var(--sans); cursor: pointer; }
.seg button[aria-pressed="true"] { background: var(--surface-3); color: var(--text); }
.matrix td, .matrix th { text-align: center; }
.matrix td:first-child, .matrix th:first-child { text-align: left; }
.matrix .cell { display: inline-block; min-width: 54px; padding: 2px 6px; border-radius: 6px; font: 11px var(--mono); }

@media (max-width: 1180px) {
  .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .explorer-grid { grid-template-columns: 1fr; }
  .grid-3 { grid-template-columns: 1fr; }
  .card-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 900px) {
  .hero { padding-top: 36px; }
  .grid-2 { grid-template-columns: 1fr; }
  .span-2 { grid-column: auto; }
  .detail-grid { grid-template-columns: 1fr; }
  .claim-grid { grid-template-columns: 1fr; }
  .shell { padding: 0 16px 48px; }
  .topbar { top: 8px; border-radius: 22px; }
  .tabs { width: 100%; justify-content: center; overflow-x: auto; }
  .section-title p { text-align: left; }
}
@media (max-width: 640px) {
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .card-grid { grid-template-columns: 1fr; }
  .wordmark-bear { display: none; }
  .wordmark-title { font-size: 14px; }
  .check-list { grid-template-columns: 1fr; }
  .kv { grid-template-columns: 1fr; }
  .kv dt { margin-top: 6px; }
  .hero h2 { font-size: 34px; }
}
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; scroll-behavior: auto !important; }
}
</style>
</head>
<body>
<div class="shell">
  <header class="topbar">
    <div class="logo" aria-hidden="true">
      <svg width="23" height="23" viewBox="0 0 24 24" fill="none">
        <path d="M12 2.5 20 6v6.2c0 4.7-3.2 7.9-8 9.3-4.8-1.4-8-4.6-8-9.3V6l8-3.5Z" stroke="var(--accent)" stroke-width="1.5"/>
        <path d="M12 7v10M12 10.5 8.6 8.6M12 13l3.4-1.9" stroke="var(--accent)" stroke-width="1.3" stroke-linecap="round"/>
        <circle cx="12" cy="7" r="1.4" fill="var(--accent)"/>
        <circle cx="8.6" cy="8.6" r="1.1" fill="var(--accent-2)"/>
        <circle cx="15.4" cy="11.1" r="1.1" fill="var(--accent-2)"/>
      </svg>
    </div>
    <div class="wordmark">
      <span class="wordmark-bear">BEAR</span>
      <span class="wordmark-title">Inherited Risk <em>Observatory</em></span>
    </div>
    <nav class="tabs" role="tablist" aria-label="Dashboard sections">
      <button class="tab" role="tab" id="tab-overview" aria-controls="view-overview" aria-selected="true" data-tab="overview">Overview</button>
      <button class="tab" role="tab" id="tab-explorer" aria-controls="view-explorer" aria-selected="false" data-tab="explorer">Dependency explorer</button>
      <button class="tab" role="tab" id="tab-shared" aria-controls="view-shared" aria-selected="false" data-tab="shared">Shared risk</button>
      <button class="tab" role="tab" id="tab-method" aria-controls="view-method" aria-selected="false" data-tab="method">Method &amp; coverage</button>
    </nav>
    <button class="icon-btn" id="theme-toggle" aria-label="Toggle light and dark theme" title="Toggle theme">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M21 12.8A8.5 8.5 0 1 1 11.2 3a6.6 6.6 0 0 0 9.8 9.8Z"/></svg>
    </button>
  </header>

  <main>
    <section class="view" id="view-overview" role="tabpanel" aria-labelledby="tab-overview"></section>
    <section class="view" id="view-explorer" role="tabpanel" aria-labelledby="tab-explorer" hidden></section>
    <section class="view" id="view-shared" role="tabpanel" aria-labelledby="tab-shared" hidden></section>
    <section class="view" id="view-method" role="tabpanel" aria-labelledby="tab-method" hidden></section>
  </main>

  <footer class="footer">
    <span><b>bearpipe</b> &middot; reproducible inherited supply-chain risk analysis for OpenSSF BEAR</span>
    <span id="footer-run"></span>
    <span><a href="report.html">Read the generated report</a> &middot; Only public OSV advisories are shown.</span>
  </footer>
</div>

<script>
const DATA = /*__BEARPIPE_DATA__*/;

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ESC[c]);
const fmtPct = (value, digits = 1) => value == null ? '&mdash;' : (value * 100).toFixed(digits) + '%';
const fmtScore = (value) => value == null ? 'unknown' : Number(value).toFixed(1);
const fmtInt = (value) => Number(value ?? 0).toLocaleString('en-US');
const bandOf = (score) => score == null ? 'unknown' : score < 3 ? 'critical' : score < 5 ? 'low' : score < 7 ? 'moderate' : 'healthy';
const BAND_VAR = { critical: '--red', low: '--orange', moderate: '--amber', healthy: '--green', unknown: '--unknown' };
const bandColor = (score) => `var(${BAND_VAR[bandOf(score)]})`;
const ECO_VAR = { npm: '--pink', PyPI: '--blue', Maven: '--amber', Cargo: '--orange' };
const ecoColor = (eco) => `var(${ECO_VAR[eco] || '--purple'})`;
const shortRoot = (purl) => String(purl || '').split('/').pop();
const rootLabel = (root) => {
  const tail = shortRoot(root.root);
  return tail + ' · ' + root.ecosystem;
};
const scorePill = (score) => {
  const band = bandOf(score);
  const cls = band === 'critical' ? 'red' : band === 'low' ? 'orange' : band === 'moderate' ? 'amber' : band === 'healthy' ? 'green' : 'gray';
  return `<span class="pill ${cls}">${fmtScore(score)}</span>`;
};
const svg = (w, h, label, content) => `<svg viewBox="0 0 ${w} ${h}" class="chart" role="img" aria-label="${esc(label)}">${content}</svg>`;

const state = {
  tab: 'overview',
  root: 0,
  node: null,
  search: '',
  minDepth: 0,
  weakOnly: false,
  hideUnknown: false,
  sortKey: 'depth',
  sortDir: 1,
  zoom: 1,
  checkEco: 'all',
  sharedSearch: '',
  sharedWeakOnly: true,
  theme: 'light',
};

function saveTheme(theme) {
  try { localStorage.setItem('bearpipe-theme', theme); } catch (e) {}
}
function applyTheme(theme) {
  state.theme = theme;
  document.documentElement.dataset.theme = theme;
  saveTheme(theme);
}

/* ------------------------------- overview ------------------------------- */

function renderOverview() {
  const s = DATA.summary;
  const m = DATA.meta;
  const goodRatio = s.good_roots ? `${s.good_roots_with_weak}/${s.good_roots}` : '0/0';
  const topRoots = [...DATA.roots].filter((r) => r.weak_rate != null).sort((a, b) => b.weak_rate - a.weak_rate);
  const worst = topRoots[0];
  const strongest = [...DATA.roots].filter((r) => r.root_score != null && r.weak_rate != null)
    .sort((a, b) => (b.root_score - b.weak_rate * 10) - (a.root_score - a.weak_rate * 10))[0];

  const kpis = [
    ['Roots analysed', fmtInt(s.roots), `${s.ecosystems.length} ecosystems · ${fmtInt(s.dependencies)} dependency observations`, ''],
    ['Weak observations', fmtInt(s.weak), `${fmtPct(s.weak_rate)} of all observations carry a low score or public advisory`, 'warn'],
    ['Hidden below direct', fmtInt(s.hidden_weak), `${fmtPct(s.hidden_weak_rate)} sit at depth 2 or deeper`, 'bad'],
    ['Unknown coverage', fmtInt(s.unknown_scores), `${fmtPct(s.unknown_rate)} have no overall score — never counted as safe`, ''],
    ['Shared weak packages', fmtInt(s.shared_weak_packages), `${fmtInt(s.shared_packages)} package versions appear in 2+ roots`, 'warn'],
    ['Good roots, risky trees', goodRatio, `roots scoring ≥ ${fmtScore(m.good)} still inherit a weak dependency`, 'bad'],
  ].map(([label, value, sub, tone]) => `
    <div class="kpi ${tone}">
      <div class="label">${esc(label)}</div>
      <div class="value">${value}</div>
      <div class="sub">${sub}</div>
    </div>`).join('');

  const verdict = worst
    ? `The ${esc(worst.ecosystem)} root <b>${esc(shortRoot(worst.root))}</b> has the highest inherited weak share (${fmtPct(worst.weak_rate)}), while <b>${esc(strongest ? shortRoot(strongest.root) : '')}</b> has the best root-score-to-tree-risk balance.`
    : 'No roots were analysed.';

  $('#view-overview').innerHTML = `
    <div class="hero">
      <div class="eyebrow">Inherited supply-chain risk · BEAR mentorship prototype</div>
      <h2>Do healthy projects <em>inherit</em> unhealthy dependencies?</h2>
      <p class="lede">A project can score well on its own security practices and still resolve a tree full of weak or vulnerable packages. This observatory measures that gap with resolved deps.dev graphs, OpenSSF Scorecard results and public OSV advisories.</p>
      <div class="hero-meta">
        <span><b>${s.roots}</b> roots</span>
        <span><b>${s.ecosystems.length}</b> ecosystems</span>
        <span><b>${fmtInt(s.dependencies)}</b> dependency observations</span>
        <span><b>${fmtInt(DATA.packages.length)}</b> package versions</span>
        ${m.generated_at ? `<span>snapshot <b>${esc(String(m.generated_at).slice(0, 10))}</b></span>` : ''}
      </div>
    </div>

    <div class="kpi-grid">${kpis}</div>

    <div class="layout grid-2">
      <section class="panel span-2">
        <div class="panel-head">
          <h3>The inheritance gap: root score vs. tree risk</h3>
          <span class="hint">Each point is a root. Up and to the right means a healthy project with a risky tree.</span>
        </div>
        ${inheritanceScatter()}
        <p class="note">${verdict} Root score describes the project's own repository practices; tree risk is measured over its resolved dependencies. They answer different questions.</p>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h3>Most frequently failing checks</h3>
          <div class="field"><select id="check-eco" aria-label="Filter checks by ecosystem">
            <option value="all">All ecosystems</option>
            ${s.ecosystems.map((eco) => `<option value="${esc(eco)}">${esc(eco)}</option>`).join('')}
          </select></div>
        </div>
        <div id="checks-chart">${checksChart('all')}</div>
        <p class="note">Denominator is repositories where the check is applicable. Whiskers are Wilson 95% intervals; small denominators are excluded from this chart and remain in the CSV.</p>
      </section>

      <section class="panel">
        <div class="panel-head"><h3>Ecosystem profile</h3><span class="hint">Dependency observations</span></div>
        ${ecosystemTable()}
      </section>

      <section class="panel">
        <div class="panel-head"><h3>Risk by depth</h3><span class="hint">How deep does weakness sit?</span></div>
        ${depthChart()}
        <p class="note">Depth is the shortest path from the root. The dashed line is the weak share at that depth; unknown scores are reported separately, never as healthy.</p>
      </section>

      <section class="panel">
        <div class="panel-head"><h3>Score distribution &amp; thresholds</h3><span class="hint">Unique package versions</span></div>
        ${bandBar()}
        ${thresholdChart()}
      </section>

      <section class="panel span-2">
        <div class="panel-head"><h3>Why a score is unknown</h3><span class="hint">Unknown is a coverage result, not a pass</span></div>
        ${missingBars()}
        <p class="note">Unmapped repositories are reported as unknown or ambiguous. No source repository is guessed, and a missing Scorecard result is never imputed as zero or as passing.</p>
      </section>
    </div>`;

  const select = $('#check-eco');
  if (select) select.addEventListener('change', (event) => {
    state.checkEco = event.target.value;
    $('#checks-chart').innerHTML = checksChart(state.checkEco);
  });
}

function inheritanceScatter() {
  const roots = DATA.roots.filter((r) => r.root_score != null && r.weak_rate != null);
  const W = 900, H = 380, pad = { l: 58, r: 26, t: 18, b: 48 };
  const x = (v) => pad.l + (v / 10) * (W - pad.l - pad.r);
  const y = (v) => H - pad.b - v * (H - pad.t - pad.b);
  const medianWeak = roots.length ? [...roots].sort((a, b) => a.weak_rate - b.weak_rate)[Math.floor(roots.length / 2)].weak_rate : 0.3;
  const gridX = [0, 2, 4, 6, 8, 10].map((t) => `<line class="gridline" x1="${x(t)}" x2="${x(t)}" y1="${pad.t}" y2="${H - pad.b}"/><text x="${x(t)}" y="${H - pad.b + 18}" text-anchor="middle">${t}</text>`).join('');
  const gridY = [0, .25, .5, .75, 1].map((t) => `<line class="gridline" x1="${pad.l}" x2="${W - pad.r}" y1="${y(t)}" y2="${y(t)}"/><text x="${pad.l - 10}" y="${y(t) + 4}" text-anchor="end">${(t * 100).toFixed(0)}%</text>`).join('');
  const points = roots.map((r, index) => {
    const jx = ((index % 3) - 1) * 3;
    const jy = ((index % 2) ? 1 : -1) * 3;
    const color = ecoColor(r.ecosystem);
    return `<g>
      <title>${esc(shortRoot(r.root))} · ${esc(r.ecosystem)} · root score ${fmtScore(r.root_score)} · weak share ${fmtPct(r.weak_rate)}</title>
      <circle cx="${x(r.root_score) + jx}" cy="${y(r.weak_rate) + jy}" r="7" style="fill:${color};stroke:var(--node-stroke);stroke-width:2" opacity=".92"/>
      <text class="label" x="${x(r.root_score) + jx + 10}" y="${y(r.weak_rate) + jy + 4}" style="fill:var(--muted)">${esc(shortRoot(r.root).split('@')[0])}</text>
    </g>`;
  }).join('');
  const legend = [...new Set(roots.map((r) => r.ecosystem))].map((eco) => `<span><i class="swatch" style="background:${ecoColor(eco)}"></i>${esc(eco)}</span>`).join('');
  return svg(W, H, 'Root Scorecard score versus inherited weak dependency share', `
    <rect x="${x(7)}" y="${pad.t}" width="${W - pad.r - x(7)}" height="${y(medianWeak) - pad.t}" fill="var(--accent)" opacity=".045"/>
    <line class="axis" x1="${x(7)}" x2="${x(7)}" y1="${pad.t}" y2="${H - pad.b}" stroke-dasharray="4 5"/>
    <line class="axis" x1="${pad.l}" x2="${W - pad.r}" y1="${y(medianWeak)}" y2="${y(medianWeak)}" stroke-dasharray="4 5"/>
    <text x="${W - pad.r - 6}" y="${pad.t + 14}" text-anchor="end" style="fill:var(--accent);font-size:10px">INHERITED RISK ZONE</text>
    ${gridX}${gridY}
    <text x="${pad.l + (W - pad.l - pad.r) / 2}" y="${H - 6}" text-anchor="middle" class="label">Root repository Scorecard score (0–10)</text>
    <text x="14" y="${pad.t + (H - pad.t - pad.b) / 2}" text-anchor="middle" class="label" transform="rotate(-90 14 ${pad.t + (H - pad.t - pad.b) / 2})">Inherited weak share</text>
    ${points}
  `) + `<div class="legend">${legend}<span><i class="swatch" style="background:var(--accent);opacity:.25"></i>below-median risk zone</span></div>`;
}

function checksChart(scope) {
  let items = scope === 'all' ? DATA.checks : DATA.checksByEcosystem.filter((item) => item.scope === scope);
  items = items.filter((item) => item.applicable >= DATA.summary.checks_min_applicable)
    .sort((a, b) => (b.low_rate ?? 0) - (a.low_rate ?? 0)).slice(0, 9);
  if (!items.length) return '<div class="empty">No check has enough applicable repositories in this scope.</div>';
  const W = 860, left = 176, right = 58, rowH = 33, top = 22, H = top + items.length * rowH + 6;
  const scale = W - left - right;
  const rows = items.map((item, index) => {
    const yy = top + index * rowH + 13;
    const rate = item.low_rate ?? 0;
    const color = rate >= .75 ? 'var(--red)' : rate >= .5 ? 'var(--orange)' : rate >= .25 ? 'var(--amber)' : 'var(--green)';
    const ci = item.ci_low != null && item.ci_high != null
      ? `<line x1="${left + item.ci_low * scale}" x2="${left + item.ci_high * scale}" y1="${yy - 9}" y2="${yy - 9}" style="stroke:var(--muted);stroke-width:1"/><line x1="${left + item.ci_low * scale}" x2="${left + item.ci_low * scale}" y1="${yy - 12}" y2="${yy - 6}" style="stroke:var(--muted)"/><line x1="${left + item.ci_high * scale}" x2="${left + item.ci_high * scale}" y1="${yy - 12}" y2="${yy - 6}" style="stroke:var(--muted)"/>`
      : '';
    return `
      <text class="label" x="${left - 12}" y="${yy}" text-anchor="end" style="fill:var(--muted)">${esc(item.label)}</text>
      <rect x="${left}" y="${yy - 5}" width="${scale}" height="10" rx="5" style="fill:var(--surface-3)"/>
      <rect x="${left}" y="${yy - 5}" width="${Math.max(2, rate * scale)}" height="10" rx="5" style="fill:${color}"/>
      ${ci}
      <text x="${W - 6}" y="${yy + 4}" text-anchor="end" style="fill:var(--muted)">${fmtPct(rate, 0)}</text>
      <text x="${left}" y="${yy + 18}" class="label" style="fill:var(--faint);font-size:9px">n=${item.applicable} · ${item.unknown} unknown</text>`;
  }).join('');
  return svg(W, H, `Check failure rates ${scope === 'all' ? 'overall' : 'for ' + scope}`, rows);
}

function ecosystemTable() {
  const rows = DATA.ecosystems.map((eco) => {
    const weakPct = eco.dependencies ? eco.weak / eco.dependencies : 0;
    const hiddenPct = eco.dependencies ? eco.hidden_weak / eco.dependencies : 0;
    const unknownPct = eco.dependencies ? eco.unknown_scores / eco.dependencies : 0;
    const clean = Math.max(0, 1 - weakPct - unknownPct);
    return `<tr>
      <td><span class="eco"><i style="background:${ecoColor(eco.ecosystem)}"></i>${esc(eco.ecosystem)}</span></td>
      <td class="mono">${eco.roots}</td>
      <td class="mono">${eco.dependencies}</td>
      <td class="mono">${eco.weak}</td>
      <td class="mono">${eco.hidden_weak}</td>
      <td class="mono">${eco.unknown_scores}</td>
      <td class="mono">${eco.vulnerable}</td>
      <td style="min-width:130px">
        <div class="stack" title="${esc(eco.ecosystem)}: ${fmtPct(weakPct)} weak, ${fmtPct(hiddenPct)} hidden, ${fmtPct(unknownPct)} unknown">
          <span style="width:${weakPct * 100}%;background:var(--orange)"></span>
          <span style="width:${unknownPct * 100}%;background:var(--unknown);opacity:.7"></span>
          <span style="width:${clean * 100}%;background:var(--green);opacity:.55"></span>
        </div>
      </td>
    </tr>`;
  }).join('');
  return `<div class="table-scroll"><table>
    <thead><tr><th>Ecosystem</th><th>Roots</th><th>Deps</th><th>Weak</th><th>Hidden</th><th>Unknown</th><th>Vuln</th><th>Composition</th></tr></thead>
    <tbody>${rows}</tbody>
  </table></div>
  <div class="legend"><span><i class="swatch" style="background:var(--orange)"></i>weak</span><span><i class="swatch" style="background:var(--unknown)"></i>unknown</span><span><i class="swatch" style="background:var(--green);opacity:.55"></i>scored, not weak</span></div>`;
}

function depthRollup() {
  const map = new Map();
  DATA.depths.forEach((row) => {
    const item = map.get(row.depth) || { depth: row.depth, observations: 0, weak: 0, unknown: 0 };
    item.observations += row.observations;
    item.weak += row.weak;
    item.unknown += row.unknown;
    map.set(row.depth, item);
  });
  return [...map.values()].sort((a, b) => a.depth - b.depth);
}

function depthChart() {
  const rows = depthRollup();
  if (!rows.length) return '<div class="empty">No depth data.</div>';
  const W = 860, H = 280, pad = { l: 44, r: 44, t: 20, b: 40 };
  const maxObs = Math.max(...rows.map((r) => r.observations), 1);
  const barW = (W - pad.l - pad.r) / rows.length * .58;
  const x = (i) => pad.l + (i + .5) * ((W - pad.l - pad.r) / rows.length);
  const y = (v) => H - pad.b - (v / maxObs) * (H - pad.t - pad.b);
  const bars = rows.map((r, i) => {
    const weakH = (r.weak / r.observations) * (H - pad.t - pad.b) * (r.observations / maxObs);
    const totalH = (r.observations / maxObs) * (H - pad.t - pad.b);
    return `<g>
      <title>depth ${r.depth}: ${r.observations} observations, ${r.weak} weak, ${r.unknown} unknown</title>
      <rect x="${x(i) - barW / 2}" y="${y(r.observations)}" width="${barW}" height="${totalH}" rx="5" style="fill:var(--surface-3)"/>
      <rect x="${x(i) - barW / 2}" y="${y(r.observations) + totalH - weakH}" width="${barW}" height="${weakH}" rx="5" style="fill:var(--orange);opacity:.85"/>
      <text x="${x(i)}" y="${y(r.observations) - 6}" text-anchor="middle">${r.observations}</text>
      <text x="${x(i)}" y="${H - pad.b + 18}" text-anchor="middle">d${r.depth}</text>
    </g>`;
  }).join('');
  const points = rows.map((r, i) => `${x(i)},${H - pad.b - (r.weak / r.observations) * (H - pad.t - pad.b)}`).join(' ');
  return svg(W, H, 'Dependency observations and weak share by depth', `
    ${[0, .25, .5, .75, 1].map((t) => `<line class="gridline" x1="${pad.l}" x2="${W - pad.r}" y1="${H - pad.b - t * (H - pad.t - pad.b)}" y2="${H - pad.b - t * (H - pad.t - pad.b)}"/><text x="${W - pad.r + 6}" y="${H - pad.b - t * (H - pad.t - pad.b) + 4}">${(t * 100).toFixed(0)}%</text>`).join('')}
    ${bars}
    <polyline points="${points}" fill="none" style="stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4"/>
    <text x="${W - pad.r + 6}" y="${pad.t - 6}" class="label">weak share</text>
  `) + `<div class="legend"><span><i class="swatch" style="background:var(--surface-3)"></i>observations</span><span><i class="swatch" style="background:var(--orange)"></i>weak</span><span><i class="swatch" style="background:var(--accent)"></i>weak share</span></div>`;
}

function bandBar() {
  const total = DATA.bands.reduce((sum, band) => sum + band.packages, 0) || 1;
  const segments = DATA.bands.map((band) => `<span style="width:${(band.packages / total) * 100}%;background:${band.band === 'unknown' ? 'var(--unknown)' : bandColor(band.max != null ? band.max - .01 : null)}" title="${esc(band.label)}: ${band.packages} packages"></span>`).join('');
  const legend = DATA.bands.map((band) => `<span><i class="swatch" style="background:${band.band === 'unknown' ? 'var(--unknown)' : bandColor(band.max != null ? band.max - .01 : null)}"></i>${esc(band.label)} <b class="mono" style="color:var(--text)">${band.packages}</b></span>`).join('');
  return `<div class="stack" style="height:14px">${segments}</div><div class="legend">${legend}</div>`;
}

function thresholdChart() {
  const rows = DATA.thresholds;
  if (!rows.length) return '';
  const W = 860, H = 250, pad = { l: 44, r: 30, t: 18, b: 38 };
  const maxRate = Math.max(...rows.map((r) => Math.max(r.weak_rate ?? 0, r.low_rate ?? 0)), .01);
  const x = (t) => pad.l + ((t - rows[0].threshold) / Math.max(rows[rows.length - 1].threshold - rows[0].threshold, 1)) * (W - pad.l - pad.r);
  const y = (v) => H - pad.b - (v / maxRate) * (H - pad.t - pad.b);
  const line = (key, color) => `<polyline points="${rows.map((r) => `${x(r.threshold)},${y(r[key] ?? 0)}`).join(' ')}" fill="none" style="stroke:${color};stroke-width:2"/>` + rows.map((r) => `<circle cx="${x(r.threshold)}" cy="${y(r[key] ?? 0)}" r="3" style="fill:${color}"><title>cutoff ${r.threshold}: ${fmtPct(r[key])}</title></circle>`).join('');
  const cutoff = DATA.meta.low;
  return svg(W, H, 'Weak share as the low-score cutoff moves', `
    ${[0, .25, .5, .75, 1].map((t) => `<line class="gridline" x1="${pad.l}" x2="${W - pad.r}" y1="${y(t * maxRate)}" y2="${y(t * maxRate)}"/><text x="${pad.l - 8}" y="${y(t * maxRate) + 4}" text-anchor="end">${((t * maxRate) * 100).toFixed(0)}%</text>`).join('')}
    ${rows.map((r) => `<text x="${x(r.threshold)}" y="${H - pad.b + 18}" text-anchor="middle">${r.threshold.toFixed(1)}</text>`).join('')}
    <line x1="${x(cutoff)}" x2="${x(cutoff)}" y1="${pad.t}" y2="${H - pad.b}" style="stroke:var(--accent);stroke-dasharray:4 4;opacity:.7"/>
    <text x="${x(cutoff) + 5}" y="${pad.t + 10}" style="fill:var(--accent);font-size:9.5px">configured ${cutoff.toFixed(1)}</text>
    ${line('low_rate', 'var(--amber)')}
    ${line('weak_rate', 'var(--red)')}
    <text x="${W - pad.r}" y="${H - 4}" text-anchor="end" class="label">low-score cutoff</text>
  `) + `<div class="legend"><span><i class="swatch" style="background:var(--amber)"></i>low score only</span><span><i class="swatch" style="background:var(--red)"></i>weak (score or advisory)</span></div>`;
}

function missingBars() {
  const reasons = DATA.summary.missing_reasons || {};
  const labels = {
    no_source_repo: 'No source repository in deps.dev',
    ambiguous_source_repo: 'Multiple source repositories',
    scorecard_unavailable: 'No Scorecard result for the repository',
    score_not_reported: 'Scorecard result without an overall score',
    other: 'Other',
  };
  const entries = Object.entries(reasons).sort((a, b) => b[1] - a[1]);
  if (!entries.length) return '<div class="empty">No missing scores in this run.</div>';
  const max = Math.max(...entries.map((entry) => entry[1]), 1);
  return entries.map(([reason, count]) => `
    <div style="display:grid;grid-template-columns:minmax(0,1fr) 2fr 44px;gap:12px;align-items:center;margin:9px 0">
      <span class="muted" style="font-size:12.5px">${esc(labels[reason] || reason)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${(count / max) * 100}%;background:var(--unknown)"></div></div>
      <span class="mono faint" style="text-align:right">${count}</span>
    </div>`).join('');
}

/* ------------------------------- explorer ------------------------------- */

function currentGraph() {
  return DATA.graphs[state.root] || { nodes: [], edges: [] };
}
function currentRoot() {
  return DATA.roots[state.root] || DATA.roots[0] || {};
}
function graphDepths() {
  return Math.max(0, ...currentGraph().nodes.map((node) => node.depth));
}
function visibleNodeSet() {
  const query = state.search.trim().toLowerCase();
  const set = new Set();
  currentGraph().nodes.forEach((node) => {
    if (node.depth < state.minDepth) return;
    if (state.weakOnly && !node.weak) return;
    if (state.hideUnknown && node.score == null) return;
    if (query) {
      const hay = `${node.name} ${node.version} ${node.purl} ${(node.vulns || []).join(' ')} ${node.repo || ''}`.toLowerCase();
      if (!hay.includes(query)) return;
    }
    set.add(node.index);
  });
  return set;
}

function renderExplorer() {
  const roots = DATA.roots.map((root, index) => `<option value="${index}" ${index === state.root ? 'selected' : ''}>${esc(rootLabel(root))}</option>`).join('');
  $('#view-explorer').innerHTML = `
    <div class="section-title">
      <h2>Dependency explorer</h2>
      <p>Pick a root, filter its tree, and inspect the blast radius. Every node is a resolved package version; edges are resolved dependency edges.</p>
    </div>
    <div class="toolbar">
      <div class="field"><span>Root</span><select id="root-select" aria-label="Select root project">${roots}</select></div>
      <div class="field">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
        <input type="search" id="node-search" placeholder="Package, purl, advisory, repo…" value="${esc(state.search)}" aria-label="Search dependencies">
      </div>
      <div class="field"><span>Min depth</span><input type="range" id="depth-range" min="0" max="${graphDepths()}" value="${state.minDepth}" aria-label="Minimum depth"><output id="depth-output">${state.minDepth}</output></div>
      <label class="switch"><input type="checkbox" id="weak-only" ${state.weakOnly ? 'checked' : ''}> Weak only</label>
      <label class="switch"><input type="checkbox" id="hide-unknown" ${state.hideUnknown ? 'checked' : ''}> Hide unknown</label>
    </div>
    <div class="root-summary" id="root-summary"></div>
    <div class="explorer-grid">
      <section class="panel">
        <div class="panel-head"><h3>Dependencies</h3><span class="hint" id="node-count"></span></div>
        <div class="table-wrap">
          <table>
            <thead><tr>
              <th><button data-sort="name">Package</button></th>
              <th><button data-sort="depth">Depth</button></th>
              <th><button data-sort="score">Score</button></th>
              <th><button data-sort="vulns">OSV</button></th>
              <th>Weak</th>
            </tr></thead>
            <tbody id="node-rows"></tbody>
          </table>
        </div>
      </section>
      <section class="panel graph-panel">
        <div class="panel-head"><h3>Blast radius</h3><span class="hint">Rings are depth from the root</span></div>
        <div class="graph-wrap" id="graph-wrap">
          <div class="graph-caption">
            <span class="graph-caption-title" id="graph-root-label"></span>
            <span class="graph-caption-sub" id="graph-root-sub"></span>
          </div>
          <div class="graph-tools">
            <button class="btn" id="zoom-in" aria-label="Zoom in">+</button>
            <button class="btn" id="zoom-out" aria-label="Zoom out">−</button>
            <button class="btn" id="zoom-reset" aria-label="Reset zoom">⟲</button>
          </div>
          <svg id="blast" viewBox="0 0 900 900" role="img" aria-label="Radial dependency graph coloured by risk"></svg>
          <div class="tooltip" id="tooltip"></div>
        </div>
        <div class="graph-legend">
          <span><i style="background:var(--red)"></i>critical &lt; 3</span>
          <span><i style="background:var(--orange)"></i>low 3–5</span>
          <span><i style="background:var(--amber)"></i>moderate 5–7</span>
          <span><i style="background:var(--green)"></i>healthy ≥ 7</span>
          <span><i style="background:var(--unknown)"></i>unknown</span>
          <span><i style="background:var(--accent)"></i>root</span>
          <span>◈ advisory ring</span>
        </div>
      </section>
    </div>
    <section class="panel detail" id="node-detail"></section>`;

  $('#root-select').addEventListener('change', (event) => {
    state.root = Number(event.target.value);
    state.node = null;
    state.minDepth = 0;
    state.zoom = 1;
    renderExplorer();
  });
  $('#node-search').addEventListener('input', (event) => {
    state.search = event.target.value;
    renderNodeTable();
    renderGraph();
  });
  $('#depth-range').addEventListener('input', (event) => {
    state.minDepth = Number(event.target.value);
    $('#depth-output').textContent = state.minDepth;
    renderNodeTable();
    renderGraph();
  });
  $('#weak-only').addEventListener('change', (event) => {
    state.weakOnly = event.target.checked;
    renderNodeTable();
    renderGraph();
  });
  $('#hide-unknown').addEventListener('change', (event) => {
    state.hideUnknown = event.target.checked;
    renderNodeTable();
    renderGraph();
  });
  $$('#view-explorer th button[data-sort]').forEach((button) => button.addEventListener('click', () => {
    const key = button.dataset.sort;
    if (state.sortKey === key) state.sortDir *= -1;
    else { state.sortKey = key; state.sortDir = 1; }
    renderNodeTable();
  }));
  $$('#view-explorer tbody').forEach((body) => body.addEventListener('click', (event) => {
    const row = event.target.closest('tr[data-i]');
    if (row) selectNode(Number(row.dataset.i));
  }));
  $('#zoom-in').addEventListener('click', () => { state.zoom = Math.min(2.6, state.zoom * 1.25); renderGraph(); });
  $('#zoom-out').addEventListener('click', () => { state.zoom = Math.max(.55, state.zoom / 1.25); renderGraph(); });
  $('#zoom-reset').addEventListener('click', () => { state.zoom = 1; renderGraph(); });

  renderRootSummary();
  renderNodeTable();
  renderGraph();
  renderDetail();
}

function renderRootSummary() {
  const root = currentRoot();
  const graph = currentGraph();
  const maxDepth = graphDepths();
  const chips = [
    ['Root score', root.root_score == null ? 'unknown' : fmtScore(root.root_score)],
    ['Dependencies', root.dependencies],
    ['Direct', root.direct],
    ['Transitive', root.transitive],
    ['Weak', root.weak],
    ['Hidden weak', root.hidden_weak],
    ['Unknown score', root.unknown_scores],
    ['Vulnerable', root.vulnerable],
    ['Max depth', maxDepth],
    ['Truncated', root.truncated ? 'yes' : 'no'],
  ];
  const el = $('#root-summary');
  if (el) el.innerHTML = chips.map(([label, value]) => `<span class="stat-chip">${esc(label)}<b>${esc(value)}</b></span>`).join('');
}

function sortedFilteredNodes() {
  const visible = visibleNodeSet();
  const nodes = currentGraph().nodes.filter((node) => visible.has(node.index));
  const key = state.sortKey;
  nodes.sort((a, b) => {
    let av, bv;
    if (key === 'name') { av = a.name.toLowerCase(); bv = b.name.toLowerCase(); }
    else if (key === 'score') { av = a.score == null ? 99 : a.score; bv = b.score == null ? 99 : b.score; }
    else if (key === 'vulns') { av = (a.vulns || []).length; bv = (b.vulns || []).length; }
    else { av = a.depth; bv = b.depth; }
    if (av < bv) return -state.sortDir;
    if (av > bv) return state.sortDir;
    return a.index - b.index;
  });
  return nodes;
}

function renderNodeTable() {
  const nodes = sortedFilteredNodes();
  const count = $('#node-count');
  if (count) count.textContent = `${nodes.length} of ${currentGraph().nodes.length} nodes`;
  const body = $('#node-rows');
  if (!body) return;
  if (!nodes.length) {
    body.innerHTML = '<tr><td colspan="5"><div class="empty">No dependency matches the current filters.</div></td></tr>';
    return;
  }
  body.innerHTML = nodes.map((node) => `
    <tr class="selectable ${state.node === node.index ? 'selected' : ''}" data-i="${node.index}" tabindex="0">
      <td>
        <div class="pkg"><span class="pkg-name">${esc(node.name)}</span><span class="pkg-ver">@${esc(node.version)}</span></div>
        <div class="purl" title="${esc(node.purl)}">${esc(node.purl)}</div>
      </td>
      <td class="mono">${node.depth}</td>
      <td>${scorePill(node.score)}</td>
      <td>${(node.vulns || []).length ? `<span class="vuln-badge">${node.vulns.length}</span>` : '<span class="faint">—</span>'}</td>
      <td>${node.weak ? '<span class="dot weak" title="low score or public advisory"></span>' : ''}</td>
    </tr>`).join('');
  $$('#node-rows tr[data-i]').forEach((row) => row.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      selectNode(Number(row.dataset.i));
    }
  }));
}

function selectNode(index) {
  state.node = state.node === index ? null : index;
  renderNodeTable();
  renderGraph();
  renderDetail();
}

function graphLayout() {
  const graph = currentGraph();
  const nodes = graph.nodes;
  if (!nodes.length) return { positions: new Map(), maxDepth: 0, parents: new Map() };
  const W = 900, cx = 450, cy = 450;
  const byDepth = new Map();
  nodes.forEach((node) => {
    if (!byDepth.has(node.depth)) byDepth.set(node.depth, []);
    byDepth.get(node.depth).push(node);
  });
  const maxDepth = Math.max(...nodes.map((node) => node.depth), 0);
  const depthOf = new Map(nodes.map((node) => [node.index, node.depth]));
  const parents = new Map();
  graph.edges.forEach(([from, to]) => {
    if ((depthOf.get(from) ?? 0) < (depthOf.get(to) ?? 0)) {
      if (!parents.has(to)) parents.set(to, []);
      parents.get(to).push(from);
    }
  });
  const positions = new Map();
  const root = nodes.find((node) => node.depth === 0) || nodes[0];
  positions.set(root.index, { x: cx, y: cy, angle: 0 });
  const gap = Math.min(74, 405 / Math.max(maxDepth, 1));
  for (let depth = 1; depth <= maxDepth; depth += 1) {
    const list = byDepth.get(depth) || [];
    if (!list.length) continue;
    const meanAngle = (index) => {
      const ps = parents.get(index) || [];
      let sx = 0, sy = 0, count = 0;
      ps.forEach((p) => {
        const pos = positions.get(p);
        if (pos) { sx += Math.cos(pos.angle); sy += Math.sin(pos.angle); count += 1; }
      });
      return count ? Math.atan2(sy / count, sx / count) : 0;
    };
    list.sort((a, b) => (meanAngle(a.index) - meanAngle(b.index)) || (a.index - b.index));
    const offset = depth % 2 ? Math.PI / list.length : 0;
    list.forEach((node, index) => {
      const angle = -Math.PI / 2 + (2 * Math.PI * index) / list.length + offset;
      positions.set(node.index, { x: cx + Math.cos(angle) * depth * gap, y: cy + Math.sin(angle) * depth * gap, angle });
    });
  }
  return { positions, maxDepth, parents };
}

function pathToSelected(graph) {
  const nodeSet = new Set();
  const edgeSet = new Set();
  if (state.node == null) return { nodeSet, edgeSet };
  const adj = new Map();
  graph.edges.forEach(([from, to]) => {
    if (!adj.has(from)) adj.set(from, []);
    adj.get(from).push(to);
  });
  const root = (graph.nodes.find((node) => node.depth === 0) || graph.nodes[0] || {}).index;
  const prev = new Map();
  const seen = new Set([root]);
  const queue = [root];
  while (queue.length) {
    const current = queue.shift();
    if (current === state.node) break;
    (adj.get(current) || []).forEach((next) => {
      if (!seen.has(next)) { seen.add(next); prev.set(next, current); queue.push(next); }
    });
  }
  let current = state.node;
  nodeSet.add(current);
  while (prev.has(current)) {
    const parent = prev.get(current);
    nodeSet.add(parent);
    edgeSet.add(parent + '-' + current);
    current = parent;
  }
  return { nodeSet, edgeSet };
}

function renderGraph() {
  const svgEl = $('#blast');
  if (!svgEl) return;
  const graph = currentGraph();
  const { positions, maxDepth } = graphLayout();
  const visible = visibleNodeSet();
  const path = pathToSelected(graph);
  const cx = 450, cy = 450;
  const rings = `<circle class="center-ring" cx="${cx}" cy="${cy}" r="26"/>` + Array.from({ length: maxDepth + 1 }, (_, depth) => {
    if (depth === 0) return '';
    const r = depth * Math.min(74, 405 / Math.max(maxDepth, 1));
    return `<circle class="ring" cx="${cx}" cy="${cy}" r="${r}"/><text class="ring-label" x="${cx + 4}" y="${cy - r + 12}">d${depth}</text>`;
  }).join('');
  const edges = graph.edges.map(([from, to]) => {
    const a = positions.get(from);
    const b = positions.get(to);
    if (!a || !b) return '';
    const onPath = path.edgeSet.has(from + '-' + to);
    const dim = !visible.has(from) || !visible.has(to);
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const len = Math.hypot(dx, dy) || 1;
    const bend = Math.min(30, len * .12);
    const mx = (a.x + b.x) / 2 - (dy / len) * bend;
    const my = (a.y + b.y) / 2 + (dx / len) * bend;
    return `<path class="edge ${dim ? 'dim' : ''} ${onPath ? 'path' : ''}" d="M${a.x} ${a.y} Q${mx} ${my} ${b.x} ${b.y}"/>`;
  }).join('');
  const nodes = graph.nodes.map((node) => {
    const pos = positions.get(node.index);
    if (!pos) return '';
    const isRoot = node.depth === 0;
    const vuln = (node.vulns || []).length > 0;
    const radius = isRoot ? 10 : 5.5 + (node.weak ? 1.2 : 0) + (vuln ? 1.3 : 0);
    const fill = isRoot ? 'var(--accent)' : bandColor(node.score);
    const dim = !visible.has(node.index);
    const selected = state.node === node.index;
    const label = `${node.name}@${node.version} · depth ${node.depth} · score ${fmtScore(node.score)}${vuln ? ' · ' + node.vulns.length + ' advisory' : ''}`;
    return `<g class="node ${dim ? 'dim' : ''} ${selected ? 'selected' : ''}" data-i="${node.index}" tabindex="0" role="button" aria-label="${esc(label)}">
      <title>${esc(label)}</title>
      <circle cx="${pos.x}" cy="${pos.y}" r="${radius + 4.5}" style="fill:${vuln ? 'var(--red)' : fill};opacity:.10"/>
      ${isRoot ? `<circle class="root-halo" cx="${pos.x}" cy="${pos.y}" r="${radius + 8}"/>` : ''}
      <circle class="core" cx="${pos.x}" cy="${pos.y}" r="${radius}" style="fill:${fill};stroke:${vuln ? 'var(--red)' : 'var(--node-stroke)'};stroke-width:${vuln ? 2 : 1.2}"/>
      <circle cx="${pos.x - radius * .3}" cy="${pos.y - radius * .34}" r="${Math.max(1.1, radius * .34)}" style="fill:#fff;opacity:.4"/>
      ${vuln ? `<circle cx="${pos.x}" cy="${pos.y}" r="${radius + 3.5}" style="fill:none;stroke:var(--red);stroke-opacity:.45;stroke-width:1"/>` : ''}
    </g>`;
  }).join('');
  const selectedNode = graph.nodes.find((node) => node.index === state.node);
  const selectedPos = selectedNode ? positions.get(selectedNode.index) : null;
  const selectedLabel = selectedNode && selectedPos
    ? `<text class="node-label" x="${selectedPos.x + 13}" y="${selectedPos.y + 3.5}">${esc(selectedNode.name.length > 24 ? selectedNode.name.slice(0, 23) + '…' : selectedNode.name)}@${esc(selectedNode.version)}</text>`
    : '';
  const scale = state.zoom;
  svgEl.innerHTML = `<g transform="translate(${cx} ${cy}) scale(${scale}) translate(${-cx} ${-cy})">
    ${rings}${edges}${nodes}${selectedLabel}
  </g>`;

  const rootNode = graph.nodes.find((node) => node.depth === 0) || graph.nodes[0];
  const rootLabel = $('#graph-root-label');
  const rootSub = $('#graph-root-sub');
  if (rootLabel) rootLabel.textContent = rootNode ? `${rootNode.name}@${rootNode.version}` : 'root';
  if (rootSub) rootSub.textContent = `${currentRoot().ecosystem || ''} · ${graph.nodes.length} nodes · ${maxDepth} level${maxDepth === 1 ? '' : 's'}`;

  const tooltip = $('#tooltip');
  $$('#blast .node').forEach((nodeEl) => {
    nodeEl.addEventListener('mouseenter', () => {
      const node = graph.nodes.find((item) => item.index === Number(nodeEl.dataset.i));
      const pos = positions.get(node.index);
      if (!node || !tooltip || !pos) return;
      tooltip.innerHTML = `<div class="t-name">${esc(node.name)}@${esc(node.version)}</div>
        <div class="t-meta">depth ${node.depth} · score ${fmtScore(node.score)} · ${(node.vulns || []).length} advisory</div>`;
      const bounds = $('#graph-wrap').getBoundingClientRect();
      tooltip.style.left = `${(pos.x / 900) * bounds.width}px`;
      tooltip.style.top = `${(pos.y / 900) * bounds.height}px`;
      tooltip.classList.add('show');
    });
    nodeEl.addEventListener('mouseleave', () => tooltip && tooltip.classList.remove('show'));
    nodeEl.addEventListener('click', () => selectNode(Number(nodeEl.dataset.i)));
    nodeEl.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); selectNode(Number(nodeEl.dataset.i)); }
    });
  });
}

function renderDetail() {
  const el = $('#node-detail');
  if (!el) return;
  const graph = currentGraph();
  const node = graph.nodes.find((item) => item.index === state.node);
  const root = currentRoot();
  if (!node) {
    el.innerHTML = `<div class="panel-head"><h3>Node detail</h3><span class="hint">Select a package in the table or the blast radius</span></div>
      <div class="detail-grid">
        <div>
          <h4>${esc(shortRoot(root.root))}</h4>
          <div class="sub">${esc(root.root)}</div>
          <div class="score-line"><span class="num">${fmtScore(root.root_score)}</span><span class="muted">root repository score</span></div>
          <div class="bar-track" style="height:9px"><div class="bar-fill" style="width:${root.root_score == null ? 0 : root.root_score * 10}%;background:${bandColor(root.root_score)}"></div></div>
          <p class="note">${esc(root.root_repo || 'No source repository mapped for the root.')}</p>
        </div>
        <div>
          <h4>Reading the graph</h4>
          <ul class="clean">
            <li>Rings are shortest-path depth from the root.</li>
            <li>Colour is the dependency's overall Scorecard score; a red outer ring marks a public OSV advisory.</li>
            <li>Grey means no overall score was available. It is unknown, not safe.</li>
            <li>Select a node to highlight the path from the root and see its checks.</li>
          </ul>
        </div>
      </div>`;
    return;
  }
  const pkg = DATA.packages.find((item) => item.purl === node.purl);
  const checks = Object.entries(node.checks || {}).sort((a, b) => a[1] - b[1]);
  const checkRows = checks.length ? checks.map(([name, score]) => `
    <div class="check-row">
      <span class="name" title="${esc(name)}">${esc(DATA.checkLabels[name] || name)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${score * 10}%;background:${bandColor(score)}"></div></div>
      <span class="val">${fmtScore(score)}</span>
    </div>`).join('') : '<div class="empty" style="padding:8px 0;text-align:left">No check scores for this node.</div>';
  const vulns = (node.vulns || []).map((id) => `<a href="https://osv.dev/vulnerability/${encodeURIComponent(id)}" target="_blank" rel="noopener noreferrer">${esc(id)}</a>`).join('');
  el.innerHTML = `
    <div class="panel-head"><h3>Node detail</h3><span class="hint">depth ${node.depth} · ${esc(node.relation || '')}</span></div>
    <div class="detail-grid">
      <div>
        <h4>${esc(node.name)} <span class="faint mono" style="font-size:13px">@${esc(node.version)}</span></h4>
        <div class="sub">${esc(node.purl)}</div>
        <div class="score-line"><span class="num" style="color:${bandColor(node.score)}">${fmtScore(node.score)}</span><span class="muted">overall Scorecard score</span>${node.weak ? '<span class="pill orange">weak</span>' : ''}</div>
        <div class="bar-track" style="height:9px"><div class="bar-fill" style="width:${node.score == null ? 0 : node.score * 10}%;background:${bandColor(node.score)}"></div></div>
        <div class="vuln-list">${vulns || '<span class="faint" style="font-size:12px">No public OSV advisories for this version.</span>'}</div>
        <p class="note">${node.repo ? `Source repository: <a href="https://${esc(node.repo)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent)">${esc(node.repo)}</a>` : 'No source repository mapped; the score is unknown rather than zero.'}${pkg ? ` · Reached from ${pkg.roots} root tree${pkg.roots === 1 ? '' : 's'} at depth ${pkg.min_depth ?? '—'}–${pkg.max_depth ?? '—'}.` : ''}</p>
      </div>
      <div>
        <h4 style="font-size:14px">Check scores</h4>
        <div class="check-list">${checkRows}</div>
      </div>
    </div>`;
}

/* -------------------------------- shared -------------------------------- */

function renderShared() {
  const weak = DATA.sharedWeak;
  const cards = weak.slice(0, 6).map((row) => `
    <div class="shared-card">
      <div class="top">
        <span class="name" title="${esc(row.purl)}">${esc(row.name)}</span>
        <span class="ver">@${esc(row.version)}</span>
      </div>
      <div class="roots">${row.roots}<span>root trees</span></div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">
        ${scorePill(row.score)}
        ${row.vulns ? `<span class="pill red">${row.vulns} OSV</span>` : ''}
        <span class="pill gray">${esc(row.ecosystem)}</span>
      </div>
      <div class="chips">${(row.root_list || []).slice(0, 5).map((root) => `<span>${esc(shortRoot(root).split('@')[0])}</span>`).join('')}${(row.root_list || []).length > 5 ? `<span>+${row.root_list.length - 5}</span>` : ''}</div>
    </div>`).join('');
  $('#view-shared').innerHTML = `
    <div class="section-title">
      <h2>Shared weak points</h2>
      <p>A weak package reached from many roots is a high-leverage fix. Sharing is counted once per root tree, so two paths in one tree do not inflate the number.</p>
    </div>
    <div class="card-grid">${cards || '<div class="empty">No weak package is shared between roots in this run.</div>'}</div>
    <div class="layout grid-2" style="margin-top:16px">
      <section class="panel span-2">
        <div class="panel-head"><h3>Where shared weakness concentrates</h3><span class="hint">Root-tree reach of each weak package</span></div>
        ${sharedChart()}
        <p class="note">${fmtPct(DATA.summary.top10_shared_weak_share)} of shared-root weak exposures come from the top 10 packages. The concentration curve in <span class="mono">tables/concentration.csv</span> has the full list.</p>
      </section>
      <section class="panel span-2">
        <div class="panel-head"><h3>All shared packages</h3><span class="hint" id="shared-count"></span></div>
        <div class="search-row">
          <div class="field" style="flex:1">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
            <input type="search" id="shared-search" placeholder="Search shared packages or ecosystems…" value="${esc(state.sharedSearch)}" aria-label="Search shared packages">
          </div>
          <label class="switch"><input type="checkbox" id="shared-weak-only" ${state.sharedWeakOnly ? 'checked' : ''}> Weak only</label>
        </div>
        <div class="table-wrap" style="max-height:520px">
          <table>
            <thead><tr><th>Package</th><th>Ecosystem</th><th>Score</th><th>OSV</th><th>Roots</th><th>Depth</th><th>Hidden</th></tr></thead>
            <tbody id="shared-rows"></tbody>
          </table>
        </div>
      </section>
    </div>`;
  $('#shared-search').addEventListener('input', (event) => { state.sharedSearch = event.target.value; renderSharedRows(); });
  $('#shared-weak-only').addEventListener('change', (event) => { state.sharedWeakOnly = event.target.checked; renderSharedRows(); });
  renderSharedRows();
}

function sharedChart() {
  const rows = DATA.sharedWeak.slice(0, 15);
  if (!rows.length) return '<div class="empty">No shared weak packages.</div>';
  const W = 900, left = 200, right = 46, rowH = 25, top = 12, H = top + rows.length * rowH + 8;
  const max = Math.max(...rows.map((row) => row.roots), 1);
  const scale = W - left - right;
  const bars = rows.map((row, index) => {
    const yy = top + index * rowH + 12;
    return `<g>
      <title>${esc(row.name)}@${esc(row.version)} · ${row.roots} roots · score ${fmtScore(row.score)}</title>
      <text class="label" x="${left - 10}" y="${yy + 4}" text-anchor="end" style="fill:var(--muted)">${esc(row.name)}@${esc(row.version)}</text>
      <rect x="${left}" y="${yy - 5}" width="${scale}" height="10" rx="5" style="fill:var(--surface-3)"/>
      <rect x="${left}" y="${yy - 5}" width="${(row.roots / max) * scale}" height="10" rx="5" style="fill:${bandColor(row.score)};opacity:.9"/>
      <text x="${W - 4}" y="${yy + 4}" text-anchor="end" style="fill:var(--muted)">${row.roots}</text>
    </g>`;
  }).join('');
  return svg(W, H, 'Most widely shared weak packages', bars);
}

function renderSharedRows() {
  const query = state.sharedSearch.trim().toLowerCase();
  const rows = DATA.shared.filter((row) => {
    if (state.sharedWeakOnly && !row.weak) return false;
    if (!query) return true;
    return `${row.name} ${row.version} ${row.purl} ${row.ecosystem}`.toLowerCase().includes(query);
  });
  const count = $('#shared-count');
  if (count) count.textContent = `${rows.length} of ${DATA.shared.length} shared packages`;
  const body = $('#shared-rows');
  if (!body) return;
  body.innerHTML = rows.length ? rows.map((row) => `
    <tr>
      <td><div class="pkg"><span class="pkg-name">${esc(row.name)}</span><span class="pkg-ver">@${esc(row.version)}</span></div><div class="purl">${esc(row.purl)}</div></td>
      <td><span class="eco"><i style="background:${ecoColor(row.ecosystem)}"></i>${esc(row.ecosystem)}</span></td>
      <td>${scorePill(row.score)}</td>
      <td class="mono">${row.vulns || '—'}</td>
      <td class="mono">${row.roots}</td>
      <td class="mono">${row.min_depth ?? '—'}–${row.max_depth ?? '—'}</td>
      <td>${row.hidden ? '<span class="pill amber">hidden</span>' : '<span class="faint">—</span>'}</td>
    </tr>`).join('') : '<tr><td colspan="7"><div class="empty">No shared package matches.</div></td></tr>';
}

/* -------------------------------- method -------------------------------- */

function renderMethod() {
  const s = DATA.summary;
  const m = DATA.meta;
  const sources = [
    ['Resolved graph', 'deps.dev v3 :dependencies', 'nodes, edges, depth, resolved versions'],
    ['Project mapping', 'deps.dev relatedProjects (SOURCE_REPO)', 'package version → source repository'],
    ['Check scores', 'OpenSSF Scorecard API (deps.dev fallback)', 'overall score and per-check scores'],
    ['Advisories', 'OSV /v1/querybatch and /v1/query', 'public advisory IDs and metadata'],
    ['Artifact check', 'Syft CycloneDX + GUAC', 'optional SBOM cross-check, not a core input'],
  ].map(([stage, source, contributes]) => `<tr><td>${esc(stage)}</td><td class="mono">${esc(source)}</td><td class="muted">${esc(contributes)}</td></tr>`).join('');
  const missing = Object.entries(s.missing_reasons || {});
  $('#view-method').innerHTML = `
    <div class="section-title">
      <h2>Method &amp; coverage</h2>
      <p>What this run can claim, what it cannot, and how missing data is handled.</p>
    </div>
    <div class="layout grid-2">
      <section class="panel span-2">
        <div class="panel-head"><h3>Claim ladder</h3><span class="hint">Use the weakest claim the data supports</span></div>
        <div class="claim-grid">
          <div class="claim yes"><h4>Supported: “In these trees we observed…”</h4><p>The roots and graph snapshots are committed, and the outputs are reproducible from the dataset.</p></div>
          <div class="claim yes"><h4>Supported: “The pipeline measures depth, missing data and sharing.”</h4><p>The metrics, tests and tables demonstrate the mechanics.</p></div>
          <div class="claim no"><h4>Not supported: “X% of ecosystem E inherits risk.”</h4><p>There is no sampling frame or probability sample. The roots are case studies.</p></div>
          <div class="claim no"><h4>Not supported: “Ecosystem A differs from B.”</h4><p>Two roots per ecosystem cannot support a between-ecosystem comparison.</p></div>
        </div>
      </section>
      <section class="panel">
        <div class="panel-head"><h3>Coverage</h3><span class="hint">Read this before any rate</span></div>
        <dl class="kv">
          <dt>Dependency observations</dt><dd>${fmtInt(s.dependencies)}</dd>
          <dt>Known overall score</dt><dd>${fmtInt(s.known_scores)} (${fmtPct(1 - s.unknown_rate)})</dd>
          <dt>Unknown overall score</dt><dd>${fmtInt(s.unknown_scores)} (${fmtPct(s.unknown_rate)})</dd>
          <dt>Unique package versions</dt><dd>${fmtInt(DATA.packages.length)}</dd>
          <dt>Source repositories with a result</dt><dd>${fmtInt(s.repos_with_result)} / ${fmtInt(s.repos_with_scorecard)}</dd>
          <dt>Scorecard date range</dt><dd>${s.scorecard_date_min ? esc(s.scorecard_date_min.slice(0, 10)) + ' → ' + esc(s.scorecard_date_max.slice(0, 10)) : '—'}</dd>
          <dt>Max observed depth</dt><dd>${fmtInt(s.max_observed_depth)}</dd>
        </dl>
        ${missing.length ? `<div class="legend" style="display:block;margin-top:14px">${missing.map(([reason, count]) => `<div style="display:flex;justify-content:space-between;gap:10px;margin:4px 0"><span>${esc(reason.replaceAll('_', ' '))}</span><b class="mono" style="color:var(--text)">${count}</b></div>`).join('')}</div>` : ''}
      </section>
      <section class="panel">
        <div class="panel-head"><h3>Sources</h3><span class="hint">One pinned dataset per run</span></div>
        <div class="table-scroll"><table><thead><tr><th>Stage</th><th>Source</th><th>Contribution</th></tr></thead><tbody>${sources}</tbody></table></div>
      </section>
      <section class="panel span-2">
        <div class="panel-head"><h3>Thresholds &amp; sensitivity</h3><span class="hint">The cutoff is a convention, not a natural boundary</span></div>
        ${thresholdChart()}
        <p class="note">Configured low cutoff: ${fmtScore(m.low)}; good root score: ${fmtScore(m.good)}. Counts move with the cutoff, so the per-package tables keep raw scores for recomputation.</p>
      </section>
      <section class="panel">
        <div class="panel-head"><h3>Reproducibility</h3><span class="hint">Every output is hashed</span></div>
        <dl class="kv">
          <dt>Run</dt><dd>${esc(m.run_id || '—')}</dd>
          <dt>Tool</dt><dd>${esc(m.tool || 'bearpipe')}</dd>
          <dt>Generated</dt><dd>${esc(m.generated_at || '—')}</dd>
          <dt>Config</dt><dd>${esc(m.config_source || '—')}</dd>
          <dt>Config hash</dt><dd title="${esc(m.config_hash || '')}">${esc((m.config_hash || '—').slice(0, 20))}…</dd>
          <dt>deps.dev</dt><dd>${esc(m.endpoints?.depsdev || '')}</dd>
          <dt>Scorecard</dt><dd>${esc(m.endpoints?.scorecard || '')}</dd>
          <dt>OSV</dt><dd>${esc(m.endpoints?.osv || '')}</dd>
        </dl>
      </section>
      <section class="panel">
        <div class="panel-head"><h3>Fairness notes</h3></div>
        <ul class="clean">
          <li>A missing score is <b>unknown</b>, never zero and never passing.</li>
          <li>OSV matches are public advisories, not proof of reachability or exploitability.</li>
          <li>Low scores describe hygiene signals; they are not accusations about maintainers.</li>
          <li>The sample is curated, not random. Results describe this pilot only.</li>
          <li>No new vulnerability details are published here; anything new goes privately to maintainers.</li>
        </ul>
      </section>
    </div>`;
}

/* -------------------------------- shell --------------------------------- */

function setTab(tab) {
  state.tab = tab;
  $$('.tab').forEach((button) => button.setAttribute('aria-selected', String(button.dataset.tab === tab)));
  $$('.view').forEach((view) => { view.hidden = view.id !== 'view-' + tab; });
  if (tab === 'explorer') { renderGraph(); }
}

function init() {
  try {
    const saved = localStorage.getItem('bearpipe-theme');
    if (saved === 'light' || saved === 'dark') state.theme = saved;
  } catch (e) {}
  applyTheme(state.theme);

  renderOverview();
  renderExplorer();
  renderShared();
  renderMethod();

  $$('.tab').forEach((button) => button.addEventListener('click', () => setTab(button.dataset.tab)));
  $$('.tab').forEach((button, index, buttons) => button.addEventListener('keydown', (event) => {
    const keys = { ArrowRight: 1, ArrowLeft: -1, Home: 0, End: 0 };
    if (!(event.key in keys)) return;
    event.preventDefault();
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? buttons.length - 1 : (index + keys[event.key] + buttons.length) % buttons.length;
    buttons[next].focus();
    setTab(buttons[next].dataset.tab);
  }));
  $('#theme-toggle').addEventListener('click', () => applyTheme(state.theme === 'dark' ? 'light' : 'dark'));
  const footerRun = $('#footer-run');
  if (footerRun) footerRun.textContent = `${DATA.meta.run_id || ''} · generated ${DATA.meta.generated_at ? DATA.meta.generated_at.slice(0, 10) : ''}`;
  setTab('overview');
}

init();
</script>
</body>
</html>
"""


def _graph_payload(dataset: dict[str, Any], low_score: float) -> list[dict[str, Any]]:
    graphs = []
    for root in dataset.get("roots", []):
        graph = root.get("graph") or {}
        nodes = []
        for node in graph.get("nodes", []):
            osv = node.get("osv") or {}
            vulns = list(osv.get("ids_union") or [])
            score = node.get("score")
            nodes.append(
                {
                    "index": node.get("index"),
                    "purl": node.get("purl"),
                    "name": node.get("name"),
                    "version": node.get("version"),
                    "depth": node.get("depth"),
                    "relation": node.get("relation"),
                    "score": score,
                    "weak": (score is not None and score < low_score) or bool(vulns),
                    "vulns": vulns,
                    "repo": (node.get("repo") or {}).get("repo"),
                    "checks": {
                        name: value
                        for name, value in (node.get("checks") or {}).items()
                        if value is not None
                    },
                }
            )
        edges = [
            [edge.get("from"), edge.get("to")]
            for edge in graph.get("edges", [])
            if edge.get("from") is not None and edge.get("to") is not None
        ]
        graphs.append(
            {
                "root": root.get("root_purl"),
                "ecosystem": (root.get("system") or "").upper(),
                "status": root.get("status"),
                "nodes": nodes,
                "edges": edges,
            }
        )
    return graphs


def dashboard_payload(dataset: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
    summary = analysis["summary"]
    run = dataset.get("run", {})
    config = dataset.get("config", {})
    thresholds = summary.get("thresholds", {})
    return {
        "meta": {
            "run_id": run.get("run_id"),
            "tool": run.get("tool"),
            "generated_at": summary.get("generated_at"),
            "config_source": run.get("config_source"),
            "config_hash": run.get("config_hash"),
            "config_name": config.get("name"),
            "config_description": config.get("description"),
            "low": thresholds.get("low_score", 5.0),
            "good": thresholds.get("good_score", 7.0),
            "endpoints": run.get("endpoints", {}),
        },
        "summary": summary,
        "ecosystems": analysis["ecosystems"],
        "roots": analysis["roots"],
        "packages": analysis["packages"],
        "shared": analysis["shared"],
        "sharedWeak": analysis["shared_weak"],
        "checks": analysis["checks"],
        "checksByEcosystem": analysis["checks_by_ecosystem"],
        "missing": analysis["missing"],
        "depths": analysis["depths"],
        "thresholds": analysis["thresholds"],
        "bands": analysis["bands"],
        "concentration": analysis["concentration"],
        "checkLabels": CHECK_LABELS,
        "graphs": _graph_payload(dataset, float(thresholds.get("low_score", 5.0))),
    }


def render_dashboard(dataset: dict[str, Any], analysis: dict[str, Any], title: str | None = None) -> str:
    payload = dashboard_payload(dataset, analysis)
    data_json = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    ).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    page_title = title or "BEAR · Inherited Risk Observatory"
    return (
        DASHBOARD_TEMPLATE.replace("__BEARPIPE_TITLE__", escape(page_title))
        .replace("/*__BEARPIPE_DATA__*/", data_json)
    )
