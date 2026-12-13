"""產生「別漏了」靜態網站：讀 posts/*.json，輸出到 upload/。
用法：python build.py
"""
import datetime as dt
import html
import io
import json
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'upload')
SITE = {
    'name': '別漏了',
    'tagline': '重要但容易漏掉的生活資訊，一則一分鐘看完',
    'headline': '重要的生活資訊，不再錯過。',
    'sub': '補助申請・政策變動・生活權益',
    'url': 'https://tw-dont-miss.pages.dev',
    'calc': 'https://tw-overtime-calc.pages.dev',
}
CATS = ['補助', '勞工', '勞保', '長照', '發票', '稅務', '健保', '詐騙', '交通', '其他']
WEEK = '一二三四五六日'
LIMIT_HOME = 7  # 首頁顯示最近幾期（每天一期＝一週）
SOON_DAYS = 30  # Hero「即將截止」統計範圍

# 分類顏色：只用在標籤、色點與細邊框
CAT_VAR = {
    '補助': 'subsidy', '勞工': 'labor', '勞保': 'li', '長照': 'ltc', '發票': 'invoice',
    '稅務': 'tax', '健保': 'nhi', '詐騙': 'scam', '交通': 'traffic', '其他': 'other',
}


def esc(s):
    return html.escape(str(s), quote=True)


def d(s):
    return dt.date.fromisoformat(s)


def fmt(s, week=False, short=False):
    x = d(s)
    t = f'{x.month}/{x.day}' if short and x.year == dt.date.today().year else f'{x.year}/{x.month}/{x.day}'
    return t + (f'（{WEEK[x.weekday()]}）' if week else '')


def load_posts():
    posts = []
    for name in sorted(os.listdir(os.path.join(ROOT, 'posts'))):
        if not name.endswith('.json'):
            continue
        with io.open(os.path.join(ROOT, 'posts', name), encoding='utf-8') as f:
            p = json.load(f)
        assert p['date'] == name[:-5], f'{name}: date 要和檔名一樣'
        for i, it in enumerate(p['items'], 1):
            for k in ('cat', 'title', 'summary', 'links'):
                assert it.get(k), f'{name} 第 {i} 則缺 {k}'
            assert it['cat'] in CATS, f'{name} 第 {i} 則分類 {it["cat"]} 不在清單'
            for k in ('deadline', 'effective', 'start'):
                if it.get(k):
                    d(it[k])
            if it.get('kpi'):
                assert it['kpi'].get('v') and it['kpi'].get('l'), f'{name} 第 {i} 則 kpi 要有 v 和 l'
            for k in ('who', 'todo'):
                if k in it:
                    assert isinstance(it[k], str) and it[k].strip(), f'{name} 第 {i} 則 {k} 不能空白'
            for l in it['links']:
                assert l['u'].startswith('https://'), f'{name} 第 {i} 則連結要 https'
            it['id'] = f'{p["date"]}-{i}'
            it['date'] = p['date']
        posts.append(p)
    posts.sort(key=lambda p: p['date'], reverse=True)
    return posts


# ---------- Icons（Lucide，ISC License，線條風格） ----------
_ICON = {
    'bell': '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
    'calendar': '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
    'calendar-check': '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/><path d="m9 16 2 2 4-4"/>',
    'clock': '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    'external': '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    'shield': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    'chevron-right': '<path d="m9 18 6-6-6-6"/>',
    'chevron-left': '<path d="m15 18-6-6 6-6"/>',
    'alert': '<circle cx="12" cy="12" r="10"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
    'users': '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    'check': '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    'rss': '<path d="M4 11a9 9 0 0 1 9 9"/><path d="M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1"/>',
    'archive': '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
}


def icon(name, cls='i'):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_ICON[name]}</svg>')


