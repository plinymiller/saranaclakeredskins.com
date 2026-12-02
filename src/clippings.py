"""Newspaper clippings archive for saranaclakeredskins.com.

Data: src/clippings_data/clippings.json (scans in /clippings/img/) and honors_compiled.json.
Pages: /clippings.html (filterable archive) and /clippings/<id>.html (zoomable scan + transcription).
Helpers season_strip() and class_strip() add "In the papers" strips to season and class-year pages.
"""
import json
import re
from html import escape as _esc
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "clippings_data"
OUT = ROOT / "clippings"
CONTACT = "brian@b-tuff.co"


def E(s) -> str:
    return _esc(str(s)) if s is not None else ""


def load():
    return json.loads((DATA / "clippings.json").read_text(encoding="utf-8"))


def load_honors():
    p = DATA / "honors_compiled.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def submit_href(subject="Clipping for the Saranac Lake archive"):
    body = ("Hi! I have a clipping for the archive.\n\nPaper and date (if known):\nWho or what it's about:\nClass year(s):\n\n"
            "Please attach a photo or scan of the clipping. A phone photo taken straight on in good light is fine.\n")
    return f"mailto:{CONTACT}?subject={quote(subject)}&body={quote(body)}"


def paper_line(c, short=False):
    p = c["paper"]
    if c.get("paper_status") == "probable":
        p += " (probably)"
    bits = [E(p), E(c["date_display"])]
    if c.get("page") and not short:
        bits.append(f"page {E(c['page'])}")
    return " &middot; ".join(bits)


def sl_names(c, n=4):
    names = [p["name"] for p in c["people"]]
    s = ", ".join(names[:n])
    return s + (f" and {len(names) - n} more" if len(names) > n else "")


def classes_label(c):
    a, b = c["class_years"][0], c["class_years"][-1]
    return f"Classes of {a}&ndash;{str(b)[-2:]}"


def card(c, prefix="", heading="h3"):
    return (f'<li class="clip-card" data-cy="{" ".join(map(str, c["class_years"]))}" data-sport="{E(c["sport"])}" data-dec="{c["decade"]}" '
            f'data-paper="{E(c["paper"])}" data-q="{E((c["headline"] + " " + c["transcription"] + " " + " ".join(p["name"] for p in c["people"])).lower())}">'
            f'<a href="{prefix}clippings/{c["id"]}.html"><span class="clip-th"><img src="{prefix}{c["thumb"]}" width="{c["tw"]}" height="{c["th"]}" alt="" loading="lazy"></span>'
            f'<span class="clip-meta">{c["sport"]} &middot; Fall {c["season"]}</span>'
            f'<{heading} class="clip-h">{E(c["headline"])}</{heading}>'
            f'<span class="clip-src">{paper_line(c, True)}</span>'
            f'<span class="clip-names"><b>Saranac Lake:</b> {E(sl_names(c))}</span>'
            f'<span class="clip-cy">{classes_label(c)}</span></a></li>')


def honors_rows(c_list, compiled, prefix=""):
    rows = []
    for c in c_list:
        for p in c["people"]:
            flag = ' <span class="flag" title="Listed as &ldquo;Saranac&rdquo;; probably Saranac Lake, not confirmed">&ldquo;Saranac&rdquo;</span>' if p.get("flag") else ""
            rows.append(f'<li><b>{E(p["name"])}</b>{flag}, {E(p["honor"])} <span class="hsrc">Source: <a href="{prefix}clippings/{c["id"]}.html">{paper_line(c, True)} clipping</a></span></li>')
    for h in compiled:
        rows.append(f'<li><b>{E(h["name"])}</b>, {E(h["honor"])} <span class="hsrc">Source: compiled league records ({E(h["source"])})</span></li>')
    return rows


def season_strip(year, prefix="../"):
    cl = [c for c in load() if c["season"] == year]
    hon = [h for h in load_honors() if h["season"] == year]
    if not cl and not hon:
        return ""
    out = ['<section class="papers-strip" aria-labelledby="pp-h"><div class="pp-head"><h2 class="h2" id="pp-h">In the papers</h2>'
           f'<a class="pp-all" href="{prefix}clippings.html">All clippings</a></div>']
    if cl:
        out.append(f'<ul class="clip-grid">{"".join(card(c, prefix) for c in cl)}</ul>')
    rows = honors_rows(cl, hon, prefix)
    if rows:
        out.append('<h3 class="pp-sub">Honors named in the papers <span class="cand">Candidates</span></h3>'
                   '<p class="fine">Names as printed. We list them here as candidates until someone confirms each player and spelling.</p>'
                   f'<ul class="honor-list">{"".join(rows)}</ul>')
    out.append("</section>")
    return "".join(out)


