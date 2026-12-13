"""產生「別漏了」靜態網站：讀 posts/*.json，輸出到 upload/。
用法：python build.py
"""
import datetime as dt
import html
import io
import json
import os
import shutil

TZ = dt.timezone(dt.timedelta(hours=8))

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'upload')
SITE = {
    'name': '別漏了',
    'tagline': '重要但容易漏掉的生活資訊，一則一分鐘看完',
    'headline': '重要的生活資訊，不再錯過。',
    'sub': '每天花一分鐘，掌握與你有關的生活權益。',
    'url': 'https://tw-dont-miss.pages.dev',
    'calc': 'https://tw-overtime-calc.pages.dev',
    'home_title': '別漏了｜補助截止、新制生效，重要生活資訊每天整理',
    'og': '/og.png',
    'logo': '/logo.png',
}
CATS = ['補助', '勞工', '勞保', '長照', '發票', '稅務', '健保', '詐騙', '交通', '其他']
ACTS = ['申請', '領獎', '登記', '繳費', '報名']  # 截止日要「做」的事（選填）
WEEK = '一二三四五六日'
LIMIT_HOME = 7  # 首頁顯示最近幾期（每天一期＝一週）
SOON_DAYS = 30  # 首頁摘要「30 天內截止」
URGENT_DAYS = 7

# 分類顏色：低飽和，只用在分類前的小圓點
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
            if it.get('act'):
                assert it['act'] in ACTS and it.get('deadline'), f'{name} 第 {i} 則 act 要是 {ACTS} 之一，且要有 deadline'
            for l in it['links']:
                assert l['u'].startswith('https://'), f'{name} 第 {i} 則連結要 https'
            it['id'] = f'{p["date"]}-{i}'
            it['date'] = p['date']
        posts.append(p)
    posts.sort(key=lambda p: p['date'], reverse=True)
    return posts


# ---------- Icons（Lucide，ISC License） ----------
_ICON = {
    'calendar': '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
    'calendar-check': '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/><path d="m9 16 2 2 4-4"/>',
    'clock': '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    'external': '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    'shield': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    'chevron-right': '<path d="m9 18 6-6-6-6"/>',
    'chevron-left': '<path d="m15 18-6-6 6-6"/>',
    'alert': '<circle cx="12" cy="12" r="10"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
    'moon': '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
    'sun': '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>',
    'type': '<path d="M4 7V4h16v3"/><path d="M9 20h6"/><path d="M12 4v16"/>',
    'history': '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
}


def icon(name, cls='i'):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{_ICON[name]}</svg>')


