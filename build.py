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
    'url': 'https://tw-dont-miss.pages.dev',
    'calc': 'https://tw-overtime-calc.pages.dev',
}
CATS = ['補助', '勞工', '勞保', '長照', '發票', '稅務', '健保', '詐騙', '交通', '其他']
WEEK = '一二三四五六日'
LIMIT_HOME = 7  # 首頁顯示最近幾期（每天一期＝一週）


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
            for l in it['links']:
                assert l['u'].startswith('https://'), f'{name} 第 {i} 則連結要 https'
            it['id'] = f'{p["date"]}-{i}'
        posts.append(p)
    posts.sort(key=lambda p: p['date'], reverse=True)
    return posts


CAT_COLOR = {
    '補助': '#16a34a', '勞工': '#2563eb', '勞保': '#4f46e5', '長照': '#0d9488', '發票': '#d97706',
    '稅務': '#ea580c', '健保': '#db2777', '詐騙': '#dc2626', '交通': '#7c3aed', '其他': '#64748b',
}

CSS = """
:root{--bg:#f4f6fb;--card:#fff;--text:#172033;--muted:#5d6779;--line:#e4e8f0;--brand:#ef6c2f;--brand2:#f59e0b;--ink:#0f1b33;--red:#dc2626;--green:#16a34a;--shadow:0 1px 2px rgba(15,27,51,.06),0 4px 14px rgba(15,27,51,.06)}
@media (prefers-color-scheme:dark){:root{--bg:#0d1320;--card:#161e2e;--text:#e7ecf5;--muted:#9aa6bb;--line:#263248;--ink:#0a0f1a;--shadow:none}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI","Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif;background:var(--bg);color:var(--text);line-height:1.65}
a{color:inherit}
.wrap{max-width:780px;margin:0 auto;padding:0 16px}
.hero{background:linear-gradient(135deg,#0f1b33 0%,#1e3a6e 60%,#2b4f8f 100%);color:#fff;padding:22px 0 26px}
.brand{display:flex;align-items:center;gap:12px;text-decoration:none;color:#fff}
.logo{width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,var(--brand),var(--brand2));display:grid;place-items:center;font-weight:800;font-size:1.35rem;box-shadow:0 4px 12px rgba(239,108,47,.4)}
.brand b{font-size:1.6rem;letter-spacing:.06em}
.hero p{margin:10px 0 0;color:#c9d5ec;font-size:.98rem}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.meta span{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);border-radius:999px;padding:3px 12px;font-size:.82rem;color:#e8eefb}
main{padding:6px 0 36px}
.sec-h{display:flex;align-items:center;gap:8px;font-size:1.12rem;margin:24px 0 12px}
.sec-h::before{content:"";width:5px;height:1.1em;border-radius:3px;background:linear-gradient(var(--brand),var(--brand2))}
.cds,.filters{scrollbar-width:none}
.cds::-webkit-scrollbar,.filters::-webkit-scrollbar{display:none}
.cds{display:flex;gap:10px;overflow-x:auto;padding:2px 2px 10px;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch}
.cd{flex:0 0 172px;scroll-snap-align:start;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 13px;text-decoration:none;box-shadow:var(--shadow);display:flex;flex-direction:column;gap:2px;border-top:4px solid var(--c)}
.cd-top{display:flex;align-items:baseline;gap:4px}
.cd-n{font-size:1.9rem;font-weight:800;line-height:1.1;color:var(--c)}
.cd-u{font-size:.8rem;color:var(--muted);font-weight:600}
.cd.soon .cd-n,.cd.soon .cd-u{color:var(--red)}
.cd-t{font-size:.9rem;font-weight:600;line-height:1.45;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.cd-d{font-size:.76rem;color:var(--muted);margin-top:auto;padding-top:4px}
.filters{position:sticky;top:0;z-index:5;background:var(--bg);display:flex;gap:6px;overflow-x:auto;padding:10px 0;margin:0 -16px;padding-left:16px;padding-right:16px}
.filters button{flex:0 0 auto;border:1px solid var(--line);background:var(--card);border-radius:999px;padding:5px 13px;font-size:.88rem;cursor:pointer;color:var(--text);display:flex;align-items:center;gap:6px;font-family:inherit}
.filters button i{width:8px;height:8px;border-radius:50%;background:var(--c)}
.filters button[aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:#fff}
@media (prefers-color-scheme:dark){.filters button[aria-pressed=true]{background:#e7ecf5;color:#0d1320;border-color:#e7ecf5}}
.issue{margin-top:14px}
.issue-h{display:flex;flex-direction:column;gap:2px;margin:18px 0 8px}
.issue-h time{font-size:.82rem;font-weight:700;color:var(--brand);letter-spacing:.03em}
.issue-h .it{margin:0;font-size:1.08rem;line-height:1.45}
.issue-h a{text-decoration:none}
.issue-h a:hover{text-decoration:underline}
.item{position:relative;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px 13px 19px;margin:10px 0;box-shadow:var(--shadow);overflow:hidden}
.item::before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:var(--c)}
.item h3{margin:6px 0 4px;font-size:1.08rem;line-height:1.45}
.item p{margin:0 0 8px;font-size:.97rem;color:var(--text)}
.tags{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:.78rem}
.cat{color:var(--c);background:color-mix(in srgb,var(--c) 12%,transparent);border-radius:6px;padding:1px 8px;font-weight:700}
.due{border-radius:6px;padding:1px 8px;background:color-mix(in srgb,var(--muted) 12%,transparent);color:var(--muted);font-weight:600}
.due.soon{background:color-mix(in srgb,var(--red) 13%,transparent);color:var(--red)}
.due.live{background:color-mix(in srgb,var(--green) 13%,transparent);color:var(--green)}
.due.past{text-decoration:line-through;opacity:.7}
.refs{display:flex;flex-wrap:wrap;gap:6px;margin:0}
.refs a{font-size:.8rem;text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:2px 10px;color:var(--muted);background:var(--bg)}
.refs a::after{content:" ↗"}
.refs a:hover{color:var(--brand);border-color:var(--brand)}
.more,.pager a{display:inline-block;text-decoration:none;border:1px solid var(--line);background:var(--card);border-radius:999px;padding:6px 16px;font-size:.9rem}
.more{display:block;width:max-content;margin:22px auto}
.pager{display:flex;justify-content:space-between;gap:10px;margin:22px 0}
.archive{list-style:none;padding:0;margin:0}
.archive li{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin:8px 0}
.archive time{display:block;font-size:.8rem;color:var(--brand);font-weight:700}
.archive a{text-decoration:none;font-weight:600}
footer{margin-top:10px;border-top:1px solid var(--line);padding:18px 0 32px;color:var(--muted);font-size:.85rem}
footer p{margin:5px 0}
footer a{color:var(--brand)}
.hidden{display:none!important}
"""

