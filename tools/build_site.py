"""Rebuild index.html from src/issueN.html + issues.json + sources.json + reactions.json.
Usage: python3 tools/build_site.py
       python3 tools/build_site.py --preview views.html   (three-views preview, noindex)
"""
import argparse, datetime, json, os, re, html
from urllib.parse import quote
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ap = argparse.ArgumentParser()
_ap.add_argument('--preview', metavar='OUT', default=None)
PREVIEW = _ap.parse_args().preview
VIEWS = True  # three reading views (Latest / Back issues / Doomscroll) are the live design
BASE = 'https://camrenmulcair.github.io/off-the-record/'
J = lambda f: json.load(open(os.path.join(ROOT, f)))
issues = J('issues.json')
sources = J('sources.json')
reactions = J('reactions.json')
# where each "Called it" call was first made: call-N-K -> story id ("iN-slug"), or {"note": ...} for calls made outside an issue
CALLS = J('calls.json') if os.path.exists(os.path.join(ROOT, 'calls.json')) else {}

SEC_FILTER = {'Breaking': 'breaking', 'Foreign Affairs': 'foreign', 'Domestic': 'domestic',
              'Markets': 'markets', 'Bread and Circuses': 'circus', 'Good News': 'good', 'Monetary Policy': 'markets', "Last Week's Call": 'calls'}

def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:40].strip('-')

def srcs_for(n, title):
    for k, v in sources.get(str(n), {}).items():
        if not k.startswith('__') and title.startswith(k):
            return v
    return None

SHARE_SVG = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M12 3v12M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'

def src_html(lst):
    if not lst:
        return ''
    li = ''.join(f'<li><a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(t)}</a></li>' for t, u in lst)
    return f'<details class="sources"><summary>Sources · {len(lst)}</summary><ul>{li}</ul></details>'


WRITERS = []

def decorate_bc(el, title, n):
    kind = el.get('data-kind', 'sports')
    w = el.get('data-writer', 'Guest')
    if w not in WRITERS:
        WRITERS.append(w)
    W = html.escape(w)
    K = 'SPORTS' if kind == 'sports' else 'MEDIA'
    el['class'] = el.get('class', []) + ['sp' if kind == 'sports' else 'md']
    under = ('<div class="valance" aria-hidden="true"></div><div class="drape l" aria-hidden="true"></div><div class="drape r" aria-hidden="true"></div>'
             f'<div class="ctitle" aria-hidden="true"><b>Bread and Circuses</b><span>{K}</span></div>')
    if kind == 'sports':
        under += '<div class="turf" aria-hidden="true"></div><div class="beam a" aria-hidden="true"></div><div class="beam b" aria-hidden="true"></div>'
        top = (f'<div class="board" aria-hidden="true"><div class="top"><span>BREAD AND CIRCUSES : SPORTS</span><span><span class="dot">●</span> LIVE</span></div>'
               f'<div class="main"><span class="nm">{W}</span><span class="clk" data-clock>00:00</span></div></div>')
        t = f'BREAD AND CIRCUSES · SPORTS · ISSUE NO. {n} · GUEST WRITER: {W.upper()} · READ THE FULL PIECE ABOVE · BREAD AND CIRCUSES · SPORTS ·'
        bottom = (f'<div class="foot-space"></div><div class="l3" aria-hidden="true"><span class="nm">{W} · Guest correspondent</span>'
                  f'<span class="tk"><span>{t}</span></span></div>')
    else:
        under += '<div class="halftone" aria-hidden="true"></div>' + ''.join(
            f'<span class="flash" aria-hidden="true" style="{s}"></span>' for s in [
                'left:-30px;top:20px;animation-delay:2.3s', 'right:-20px;top:60px;animation-delay:2.55s',
                'left:40%;top:-40px;animation-delay:2.8s', 'right:30%;bottom:-20px;animation-delay:3s',
                'left:-20px;bottom:40px;animation-delay:3.25s'])
        top = f'<div class="marquee" aria-hidden="true"><i></i><i></i><i></i><b><small>STARRING</small>{W}</b><i></i><i></i><i></i></div>'
        cam = lambda flip, lens: ('<svg viewBox="0 0 40 50"><circle cx="20" cy="10" r="7" fill="#141416"/><rect x="10" y="18" width="20" height="32" rx="6" fill="#141416"/>'
                                  + ('<rect x="18" y="4" width="18" height="12" rx="3" fill="#333"/><circle cx="30" cy="10" r="4" fill="%s"/>' if not flip else
                                     '<rect x="2" y="6" width="18" height="12" rx="3" fill="#333"/><circle cx="8" cy="12" r="4" fill="%s"/>') % lens + '</svg>')
        bottom = ('<div class="foot-space"></div><div class="press" aria-hidden="true">'
                  + cam(False, '#fff') + cam(True, '#fff') + cam(False, '#fff') + cam(True, '#ff2d8a') + '</div>')
    el.insert(0, BeautifulSoup(under, 'html.parser'))
    el.select_one('.ftab').insert_after(BeautifulSoup(top, 'html.parser'))
    tools = el.select_one('.st-tools')
    tools.insert_after(BeautifulSoup(bottom, 'html.parser'))