CSS = """
:root{
  color-scheme:light;
  --bg:#F8F7F4;--card:#FFFFFF;--hero:#FFF2DF;--soft:#F3F1EC;--primary:#E98B36;--primary-text:#9A4F0E;
  --text:#292D32;--muted:#62676D;--border:#E5E2DC;--border-strong:#CFCAC1;
  --urgent:#C43E3E;--urgent-bg:#FCF2F0;--success:#367B59;--success-bg:#EFF7F2;--highlight:#FFF7EA;
  --cat-subsidy:#4E8B6A;--cat-labor:#4F78A8;--cat-li:#7A6CA6;--cat-ltc:#3F8A84;--cat-invoice:#B07D2A;
  --cat-tax:#B36A3A;--cat-nhi:#AE5C7C;--cat-scam:#C43E3E;--cat-traffic:#7B6AA6;--cat-other:#8A8E93;
  --radius:16px;--gap:1rem;--pad:1.375rem;--section:2.5rem;
  --shadow:0 1px 2px rgba(41,45,50,.04),0 4px 14px rgba(41,45,50,.05);
  --shadow-hover:0 2px 4px rgba(41,45,50,.05),0 10px 24px rgba(41,45,50,.08);
  --dur:180ms;--ease:ease-out;
  --font:"Noto Sans TC","PingFang TC","Microsoft JhengHei",system-ui,-apple-system,"Segoe UI",sans-serif;
}
html[data-theme=dark]{
  color-scheme:dark;
  --bg:#1D1F22;--card:#26292D;--hero:#2B2722;--soft:#2F3236;--primary:#F0A35C;--primary-text:#F4B678;
  --text:#F2F0EC;--muted:#B9B5AE;--border:#3A3E43;--border-strong:#50555B;
  --urgent:#F28B82;--urgent-bg:#3D2A29;--success:#8CCBA6;--success-bg:#263A2F;--highlight:#332D25;
  --cat-subsidy:#8CCBA6;--cat-labor:#93B4DB;--cat-li:#B7ABDB;--cat-ltc:#86C9C3;--cat-invoice:#E2BC74;
  --cat-tax:#E3A57B;--cat-nhi:#E0A0B9;--cat-scam:#F28B82;--cat-traffic:#B9AADD;--cat-other:#B9B5AE;
  --shadow:0 1px 2px rgba(0,0,0,.2);--shadow-hover:0 6px 18px rgba(0,0,0,.3);
}
html{font-size:100%;-webkit-text-size-adjust:100%;scroll-padding-top:5rem}
html[data-fs="2"]{font-size:112.5%}
html[data-fs="3"]{font-size:125%}
*,*::before,*::after{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--font);font-size:1.0625rem;line-height:1.75;overflow-x:hidden}
a{color:inherit}
:focus-visible{outline:3px solid var(--primary-text);outline-offset:3px;border-radius:6px}
.i{width:1.1em;height:1.1em;flex:0 0 auto;vertical-align:-.15em}
.wrap{width:calc(100% - 2rem);max-width:1200px;margin:0 auto}
@media (min-width:1280px){.wrap{width:min(1200px,75vw)}}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip{position:absolute;left:1rem;top:-4rem;background:var(--card);color:var(--text);padding:.6rem 1rem;border-radius:10px;border:2px solid var(--primary-text);z-index:10}
.skip:focus{top:1rem}

/* 導覽列 */
.nav .wrap{display:flex;align-items:center;justify-content:space-between;gap:.75rem;min-height:4.25rem;flex-wrap:wrap}
.brand{display:inline-flex;align-items:center;gap:.6rem;min-height:44px;text-decoration:none}
.logo{width:2.25rem;height:2.25rem;border-radius:.7rem;background:var(--primary);color:#292D32;display:grid;place-items:center;font-weight:900;font-size:1.35rem;line-height:1}
.brand b{font-size:1.35rem;font-weight:700;letter-spacing:.04em}
.tools{display:flex;flex-wrap:wrap;gap:.4rem}
.tool{display:inline-flex;align-items:center;gap:.4rem;min-height:44px;min-width:44px;padding:0 .85rem;border-radius:12px;border:1px solid var(--border);background:var(--card);color:var(--text);font:500 .9375rem/1 var(--font);cursor:pointer;text-decoration:none;transition:border-color var(--dur) var(--ease),background var(--dur) var(--ease)}
.tool:hover{border-color:var(--border-strong);background:var(--soft)}
.page-top{border-bottom:1px solid var(--border);background:var(--card)}

/* 首頁標頭 */
.hero{background:var(--hero);border-bottom:1px solid var(--border)}
.hero .brand{visibility:hidden}
.hero-body{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:2.5rem;align-items:center;padding:.5rem 0 3rem}
.hero-brand{display:flex;align-items:center;gap:.9rem;margin-bottom:1rem}
.hero-brand .logo{width:3.25rem;height:3.25rem;border-radius:1rem;font-size:2rem}
.hero-brand b{font-size:2.125rem;font-weight:900;letter-spacing:.06em;line-height:1.2}
.hero h1{font-size:1.875rem;font-weight:700;line-height:1.45;margin:0 0 .4rem}
.hero .sub{margin:0;font-size:1.125rem;color:var(--text)}
.trust{list-style:none;padding:0;margin:1.25rem 0 0;display:flex;flex-wrap:wrap;gap:.5rem 1.25rem;font-size:.9375rem;color:var(--muted)}
.trust li{display:inline-flex;align-items:center;gap:.4rem}
.trust .i{color:var(--primary-text)}
.today{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:1.25rem 1.375rem;box-shadow:var(--shadow)}
.today h2{font-size:1.125rem;font-weight:700;margin:0 0 .5rem;display:flex;align-items:center;gap:.5rem}
.today h2 .i{color:var(--primary-text)}
.today ul{list-style:none;padding:0;margin:0}
.today li{padding:.55rem 0;border-top:1px solid var(--border);display:flex;align-items:baseline;gap:.5rem}
.today li:first-child{border-top:0}
.today strong{font-size:1.25rem}
.today .is-urgent strong{color:var(--urgent)}
.today a{display:inline-flex;align-items:center;gap:.25rem;margin-top:.75rem;min-height:44px;font-weight:700;color:var(--primary-text);text-underline-offset:4px}

/* 區塊 */
main{padding-bottom:var(--section)}
.section{margin-top:var(--section)}
.sec-head{display:flex;align-items:flex-end;justify-content:space-between;gap:1rem;margin-bottom:1rem;flex-wrap:wrap}
.sec-title{font-size:1.5rem;font-weight:700;line-height:1.4;margin:0}
.sec-desc{margin:.25rem 0 0;color:var(--muted);font-size:1rem}

/* 這些日期別忘了 */
.cd-ctrl{display:flex;align-items:center;gap:.5rem}
.cd-hint{font-size:.9375rem;color:var(--muted);margin-right:.25rem}
.arrow{width:44px;height:44px;display:grid;place-items:center;border-radius:50%;border:1px solid var(--border-strong);background:var(--card);color:var(--text);cursor:pointer;transition:background var(--dur) var(--ease)}
.arrow:hover{background:var(--soft)}
.arrow:disabled{opacity:.4;cursor:default}
.arrow .i{width:1.25rem;height:1.25rem}
.cd-track{position:relative;display:grid;grid-auto-flow:column;grid-auto-columns:max(13.5rem,calc((100% - 3 * var(--gap)) / 4));gap:var(--gap);overflow-x:auto;scroll-snap-type:x mandatory;padding:.25rem .125rem .75rem;margin:-.25rem -.125rem 0;scrollbar-width:thin}
.cd{scroll-snap-align:start;position:relative;display:flex;flex-direction:column;gap:.6rem;min-width:0;background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:1.25rem;box-shadow:var(--shadow);text-decoration:none;transition:border-color var(--dur) var(--ease),box-shadow var(--dur) var(--ease),transform var(--dur) var(--ease)}
.cd:hover{border-color:var(--border-strong);box-shadow:var(--shadow-hover);transform:translateY(-2px)}
.cd-title{font-size:1.125rem;font-weight:700;line-height:1.5;margin:0}
.cd-days{margin:0;font-size:1rem;font-weight:500;padding:.45rem .7rem;border-radius:10px;background:var(--soft)}
.cd-days .i{margin-right:.35rem}
.cd-days strong{font-size:1.375rem;line-height:1.2}
.cd-days.is-urgent{color:var(--urgent);background:var(--urgent-bg)}
.cd-days.is-live{color:var(--success);background:var(--success-bg)}
.cd-date{margin:0;font-size:.9375rem;color:var(--muted);display:flex;align-items:center;gap:.4rem}
.cd-btn{margin-top:auto;padding-top:.6rem;border-top:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;gap:.5rem;min-height:44px;font-weight:700;color:var(--primary-text)}

/* 分類 */
.cat{display:inline-flex;align-items:center;gap:.45rem;font-size:.875rem;font-weight:500;color:var(--muted)}
.cat::before{content:"";width:.6rem;height:.6rem;border-radius:50%;background:var(--c)}

/* 篩選 */
.filter-bar{position:sticky;top:0;z-index:5;background:var(--bg);padding:.75rem 1rem;margin:0 -1rem .5rem;border-bottom:1px solid transparent}
.filter-bar.is-stuck{border-bottom-color:var(--border)}
.filter-l{font-size:.9375rem;color:var(--muted);margin:0 0 .4rem}
.filters{display:flex;gap:.5rem;overflow-x:auto;padding-bottom:.25rem;scrollbar-width:thin}
.pill{flex:0 0 auto;display:inline-flex;align-items:center;gap:.5rem;min-height:44px;padding:0 1.1rem;border-radius:999px;border:1px solid var(--border-strong);background:var(--card);color:var(--text);font:500 1rem/1 var(--font);cursor:pointer;transition:background var(--dur) var(--ease),border-color var(--dur) var(--ease)}
.pill i{width:.6rem;height:.6rem;border-radius:50%;background:var(--c,var(--muted))}
.pill:hover{background:var(--soft)}
.pill[aria-pressed=true]{background:var(--text);border-color:var(--text);color:var(--bg)}
.pill[aria-pressed=true]::after{content:"✓";font-size:.9em}

/* 每天的消息 */
.issue{margin-top:2rem}
.issue:first-of-type{margin-top:.75rem}
.issue-head{margin-bottom:1rem}
.issue-date{display:block;font-size:.9375rem;font-weight:500;color:var(--primary-text)}
.issue-title{font-size:1.25rem;font-weight:700;line-height:1.5;margin:.15rem 0 0}
.issue-title a{text-decoration:none}
.issue-title a:hover{text-decoration:underline;text-underline-offset:4px}
h1.issue-title{font-size:1.75rem}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.25rem;align-items:stretch}

/* 消息卡片 */
.item{position:relative;display:flex;flex-direction:column;gap:.75rem;min-width:0;background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:var(--pad);box-shadow:var(--shadow);transition:border-color var(--dur) var(--ease),box-shadow var(--dur) var(--ease)}
.item:hover{border-color:var(--border-strong);box-shadow:var(--shadow-hover)}
.item:target{border-color:var(--primary);box-shadow:0 0 0 3px color-mix(in srgb,var(--primary) 30%,transparent)}
.item-meta{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.4rem .75rem}
.status{display:inline-flex;align-items:center;gap:.35rem;font-size:.9375rem;font-weight:500;color:var(--muted)}
.status.is-urgent{color:var(--urgent);background:var(--urgent-bg);padding:.2rem .6rem;border-radius:8px;font-weight:700}
.status.is-live{color:var(--success)}
.status.is-past{color:var(--muted)}
.item-title{font-size:1.25rem;font-weight:700;line-height:1.5;margin:0}
.item-title a{text-decoration:none}
.item-title a:hover{text-decoration:underline;text-underline-offset:4px;text-decoration-color:var(--primary)}
h1.item-title{font-size:1.75rem}
.crumbs ol{list-style:none;padding:0;margin:1.25rem 0 0;display:flex;flex-wrap:wrap;gap:.25rem .5rem;font-size:.9375rem;color:var(--muted)}
.crumbs li+li::before{content:"›";margin-right:.5rem}
.crumbs a{color:var(--text);text-underline-offset:3px;display:inline-block;min-height:44px;line-height:44px}
.crumbs [aria-current]{line-height:44px}
.single{max-width:760px}
.related{list-style:none;padding:0;margin:0;display:grid;gap:.75rem}
.related a{display:flex;align-items:center;justify-content:space-between;gap:1rem;min-height:44px;background:var(--card);border:1px solid var(--border);border-radius:12px;padding:.85rem 1.1rem;text-decoration:none}
.related a:hover{border-color:var(--border-strong)}
.related small{display:block;color:var(--muted);font-size:.875rem}
footer nav a{display:inline-block;margin-right:.6rem}
.kpi{margin:0;padding:.6rem .85rem;border-left:4px solid var(--primary);background:var(--highlight);border-radius:0 10px 10px 0;font-size:1rem}
.kpi strong{font-size:1.25rem;margin-right:.35rem}
.kpi span{color:var(--muted)}
.item-sum{margin:0}
.facts{margin:0;display:grid;gap:.4rem;font-size:1rem}
.fact{display:grid;grid-template-columns:auto minmax(0,1fr);gap:.1rem .6rem}
.fact dt{font-weight:700;white-space:nowrap}
.fact dd{margin:0}
.dates{margin:0;padding:0;list-style:none;display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;font-size:.9375rem;color:var(--muted)}
.dates li{display:inline-flex;align-items:center;gap:.4rem}
.sources{margin-top:auto;padding-top:.75rem;border-top:1px solid var(--border);font-size:.9375rem}
.src-h{display:flex;align-items:center;gap:.4rem;color:var(--success);font-weight:700;margin-bottom:.15rem}
.sources ul{list-style:none;padding:0;margin:0}
.sources a{display:inline-flex;align-items:center;gap:.35rem;min-height:44px;color:var(--text);text-decoration:underline;text-decoration-color:var(--border-strong);text-underline-offset:4px}
.sources a:hover{color:var(--primary-text);text-decoration-color:currentColor}

/* 其他 */
.more,.pager a{display:inline-flex;align-items:center;gap:.4rem;min-height:48px;padding:0 1.25rem;border-radius:12px;border:1px solid var(--border-strong);background:var(--card);font-weight:700;text-decoration:none}
.more{margin:2rem auto 0;display:flex;width:max-content}
.more:hover,.pager a:hover{background:var(--soft)}
.pager{display:flex;justify-content:space-between;gap:.75rem;margin-top:2rem;flex-wrap:wrap}
.archive{list-style:none;padding:0;margin:0;display:grid;gap:.75rem}
.archive a{display:flex;align-items:center;justify-content:space-between;gap:1rem;background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:1.1rem 1.25rem;text-decoration:none;box-shadow:var(--shadow)}
.archive a:hover{border-color:var(--border-strong)}
.archive time{display:block;font-size:.9375rem;color:var(--primary-text);font-weight:500}
.archive strong{font-size:1.125rem}
.empty{color:var(--muted)}
footer{border-top:1px solid var(--border);padding:1.75rem 0 2.5rem;color:var(--muted);font-size:.9375rem;background:var(--card)}
footer p{margin:.4rem 0}
footer a{color:var(--text);text-underline-offset:3px}
.hidden{display:none!important}
.fade-in{animation:fade var(--dur) var(--ease)}
@keyframes fade{from{opacity:0}to{opacity:1}}

/* 響應式 */
@media (max-width:1023px){
  .hero-body{grid-template-columns:1fr;gap:1.5rem}
  .cd-track{grid-auto-columns:max(15.5rem,calc((100% - var(--gap)) / 2))}
}
@media (max-width:759px){
  .grid{grid-template-columns:1fr}
}
@media (max-width:639px){
  :root{--section:2rem;--pad:1.125rem}
  .hero-body{padding:0 0 2rem}
  .hero-brand b{font-size:1.875rem}
  .hero-brand .logo{width:2.75rem;height:2.75rem;font-size:1.6rem}
  .hero h1{font-size:1.625rem}
  .hero .sub{font-size:1.0625rem}
  .sec-title{font-size:1.375rem}
  .cd-track{grid-auto-columns:min(85%,22rem)}
  .tool{padding:0 .7rem}
}
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{transition:none!important;animation:none!important;scroll-behavior:auto!important}
}
"""