JS = """
(function(){
  var DAY=864e5, now=new Date(); var today=new Date(now.getFullYear(),now.getMonth(),now.getDate());
  function days(s){var p=s.split('-');return Math.round((new Date(+p[0],p[1]-1,+p[2])-today)/DAY);}
  document.querySelectorAll('.due[data-deadline]').forEach(function(el){
    var n=days(el.getAttribute('data-deadline')), dt=el.getAttribute('data-date');
    if(n<0){el.textContent=dt+' 已截止';el.classList.add('past');}
    else if(n===0){el.textContent='今天截止';el.classList.add('soon');}
    else{el.textContent=dt+' 截止・剩 '+n+' 天';if(n<=7)el.classList.add('soon');}
  });
  document.querySelectorAll('.due[data-effective]').forEach(function(el){
    var n=days(el.getAttribute('data-effective')), dt=el.getAttribute('data-date');
    if(n<=0){el.textContent=dt+' 已上路';el.classList.add('live');}
    else{el.textContent=dt+' 上路・'+n+' 天後';}
  });
  document.querySelectorAll('.cd').forEach(function(c){
    var k=c.getAttribute('data-kind'), n=days(c.getAttribute('data-when'));
    var num=c.querySelector('.cd-n'), u=c.querySelector('.cd-u');
    if(k==='deadline'){ if(n<0){c.classList.add('hidden');return;} if(n===0){num.textContent='今天';u.textContent='截止';} else {num.textContent=n;u.textContent='天後截止';} if(n<=7)c.classList.add('soon'); }
    else { if(n<=0){c.classList.add('hidden');return;} num.textContent=n; u.textContent='天後上路'; }
  });
  var box=document.querySelector('.cds');
  if(box&&!box.querySelector('.cd:not(.hidden)'))box.closest('section').classList.add('hidden');
  var btns=document.querySelectorAll('.filters button');
  btns.forEach(function(b){b.addEventListener('click',function(){
    var c=b.getAttribute('data-cat');
    btns.forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
    document.querySelectorAll('.item').forEach(function(it){it.classList.toggle('hidden',c!=='all'&&it.getAttribute('data-cat')!==c);});
    document.querySelectorAll('.issue').forEach(function(s){s.classList.toggle('hidden',!s.querySelector('.item:not(.hidden)'));});
  });});
})();
"""