GN_WRITERS = []

def decorate_gn(el, title, n):
    w = el.get('data-writer', 'Guest')
    if w not in GN_WRITERS:
        GN_WRITERS.append(w)
    W = html.escape(w)
    under = ('<div class="sky" aria-hidden="true"></div><div class="rays" aria-hidden="true"></div>'
             '<div class="night" aria-hidden="true"><i class="star" style="left:12%;top:18%"></i><i class="star" style="left:78%;top:12%"></i>'
             '<i class="star" style="left:30%;top:40%"></i><i class="star" style="left:88%;top:46%"></i><i class="star" style="left:58%;top:24%"></i></div>'
             '<div class="rainbow" aria-hidden="true"></div>'
             '<div class="sunlit" aria-hidden="true"></div>'
             '<div class="cloud c1" aria-hidden="true"></div><div class="cloud c2" aria-hidden="true"></div><div class="cloud c3" aria-hidden="true"></div>'
             '<svg class="birds" viewBox="0 0 60 20" aria-hidden="true"><path d="M2 10q5-6 10 0q5-6 10 0M30 6q4-5 8 0q4-5 8 0M44 14q3-4 6 0q3-4 6 0" fill="none" stroke="#3a4a63" stroke-width="1.6" stroke-linecap="round"/></svg>'
             '<i class="spark" style="left:14%;top:30%"></i><i class="spark" style="left:72%;top:58%;animation-delay:1.1s"></i><i class="spark" style="left:40%;top:82%;animation-delay:2.2s"></i>'
             '<div class="sun" aria-hidden="true"></div>'
             '<div class="gtitle" aria-hidden="true"><b>Good News</b><span>FOR ONCE</span></div>')
    top = (f'<div class="ribbon" aria-hidden="true"><svg viewBox="0 0 24 24" width="18" height="18"><circle cx="12" cy="12" r="5" fill="#ffb703"/>'
           + ''.join(f'<rect x="11" y="1" width="2" height="4" rx="1" fill="#ffb703" transform="rotate({a} 12 12)"/>' for a in range(0, 360, 45))
           + f'</svg><small>FILED BY</small><b>{W}</b><small>GUEST</small></div>')
    el.insert(0, BeautifulSoup(under, 'html.parser'))
    el.select_one('.ftab').insert_after(BeautifulSoup(top, 'html.parser'))

calls_all = []
STORYCOUNT = {}
HEADLINES = []
STORY_IDS = set()

def origin_of(cid):
    v = CALLS.get(cid)
    return v if isinstance(v, str) else None

def note_of(cid):
    v = CALLS.get(cid)
    return v.get('note') if isinstance(v, dict) else None

def issue_of(sid):
    return int(re.match(r'i(\d+)-', sid).group(1))