HEAD_JS = ("try{var s=localStorage,h=document.documentElement;"
           "if(s.getItem('dm-theme')==='dark')h.setAttribute('data-theme','dark');"
           "var f=s.getItem('dm-fs');if(f==='2'||f==='3')h.setAttribute('data-fs',f);}catch(e){}")

JS = """
(function(){
  var DAY=864e5, now=new Date(); var today=new Date(now.getFullYear(),now.getMonth(),now.getDate());
  function days(s){var p=s.split('-');return Math.round((new Date(+p[0],p[1]-1,+p[2])-today)/DAY);}
  function iso(x){return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0');}
  var URGENT=7;
  /* 剩幾天的白話說法（日期計算不變） */
  function phrase(kind,n,act,started){
    if(kind==='deadline'){
      if(n<0)return{t:'已經截止',c:'is-past'};
      if(n===0)return{t:'今天是最後一天'+(act&&started?'可以'+act:''),c:'is-urgent'};
      if(act&&started)return{t:(n<=URGENT?'只剩 ':'還有 ')+'<strong>'+n+'</strong> 天可以'+act,c:n<=URGENT?'is-urgent':''};
      return{t:'還有 <strong>'+n+'</strong> 天截止',c:n<=URGENT?'is-urgent':''};
    }
    if(n<=0)return{t:'已經生效',c:'is-live'};
    return{t:'還有 <strong>'+n+'</strong> 天生效',c:'is-live'};
  }
  function apply(el){
    var kind=el.getAttribute('data-kind'), n=days(el.getAttribute('data-when')), act=el.getAttribute('data-act');
    var st=el.getAttribute('data-start'), started=!st||days(st)<=0;
    var r=phrase(kind,n,act,started), t=el.querySelector('.ph');
    if(t)t.innerHTML=r.t;
    el.classList.remove('is-urgent','is-live','is-past'); if(r.c)el.classList.add(r.c);
    return n;
  }
  document.querySelectorAll('.status[data-when]').forEach(apply);
  document.querySelectorAll('.cd').forEach(function(c){
    var d=c.querySelector('.cd-days'), n=apply(d), kind=d.getAttribute('data-kind');
    if((kind==='deadline'&&n<0)||(kind==='effective'&&n<=0))c.classList.add('hidden');
  });
  var sec=document.getElementById('dates');
  if(sec&&!sec.querySelector('.cd:not(.hidden)'))sec.classList.add('hidden');
  /* 今日摘要（依資料計算） */
  var box=document.querySelector('.today');
  if(box){
    var t=iso(today), latest=box.getAttribute('data-latest'), soonMax=+box.getAttribute('data-soon');
    var isToday=latest===t;
    box.querySelector('[data-k=new-l]').textContent=isToday?'今天新增':'最近一期（'+box.getAttribute('data-latest-label')+'）新增';
    box.querySelector('[data-k=new]').textContent=document.querySelectorAll('.item[data-date="'+latest+'"]').length;
    var soon=0, live=0;
    document.querySelectorAll('.cd .cd-days').forEach(function(x){var n=days(x.getAttribute('data-when'));
      if(x.getAttribute('data-kind')==='deadline'){if(n>=0&&n<=soonMax)soon++;}else if(n>0)live++;});
    box.querySelector('[data-k=soon]').textContent=soon;
    box.querySelector('[data-k=live]').textContent=live;
  }
  /* 左右切換 */
  var track=document.querySelector('.cd-track'), prev=document.querySelector('[data-cd=prev]'), next=document.querySelector('[data-cd=next]');
  function upd(){if(!track||!prev)return;var max=track.scrollWidth-track.clientWidth-2;
    prev.disabled=track.scrollLeft<=2; next.disabled=track.scrollLeft>=max;
    document.querySelector('.cd-ctrl').classList.toggle('hidden',max<=0);}
  if(track&&prev){
    function go(dir){
      var max=track.scrollWidth-track.clientWidth, target=Math.max(0,Math.min(max,track.scrollLeft+dir*track.clientWidth));
      var smooth=!window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      track.scrollTo({left:target,behavior:smooth?'smooth':'auto'});
      setTimeout(function(){ if(Math.abs(track.scrollLeft-target)>40)track.scrollLeft=target; upd(); },450);
    }
    prev.addEventListener('click',function(){go(-1);});
    next.addEventListener('click',function(){go(1);});
    track.addEventListener('scroll',upd,{passive:true});
    window.addEventListener('resize',upd); upd();
  }
  /* 分類篩選 */
  var btns=document.querySelectorAll('.pill'), live=document.getElementById('filter-status');
  btns.forEach(function(b){b.addEventListener('click',function(){
    var c=b.getAttribute('data-cat'), shown=0;
    btns.forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
    document.querySelectorAll('.item').forEach(function(it){
      var show=c==='all'||it.getAttribute('data-cat')===c; if(show)shown++;
      it.classList.toggle('hidden',!show); it.classList.remove('fade-in');
      if(show){void it.offsetWidth; it.classList.add('fade-in');}
    });
    document.querySelectorAll('.issue').forEach(function(s){s.classList.toggle('hidden',!s.querySelector('.item:not(.hidden)'));});
    if(live)live.textContent=(c==='all'?'顯示全部':'只顯示「'+c+'」')+'，共 '+shown+' 則';
  });});
  var bar=document.querySelector('.filter-bar');
  if(bar&&'IntersectionObserver' in window){var s=document.createElement('div');bar.parentNode.insertBefore(s,bar);
    new IntersectionObserver(function(e){bar.classList.toggle('is-stuck',!e[0].isIntersecting);}).observe(s);}
  /* 字級與深色模式（使用者自選，記在這台裝置） */
  var h=document.documentElement, FS=['標準','大','特大'];
  function fsLabel(){var f=+(h.getAttribute('data-fs')||1);document.querySelectorAll('[data-tool=fs]').forEach(function(b){
    b.querySelector('.t').textContent='字級：'+FS[f-1]; b.setAttribute('aria-label','文字大小：'+FS[f-1]+'，按一下換大小');});}
  function thLabel(){var dark=h.getAttribute('data-theme')==='dark';document.querySelectorAll('[data-tool=theme]').forEach(function(b){
    b.querySelector('.t').textContent=dark?'淺色':'深色'; b.setAttribute('aria-pressed',dark?'true':'false');
    b.setAttribute('aria-label','深色模式'); b.querySelector('.i-sun').classList.toggle('hidden',!dark); b.querySelector('.i-moon').classList.toggle('hidden',dark);});}
  document.querySelectorAll('[data-tool=fs]').forEach(function(b){b.addEventListener('click',function(){
    var f=(+(h.getAttribute('data-fs')||1))%3+1; if(f===1)h.removeAttribute('data-fs'); else h.setAttribute('data-fs',f);
    try{localStorage.setItem('dm-fs',String(f));}catch(e){} fsLabel(); upd&&upd();});});
  document.querySelectorAll('[data-tool=theme]').forEach(function(b){b.addEventListener('click',function(){
    var dark=h.getAttribute('data-theme')!=='dark'; if(dark)h.setAttribute('data-theme','dark'); else h.removeAttribute('data-theme');
    try{localStorage.setItem('dm-theme',dark?'dark':'light');}catch(e){} thLabel();});});
  fsLabel(); thLabel();
})();
"""