CSS = """
:root{
  color-scheme:dark;
  --bg:#0B1120;--surface:#151F30;--surface-2:#1A2638;--border:#263449;--border-strong:#34465f;
  --brand:#FFAA45;--brand-ink:#1a1206;--text:#F1F5F9;--muted:#94A3B8;--urgent:#FF6470;--ok:#34D399;
  --cat-subsidy:#34D399;--cat-labor:#60A5FA;--cat-li:#A78BFA;--cat-ltc:#2DD4BF;--cat-invoice:#FBBF24;
  --cat-tax:#FB923C;--cat-nhi:#F472B6;--cat-scam:#FF6470;--cat-traffic:#C084FC;--cat-other:#94A3B8;
  --radius:16px;--gap:16px;--pad:22px;--section:40px;
  --shadow:0 1px 0 rgba(255,255,255,.03) inset,0 8px 24px -12px rgba(0,0,0,.5);
  --shadow-hover:0 1px 0 rgba(255,255,255,.04) inset,0 16px 32px -14px rgba(0,0,0,.6);
  --ease:cubic-bezier(.2,.7,.2,1);--dur:200ms;
  --font:"Inter","Noto Sans TC",system-ui,-apple-system,"Segoe UI","PingFang TC","Microsoft JhengHei",sans-serif;
}
@media (prefers-color-scheme:light){
  :root{
    color-scheme:light;
    --bg:#F5F7FB;--surface:#FFFFFF;--surface-2:#F1F4F9;--border:#E2E8F0;--border-strong:#CBD5E1;
    --brand:#C2610C;--brand-ink:#ffffff;--text:#0F172A;--muted:#475569;--urgent:#D62839;--ok:#047857;
    --cat-subsidy:#047857;--cat-labor:#1D4ED8;--cat-li:#6D28D9;--cat-ltc:#0F766E;--cat-invoice:#A16207;
    --cat-tax:#C2410C;--cat-nhi:#BE185D;--cat-scam:#D62839;--cat-traffic:#7E22CE;--cat-other:#475569;
    --shadow:0 1px 2px rgba(15,23,42,.04),0 6px 20px -12px rgba(15,23,42,.18);
    --shadow-hover:0 2px 4px rgba(15,23,42,.05),0 14px 28px -14px rgba(15,23,42,.25);
  }
}
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-padding-top:80px}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--font);font-size:15px;line-height:1.7;-webkit-font-smoothing:antialiased;overflow-x:hidden}
a{color:inherit;text-decoration:none}
:focus-visible{outline:2px solid var(--brand);outline-offset:2px;border-radius:8px}
.i{width:16px;height:16px;flex:0 0 auto}
.wrap{width:calc(100% - 32px);max-width:1200px;margin:0 auto}
@media (min-width:1280px){.wrap{width:min(1200px,75vw)}}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}

/* 頂部導覽 */
.nav{position:relative;z-index:2}
.nav .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:64px}
.brand{display:inline-flex;align-items:center;gap:10px;min-height:44px}
.logo{width:34px;height:34px;border-radius:10px;background:var(--brand);color:var(--brand-ink);display:grid;place-items:center;font-weight:800;font-size:20px;line-height:1}
.brand b{font-size:20px;font-weight:800;letter-spacing:.04em}
.nav-links{display:flex;gap:4px}
.nav-links a{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0 12px;border-radius:999px;color:var(--muted);font-size:14px;font-weight:500;transition:color var(--dur) var(--ease),background var(--dur) var(--ease)}
.nav-links a:hover{color:var(--text);background:var(--surface)}
.page-top .nav{border-bottom:1px solid var(--border);background:var(--bg)}

/* Hero：深海軍藍，兩種模式都維持深色 */
.hero{position:relative;overflow:hidden;color:#F1F5F9;background:radial-gradient(900px 380px at 85% -10%,rgba(255,170,69,.10),transparent 60%),radial-gradient(700px 320px at 0% 110%,rgba(96,165,250,.10),transparent 60%),linear-gradient(180deg,#0E1830 0%,#0B1120 100%);border-bottom:1px solid #1d2a40}
.hero .brand{display:none}
.hero .nav .wrap{justify-content:flex-end}
.hero .nav-links a{color:#94A3B8}
.hero .nav-links a:hover{color:#F1F5F9;background:rgba(255,255,255,.06)}
.hero-body{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:40px;align-items:center;padding:8px 0 48px}
.hero-brand{display:flex;align-items:center;gap:14px;margin-bottom:18px}
.hero-brand .logo{width:52px;height:52px;border-radius:14px;font-size:30px;color:#1a1206;background:#FFAA45;box-shadow:0 0 0 6px rgba(255,170,69,.12)}
.hero-brand b{font-size:36px;font-weight:800;letter-spacing:.06em;line-height:1.1}
.hero h1{font-size:32px;font-weight:700;line-height:1.35;margin:0 0 6px;letter-spacing:.01em}
.hero .sub{margin:0;color:#94A3B8;font-size:16px;letter-spacing:.08em}
.trust{display:flex;flex-wrap:wrap;gap:8px;margin-top:20px}
.trust span{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:500;color:#CBD5E1;padding:6px 12px;border-radius:999px;background:rgba(255,255,255,.04);border:1px solid rgba(148,163,184,.18)}
.trust .i{width:14px;height:14px;color:#FFAA45}
.stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.stat{background:rgba(21,31,48,.7);border:1px solid #263449;border-radius:var(--radius);padding:18px 16px}
.stat-l{display:flex;align-items:center;gap:6px;color:#94A3B8;font-size:13px;font-weight:500;line-height:1.4}
.stat-l .i{width:15px;height:15px}
.stat-n{font-family:"Inter",var(--font);font-size:36px;font-weight:700;line-height:1.15;margin-top:8px;font-variant-numeric:tabular-nums}
.stat-u{font-size:14px;color:#94A3B8;font-weight:500;margin-left:4px}
.stat.is-urgent .stat-n,.stat.is-urgent .stat-l .i{color:#FF6470}
.stat.is-new .stat-l .i{color:#FFAA45}
.stat.is-live .stat-l .i{color:#34D399}

/* 區塊 */
main{padding-bottom:var(--section)}
.section{margin-top:var(--section)}
.sec-head{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;margin-bottom:16px}
.sec-title{font-size:22px;font-weight:700;line-height:1.3;margin:0;display:flex;align-items:center;gap:10px}
.sec-title .i{width:20px;height:20px;color:var(--brand)}
.sec-desc{margin:4px 0 0;color:var(--muted);font-size:14px}

/* 倒數卡片 */
.cd-ctrl{display:flex;gap:8px}
.icon-btn{width:44px;height:44px;display:grid;place-items:center;border-radius:12px;border:1px solid var(--border);background:var(--surface);color:var(--text);cursor:pointer;transition:background var(--dur) var(--ease),border-color var(--dur) var(--ease),opacity var(--dur)}
.icon-btn:hover{border-color:var(--border-strong);background:var(--surface-2)}
.icon-btn:active{transform:translateY(1px)}
.icon-btn:disabled{opacity:.35;cursor:default}
.icon-btn .i{width:18px;height:18px}
.cd-track{display:grid;grid-auto-flow:column;grid-auto-columns:calc((100% - 3 * var(--gap)) / 4);gap:var(--gap);overflow-x:auto;scroll-snap-type:x mandatory;scroll-behavior:smooth;padding:6px 2px 10px;margin:-6px -2px 0;scrollbar-width:none}
.cd-track::-webkit-scrollbar{display:none}
.cd{scroll-snap-align:start;position:relative;display:flex;flex-direction:column;gap:12px;min-width:0;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:20px;box-shadow:var(--shadow);transition:transform var(--dur) var(--ease),border-color var(--dur) var(--ease),box-shadow var(--dur) var(--ease)}
.cd::before{content:"";position:absolute;top:-1px;left:20px;width:36px;height:2px;border-radius:0 0 2px 2px;background:var(--c)}
.cd:hover{transform:translateY(-3px);border-color:var(--border-strong);box-shadow:var(--shadow-hover)}
.cd.is-urgent{border-color:color-mix(in srgb,var(--urgent) 45%,var(--border));background:radial-gradient(260px 140px at 100% 0%,color-mix(in srgb,var(--urgent) 14%,transparent),transparent 70%),var(--surface)}
.cd-head{display:flex;align-items:center;justify-content:space-between;gap:8px}
.cd-num{display:flex;align-items:baseline;gap:6px}
.cd-n{font-family:"Inter",var(--font);font-size:40px;font-weight:700;line-height:1;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.cd.is-urgent .cd-n{color:var(--urgent)}
.cd-u{font-size:14px;font-weight:500;color:var(--muted)}
.cd-title{font-size:16px;font-weight:600;line-height:1.5;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:3em}
.cd-foot{margin-top:auto;display:flex;align-items:center;justify-content:space-between;gap:8px;padding-top:12px;border-top:1px solid var(--border);font-size:13px;font-weight:500;color:var(--muted)}
.cd-foot span{display:inline-flex;align-items:center;gap:6px}
.cd-more{color:var(--text)}
.cd-more .i{transition:transform var(--dur) var(--ease)}
.cd:hover .cd-more .i{transform:translateX(3px)}

/* 標籤 */
.tag{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:500;line-height:1;padding:6px 10px;border-radius:999px;color:var(--text);background:var(--surface-2);border:1px solid var(--border);white-space:nowrap}
.tag::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--c)}
.status{display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:600;line-height:1;padding:6px 10px;border-radius:999px;color:var(--muted);background:var(--surface-2);white-space:nowrap}
.status .i{width:13px;height:13px}
.status.is-urgent{color:var(--urgent);background:color-mix(in srgb,var(--urgent) 14%,transparent)}
.status.is-live{color:var(--ok);background:color-mix(in srgb,var(--ok) 14%,transparent)}
.status.is-past{text-decoration:line-through;opacity:.75}

/* 篩選器 */
.filters{position:sticky;top:0;z-index:5;display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;padding:12px 16px;margin:0 -16px 8px;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px)}
.filters::-webkit-scrollbar{display:none}
.pill{flex:0 0 auto;display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--border);background:var(--surface);color:var(--muted);font:500 14px/1 var(--font);cursor:pointer;transition:color var(--dur) var(--ease),background var(--dur) var(--ease),border-color var(--dur) var(--ease)}
.pill i{width:8px;height:8px;border-radius:50%;background:var(--c,var(--muted))}
.pill:hover{color:var(--text);border-color:var(--border-strong)}
.pill:active{transform:translateY(1px)}
.pill[aria-pressed=true]{color:var(--bg);background:var(--text);border-color:var(--text)}

/* 每期 */
.issue{margin-top:32px}
.issue:first-of-type{margin-top:8px}
.issue-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px;margin-bottom:16px}
.issue-date{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:500;color:var(--brand)}
.issue-date .i{width:14px;height:14px}
.issue-title{font-size:18px;font-weight:600;line-height:1.45;margin:0;flex:1 1 100%}
.issue-title a:hover{text-decoration:underline;text-underline-offset:3px}
h1.issue-title{font-size:26px;font-weight:700}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;align-items:stretch}

/* 資訊卡片 */
.item{position:relative;display:flex;flex-direction:column;gap:12px;min-width:0;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:var(--pad);box-shadow:var(--shadow);transition:transform var(--dur) var(--ease),border-color var(--dur) var(--ease),box-shadow var(--dur) var(--ease)}
.item:hover{transform:translateY(-2px);border-color:var(--border-strong);box-shadow:var(--shadow-hover)}
.item:target{border-color:var(--brand)}
.item-top{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.item-title{font-size:18px;font-weight:600;line-height:1.5;margin:0}
.kpi{display:flex;flex-direction:column;gap:2px;padding:12px 14px;border-radius:12px;background:var(--surface-2);border:1px solid var(--border)}
.kpi-v{font-family:"Inter",var(--font);font-size:30px;font-weight:700;line-height:1.2;color:var(--text);font-variant-numeric:tabular-nums;letter-spacing:-.01em;overflow-wrap:anywhere}
.kpi-l{font-size:13px;font-weight:500;color:var(--muted)}
.item-sum{margin:0;color:var(--text);opacity:.92}
.facts{margin:0;display:grid;gap:8px}
.fact{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 10px;align-items:start;font-size:14px}
.fact dt{display:inline-flex;align-items:center;gap:6px;color:var(--muted);font-weight:500;white-space:nowrap;line-height:1.7}
.fact dt .i{width:15px;height:15px}
.fact dd{margin:0}
.dates{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;font-weight:500;color:var(--muted)}
.dates span{display:inline-flex;align-items:center;gap:6px}
.dates .i{width:14px;height:14px}
.sources{margin-top:auto;padding-top:12px;border-top:1px solid var(--border);display:flex;flex-wrap:wrap;align-items:center;gap:2px 14px;font-size:13px}
.src-h{display:inline-flex;align-items:center;gap:5px;color:var(--ok);font-weight:500}
.src-h .i{width:14px;height:14px}
.sources a{display:inline-flex;align-items:center;gap:4px;min-height:36px;color:var(--muted);font-weight:500;transition:color var(--dur) var(--ease)}
.sources a .i{width:13px;height:13px}
.sources a:hover{color:var(--brand)}

/* 其他 */
.more{display:flex;width:max-content;margin:32px auto 0;align-items:center;gap:6px;min-height:44px;padding:0 20px;border-radius:999px;border:1px solid var(--border);background:var(--surface);font-weight:500;transition:border-color var(--dur) var(--ease)}
.more:hover{border-color:var(--border-strong)}
.pager{display:flex;justify-content:space-between;gap:12px;margin-top:32px}
.pager a{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0 18px;border-radius:999px;border:1px solid var(--border);background:var(--surface);font-size:14px;font-weight:500}
.archive{list-style:none;padding:0;margin:0;display:grid;gap:12px}
.archive a{display:flex;align-items:center;justify-content:space-between;gap:16px;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:18px 20px;transition:border-color var(--dur) var(--ease),transform var(--dur) var(--ease)}
.archive a:hover{border-color:var(--border-strong);transform:translateY(-2px)}
.archive time{display:block;font-size:13px;font-weight:500;color:var(--brand)}
.archive strong{font-weight:600}
.empty{color:var(--muted)}
footer{border-top:1px solid var(--border);padding:28px 0 40px;color:var(--muted);font-size:13px}
footer p{margin:6px 0}
footer a{color:var(--text);text-decoration:underline;text-underline-offset:3px}
.hidden{display:none!important}
.fade-in{animation:fade var(--dur) var(--ease)}
@keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}

/* 響應式 */
@media (max-width:1023px){
  .hero-body{grid-template-columns:1fr;gap:28px}
  .cd-track{grid-auto-columns:calc((100% - var(--gap)) / 2)}
}
@media (max-width:759px){
  .grid{grid-template-columns:1fr}
}
@media (max-width:639px){
  :root{--section:32px;--pad:20px}
  .hero-body{padding:0 0 32px}
  .hero-brand b{font-size:30px}
  .hero-brand .logo{width:44px;height:44px;font-size:26px}
  .hero h1{font-size:24px}
  .hero .sub{font-size:14px}
  .stats{gap:8px}
  .stat{padding:14px 12px}
  .stat-n{font-size:28px}
  .stat-l{font-size:12px}
  .stat-l .i{display:none}
  .sec-title{font-size:20px}
  .sec-head{align-items:flex-start}
  .cd-ctrl{display:none}
  .cd-track{grid-auto-columns:82%;margin-right:-16px;padding-right:16px}
  .kpi-v{font-size:26px}
  .nav-links a span{display:none}
}
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{transition:none!important;animation:none!important;scroll-behavior:auto!important}
}
"""