def issue_block(n, week, latest):
    raw = open(os.path.join(ROOT, 'src', f'issue{n}.html')).read()
    body = raw.split('<div class="page">', 1)[1]
    soup = BeautifulSoup(body, 'html.parser')
    for x in soup.select('.m2, .foot, .sig, .burn, .chat'):  # group-chat quotes live in Best reactions on the site
        x.decompose()
    sec = 'Breaking'
    # walk top-level children in order
    for el in list(soup.children):
        if not getattr(el, 'name', None):
            continue
        cls = el.get('class', [])
        if 'sec' in cls:
            sec = el.get_text(strip=True)
            el.name = 'h3'
            el['data-f'] = SEC_FILTER.get(sec, 'other')
            if el.get('style'):
                el['style'] = el['style'].replace('margin-top:12px', 'margin-top:22px')
            continue
        if 'brk' in cls or 'story' in cls:
            f = 'breaking' if 'brk' in cls else SEC_FILTER.get(sec, 'other')
            h = el.find('h3')
            title = h.get_text(' ', strip=True)
            HEADLINES.append(title)
            sid = f'i{n}-{slug(title)}'
            STORY_IDS.add(sid)
            el['id'] = sid
            el['data-f'] = f
            STORYCOUNT[n] = STORYCOUNT.get(n, 0) + 1
            label = 'BREAKING' if f == 'breaking' else sec.upper()
            color = {'breaking': '#141416', 'foreign': '#d97706', 'domestic': '#e5384f', 'markets': '#8e3fa6', 'circus': '#0f8b8d', 'good': '#1a7fd4'}.get(f, '#6b6e78')
            # a Breaking story can also carry its section (data-sec="Domestic"): tab label + second filter
            bsec = el.get('data-sec') if f == 'breaking' else None
            if bsec:
                el['data-f2'] = SEC_FILTER.get(bsec, 'other')
            tlabel = (' · ' + html.escape(bsec.upper()) if bsec else '') if f == 'breaking' else ' · ' + html.escape(label)
            el.insert(0, BeautifulSoup(f'<span class="ftab" style="--tab:{color}" aria-hidden="true">FILE {STORYCOUNT[n]:02d}{tlabel}</span>', 'html.parser'))
            el['class'] = cls + ['reveal']
            h.name = 'h3' if 'brk' in cls else 'h4'
            h['class'] = ['hl']
            inner = h.decode_contents()
            h.clear()
            h.append(BeautifulSoup(f'<span>{inner}</span>', 'html.parser'))
            tools = BeautifulSoup(
                f'<div class="st-tools">{src_html(srcs_for(n, title))}'
                f'<button class="share" type="button" data-id="{sid}" data-title="{html.escape(title)}" '
                f'aria-label="Share this story: {html.escape(title)}">{SHARE_SVG}<span>Share</span></button></div>',
                'html.parser')
            # wrap every text block so the redaction bar covers the whole story
            for t in el.select('.dek, .bl') + [x for x in el.find_all('p', recursive=False) if not x.get('class')]:
                inner_t = t.decode_contents()
                t.clear()
                t.append(BeautifulSoup(f'<span class="rd">{inner_t}</span>', 'html.parser'))
            el.append(tools)
            if 'bc' in cls:
                decorate_bc(el, title, n)
            if 'gn' in cls:
                decorate_gn(el, title, n)
            continue
        if 'score' in cls:
            el['data-f'] = 'calls'
            el['class'] = cls + ['reveal']
            for k, r in enumerate(el.select('.row'), 1):
                r.append(BeautifulSoup('<span class="ci" aria-hidden="true">CALLED IT</span>', 'html.parser'))
                lab = r.find('b').get_text(strip=True)
                ok = '✓' in r.find(class_='ck').get_text() or True
                r['id'] = f'call-{n}-{k}'
                calls_all.append((n, lab, ok, f'call-{n}-{k}'))
                # link back to where the call was first made (or show the note it was made in)
                cid = f'call-{n}-{k}'
                back = ''
                if note_of(cid):
                    back = f'<span class="c-back c-note">{html.escape(note_of(cid))}</span>'
                elif origin_of(cid):
                    o = origin_of(cid)
                    back = f'<a class="c-back" href="#{o}">See the original call · Issue {issue_of(o)} ↑</a>'
                if back:
                    txt = [c for c in r.find_all('div', recursive=False) if 'ck' not in (c.get('class') or [])][0]
                    txt.append(BeautifulSoup(back, 'html.parser'))
            cs = sources.get(str(n), {}).get('__calls')
            if cs:
                el.append(BeautifulSoup(f'<div class="st-tools">{src_html(cs)}</div>', 'html.parser'))
            continue
        # placeholder boxes (e.g. "Coming next week") belong to the calls section
        if el.name == 'div' and 'Coming next week' in el.get_text():
            el['data-f'] = 'calls'
    # split: the sticky stack of stories, then the tail (scorecard, chat...) so the stack
    # closes as one pile before the tail scrolls in
    tops = [x for x in soup.children if getattr(x, 'name', None)]
    # the scorecard leads the issue (above Breaking), with its heading
    lead = []
    for i, x in enumerate(tops):
        if 'score' in x.get('class', []):
            if i and tops[i - 1].name == 'h3' and tops[i - 1].get('data-f') == 'calls':
                lead.append(tops[i - 1])
            lead.append(x)
    tops = [x for x in tops if x not in lead]
    last = max([i for i, x in enumerate(tops) if set(x.get('class', [])) & {'story', 'brk'}], default=len(tops) - 1)
    stack = ''.join(str(x) for x in lead) + ''.join(str(x) for x in tops[:last + 1])
    # the folder cover slides over the pile at the end of the stories, then everything leaves together
    stack += '<!--CLOSER-->'
    tail = ''.join(str(x) for x in tops[last + 1:]).replace('</div></body></html>', '')
    content = stack + ('\n  </div>\n  <div class="ibody itail">\n  ' + tail if tail.strip() else '')
    wa = 'https://wa.me/?text=' + quote(f'Re: Off the Record, Issue {n} — ')
    dn = f'data-n="{n}" ' if VIEWS else ''
    to_stand = '<button type="button" class="to-stand" data-view="stand">← Back to the newsstand</button>\n  ' if VIEWS else ''
    nextup = ''
    if VIEWS:
        prev = (f'<button type="button" data-open="{n-1}">← Issue No. {n-1}</button>'
                if any(x['n'] == n - 1 for x in issues) else '')
        nextup = ('\n  <nav class="next-up" aria-label="Keep reading">'
                  f'<p class="nu-k">END OF ISSUE NO. {n}</p><p class="nu-h">Keep reading</p>'
                  f'<div class="nu-b">{prev}<button type="button" data-view="stand">Back issues</button>'
                  '<button type="button" data-view="doom">Doomscroll everything</button></div></nav>')
    # the folder cover slides over the pile at the end of the stories; its empty space holds Keep reading
    content = content.replace('<!--CLOSER-->', f'<div class="closer"><span class="ctab" aria-hidden="true">OFF THE RECORD</span>'
              f'<span class="cno" aria-hidden="true">ISSUE NO. {n}</span><span class="cfile" aria-hidden="true">END OF FILE</span>'
              f'<span class="cstamp2" aria-hidden="true">FILE CLOSED</span>{nextup}</div>', 1)
    nextup = ''
    return f'''<article class="issue{' latest' if latest else ''}" id="issue-{n}" {dn}aria-labelledby="h-issue-{n}">
  {to_stand}<header class="ihead"><h2 id="h-issue-{n}">Issue No. {n}</h2><span class="idate">{datetime.datetime.strptime(week, "%b %d, %Y").strftime("%A")}, {week}</span></header>
  <div class="iactions">
    <button class="listen" type="button" aria-pressed="false"><span aria-hidden="true">▶</span> Listen</button>
    <a class="reply" href="{wa}" target="_blank" rel="noopener">Reply on WhatsApp</a>
    <a class="pdf" href="issues/off-the-record-issue-{n}.pdf">PDF</a>
  </div>
  <div class="ibody">
  {content}
  </div>
  <button class="expand" type="button">Show the full issue</button>{nextup}
</article>'''