def cvar(cat):
    return f'--c:var(--cat-{CAT_VAR.get(cat, "other")})'


def nav():
    return ('<nav class="nav" aria-label="主要選單"><div class="wrap">'
            f'<a class="brand" href="/"><span class="logo" aria-hidden="true">!</span><b>{esc(SITE["name"])}</b><span class="sr">回首頁</span></a>'
            '<div class="tools">'
            f'<button class="tool" type="button" data-tool="fs" aria-label="文字大小：標準，按一下換大小">{icon("type")}<span class="t">字級：標準</span></button>'
            f'<button class="tool" type="button" data-tool="theme" aria-pressed="false" aria-label="深色模式">{icon("moon", "i i-moon")}{icon("sun", "i i-sun hidden")}<span class="t">深色</span></button>'
            f'<a class="tool" href="/archive/">{icon("history")}<span>歷史消息</span></a>'
            '</div></div></nav>')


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


def phrase(kind, n, act, started):
    """沒有 JavaScript 時顯示的白話說法（JS 會依今天日期重算，邏輯相同）。"""
    if kind == 'deadline':
        if n < 0:
            return '已經截止'
        if n == 0:
            return '今天是最後一天' + (f'可以{act}' if act and started else '')
        if act and started:
            return f'{"只剩" if n <= URGENT_DAYS else "還有"} <strong>{n}</strong> 天可以{act}'
        return f'還有 <strong>{n}</strong> 天截止'
    return '已經生效' if n <= 0 else f'還有 <strong>{n}</strong> 天生效'