JS = """
(function(){
  var DAY=864e5, now=new Date(); var today=new Date(now.getFullYear(),now.getMonth(),now.getDate());
  function days(s){var p=s.split('-');return Math.round((new Date(+p[0],p[1]-1,+p[2])-today)/DAY);}
  function iso(x){return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0');}
  function setStatus(el,text,cls){if(!el)return;var t=el.querySelector('.st-t');if(t)t.textContent=text;el.classList.remove('is-urgent','is-live','is-past');if(cls)el.classList.add(cls);}
  /* 資訊卡片狀態 */
  document.querySelectorAll('.item .status[data-deadline]').forEach(function(el){
    var n=days(el.getAttribute('data-deadline'));
    if(n<0)setStatus(el,'已截止','is-past');
    else if(n===0)setStatus(el,'今天截止','is-urgent');
    else setStatus(el,(n<=7?'即將截止・':'')+'剩 '+n+' 天',n<=7?'is-urgent':'');
  });
  document.querySelectorAll('.item .status[data-effective]').forEach(function(el){
    var n=days(el.getAttribute('data-effective'));
    if(n<=0)setStatus(el,'已上路','is-live'); else setStatus(el,n+' 天後上路','');
  });
  /* 倒數卡片 */
  document.querySelectorAll('.cd').forEach(function(c){
    var k=c.getAttribute('data-kind'), n=days(c.getAttribute('data-when'));
    var num=c.querySelector('.cd-n'), u=c.querySelector('.cd-u'), st=c.querySelector('.status');
    if(k==='deadline'){
      if(n<0){c.classList.add('hidden');return;}
      num.textContent=n===0?'今天':n; u.textContent=n===0?'截止':'天後截止';
      c.classList.toggle('is-urgent',n<=7); setStatus(st,n<=7?'即將截止':'截止倒數',n<=7?'is-urgent':'');
    } else {
      if(n<=0){c.classList.add('hidden');return;}
      num.textContent=n; u.textContent='天後上路'; setStatus(st,'即將上路','is-live');
    }
  });
  var sec=document.getElementById('countdown');
  if(sec&&!sec.querySelector('.cd:not(.hidden)'))sec.classList.add('hidden');
  /* Hero 統計（依資料動態計算） */
  var stats=document.querySelector('.stats');
  if(stats){
    var t=iso(today), latest=stats.getAttribute('data-latest'), soonMax=+stats.getAttribute('data-soon');
    var newN=document.querySelectorAll('.item[data-date="'+t+'"]').length;
    if(latest!==t){newN=document.querySelectorAll('.item[data-date="'+latest+'"]').length;stats.querySelector('[data-stat=new] .stat-lt').textContent='最近一期新增';}
    else stats.querySelector('[data-stat=new] .stat-lt').textContent='今日新增';
    var soon=0, live=0;
    document.querySelectorAll('.cd').forEach(function(c){var n=days(c.getAttribute('data-when'));
      if(c.getAttribute('data-kind')==='deadline'){if(n>=0&&n<=soonMax)soon++;}else if(n>0)live++;});
    stats.querySelector('[data-stat=new] .stat-v').textContent=newN;
    stats.querySelector('[data-stat=soon] .stat-v').textContent=soon;
    stats.querySelector('[data-stat=live] .stat-v').textContent=live;
  }
  /* 倒數卡片左右切換 */
  var track=document.querySelector('.cd-track'), prev=document.querySelector('[data-cd=prev]'), next=document.querySelector('[data-cd=next]');
  function upd(){if(!track||!prev)return;var max=track.scrollWidth-track.clientWidth-2;
    prev.disabled=track.scrollLeft<=2; next.disabled=track.scrollLeft>=max;
    prev.parentNode.classList.toggle('hidden',max<=0);}
  if(track&&prev){
    function go(dir){
      var max=track.scrollWidth-track.clientWidth, target=Math.max(0,Math.min(max,track.scrollLeft+dir*track.clientWidth));
      track.scrollTo({left:target,behavior:'smooth'});
      setTimeout(function(){ if(Math.abs(track.scrollLeft-target)>40){track.style.scrollBehavior='auto';track.scrollLeft=target;track.style.scrollBehavior='';} upd(); },450);
    }
    prev.addEventListener('click',function(){go(-1);});
    next.addEventListener('click',function(){go(1);});
    track.addEventListener('scroll',upd,{passive:true});
    window.addEventListener('resize',upd); upd();
  }
  /* 分類篩選 */
  var btns=document.querySelectorAll('.pill');
  btns.forEach(function(b){b.addEventListener('click',function(){
    var c=b.getAttribute('data-cat');
    btns.forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
    document.querySelectorAll('.item').forEach(function(it){
      var show=c==='all'||it.getAttribute('data-cat')===c;
      it.classList.toggle('hidden',!show); it.classList.remove('fade-in');
      if(show){void it.offsetWidth; it.classList.add('fade-in');}
    });
    document.querySelectorAll('.issue').forEach(function(s){s.classList.toggle('hidden',!s.querySelector('.item:not(.hidden)'));});
  });});
})();
"""