arts = [issue_block(i['n'], i['week'], k == 0) for k, i in enumerate(issues)]

def breaking_title(n):
    soup = BeautifulSoup(open(os.path.join(ROOT, 'src', f'issue{n}.html')).read(), 'html.parser')
    h = soup.select_one('.brk h3')
    return h.get_text(' ', strip=True) if h else ''

import datetime
covers = ''
for i in issues[1:]:
    covers += (f'<a class="cov" href="#issue-{i["n"]}"><span class="t">Off the Record</span>'
               f'<span class="n">ISSUE NO. {i["n"]} · {i["week"].upper().replace(", 2026", "")}</span>'
               f'<span class="st" aria-hidden="true">NOT FOR DISTRIBUTION</span>'
               f'<span class="b"><span class="lab2">BREAKING</span><span class="h">{html.escape(breaking_title(i["n"]))}</span></span></a>')
try:
    nxt = datetime.datetime.strptime(issues[0]['week'], '%b %d, %Y') + datetime.timedelta(days=1)
    while nxt.weekday() not in (1, 3):  # issues go out Tuesdays and Thursdays
        nxt += datetime.timedelta(days=1)
    nxt_s = nxt.strftime('%b %-d').upper()
except Exception:
    nxt_s = 'SOON'
covers += f'<div class="cov next" aria-hidden="true">ISSUE NO. {issues[0]["n"] + 1}<br>COMING {nxt_s}</div>'
back = f'''<section class="back" id="back" aria-labelledby="h-back">
  <div class="pin"><div class="bhead"><h2 id="h-back">Back issues</h2><p>Tap a cover to read it.</p></div>
  <div class="strip" id="strip">{covers}</div></div>
</section>'''
if not VIEWS:
    arts.insert(1, back)