def when_attrs(kind, when, it):
    a = f'data-kind="{kind}" data-when="{when}"'
    if kind == 'deadline' and it.get('act'):
        a += f' data-act="{esc(it["act"])}"'
    if kind == 'deadline' and it.get('start'):
        a += f' data-start="{it["start"]}"'
    return a


def hero(posts, today):
    latest = posts[0]
    rows = upcoming_rows(posts, today)
    soon = sum(1 for w, k, _ in rows if k == 'deadline' and (d(w) - today).days <= SOON_DAYS)
    live = sum(1 for w, k, _ in rows if k == 'effective')
    is_today = latest['date'] == today.isoformat()
    new_l = '今天新增' if is_today else f'最近一期（{fmt(latest["date"], short=True)}）新增'
    return (
        '<header class="hero">' + nav() +
        '<div class="wrap hero-body"><div>'
        f'<div class="hero-brand"><span class="logo" aria-hidden="true">!</span><b>{esc(SITE["name"])}</b></div>'
        f'<h1>{esc(SITE["headline"])}</h1><p class="sub">{esc(SITE["sub"])}</p>'
        '<ul class="trust">'
        f'<li>{icon("calendar-check")}每天更新</li><li>{icon("shield")}每則都附政府官方資訊</li>'
        f'<li>{icon("calendar")}最後更新：{fmt(latest["date"], True)}</li></ul></div>'
        f'<section class="today" aria-labelledby="today-h" data-latest="{latest["date"]}" '
        f'data-latest-label="{fmt(latest["date"], short=True)}" data-soon="{SOON_DAYS}">'
        f'<h2 id="today-h">{icon("calendar")}今天的重點</h2><ul>'
        f'<li><span data-k="new-l">{new_l}</span><strong data-k="new">{len(latest["items"])}</strong>則消息</li>'
        f'<li class="is-urgent"><strong data-k="soon">{soon}</strong>件事在 {SOON_DAYS} 天內截止</li>'
        f'<li><strong data-k="live">{live}</strong>項新規定即將生效</li></ul>'
        f'<a href="#dates">先看哪些日期快到了{icon("chevron-right")}</a></section>'
        '</div></header>')


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def breadcrumb_ld(trail):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': n, 'item': SITE['url'] + u} for i, (n, u) in enumerate(trail, 1)]}