def cvar(cat):
    return f'--c:var(--cat-{CAT_VAR.get(cat, "other")})'


def nav():
    return (f'<nav class="nav" aria-label="主要導覽"><div class="wrap">'
            f'<a class="brand" href="/" aria-label="{esc(SITE["name"])} 首頁"><span class="logo" aria-hidden="true">!</span><b>{esc(SITE["name"])}</b></a>'
            f'<div class="nav-links"><a href="/archive/" aria-label="所有期數">{icon("archive")}<span>所有期數</span></a>'
            f'<a href="/feed.xml" aria-label="RSS 訂閱">{icon("rss")}<span>RSS</span></a></div></div></nav>')


def upcoming_rows(posts, today):
    rows = []
    for p in posts:
        for it in p['items']:
            if it.get('deadline') and d(it['deadline']) >= today:
                rows.append((it['deadline'], 'deadline', it))
            elif it.get('effective') and d(it['effective']) > today:
                rows.append((it['effective'], 'effective', it))
    rows.sort(key=lambda r: r[0])
    return rows


def hero(posts, today):
    latest = posts[0]
    rows = upcoming_rows(posts, today)
    soon = sum(1 for w, k, _ in rows if k == 'deadline' and (d(w) - today).days <= SOON_DAYS)
    live = sum(1 for w, k, _ in rows if k == 'effective')
    new_label = '今日新增' if latest['date'] == today.isoformat() else '最近一期新增'

    def stat(key, cls, ic, label, n):
        return (f'<div class="stat {cls}" data-stat="{key}"><div class="stat-l">{icon(ic)}<span class="stat-lt">{label}</span></div>'
                f'<div class="stat-n"><span class="stat-v">{n}</span><span class="stat-u">則</span></div></div>')
    return (
        '<header class="hero">' + nav() +
        '<div class="wrap hero-body"><div>'
        f'<div class="hero-brand"><span class="logo" aria-hidden="true">!</span><b>{esc(SITE["name"])}</b></div>'
        f'<h1>{esc(SITE["headline"])}</h1><p class="sub">{esc(SITE["sub"])}</p>'
        '<div class="trust">'
        f'<span>{icon("bell")}每日更新</span><span>{icon("shield")}政府官方來源</span>'
        f'<span>{icon("calendar")}最後更新 {fmt(latest["date"], True)}</span></div></div>'
        f'<div class="stats" data-latest="{latest["date"]}" data-soon="{SOON_DAYS}" aria-label="資訊統計">'
        + stat('new', 'is-new', 'bell', new_label, len(latest['items']))
        + stat('soon', 'is-urgent', 'alert', f'{SOON_DAYS} 天內截止', soon)
        + stat('live', 'is-live', 'calendar-check', '即將上路', live)
        + '</div></div></header>')


