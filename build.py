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
    'url': 'https://tw-dont-miss.eddie25796.workers.dev',
    'calc': 'https://tw-overtime-calc.pages.dev',
}
CATS = ['補助', '勞工', '勞保', '長照', '發票', '稅務', '健保', '詐騙', '交通', '其他']
WEEK = '一二三四五六日'
LIMIT_HOME = 8  # 首頁顯示最近幾期


def esc(s):
    return html.escape(str(s), quote=True)


def d(s):
    return dt.date.fromisoformat(s)


def fmt(s, week=False):
    x = d(s)
    t = f'{x.year}/{x.month}/{x.day}'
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


CSS = """
:root{--bg:#f6f7f9;--card:#fff;--text:#1f2328;--muted:#5b6470;--line:#e3e6ea;--brand:#c2410c;--soft:#fff1e8;--red:#b91c1c;--green:#15803d}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI","Noto Sans TC","Microsoft JhengHei",sans-serif;background:var(--bg);color:var(--text);line-height:1.6}
a{color:var(--brand)}
.wrap{max-width:760px;margin:0 auto;padding:0 16px}
header{background:var(--card);border-bottom:1px solid var(--line);padding:18px 0 12px}
header h1{margin:0;font-size:1.5rem}
header h1 a{color:var(--text);text-decoration:none}
header p{margin:4px 0 0;color:var(--muted);font-size:.95rem}
main{padding:16px 0 32px}
h2{font-size:1.15rem;margin:22px 0 10px}
.issue{margin-top:16px}
.issue-h{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline}
.issue-h time{color:var(--muted);font-size:.9rem}
.issue-h a{color:var(--text);text-decoration:none}
.item{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:10px 0}
.item h3{margin:4px 0 4px;font-size:1.05rem;line-height:1.45}
.item p{margin:0 0 6px;font-size:.97rem}
.tags{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:.8rem}
.cat{background:var(--soft);color:var(--brand);border-radius:999px;padding:1px 9px;font-weight:600}
.due{border-radius:999px;padding:1px 9px;background:#eef2f6;color:var(--muted)}
.due.soon{background:#fde8e8;color:var(--red);font-weight:600}
.due.live{background:#e7f6ec;color:var(--green)}
.due.past{text-decoration:line-through}
.refs{font-size:.85rem;color:var(--muted);margin:0;padding:0;list-style:none}
.upcoming{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:6px 14px}
.upcoming ul{list-style:none;margin:0;padding:0}
.upcoming li{padding:7px 0;border-bottom:1px solid var(--line);display:flex;gap:10px;align-items:baseline}
.upcoming li:last-child{border-bottom:0}
.upcoming .when{flex:0 0 auto;font-size:.82rem;min-width:5.2em}
.upcoming a{color:var(--text)}
.filters{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0 0}
.filters button{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:4px 12px;font-size:.88rem;cursor:pointer;color:var(--text)}
.filters button[aria-pressed=true]{background:var(--brand);border-color:var(--brand);color:#fff}
.more{display:block;text-align:center;margin:18px 0}
.pager{display:flex;justify-content:space-between;gap:10px;margin:20px 0;font-size:.92rem}
.archive li{margin:6px 0}
footer{border-top:1px solid var(--line);padding:16px 0 28px;color:var(--muted);font-size:.85rem}
footer p{margin:4px 0}
.hidden{display:none!important}
"""

JS = """
(function(){
  var DAY=864e5, now=new Date(); var today=new Date(now.getFullYear(),now.getMonth(),now.getDate());
  function days(s){var p=s.split('-');return Math.round((new Date(+p[0],p[1]-1,+p[2])-today)/DAY);}
  document.querySelectorAll('[data-deadline]').forEach(function(el){
    var n=days(el.getAttribute('data-deadline')), lab=el.getAttribute('data-label')||'截止';
    var pre=el.getAttribute('data-date')?el.getAttribute('data-date')+' '+lab+'・':'';
    if(n<0){el.textContent=(el.getAttribute('data-date')||'')+' 已'+lab;el.classList.add('past');var li=el.closest('[data-upcoming]');if(li)li.classList.add('hidden');}
    else if(n===0){el.textContent=pre+'今天'+lab;el.classList.add('soon');}
    else{el.textContent=pre+'剩 '+n+' 天';if(n<=7)el.classList.add('soon');}
  });
  document.querySelectorAll('[data-effective]').forEach(function(el){
    var n=days(el.getAttribute('data-effective'));
    var pre=el.getAttribute('data-date')?el.getAttribute('data-date')+' 上路・':'';
    if(n<=0){el.textContent=(el.getAttribute('data-date')||'')+' 已上路';el.classList.add('live');var li=el.closest('[data-upcoming]');if(li)li.classList.add('hidden');}
    else{el.textContent=pre+n+' 天後';}
  });
  var box=document.querySelector('.upcoming');
  if(box&&!box.querySelector('li:not(.hidden)'))box.closest('section').classList.add('hidden');
  var btns=document.querySelectorAll('.filters button');
  btns.forEach(function(b){b.addEventListener('click',function(){
    var c=b.getAttribute('data-cat');
    btns.forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
    document.querySelectorAll('.item').forEach(function(it){it.classList.toggle('hidden',c!=='all'&&it.getAttribute('data-cat')!==c);});
    document.querySelectorAll('.issue').forEach(function(s){s.classList.toggle('hidden',!s.querySelector('.item:not(.hidden)'));});
  });});
})();
"""