def class_strip(year, prefix=""):
    cl = [c for c in load() if year in c["class_years"]]
    if not cl:
        return ""
    return (f'<section class="papers-strip class-strip wrap-inner" aria-labelledby="pp-h"><div class="pp-head"><h2 class="h2" id="pp-h">In the papers</h2>'
            f'<a class="pp-all" href="{prefix}clippings.html?cy={year}">All clippings for the Class of {year}</a></div>'
            f'<p class="fine">Football clippings from the falls when the Class of {year} was in school. Each one lists the Saranac Lake players it names.</p>'
            f'<ul class="clip-grid">{"".join(card(c, prefix) for c in cl)}</ul></section>')


def build(g: dict) -> None:
    head, header, footer, year_file = g["head"], g["header"], g["footer"], g["year_file"]
    clips = sorted(load(), key=lambda c: c["season"])
    OUT.mkdir(exist_ok=True)
    css = '<link rel="stylesheet" href="assets/clippings.css?v=1">\n</head>'

    def up(html):
        return re.sub(r'(href|src)="(?!https?:|mailto:|#|/|\.\./|data:)([^"]*)"', r'\1="../\2"', html)

    # ---------- archive ----------
    cys = sorted({y for c in clips for y in c["class_years"]})
    decs = sorted({c["decade"] for c in clips})
    papers = sorted({c["paper"] for c in clips}, key=lambda p: (p.startswith("Unidentified"), p))
    sports = sorted({c["sport"] for c in clips})
    opt = lambda vals, fmt=str: "".join(f'<option value="{E(v)}">{E(fmt(v))}</option>' for v in vals)
    crops_html = (DATA / "crops_section.html").read_text(encoding="utf-8")
    body = f"""<main id="main" class="wrap clip-main">
<header class="pagehead"><span class="label">Newspaper clippings</span><h1>In the papers</h1>
<p class="lede">Clippings about Saranac Lake High School teams, each with a scan you can zoom and the text typed out so you can search it. Every clipping is also filed under the season it covers and the classes that were in school that fall.</p></header>
<div class="clip-intro">
  <p><b>{len(clips)} clippings</b> so far, all football, {clips[0]["season"]} to {clips[-1]["season"]}. Most are All-Northern and All-NAC all-star teams.</p>
  <a class="btn" href="#send">Send us a clipping</a>
</div>
<form class="filters clip-filters" role="search" aria-label="Filter clippings" onsubmit="return false">
  <label class="sr-only" for="f-q">Search names and text</label><input type="search" id="f-q" placeholder="Search names or text">
  <label class="sr-only" for="f-cy">Class year</label><select id="f-cy"><option value="">Any class year</option>{opt(cys, lambda y: f"Class of {y}")}</select>
  <label class="sr-only" for="f-sport">Sport</label><select id="f-sport"><option value="">Any sport</option>{opt(sports)}</select>
  <label class="sr-only" for="f-dec">Decade</label><select id="f-dec"><option value="">Any decade</option>{opt(decs, lambda d: f"{d}s")}</select>
  <label class="sr-only" for="f-paper">Paper</label><select id="f-paper"><option value="">Any paper</option>{opt(papers)}</select>
  <button type="button" class="btn ghost" id="f-reset">Reset</button>
</form>
<p class="sb-count" id="clip-count" aria-live="polite">{len(clips)} clippings</p>
<ul class="clip-grid lg" id="clip-list">{"".join(card(c, "", "h2") for c in clips)}</ul>
<p class="empty" id="clip-empty" hidden>No clippings match. Try another class year or decade, or <a href="#send">send us one</a>.</p>

<div class="crops-sec" id="newly-found">
<header class="pagehead"><p class="kicker">Newly found</p><h2 class="h2">Saranac Lake football in the papers, 1937&ndash;1977</h2>
<p class="lede">Two sports pages from the <i>Ogdensburg Journal</i> (November 16, 1940 and November 6, 1969), plus eight All-Northern football clippings. The 1940 All-Northern team lists Doty of Saranac Lake at left tackle on the second team. The 1969 roster names John Sargent of Saranac Lake.</p>
<p class="fine">Seven of the smaller clippings do not show a paper name, and their dates are estimated as November of each year.</p></header>
{crops_html}
</div>

<section class="clip-send" id="send" aria-labelledby="send-h">
  <h2 class="h2" id="send-h">Send us a clipping</h2>
  <p>Have a clipping in a scrapbook or a box? Take a photo of it, straight on and in good light, and email it to us. Tell us the paper and date if you know them, and who's in it. We'll type it out, file it under the right season and class years, and credit you if you'd like.</p>
  <p><a class="btn" href="{E(submit_href())}">Email a clipping</a> <span class="fine">or write to <a href="mailto:{CONTACT}">{CONTACT}</a></span></p>
  <p class="fine">Please send only the clipping and the details above. Don't send addresses, phone numbers or other private information about anyone.</p>
</section>

<section class="clip-rights" aria-labelledby="rights-h">
  <h2 class="h2" id="rights-h">Copyright and takedown</h2>
  <ul class="facts">
    <li>These clippings come from personal scrapbooks. Each one stays credited to the newspaper that printed it, and the paper owns its copyright.</li>
    <li>We show them for non-commercial school history only: cropped to the story about our teams, at reading size, with the text typed out. We never sell them.</li>
    <li>Anything published before 1931 is in the US public domain.</li>
    <li>If you hold the rights to a clipping and want it changed or removed, email <a href="mailto:{CONTACT}?subject=Clipping%20takedown%20request">{CONTACT}</a> and we will take it down promptly.</li>
  </ul>
  <p class="fine">How we source game scores and stories: <a href="football/credits.html">Sources and credits</a>.</p>
</section>
</main>"""
    html = head("Newspaper Clippings | Saranac Lake Redskins",
                "Newspaper clippings about Saranac Lake High School teams: zoomable scans with typed-out text, filed by class year, sport and decade.").replace("</head>", css)
    # Share card for the Facebook posts that link to /clippings.html
    html = re.sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="Newly found: Saranac Lake football in the papers, 1937&ndash;1977">', html)
    html = re.sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="Clippings from the Ogdensburg Journal and eight All-Northern football cuttings, 1937 to 1977. Send what you have to brian@b-tuff.co.">', html)
    html = re.sub(r'<meta property="og:image" content="[^"]*">', '<meta property="og:image" content="https://saranaclakeredskins.com/assets/clippings/og-1200x630.png">', html)
    html = re.sub(r'<meta property="og:image:alt" content="[^"]*">', '<meta property="og:image:alt" content="Newly found Saranac Lake football newspaper clippings, 1937 to 1977">', html)
    html += f'<body class="clips">\n{header("clippings")}\n{body}\n{footer()}\n<script src="assets/clippings.js?v=1" defer></script>\n</body>\n</html>\n'
    (ROOT / "clippings.html").write_text(html, encoding="utf-8")

    # ---------- one page per clipping ----------
    for i, c in enumerate(clips):
        prev_c = clips[i - 1] if i > 0 else None
        next_c = clips[i + 1] if i + 1 < len(clips) else None
        ppl = []
        for p in c["people"]:
            name = f'<a href="{E(p["link"])}">{E(p["name"])}</a>' if p.get("link") else E(p["name"])
            bits = [f'<span class="pc-honor">{E(p["honor"])}</span>']
            if p.get("class_year"):
                bits.append(f'<span class="pc-cy">Likely <a href="{year_file(p["class_year"])}">Class of {p["class_year"]}</a>. {E(p.get("class_note") or "")}</span>')
            elif p.get("class_note"):
                bits.append(f'<span class="pc-cy">{E(p["class_note"])}</span>')
            if p.get("flag"):
                bits.append(f'<span class="flag">Listed as &ldquo;Saranac&rdquo;</span>')
            if p.get("read_confidence") == "low":
                bits.append('<span class="flag">Hard to read</span>')
            if p.get("note"):
                bits.append(f'<span class="pc-note">{E(p["note"])}</span>')
            ppl.append(f'<li class="pchip"><span class="pc-name">{name}</span>{"".join(bits)}</li>')
        conf = "".join(f'<div class="note conflict"><strong>Check this</strong><p>{E(x)}</p></div>' for x in c.get("conflicts") or [])
        filed = [f'<a href="football/{c["season"]}.html">Fall {c["season"]} football season</a>'] + [f'<a href="{year_file(y)}">Class of {y}</a>' for y in c["class_years"]]
        nav = []
        if prev_c:
            nav.append(f'<a class="pn prev" href="clippings/{prev_c["id"]}.html">&larr; {prev_c["season"]}</a>')
        nav.append('<a class="pn up" href="clippings.html">All clippings</a>')
        if next_c:
            nav.append(f'<a class="pn next" href="clippings/{next_c["id"]}.html">{next_c["season"]} &rarr;</a>')
        body = f"""<nav class="crumbs" aria-label="Breadcrumb"><a href="clippings.html">Clippings</a> <span aria-hidden="true">/</span> <span aria-current="page">{c["season"]} {E(c["headline"][:40])}{"&hellip;" if len(c["headline"]) > 40 else ""}</span></nav>
<main id="main" class="wrap clip-main clip-one">
<header class="clip-head">
  <p class="label">{E(c["sport"])} &middot; Fall {c["season"]}</p>
  <h1>{E(c["headline"])}</h1>
  <p class="clip-byline">{paper_line(c)}</p>
  <p class="fine">{E(c["paper_note"])}</p>
</header>
<div class="clip-layout">
  <section class="viewer" aria-label="Scan of the clipping">
    <div class="vw-bar" role="toolbar" aria-label="Zoom">
      <button type="button" class="vw-b" data-z="out" aria-label="Zoom out">&minus;</button>
      <button type="button" class="vw-b" data-z="fit">Fit</button>
      <button type="button" class="vw-b" data-z="in" aria-label="Zoom in">+</button>
      <span class="vw-pct" aria-live="polite">Fit</span>
      <a class="vw-open" href="{c["image"]}" target="_blank" rel="noopener">Open full size</a>
    </div>
    <div class="vw-stage" tabindex="0" aria-label="Scan. Use the zoom buttons, or plus and minus keys, then scroll or drag to move around.">
      <img class="vw-img" src="{c["image"]}" width="{c["w"]}" height="{c["h"]}" alt="Newspaper scan: {E(c["headline"])}, {E(c["date_display"])}. The full text is typed out on this page.">
    </div>
    {f'<p class="fine">{E(c["image_note"])}</p>' if c.get("image_note") else ""}
  </section>
  <div class="clip-side">
    <section aria-labelledby="sl-h"><h2 class="h2" id="sl-h">Saranac Lake names</h2>
      <ul class="pchips">{"".join(ppl)}</ul>
      <p class="fine">Names are as printed. Class years are our best guess until confirmed. <a href="mailto:{CONTACT}?subject={quote("Clipping " + str(c["season"]) + ": correction")}">Know who this is?</a></p>
    </section>
    {conf}
    <section aria-labelledby="fl-h"><h2 class="h2" id="fl-h">Filed under</h2><ul class="filed">{"".join(f"<li>{x}</li>" for x in filed)}</ul></section>
  </div>
</div>
<section class="transcript" aria-labelledby="tx-h">
  <h2 class="h2" id="tx-h">Text of the clipping</h2>
  <p class="fine">Typed from the scan ({E(c["scope"])}). [?] marks a word we couldn&rsquo;t read clearly.</p>
  <div class="tx">{"".join(f"<p>{E(par)}</p>" for par in c["transcription"].split(chr(10) + chr(10)))}</div>
</section>
<p class="clip-credit">Clipping: {paper_line(c)}. &copy; the publisher. Shown for non-commercial school history. To have it changed or removed, email <a href="mailto:{CONTACT}?subject=Clipping%20takedown%20request">{CONTACT}</a>. From the Scores and Articles collection.</p>
<nav class="pager" aria-label="Clippings">{"".join(nav)}</nav>
</main>"""
        html = head(f"{c['season']}: {c['headline']} | Clippings | Saranac Lake Redskins",
                    f"{c['date_display']} newspaper clipping, {c['headline']}. Saranac Lake names: {sl_names(c, 6)}.").replace("</head>", css)
        html += f'<body class="clips">\n{header("clippings")}\n{body}\n{footer()}\n<script src="assets/clippings.js?v=1" defer></script>\n</body>\n</html>\n'
        (OUT / f"{c['id']}.html").write_text(up(html), encoding="utf-8")
    print(f"clippings: {len(clips)} pages")