def page(title, desc, path, body, og_type='website', top=None):
    url = SITE['url'] + path
    full = title if title == SITE['name'] else f'{title}｜{SITE["name"]}'
    head = top if top is not None else f'<header class="page-top">{nav()}</header>'
    return f'''<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0B1120">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE['name'])}" href="/feed.xml">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='16' fill='%23FFAA45'/%3E%3Ctext x='32' y='46' font-size='40' text-anchor='middle' fill='%231a1206' font-family='sans-serif' font-weight='800'%3E!%3C/text%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Noto+Sans+TC:wght@400;500;600;700;800&display=swap">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(full)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:locale" content="zh_TW">
<style>{CSS}</style>
</head>
<body>
{head}
<main class="wrap">
{body}
</main>
<footer><div class="wrap">
<p><strong>本站資訊僅供參考</strong>，以政府機關公告原文為準；資格、金額、期限請點官方來源確認。</p>
<p>需要算錢？<a href="{SITE['calc']}/">勞基法・勞健保試算小幫手</a>（加班費、特休、請假扣薪、勞健保、資遣費）</p>
<p><a href="/archive/">所有期數</a>・<a href="/feed.xml">RSS 訂閱</a></p>
</div></footer>
<script>{JS}</script>
</body>
</html>
'''


def status_chip(it):
    """資訊卡片上方的狀態（有截止日看截止，否則看上路日）。文字由 JS 依今天日期更新。"""
    if it.get('deadline'):
        return (f'<span class="status" data-deadline="{it["deadline"]}">{icon("clock")}'
                f'<span class="st-t">{fmt(it["deadline"], short=True)} 截止</span></span>')
    if it.get('effective'):
        return (f'<span class="status" data-effective="{it["effective"]}">{icon("calendar-check")}'
                f'<span class="st-t">{fmt(it["effective"], short=True)} 上路</span></span>')
    return ''