def crumbs(trail):
    lis = ''.join(f'<li><a href="{u}">{esc(n)}</a></li>' for n, u in trail[:-1]) + f'<li aria-current="page">{esc(trail[-1][0])}</li>'
    return f'<nav class="crumbs" aria-label="目前位置"><ol>{lis}</ol></nav>'


CAT_LINKS = ''


def page(title, desc, path, body, og_type='website', top=None, ld=None):
    url = SITE['url'] + path
    full = SITE['home_title'] if path == '/' else (title if title == SITE['name'] else f'{title}｜{SITE["name"]}')
    lds = ''.join(jsonld(x) for x in (ld or []))
    head = top if top is not None else f'<header class="page-top">{nav()}</header>'
    return f'''<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#FFF2DF">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE['name'])}" href="/feed.xml">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='16' fill='%23E98B36'/%3E%3Ctext x='32' y='46' font-size='40' text-anchor='middle' fill='%23292D32' font-family='sans-serif' font-weight='900'%3E!%3C/text%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700;900&display=swap">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(full)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:locale" content="zh_TW">
<meta property="og:site_name" content="{esc(SITE['name'])}">
<meta property="og:image" content="{SITE['url']}{SITE['og']}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="別漏了：重要的生活資訊，不再錯過。">
<meta name="twitter:card" content="summary_large_image">
{lds}
<script>{HEAD_JS}</script>
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#main">跳到主要內容</a>
{head}
<main class="wrap" id="main">
{body}
</main>
<footer><div class="wrap">
<p><strong>本站資訊僅供參考</strong>，請以政府機關公告原文為準；資格、金額、日期請點「政府官方資訊」確認。</p>
<p>需要算錢？<a href="{SITE['calc']}/">勞基法・勞健保試算小幫手</a>（加班費、特休、請假扣薪、勞健保、資遣費）</p>
<nav aria-label="依分類看消息"><p>依分類看：{CAT_LINKS}</p></nav>
<p><a href="/archive/">歷史消息</a>・<a href="/feed.xml">RSS 訂閱</a></p>
</div></footer>
<script>{JS}</script>
</body>
</html>
'''


def status_chip(it, today):
    """消息卡片右上的剩餘天數（有截止日看截止，否則看生效日）。"""
    if it.get('deadline'):
        kind, when = 'deadline', it['deadline']
    elif it.get('effective'):
        kind, when = 'effective', it['effective']
    else:
        return ''
    n = (d(when) - today).days
    started = not it.get('start') or d(it['start']) <= today
    ic = 'clock' if kind == 'deadline' else 'calendar-check'
    return (f'<span class="status" {when_attrs(kind, when, it)}>{icon(ic)}'
            f'<span class="ph">{phrase(kind, n, it.get("act"), started)}</span></span>')


def dates_row(it):
    out = []
    if it.get('start'):
        out.append(f'<li>{icon("calendar")}開始受理：{fmt(it["start"], True)}</li>')
    if it.get('deadline'):
        label = f'{it["act"]}截止' if it.get('act') else '截止日期'
        out.append(f'<li>{icon("calendar")}{label}：{fmt(it["deadline"], True)}</li>')
    if it.get('effective'):
        out.append(f'<li>{icon("calendar-check")}生效日期：{fmt(it["effective"], True)}</li>')
    return f'<ul class="dates">{"".join(out)}</ul>' if out else ''


def item_html(it, today, hn='h3', link=True):
    parts = [f'<article class="item" id="{it["id"]}" data-cat="{esc(it["cat"])}" data-date="{it["date"]}" style="{cvar(it["cat"])}">',
             f'<div class="item-meta"><span class="cat"><span class="sr">分類：</span>{esc(it["cat"])}</span>{status_chip(it, today)}</div>',
             (f'<{hn} class="item-title"><a href="/n/{it["id"]}/">{esc(it["title"])}</a></{hn}>' if link
              else f'<{hn} class="item-title">{esc(it["title"])}</{hn}>')]
    if it.get('kpi'):
        parts.append(f'<p class="kpi"><strong>{esc(it["kpi"]["v"])}</strong><span>{esc(it["kpi"]["l"])}</span></p>')
    parts.append(f'<p class="item-sum">{esc(it["summary"])}</p>')
    facts = ''
    if it.get('who'):
        facts += f'<div class="fact"><dt>適用對象</dt><dd>{esc(it["who"])}</dd></div>'
    if it.get('todo'):
        facts += f'<div class="fact"><dt>該做什麼</dt><dd>{esc(it["todo"])}</dd></div>'
    if facts:
        parts.append(f'<dl class="facts">{facts}</dl>')
    parts.append(dates_row(it))
    links = ''.join(f'<li><a href="{esc(l["u"])}" rel="noopener" target="_blank">{esc(l["t"])}{icon("external")}'
                    f'<span class="sr">（另開新視窗）</span></a></li>' for l in it['links'])
    parts.append(f'<div class="sources"><p class="src-h">{icon("shield")}政府官方資訊</p><ul>{links}</ul></div></article>')
    return ''.join(parts)


