# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/9/2026
# Description: GUI styling (AI-assisted, GUI only). The page's CSS is kept in Python so the app
# runs without a separate assets folder.

PAGE_CSS = """
*{box-sizing:border-box} :root{color-scheme:light}
body{margin:0;background:#f0f4f6;color:#19394a;font:15px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:1550px;margin:auto;padding:28px}
header{display:flex;justify-content:space-between;align-items:center;gap:20px;background:#143849;color:#fff;border-radius:20px;padding:30px 34px;margin-bottom:20px}
.eyebrow{font-size:11px;letter-spacing:.2em;color:#a5d9d4;font-weight:700}
h1{font-size:clamp(28px,4vw,42px);letter-spacing:-.04em;line-height:1.1;margin:12px 0}
header p{margin:0;color:#c5d9de}.header-tag{font-size:10px;letter-spacing:.09em;padding:9px 12px;border:1px solid #65858d;border-radius:30px;white-space:nowrap}
section,aside,details{background:#fff;border:1px solid #dce5e8;border-radius:16px;padding:22px;margin-bottom:18px}
h2{font-size:19px;letter-spacing:-.02em;margin:0 0 14px}h3{font-size:14px;margin:18px 0 10px}
.toolbar{display:flex;flex-wrap:wrap;align-items:end;gap:14px}.field{min-width:175px;flex:1}.field.small{min-width:110px;max-width:130px}
label{display:block;font-size:12px;font-weight:700;margin-bottom:6px;color:#45606b}
input[type=number]{width:100%;padding:9px;border:1px solid #b9cbd0;border-radius:6px;font:inherit}
button,select{font:inherit;border:1px solid #becfd4;border-radius:7px;padding:9px 13px;background:#fff;color:#254958;cursor:pointer}
button:hover{background:#edf5f4}button.primary,#play{background:#147d80;border-color:#147d80;color:#fff}button:disabled{opacity:.45;cursor:default}
:focus-visible{outline:3px solid #da8e28;outline-offset:3px}
.hint{font-size:12px;color:#586f79;margin:8px 0 14px;line-height:1.6}.run-label{font-size:13px;font-weight:700;padding:2px 0 14px}
#message:not(:empty){padding:14px;background:#fff0db;border:1px solid #e5c48f;border-radius:8px;margin-bottom:14px}
.playback{flex:3;min-width:350px}.playback-buttons{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.playback label{margin:0}#time-readout{font:12px ui-monospace,monospace;margin-left:auto}
input[type=range]{width:100%;margin-top:12px;accent-color:#147d80}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:18px 0}
.metric{background:#fff;border:1px solid #dce5e8;border-radius:13px;padding:20px;border-top:3px solid #2d9292}.metric strong{display:block;font-size:clamp(20px,2.2vw,30px);letter-spacing:-.04em;font-variant-numeric:tabular-nums}.metric span{font-size:12px;color:#58717d}
.stage{display:grid;grid-template-columns:minmax(0,1fr) 310px;gap:18px;align-items:start}.section-title{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.section-title h2{margin-bottom:10px}#playback-clock{font:14px ui-monospace,monospace;color:#147d80;font-weight:bold}
.scene svg{width:100%;display:block;border-radius:12px}.scene-empty{min-height:450px;display:flex;flex-direction:column;align-items:center;justify-content:center;background:#edf4ef;border-radius:12px;text-align:center;padding:30px}.scene-empty strong{font-size:24px}.scene-empty p{color:#5c7568;max-width:320px}
.park-title{fill:#537b65;font-size:25px;font-weight:800;letter-spacing:4px}.park-subtitle{fill:#638573;font-size:10px;letter-spacing:2px}.building-label{fill:#254a3b;font-size:12px;font-weight:800}.map-priority{fill:#a54825;font-size:11px;font-weight:bold}
.scene g[role=button]{cursor:pointer}.scene g[role=button]:focus{outline:none}.scene g[role=button]:focus>circle{stroke:#147d80;stroke-width:5}
.queue-panel{position:sticky;top:12px}.queue{max-height:650px;overflow:auto}#queue-summary{font-size:12px;font-weight:700;padding-bottom:10px;border-bottom:1px solid #dfebed}
.alert-card{border:1px solid #dce5e8;border-left:3px solid #d0a057;border-radius:8px;padding:12px;margin-bottom:9px}.alert-card>div{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:11px;margin-bottom:7px}.alert-card p{font-size:12px;margin:3px 0;color:#536c77}.priority{padding:2px 7px;border-radius:4px;background:#708c97;color:white}.priority.P1{background:#b73e3e}.priority.P2{background:#b56823}.priority.P3{background:#816a17}.empty{font-size:13px;color:#71818a}
.fleet-status{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}.robot-card{border:1px solid #dae6e8;border-top:4px solid;border-radius:9px;padding:16px}.robot-card strong{font-size:16px}.robot-mode{float:right;font-size:11px;padding:3px 7px;background:#edf4f5;border-radius:20px}.robot-card p{font-size:12px;margin:12px 0 6px}.robot-card small{font-size:11px;color:#68818b}
.table-scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:12px;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:11px;border-bottom:1px solid #e3ebed;white-space:nowrap}th{background:#edf4f5;color:#48636f;font-size:11px}.selected{background:#f0f8f6}details{font-size:13px;color:#536d78}summary{font-weight:700;cursor:pointer}
@media(max-width:1050px){.stage{grid-template-columns:1fr}.queue-panel{position:static}.queue{max-height:350px}.metrics{grid-template-columns:repeat(2,1fr)}}
@media(max-width:600px){main{padding:12px}header{padding:24px;display:block}.header-tag{display:inline-block;margin-top:16px}section,aside{padding:15px}.field,.field.small{min-width:100%;max-width:none}.playback{min-width:100%}.metrics{gap:8px}.metric{padding:13px}#time-readout{margin-left:0}.scene-empty{min-height:300px}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important}}
/* Additions for the Python playback map and the extra sections. */
.scene{border-radius:24px;overflow:hidden;background:#e9f2eb}
.scene .js-plotly-plot .cursor-crosshair,.scene .nsewdrag{cursor:pointer!important}
.playback .seek{margin-top:12px;--Dash-Fill-Interactive-Strong:#147d80;--Dash-Fill-Primary-Active:#147d80;--Dash-Fill-Primary-Hover:#0f6668}
.speed-field{min-width:110px}
.playback-buttons .speed-field .dash-dropdown,.playback-buttons .speed-field{width:120px}
.badge{display:inline-block;padding:2px 9px;border-radius:999px;font-size:11px;font-weight:bold}
.Error{background:#fde3df;color:#a42a1c}.Review{background:#fdf0d5;color:#8a5a00}
.Normal{background:#e0f3e6;color:#1d6b38}.Unknown{background:#eceff2;color:#56636f}
.after{margin-top:14px}
#visit-table .table-scroll{max-height:440px}#visit-table th{position:sticky;top:0;z-index:1}
"""


def page_template(index_string):
    """Insert the page CSS into Dash's default HTML page."""
    return index_string.replace("</head>", "<style>" + PAGE_CSS + "</style></head>")