def dates_row(it):
    out = []
    if it.get('start'):
        out.append(f'<span>{icon("calendar")}{fmt(it["start"], True, True)} 開始{"受理" if it.get("deadline") else ""}</span>')
    if it.get('deadline'):
        out.append(f'<span>{icon("calendar")}{fmt(it["deadline"], True, True)} 截止</span>')
    if it.get('effective'):
        out.append(f'<span>{icon("calendar-check")}{fmt(it["effective"], True, True)} 上路</span>')
    return f'<div class="dates">{"".join(out)}</div>' if out else ''


def item_html(it):
    parts = [f'<article class="item" id="{it["id"]}" data-cat="{esc(it["cat"])}" data-date="{it["date"]}" style="{cvar(it["cat"])}">',
             f'<div class="item-top"><span class="tag">{esc(it["cat"])}</span>{status_chip(it)}</div>',
             f'<h3 class="item-title">{esc(it["title"])}</h3>']
    if it.get('kpi'):
        parts.append(f'<div class="kpi"><span class="kpi-v">{esc(it["kpi"]["v"])}</span><span class="kpi-l">{esc(it["kpi"]["l"])}</span></div>')
    parts.append(f'<p class="item-sum">{esc(it["summary"])}</p>')
    facts = ''
    if it.get('who'):
        facts += f'<div class="fact"><dt>{icon("users")}資格</dt><dd>{esc(it["who"])}</dd></div>'
    if it.get('todo'):
        facts += f'<div class="fact"><dt>{icon("check")}要做的事</dt><dd>{esc(it["todo"])}</dd></div>'
    if facts:
        parts.append(f'<dl class="facts">{facts}</dl>')
    parts.append(dates_row(it))
    links = ''.join(f'<a href="{esc(l["u"])}" rel="noopener" target="_blank">{esc(l["t"])}{icon("external")}'
                    f'<span class="sr">（另開新視窗）</span></a>' for l in it['links'])
    parts.append(f'<div class="sources"><span class="src-h">{icon("shield")}官方來源</span>{links}</div></article>')
    return ''.join(parts)