UPDATED = {'date': None, 'count': 0}


def cvar(cat):
    return f'--c:{CAT_COLOR.get(cat, "#64748b")}'


def page(title, desc, path, body, og_type='website'):
    url = SITE['url'] + path
    full = title if title == SITE['name'] else f'{title}｜{SITE["name"]}'
    meta = ''
    if UPDATED['date']:
        meta = (f'<div class="meta"><span>最新更新 {fmt(UPDATED["date"], True)}</span><span>每天更新</span>'
                f'<span>每則附政府原始連結</span></div>')
    return f'''<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0f1b33">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE['name'])}" href="/feed.xml">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='16' fill='%23ef6c2f'/%3E%3Ctext x='32' y='46' font-size='40' text-anchor='middle' fill='white' font-family='sans-serif' font-weight='800'%3E!%3C/text%3E%3C/svg%3E">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(full)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:locale" content="zh_TW">
<style>{CSS}</style>
</head>
<body>
<header class="hero"><div class="wrap">
<a class="brand" href="/"><span class="logo">!</span><b>{esc(SITE['name'])}</b></a>
<p>{esc(SITE['tagline'])}</p>
{meta}
</div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap">
<p><strong>本站資訊僅供參考</strong>，以政府機關公告原文為準；資格、金額、期限請點參考連結確認。</p>
<p>需要算錢？<a href="{SITE['calc']}/">勞基法・勞健保試算小幫手</a>（加班費、特休、請假扣薪、勞健保、資遣費）</p>
<p><a href="/archive/">所有期數</a>・<a href="/feed.xml">RSS 訂閱</a></p>
</div></footer>
<script>{JS}</script>
</body>
</html>
'''


def due_badges(it):
    out = []
    if it.get('start'):
        out.append(f'<span class="due">{fmt(it["start"], short=True)} 開始{"受理" if it.get("deadline") else ""}</span>')
    if it.get('deadline'):
        out.append(f'<span class="due" data-deadline="{it["deadline"]}" data-date="{fmt(it["deadline"], short=True)}">'
                   f'{fmt(it["deadline"], short=True)} 截止</span>')
    if it.get('effective'):
        out.append(f'<span class="due" data-effective="{it["effective"]}" data-date="{fmt(it["effective"], short=True)}">'
                   f'{fmt(it["effective"], short=True)} 上路</span>')
    return ''.join(out)


def item_html(it):
    links = ''.join(f'<a href="{esc(l["u"])}" rel="noopener" target="_blank">{esc(l["t"])}</a>'
                    for l in it['links'])
    return (f'<article class="item" id="{it["id"]}" data-cat="{esc(it["cat"])}" style="{cvar(it["cat"])}">'
            f'<div class="tags"><span class="cat">{esc(it["cat"])}</span>{due_badges(it)}</div>'
            f'<h3>{esc(it["title"])}</h3><p>{esc(it["summary"])}</p>'
            f'<div class="refs" aria-label="參考連結">{links}</div></article>')