# Prediction tracker
hits = sum(1 for c in calls_all if c[2]); total = len(calls_all)
pct = round(100 * hits / total) if total else 0
def call_row(n, lab, cid):
    o, note = origin_of(cid), note_of(cid)
    pills = ''
    if note:
        pills += f'<span class="c-note">{html.escape(note)}</span>'
    elif o:
        pills += f'<a class="c-orig" href="#{o}">Called in Issue {issue_of(o)} →</a>'
    pills += f'<a class="c-conf" href="#{cid}">Came true · Issue {n} ✓</a>'
    return (f'<li><span class="ck" aria-hidden="true">✓</span><div class="cw"><span class="cl">{html.escape(lab)}</span>'
            f'<span class="cls">{pills}</span></div></li>')

call_rows = ''.join(call_row(n, lab, cid) for n, lab, ok, cid in calls_all)
# every origin must point at a real story, or its link would go nowhere
for cid in CALLS:
    o = origin_of(cid)
    if o and o not in STORY_IDS:
        print(f'WARNING: calls.json: {cid} -> {o} is not a story id')
tracker = f'''<div class="drawer-bg" id="drawer-bg" hidden></div>
<aside class="drawer" id="calls" aria-labelledby="h-calls" aria-hidden="true" data-lenis-prevent>
  <button type="button" class="drawer-x" aria-label="Close">✕</button>
  <h2 id="h-calls">Called it</h2>
  <p class="sub">Every prediction that came true. Tap one to see it.</p>
  <ul class="calls">{call_rows}</ul>
</aside>
<button type="button" class="calls-btn fab" aria-expanded="false" aria-controls="calls" aria-label="Called it: {total} predictions that came true"><span class="fab-n">{total}</span><span class="fab-t">CALLED IT</span><span class="fab-ck" aria-hidden="true">✓</span></button>'''

# "Fucked it": takes I got objectively wrong (idea by Lucas & Nikko). Each row jumps to where I
# said it (red highlight) and links out to what actually happened.
FUCKED = J('fuckedit.json') if os.path.exists(os.path.join(ROOT, 'fuckedit.json')) else []
def fucked_row(k, f):
    if f['id'] not in STORY_IDS:
        print(f"WARNING: fuckedit.json: {f['id']} is not a story id")
    t, u = f['src']
    return (f'<li><span class="xk" aria-hidden="true">✗</span><div class="cw"><span class="cl">{html.escape(f["label"])}</span>'
            f'<span class="ft">{html.escape(f["truth"])}</span><span class="cls">'
            f'<a class="f-orig" href="#{f["id"]}" data-fx="{k}">Where I said it · Issue {issue_of(f["id"])} ✗</a>'
            f'<a class="f-real" href="{html.escape(u)}" target="_blank" rel="noopener">What actually happened ↗</a>'
            f'</span><span class="fsrc">{html.escape(t)}</span></div></li>')