def issue_html(p, today, link=True):
    h = f'<a href="/p/{p["date"]}/">{esc(p["title"])}</a>' if link else esc(p['title'])
    tag = 'h3' if link else 'h1'
    item_h = 'h4' if link else 'h2'
    return (f'<section class="issue"><div class="issue-head">'
            f'<time class="issue-date" datetime="{p["date"]}">{fmt(p["date"], True)}・{len(p["items"])} 則消息</time>'
            f'<{tag} class="issue-title">{h}</{tag}></div>'
            f'<div class="grid">{"".join(item_html(it, today, item_h) for it in p["items"])}</div></section>')


def countdown_html(posts, today):
    rows = upcoming_rows(posts, today)[:12]
    if not rows:
        return ''
    cards = []
    for when, kind, it in rows:
        n = (d(when) - today).days
        started = not it.get('start') or d(it['start']) <= today
        label = (f'{it["act"]}截止' if it.get('act') else '截止') if kind == 'deadline' else '生效'
        ic = 'clock' if kind == 'deadline' else 'calendar-check'
        cards.append(
            f'<a class="cd" style="{cvar(it["cat"])}" href="/n/{it["id"]}/">'
            f'<span class="cat"><span class="sr">分類：</span>{esc(it["cat"])}</span>'
            f'<h3 class="cd-title">{esc(it["title"])}</h3>'
            f'<p class="cd-days" {when_attrs(kind, when, it)}>{icon(ic)}<span class="ph">{phrase(kind, n, it.get("act"), started)}</span></p>'
            f'<p class="cd-date">{icon("calendar")}{fmt(when, True)} {label}</p>'
            f'<span class="cd-btn">查看詳細資訊{icon("chevron-right")}</span></a>')
    return ('<section class="section" id="dates" aria-labelledby="dates-h"><div class="sec-head"><div>'
            '<h2 class="sec-title" id="dates-h">這些日期別忘了！</h2>'
            '<p class="sec-desc">依日期先後排列，剩下幾天每天會自動更新</p></div>'
            '<div class="cd-ctrl"><span class="cd-hint">可以左右滑動，或按箭頭看更多</span>'
            f'<button class="arrow" type="button" data-cd="prev" aria-label="看前面的日期">{icon("chevron-left")}</button>'
            f'<button class="arrow" type="button" data-cd="next" aria-label="看後面的日期">{icon("chevron-right")}</button></div></div>'
            f'<div class="cd-track" role="list" aria-label="即將到來的重要日期">'
            + ''.join(f'<div role="listitem" style="display:contents">{c}</div>' for c in cards)
            + '</div></section>')


def filters_html(posts):
    used = [c for c in CATS if any(it['cat'] == c for p in posts for it in p['items'])]
    btns = '<button class="pill" type="button" data-cat="all" aria-pressed="true">全部</button>' + ''.join(
        f'<button class="pill" type="button" data-cat="{esc(c)}" aria-pressed="false" style="{cvar(c)}"><i aria-hidden="true"></i>{esc(c)}</button>'
        for c in used)
    return ('<div class="filter-bar"><p class="filter-l" id="filter-l">想看哪一類？</p>'
            f'<div class="filters" role="group" aria-labelledby="filter-l">{btns}</div>'
            '<p class="sr" id="filter-status" aria-live="polite"></p></div>')


def cat_slug(c):
    return CAT_VAR[c]


def all_items(posts):
    return [it for p in posts for it in p['items']]


def item_ld(it):
    pub = dt.datetime.fromisoformat(it['date'] + 'T08:00:00').replace(tzinfo=TZ).isoformat()
    org = {'@type': 'Organization', 'name': SITE['name'], 'url': SITE['url'] + '/',
           'logo': {'@type': 'ImageObject', 'url': SITE['url'] + SITE['logo']}}
    return {'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': it['title'][:110],
            'description': it['summary'], 'datePublished': pub, 'dateModified': pub,
            'image': [SITE['url'] + SITE['og']], 'author': org, 'publisher': org,
            'mainEntityOfPage': SITE['url'] + f'/n/{it["id"]}/', 'articleSection': it['cat'],
            'inLanguage': 'zh-Hant-TW', 'isBasedOn': [l['u'] for l in it['links']]}


def item_page(it, posts, today):
    trail = [('首頁', '/'), (f'{it["cat"]}消息', f'/c/{cat_slug(it["cat"])}/'), (it['title'], f'/n/{it["id"]}/')]
    same_cat = [x for x in all_items(posts) if x['cat'] == it['cat'] and x['id'] != it['id']][:5]
    same_day = [x for p in posts if p['date'] == it['date'] for x in p['items'] if x['id'] != it['id']]
    def rel(lst):
        return '<ul class="related">' + ''.join(
            f'<li><a href="/n/{x["id"]}/"><span><small>{esc(x["cat"])}・{fmt(x["date"])}</small>{esc(x["title"])}</span>{icon("chevron-right")}</a></li>'
            for x in lst) + '</ul>'
    body = crumbs(trail) + '<div class="single section" style="margin-top:1rem">' + item_html(it, today, 'h1', link=False)
    if same_cat:
        body += f'<section class="section"><h2 class="sec-title">更多「{esc(it["cat"])}」消息</h2>{rel(same_cat)}'                f'<a class="more" href="/c/{cat_slug(it["cat"])}/">看全部「{esc(it["cat"])}」消息{icon("chevron-right")}</a></section>'
    if same_day:
        body += f'<section class="section"><h2 class="sec-title">同一天的其他消息（{fmt(it["date"])}）</h2>{rel(same_day)}</section>'
    body += f'<a class="more" href="/">回首頁看最新生活消息{icon("chevron-right")}</a></div>'
    return page(it['title'], it['summary'][:150], f'/n/{it["id"]}/', body, 'article',
                ld=[item_ld(it), breadcrumb_ld(trail)])