def issue_html(p, link=True):
    h = f'<a href="/p/{p["date"]}/">{esc(p["title"])}</a>' if link else esc(p['title'])
    tag = 'h2' if link else 'h1'
    return (f'<section class="issue"><div class="issue-head">'
            f'<time class="issue-date" datetime="{p["date"]}">{icon("calendar")}{fmt(p["date"], True)}・{len(p["items"])} 則</time>'
            f'<{tag} class="issue-title">{h}</{tag}></div>'
            f'<div class="grid">{"".join(item_html(it) for it in p["items"])}</div></section>')


def countdown_html(posts, today):
    rows = upcoming_rows(posts, today)[:12]
    if not rows:
        return ''
    cards = []
    for when, kind, it in rows:
        n = (d(when) - today).days
        urgent = kind == 'deadline' and n <= 7
        st_icon = 'alert' if kind == 'deadline' else 'calendar-check'
        st_text = ('即將截止' if urgent else '截止倒數') if kind == 'deadline' else '即將上路'
        st_cls = ' is-urgent' if urgent else (' is-live' if kind == 'effective' else '')
        cards.append(
            f'<a class="cd{" is-urgent" if urgent else ""}" data-kind="{kind}" data-when="{when}" style="{cvar(it["cat"])}" '
            f'href="/p/{it["date"]}/#{it["id"]}">'
            f'<div class="cd-head"><span class="tag">{esc(it["cat"])}</span>'
            f'<span class="status{st_cls}">{icon(st_icon)}<span class="st-t">{st_text}</span></span></div>'
            f'<div class="cd-num"><span class="cd-n">{n}</span><span class="cd-u">{"天後截止" if kind == "deadline" else "天後上路"}</span></div>'
            f'<div class="cd-title">{esc(it["title"])}</div>'
            f'<div class="cd-foot"><span>{icon("calendar")}{fmt(when, True, True)}{"截止" if kind == "deadline" else "上路"}</span>'
            f'<span class="cd-more">詳情{icon("chevron-right")}</span></div></a>')
    return ('<section class="section" id="countdown" aria-labelledby="cd-h"><div class="sec-head"><div>'
            f'<h2 class="sec-title" id="cd-h">{icon("clock")}快到期・快上路</h2>'
            '<p class="sec-desc">依截止日、上路日排序，天數每天自動更新</p></div>'
            f'<div class="cd-ctrl"><button class="icon-btn" type="button" data-cd="prev" aria-label="上一組">{icon("chevron-left")}</button>'
            f'<button class="icon-btn" type="button" data-cd="next" aria-label="下一組">{icon("chevron-right")}</button></div></div>'
            f'<div class="cd-track">{"".join(cards)}</div></section>')