if FUCKED:
    tracker += f'''
<aside class="drawer fdrawer" id="fucked" aria-labelledby="h-fucked" aria-hidden="true" data-lenis-prevent>
  <button type="button" class="drawer-x" aria-label="Close">✕</button>
  <div class="fhead"><h2 id="h-fucked">Fucked it</h2><span class="fcred">Idea by<br>Lucas &amp; Nikko</span></div>
  <p class="sub">Every take I got objectively wrong. Tap one to see where I said it, then what really happened.</p>
  <ul class="calls fucked">{''.join(fucked_row(k, f) for k, f in enumerate(FUCKED))}</ul>
</aside>
<button type="button" class="fucked-btn fab fab-l" aria-expanded="false" aria-controls="fucked" aria-label="Fucked it: {len(FUCKED)} takes I got wrong"><span class="fab-n">{len(FUCKED)}</span><span class="fab-t">FUCKED IT</span><span class="fab-ck" aria-hidden="true">✗</span></button>'''

# Best reactions
rx = ''
for r in reactions:
    b = ''
    for m in r['msgs']:
        if m.get('me'):
            b += f'<div class="bub r"><span class="nm">{html.escape(m["from"])}</span>{html.escape(m["text"])}</div>'
        else:
            b += f'<div class="bub l"><span class="nm">{html.escape(m["from"])}</span>{html.escape(m["text"])}</div>'
    rx += f'<figure class="thread"><figcaption>After <a href="#issue-{r["after"]}">Issue {r["after"]}</a></figcaption>{b}</figure>'
reacts = f'''<section class="panel" id="reactions" aria-labelledby="h-rx">
  <h2 id="h-rx">Best reactions</h2>
  <p class="sub">Straight from the group chat.</p>
  <div class="rx-window" data-lenis-prevent tabindex="0" aria-label="Group chat reactions, scrollable">{rx}</div>
  {'<p class="rx-more">Scroll inside the box for more ↓</p>' if len(reactions) > 1 else ''}
</section>'''

filters = ''.join(f'<button type="button" class="fl" data-f="{k}" aria-pressed="{"true" if k=="all" else "false"}">{v}</button>'
                  for k, v in [('all', 'All'), ('breaking', 'Breaking'), ('foreign', 'Foreign Affairs'),
                               ('domestic', 'Domestic'), ('markets', 'Markets'), ('circus', 'Bread &amp; Circuses'), ('good', 'Good News'), ('calls', "Last Week's Call")])
bcchips = ''.join([f'<button type="button" class="bcc" data-w="all" aria-pressed="true">Everyone</button>'] +
                  [f'<button type="button" class="bcc" data-w="{html.escape(w)}" aria-pressed="false">{html.escape(w)}</button>' for w in WRITERS] +
                  ['<button type="button" class="bcc" data-k="sports" aria-pressed="false">Sports only</button>',
                   '<button type="button" class="bcc" data-k="media" aria-pressed="false">Media only</button>'])
gnchips = ''.join([f'<button type="button" class="gnc" data-w="all" aria-pressed="true">Everyone</button>'] +
                  [f'<button type="button" class="gnc" data-w="{html.escape(w)}" aria-pressed="false">{html.escape(w)}</button>' for w in GN_WRITERS])