def issue_html(p, link=True):
    h = f'<a href="/p/{p["date"]}/">{esc(p["title"])}</a>' if link else esc(p['title'])
    tag = 'h2' if link else 'h1'
    return (f'<section class="issue"><div class="issue-h"><time datetime="{p["date"]}">{fmt(p["date"], True)}・{len(p["items"])} 則</time>'
            f'<{tag} class="it">{h}</{tag}></div>'
            + ''.join(item_html(it) for it in p['items']) + '</section>')


def upcoming_html(posts, today):
    rows = []
    for p in posts:
        for it in p['items']:
            if it.get('deadline') and d(it['deadline']) >= today:
                rows.append((it['deadline'], 'deadline', it))
            elif it.get('effective') and d(it['effective']) > today:
                rows.append((it['effective'], 'effective', it))
    rows.sort(key=lambda r: r[0])
    if not rows:
        return ''
    cards = ''.join(
        f'<a class="cd" data-kind="{kind}" data-when="{when}" style="{cvar(it["cat"])}" href="/p/{it["id"][:10]}/#{it["id"]}">'
        f'<span class="cd-top"><span class="cd-n">{(d(when) - today).days}</span>'
        f'<span class="cd-u">{"天後截止" if kind == "deadline" else "天後上路"}</span></span>'
        f'<span class="cd-t">{esc(it["title"])}</span><span class="cd-d">{fmt(when, True, True)}・{esc(it["cat"])}</span></a>'
        for when, kind, it in rows[:12])
    return f'<section><h2 class="sec-h">快到期・快上路</h2><div class="cds">{cards}</div></section>'


def filters_html(posts):
    used = [c for c in CATS if any(it['cat'] == c for p in posts for it in p['items'])]
    btns = '<button type="button" data-cat="all" aria-pressed="true">全部</button>' + ''.join(
        f'<button type="button" data-cat="{esc(c)}" aria-pressed="false" style="{cvar(c)}"><i></i>{esc(c)}</button>' for c in used)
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
    UPDATED['date'] = latest['date']
    home = upcoming_html(posts, today) + '<h2 class="sec-h">最新資訊</h2>' + filters_html(posts[:LIMIT_HOME])
    home += ''.join(issue_html(p) for p in posts[:LIMIT_HOME])
    if len(posts) > LIMIT_HOME:
        home += '<a class="more" href="/archive/">看更早的資訊 →</a>'
    write('index.html', page(SITE['name'], f'{SITE["tagline"]}。最新：{latest["title"]}', '/', home))

    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        pager = '<nav class="pager">' + (
            f'<a href="/p/{older["date"]}/">← {fmt(older["date"])}</a>' if older else '<span></span>') + (
            f'<a href="/p/{newer["date"]}/">{fmt(newer["date"])} →</a>' if newer else '<span></span>') + '</nav>'
        desc = '；'.join(it['title'] for it in p['items'])[:150]
        write(f'p/{p["date"]}/index.html', page(f'{fmt(p["date"])} {p["title"]}', desc, f'/p/{p["date"]}/',
                                          issue_html(p, link=False) + pager, 'article'))

    lis = ''.join(f'<li><time>{fmt(p["date"], True)}・{len(p["items"])} 則</time><a href="/p/{p["date"]}/">{esc(p["title"])}</a></li>'
                  for p in posts)
    write('archive/index.html', page('所有期數', f'{SITE["name"]}所有期數列表', '/archive/',
                               f'<h2 class="sec-h">所有期數</h2><ul class="archive">{lis}</ul>'))
    write('404.html', page('找不到這一頁', '找不到這一頁', '/404', '<h2 class="sec-h">找不到這一頁</h2><p><a class="more" href="/">回首頁看最新資訊</a></p>'))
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