def filters_html(posts):
    used = [c for c in CATS if any(it['cat'] == c for p in posts for it in p['items'])]
    btns = '<button class="pill" type="button" data-cat="all" aria-pressed="true">全部</button>' + ''.join(
        f'<button class="pill" type="button" data-cat="{esc(c)}" aria-pressed="false" style="{cvar(c)}"><i aria-hidden="true"></i>{esc(c)}</button>'
        for c in used)
    return f'<div class="filters" role="group" aria-label="依分類篩選">{btns}</div>'


def rss(posts):
    def rfc(s):
        x = d(s)
        return dt.datetime(x.year, x.month, x.day, 8, 0, tzinfo=dt.timezone(dt.timedelta(hours=8))).strftime('%a, %d %b %Y %H:%M:%S %z')
    items = ''
    for p in posts[:20]:
        desc = ''.join(f'<p><b>{esc(it["title"])}</b><br>{esc(it["summary"])}</p>' for it in p['items'])
        items += (f'<item><title>{esc(p["title"])}</title><link>{SITE["url"]}/p/{p["date"]}/</link>'
                  f'<guid>{SITE["url"]}/p/{p["date"]}/</guid><pubDate>{rfc(p["date"])}</pubDate>'
                  f'<description>{esc(desc)}</description></item>')
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{esc(SITE["name"])}</title>'
            f'<link>{SITE["url"]}/</link><description>{esc(SITE["tagline"])}</description><language>zh-TW</language>'
            f'{items}</channel></rss>\n')


def write(rel, text):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def main():
    posts = load_posts()
    today = dt.date.today()
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    latest = posts[0]
    home = countdown_html(posts, today)
    home += ('<section class="section" aria-labelledby="latest-h"><div class="sec-head"><div>'
             f'<h2 class="sec-title" id="latest-h">{icon("bell")}最新資訊</h2>'
             '<p class="sec-desc">每則一兩句話講重點，詳細內容請點官方來源</p></div></div>'
             + filters_html(posts[:LIMIT_HOME]) + ''.join(issue_html(p) for p in posts[:LIMIT_HOME]) + '</section>')
    if len(posts) > LIMIT_HOME:
        home += f'<a class="more" href="/archive/">看更早的資訊{icon("chevron-right")}</a>'
    write('index.html', page(SITE['name'], f'{SITE["tagline"]}。最新：{latest["title"]}', '/', home,
                             top=hero(posts, today)))

    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        pager = '<nav class="pager" aria-label="上一期、下一期">' + (
            f'<a href="/p/{older["date"]}/">{icon("chevron-left")}{fmt(older["date"])}</a>' if older else '<span></span>') + (
            f'<a href="/p/{newer["date"]}/">{fmt(newer["date"])}{icon("chevron-right")}</a>' if newer else '<span></span>') + '</nav>'
        desc = '；'.join(it['title'] for it in p['items'])[:150]
        write(f'p/{p["date"]}/index.html', page(f'{fmt(p["date"])} {p["title"]}', desc, f'/p/{p["date"]}/',
                                                '<div class="section">' + issue_html(p, link=False) + pager + '</div>', 'article'))

    lis = ''.join(f'<li><a href="/p/{p["date"]}/"><span><time>{fmt(p["date"], True)}・{len(p["items"])} 則</time>'
                  f'<strong>{esc(p["title"])}</strong></span>{icon("chevron-right")}</a></li>' for p in posts)
    write('archive/index.html', page('所有期數', f'{SITE["name"]}所有期數列表', '/archive/',
                                     f'<section class="section"><div class="sec-head"><h1 class="sec-title">{icon("archive")}所有期數</h1></div>'
                                     f'<ul class="archive">{lis}</ul></section>'))
    write('404.html', page('找不到這一頁', '找不到這一頁', '/404',
                           f'<section class="section"><h1 class="sec-title">{icon("alert")}找不到這一頁</h1>'
                           f'<p class="empty">網址可能打錯了，或這一頁已經移除。</p><a class="more" href="/">回首頁看最新資訊{icon("chevron-right")}</a></section>'))
    write('feed.xml', rss(posts))
    urls = [('/', latest['date']), ('/archive/', latest['date'])] + [(f'/p/{p["date"]}/', p['date']) for p in posts]
    write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + ''.join(f'<url><loc>{SITE["url"]}{u}</loc><lastmod>{m}</lastmod></url>' for u, m in urls) + '</urlset>\n')
    write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {SITE["url"]}/sitemap.xml\n')
    static = os.path.join(ROOT, 'static')
    if os.path.isdir(static):
        for name in os.listdir(static):
            shutil.copy(os.path.join(static, name), os.path.join(OUT, name))
    n = sum(len(p['items']) for p in posts)
    print(f'OK：{len(posts)} 期、{n} 則 → upload/')


if __name__ == '__main__':
    main()