LOGO = '<svg class="logo" width="52" height="52" viewBox="0 0 100 100" aria-hidden="true" focusable="false"><rect x="4" y="4" width="92" height="92" rx="20" fill="#fff" stroke="#111" stroke-width="4"/><rect x="16" y="22" width="56" height="13" rx="1.5" fill="#111"/><rect x="16" y="41" width="68" height="18" rx="1.5" fill="#e5384f"/><text x="22" y="55" font-family="IBM Plex Mono, monospace" font-weight="700" font-size="14" fill="#fff" letter-spacing="2">OTR</text><rect x="16" y="65" width="46" height="13" rx="1.5" fill="#111"/></svg>'
L = issues[0]['n']
# special-edition intro for the latest issue only (e.g. "special": "cyber" in issues.json)
intro = ''
if issues[0].get('special') == 'cyber':
    intro = (f'<section class="cyintro" id="cyintro" aria-label="Special edition: Happy Cyber Month">'
             f'<pre class="rain" aria-hidden="true"></pre><div class="scan" aria-hidden="true"></div>'
             f'<div class="box"><p class="p" aria-hidden="true">root@off-the-record:~$ ./issue{L}</p>'
             f'<h2 class="big" data-text="HAPPY CYBER MONTH!">HAPPY CYBER MONTH!</h2>'
             f'<p class="oct">(technically it was Oct)</p>'
             f'<p class="sub">A special edition of Off the Record</p>'
             f'<p class="go" aria-hidden="true">SCROLL FOR ISSUE NO. {L} ↓</p></div></section>\n')
# preview-only pieces: view switcher, back-issues newsstand, and their head/script additions
TITLE = "Off the Record · What your feed won't tell you"
HEAD_EXTRA = ''
VIEWS_JS = ''
SWITCH = ''
STAND = ''
TOGGLE = f'  <label class="toggle"><input type="checkbox" id="showall"> <span>Show all issues</span><small>Off: latest issue plus the back-issue strip. On: every issue in full.</small></label>\n'
if VIEWS:
    TOGGLE = ''
    HEAD_EXTRA = '<link rel="stylesheet" href="views.css">\n' + ('<meta name="robots" content="noindex">\n' if PREVIEW else '')
    VIEWS_JS = '<script src="views.js" defer></script>\n'
    SWITCH = ('\n<div class="views" role="group" aria-label="How to read">'
              '<button type="button" data-view="latest" aria-pressed="true">Latest</button>'
              '<button type="button" data-view="stand" aria-pressed="false">Back issues</button>'
              '<button type="button" data-view="doom" aria-pressed="false">Doomscroll</button></div>\n'
              '<div class="doomorder" role="group" aria-label="Order" hidden>'
              '<button type="button" data-order="new" aria-pressed="true">Newest first</button>'
              '<button type="button" data-order="old" aria-pressed="false">Oldest first</button></div>')
    dossiers = ''
    for k, i in enumerate(issues):
        n = i['n']
        theme = i.get('theme') or i.get('special') or 'manila'
        week = i['week']
        wd = datetime.datetime.strptime(week, '%b %d, %Y').strftime('%A')
        kick = {'cyber': '<span class="d-kick">HAPPY CYBER MONTH!</span>',
                'war': '<span class="d-kick">&#9876; WAR FILE</span><span class="d-holes" aria-hidden="true"></span>'}.get(theme, '')
        dossiers += (f'<button type="button" class="dossier th-{theme}" data-open="{n}">'
                     f'<span class="d-tab">FILE NO. {n}</span>'
                     f'<span class="d-date">{wd}, {week}</span>{kick}'
                     '<span class="d-brk">BREAKING</span>'
                     f'<span class="d-h">{html.escape(breaking_title(n))}</span>'
                     f'<span class="d-n">{STORYCOUNT.get(n, 0)} stories</span>'
                     f'<span class="d-st" aria-hidden="true">{"NEW" if k == 0 else ("TOP SECRET" if theme == "war" else "NOT FOR DISTRIBUTION")}</span>'
                     '</button>')
    stacks = ''.join(f'<span class="stack"><b>{html.escape(breaking_title(i["n"]))}</b></span>'
                     for i in issues[:3])
    STAND = ('<section class="stand" id="stand" aria-labelledby="h-stand" hidden>\n'
             '  <div class="kiosk">\n'
             '    <div class="roof" aria-hidden="true"><span class="frieze"></span><span class="sign">NEWS · OFF THE RECORD · ALL EDITIONS</span><span class="bulbs"></span></div>\n'
             '    <div class="booth">\n'
             '      <div class="stand-in">\n'
             '        <h2 id="h-stand">Back issues</h2>\n'
             '        <p class="sub">Every file on the rack. Pick one.</p>\n'
             '        <span class="card c1" aria-hidden="true">ALL FILES<br><b>FREE</b></span>\n'
             f'        <div class="rack">{dossiers}</div>\n'
             '      </div>\n'
             '    </div>\n'
             f'    <div class="counter" aria-hidden="true">{stacks}</div>\n'
             '  </div>\n'
             '  <div class="street" aria-hidden="true"><span class="crate"></span><span class="box"></span><span class="card c2">EXTRA!<br>EXTRA!</span></div>\n'
             '</section>\n')