def page(title, desc, path, body, og_type='website'):
    url = SITE['url'] + path
    full = title if title == SITE['name'] else f'{title}｜{SITE["name"]}'
    return f'''<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE['name'])}" href="/feed.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(full)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:locale" content="zh_TW">
<style>{CSS}</style>
</head>
<body>
<header><div class="wrap">
<h1><a href="/">{esc(SITE['name'])}</a></h1>
<p>{esc(SITE['tagline'])}。每 2～3 天更新，每則都附政府原始連結。</p>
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
    if it.get('start') and not it.get('deadline'):
        out.append(f'<span class="due">{fmt(it["start"])} 開始</span>')
    if it.get('start') and it.get('deadline'):
        out.append(f'<span class="due">{fmt(it["start"])} 開始受理</span>')
    if it.get('deadline'):
        out.append(f'<span class="due" data-deadline="{it["deadline"]}" data-date="{fmt(it["deadline"])}">'
                   f'{fmt(it["deadline"])} 截止</span>')
    if it.get('effective'):
        out.append(f'<span class="due" data-effective="{it["effective"]}" data-date="{fmt(it["effective"])}">'
                   f'{fmt(it["effective"])} 上路</span>')
    return ''.join(out)


def item_html(it):
    links = '・'.join(f'<a href="{esc(l["u"])}" rel="noopener" target="_blank">{esc(l["t"])}</a>'
                     for l in it['links'])
    return (f'<article class="item" id="{it["id"]}" data-cat="{esc(it["cat"])}">'
            f'<div class="tags"><span class="cat">{esc(it["cat"])}</span>{due_badges(it)}</div>'
            f'<h3>{esc(it["title"])}</h3><p>{esc(it["summary"])}</p>'
            f'<p class="refs">參考：{links}</p></article>')


def issue_html(p, link=True):
    h = f'<a href="/p/{p["date"]}/">{esc(p["title"])}</a>' if link else esc(p['title'])
    tag = 'h2' if link else 'h1'
    return (f'<section class="issue"><div class="issue-h"><time datetime="{p["date"]}">{fmt(p["date"], True)}</time>'
            f'<{tag} style="margin:0;font-size:1.1rem">{h}</{tag}></div>'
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
    lis = ''.join(
        f'<li data-upcoming><span class="due when" data-{kind}="{when}"></span>'
        f'<a href="/p/{it["id"][:10]}/#{it["id"]}">{esc(it["title"])}</a></li>'
        for when, kind, it in rows[:12])
    return f'<section><h2>快到期・快上路</h2><div class="upcoming"><ul>{lis}</ul></div></section>'


def filters_html(posts):
    used = [c for c in CATS if any(it['cat'] == c for p in posts for it in p['items'])]
    btns = '<button type="button" data-cat="all" aria-pressed="true">全部</button>' + ''.join(
        f'<button type="button" data-cat="{esc(c)}" aria-pressed="false">{esc(c)}</button>' for c in used)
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
    home = upcoming_html(posts, today) + '<h2>最新資訊</h2>' + filters_html(posts[:LIMIT_HOME])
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

    lis = ''.join(f'<li><time>{fmt(p["date"])}</time> <a href="/p/{p["date"]}/">{esc(p["title"])}</a>'
                  f'（{len(p["items"])} 則）</li>' for p in posts)
    write('archive/index.html', page('所有期數', f'{SITE["name"]}所有期數列表', '/archive/',
                               f'<h2>所有期數</h2><ul class="archive">{lis}</ul>'))
    write('404.html', page('找不到這一頁', '找不到這一頁', '/404', '<h2>找不到這一頁</h2><p><a href="/">回首頁看最新資訊</a></p>'))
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