def category_page(cat, posts, today):
    items = [x for x in all_items(posts) if x['cat'] == cat]
    path = f'/c/{cat_slug(cat)}/'
    trail = [('首頁', '/'), (f'{cat}消息', path)]
    body = (crumbs(trail) + f'<section class="section" style="margin-top:1rem"><div class="sec-head"><div>'
            f'<h1 class="sec-title">{esc(cat)}消息</h1><p class="sec-desc">和「{esc(cat)}」有關的生活消息，共 {len(items)} 則，新的在最上面；每則都附政府官方資訊。</p></div></div>'
            f'<div class="grid">{"".join(item_html(x, today, "h2") for x in items)}</div></section>')
    desc = f'{cat}相關的重要生活資訊：' + '；'.join(x['title'] for x in items[:4])
    ld = [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': f'{cat}消息', 'url': SITE['url'] + path,
           'description': desc[:150]}, breadcrumb_ld(trail)]
    return page(f'{cat}消息', desc[:150], path, body, ld=ld)


def rss(posts):
    def rfc(s):
        x = d(s)
        return dt.datetime(x.year, x.month, x.day, 8, 0, tzinfo=dt.timezone(dt.timedelta(hours=8))).strftime('%a, %d %b %Y %H:%M:%S %z')
    items = ''
    for it in all_items(posts)[:50]:
        u = f'{SITE["url"]}/n/{it["id"]}/'
        items += (f'<item><title>{esc(it["title"])}</title><link>{u}</link><guid>{u}</guid>'
                  f'<category>{esc(it["cat"])}</category><pubDate>{rfc(it["date"])}</pubDate>'
                  f'<description>{esc(it["summary"])}</description></item>')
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

    global CAT_LINKS
    used = [c for c in CATS if any(it['cat'] == c for it in all_items(posts))]
    CAT_LINKS = ''.join(f'<a href="/c/{cat_slug(c)}/">{esc(c)}</a>' for c in used)
    latest = posts[0]
    home = countdown_html(posts, today)
    home += ('<section class="section" aria-labelledby="latest-h"><div class="sec-head"><div>'
             '<h2 class="sec-title" id="latest-h">最新生活消息</h2>'
             '<p class="sec-desc">每則用一兩句話說重點，想看完整內容請點「政府官方資訊」</p></div></div>'
             + filters_html(posts[:LIMIT_HOME]) + ''.join(issue_html(p, today) for p in posts[:LIMIT_HOME]) + '</section>')
    if len(posts) > LIMIT_HOME:
        home += f'<a class="more" href="/archive/">看更早的歷史消息{icon("chevron-right")}</a>'
    home_ld = [{'@context': 'https://schema.org', '@type': 'WebSite', 'name': SITE['name'], 'url': SITE['url'] + '/',
                'inLanguage': 'zh-Hant-TW', 'description': SITE['sub']},
               {'@context': 'https://schema.org', '@type': 'Organization', 'name': SITE['name'], 'url': SITE['url'] + '/',
                'logo': SITE['url'] + SITE['logo']}]
    write('index.html', page(SITE['name'], f'{SITE["tagline"]}：補助申請截止日、新制生效日、勞保與長照等生活權益，每天整理並附政府官方連結。', '/', home,
                             top=hero(posts, today), ld=home_ld))
    for it in all_items(posts):
        write(f'n/{it["id"]}/index.html', item_page(it, posts, today))
    for c in used:
        write(f'c/{cat_slug(c)}/index.html', category_page(c, posts, today))

    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        pager = '<nav class="pager" aria-label="前一天、後一天的消息">' + (
            f'<a href="/p/{older["date"]}/">{icon("chevron-left")}前一天（{fmt(older["date"])}）</a>' if older else '<span></span>') + (
            f'<a href="/p/{newer["date"]}/">後一天（{fmt(newer["date"])}）{icon("chevron-right")}</a>' if newer else '<span></span>') + '</nav>'
        desc = '；'.join(it['title'] for it in p['items'])[:150]
        write(f'p/{p["date"]}/index.html', page(f'{fmt(p["date"])} {p["title"]}', desc, f'/p/{p["date"]}/',
                                                '<div class="section">' + issue_html(p, today, link=False) + pager
                                                + f'<a class="more" href="/">回首頁看最新生活消息{icon("chevron-right")}</a></div>', 'article'))

    lis = ''.join(f'<li><a href="/p/{p["date"]}/"><span><time>{fmt(p["date"], True)}・{len(p["items"])} 則消息</time>'
                  f'<strong>{esc(p["title"])}</strong></span>{icon("chevron-right")}</a></li>' for p in posts)
    write('archive/index.html', page('歷史消息', f'{SITE["name"]}過去每一天的生活消息', '/archive/',
                                     '<section class="section"><div class="sec-head"><div><h1 class="sec-title">歷史消息</h1>'
                                     '<p class="sec-desc">過去每一天整理的生活消息，新的在最上面</p></div></div>'
                                     f'<ul class="archive">{lis}</ul></section>'))
    write('404.html', page('找不到這一頁', '找不到這一頁', '/404',
                           '<section class="section"><h1 class="sec-title">找不到這一頁</h1>'
                           f'<p class="empty">網址可能打錯了，或這一頁已經移除。</p><a class="more" href="/">回首頁看最新生活消息{icon("chevron-right")}</a></section>'))
    write('feed.xml', rss(posts))
    urls = ([('/', latest['date']), ('/archive/', latest['date'])] + [(f'/p/{p["date"]}/', p['date']) for p in posts]
            + [(f'/n/{it["id"]}/', it['date']) for it in all_items(posts)]
            + [(f'/c/{cat_slug(c)}/', max(it['date'] for it in all_items(posts) if it['cat'] == c)) for c in used])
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