page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<meta name="description" content="Off the Record: a weekly newsletter. Every issue, newest first.">
<meta name="color-scheme" content="light dark">
<meta property="og:type" content="website">
<meta property="og:title" content="Off the Record · Issue No. {L}">
<meta property="og:description" content="What your feed won't tell you. Every issue, newest first.">
<meta property="og:url" content="{BASE}">
<meta property="og:image" content="{BASE}media/og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Off the Record masthead with a red Not for Distribution stamp">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#eceef2" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0e0f12" media="(prefers-color-scheme: dark)">
<link rel="icon" href="media/icon.png">
<link rel="stylesheet" href="style.css">
{HEAD_EXTRA}<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<a class="skip" href="#issue-{L}">Skip to the latest issue</a>
<section class="cover" id="cover" aria-label="Off the Record">
  <div class="pin">
    <header class="mast" id="folder">
      {LOGO}
      <div class="box"><h1>Off the Record</h1><p class="tg">What your feed won't tell you</p></div>
      <p class="il">A weekly newsletter · Montreal</p>
      <p class="il2">Latest: Issue No. {L} · {issues[0]['week']}</p>
      <div class="stamp" id="cstamp" aria-hidden="true">NOT FOR DISTRIBUTION</div>
    </header>
    <p class="hint" id="hint" aria-hidden="true">SCROLL TO OPEN THE FILE ↓</p>
  </div>
</section>
{intro}<div class="col">
{SWITCH}
{reacts}
<div class="controls">
  <div class="filters" role="group" aria-label="Show only one section">{filters}</div>
  <div class="bcf" role="group" aria-label="Bread and Circuses writers" hidden>{bcchips}</div>
  <div class="gnf" role="group" aria-label="Good News writers" hidden>{gnchips}</div>
{TOGGLE}</div>
<p class="sr-only" id="announce" aria-live="polite"></p>
{STAND}<main>
{chr(10).join(arts)}
</main>
<footer class="signoff">
  <p class="sig">— C.</p>
  <p class="burn">BURN AFTER READING</p>
</footer>
</div>
{tracker}
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script src="vendor/lenis.min.js" defer></script>
<script src="vendor/gsap.min.js" defer></script>
<script src="vendor/ScrollTrigger.min.js" defer></script>
<script src="app.js" defer></script>
{VIEWS_JS}</body>
</html>'''
import hashlib
def ver(f):
    return hashlib.md5(open(os.path.join(ROOT, f), 'rb').read()).hexdigest()[:8]
assets = ['style.css', 'app.js', 'vendor/lenis.min.js', 'vendor/gsap.min.js', 'vendor/ScrollTrigger.min.js']
if VIEWS:
    assets += ['views.css', 'views.js']
for f in assets:
    page = page.replace(f'"{f}"', f'"{f}?v={ver(f)}"')
# "Fucked it": mark only the sentences I got wrong, not the whole story
for k, f in enumerate(FUCKED):
    for q in f.get('quotes', []):
        qh = html.escape(q, quote=False)
        if qh not in page:
            print(f'WARNING: fuckedit.json: quote not found: {q}')
        page = page.replace(qh, f'<mark class="fx" data-fx="{k}">{qh}</mark>', 1)
out = os.path.join(ROOT, PREVIEW) if PREVIEW else os.path.join(ROOT, 'index.html')
open(out, 'w').write(page)
print('built', len(arts), 'issues,', total, 'calls')
