"""HTML report for the Plagiarism Check engine (reuses the ChetaMeck look)."""

import html
from datetime import datetime

from chetameck.report import _CSS, LOGO_MUCOS, sticker_uri

LABEL = {"green": "Low overlap", "yellow": "Check", "red": "High overlap",
         "na": "Not run"}
# The report never reproduces the manuscript: matched passages are shown as
# short excerpts only, so a report can be shared without republishing the text.
MAX_EXCERPT_WORDS = 40
COLORS = ["#ffd54f", "#81d4fa", "#a5d6a7", "#f48fb1", "#ce93d8", "#ffab91",
          "#b0bec5", "#c5e1a5"]

_EXTRA_CSS = """
.cards { display:flex; gap:12px; flex-wrap:wrap; margin:16px 0; }
.card { background:var(--panel); border-radius:8px; padding:12px 18px; min-width:150px; }
.card .big { font-size:1.8em; font-weight:600; }
.card .lbl { color:var(--muted); font-size:.85em; }
.src { background:var(--panel); border-radius:8px; margin:10px 0; padding:12px 16px;
       border-left:5px solid var(--na); }
.src.red { border-left-color:var(--red); } .src.yellow { border-left-color:var(--yellow); }
.src.green { border-left-color:var(--green); }
.src h4 { margin:0 0 4px; } .src .meta { color:var(--muted); font-size:.88em; }
.tag { display:inline-block; font-size:.75em; padding:1px 8px; border-radius:10px;
       background:var(--panel2); color:var(--muted); margin-left:6px; }
.pass { border-top:1px solid var(--line); margin-top:8px; padding-top:6px; font-size:.9em; }
.pass .a, .pass .b { padding:4px 8px; border-radius:4px; margin:2px 0; }
.pass .a { background:var(--panel2); } .pass .b { border:1px dashed var(--line); }
details summary { cursor:pointer; color:var(--link); }
.note { color:var(--muted); font-size:.9em; }
"""


def _e(x):
    return html.escape(str(x if x is not None else ""))


def _excerpt(text, limit=MAX_EXCERPT_WORDS):
    words = str(text or "").split()
    if len(words) <= limit:
        return " ".join(words)
    return " ".join(words[:limit]) + f" \u2026 [{len(words) - limit} more words]"


def _src_card(i, s):
    tl = ("green" if s["coverage"] < 0.05 else
          "yellow" if s["coverage"] < 0.15 else "red")
    if s["same_work"]:
        tl = "na"
    tags = f'<span class="tag">{_e(s.get("source", ""))}</span>'
    if s["same_work"]:
        tags += '<span class="tag">same work / earlier version - not counted</span>'
    if s["cited"]:
        tags += '<span class="tag">cited in reference list</span>'
    title = _e(s["title"] or s["name"])
    if s.get("url"):
        title = f'<a href="{_e(s["url"])}" target="_blank">{title}</a>'
    meta = " &middot; ".join(x for x in (_e(s.get("authors", "")),
                                         _e(s.get("year") or "")) if x)
    swatch = (f'<span style="background:{COLORS[(i - 1) % len(COLORS)]};'
              'padding:0 8px;border-radius:3px;margin-right:6px">&nbsp;</span>')
    passages = ""
    for p in s["passages"]:
        passages += (f'<div class="pass"><div class="a"><b>Manuscript '
                     f'({p["words"]} words):</b> {_e(_excerpt(p["manuscript"]))}</div>'
                     f'<div class="b"><b>Source:</b> {_e(_excerpt(p["source"]))}</div></div>')
    if s["n_runs"] > len(s["passages"]):
        passages += (f'<p class="note">{s["n_runs"] - len(s["passages"])} more '
                     'matching passages not shown.</p>')
    if s["same_work"] and s["n_runs"]:
        # an earlier version of the same work can match almost the whole text
        body = (f'<p class="note">{s["n_runs"]} matching passage(s) with this '
                'version of the same work; not shown.</p>')
    elif s["n_runs"]:
        body = (f"<details><summary>{s['n_runs']} matching passage(s)</summary>"
                f"{passages}</details>")
    else:
        body = '<p class="note">No passage of 8+ identical words.</p>'
    return (f'<div class="src {tl}"><h4>{swatch}[{i}] {title}{tags}</h4>'
            f'<div class="meta">{meta}</div>'
            f'<div><b>{s["coverage"]:.1%}</b> of the manuscript '
            f'({s["matched_words"]} words) matches this source.</div>{body}</div>')


def _owners(doc, sources):
    """Index of the first counted source covering each manuscript word."""
    owner = [None] * len(doc.words)
    for si, s in enumerate(sources, 1):
        if s["same_work"]:
            continue
        for t, c in enumerate(s["covered"]):
            if c and owner[t] is None:
                owner[t] = si
    return owner


def _sections_html(doc, sources, info):
    """Per-section counts of matched and searched words (no manuscript text)."""
    owner = _owners(doc, sources)
    cur, old = info["current_idx"], info["earlier_idx"]
    stats = {}
    for i, (s0, _e0) in enumerate(doc.spans):
        header = doc.rows[doc.row_of_char(s0)]["header"] or "(no heading)"
        st = stats.setdefault(header, {"words": 0, "matched": 0, "srcs": set(),
                                       "cur": 0, "old": 0})
        st["words"] += 1
        if owner[i]:
            st["matched"] += 1
            st["srcs"].add(owner[i])
        if i in cur:
            st["cur"] += 1
        elif i in old:
            st["old"] += 1
    if not stats:
        return ""
    rows = "".join(
        f"<tr><td>{_e(h)}</td><td>{st['words']}</td>"
        f"<td>{st['matched']} ({st['matched'] / max(st['words'], 1):.0%})</td>"
        f"<td>{', '.join(f'[{n}]' for n in sorted(st['srcs'])) or '&ndash;'}</td>"
        f"<td>{st['cur']}</td><td>{st['old']}</td></tr>"
        for h, st in stats.items())
    return (
        "<h2 class='cat'>Overlap by section</h2>"
        "<p class='note'>The manuscript text is not reproduced in this report. "
        "Matched passages appear as short excerpts under each source above.</p>"
        "<table class='meta'><tr><th>Section</th><th>Words</th>"
        "<th>Words matching sources</th><th>Sources</th>"
        "<th>Words searched online (this run)</th>"
        "<th>Words searched (earlier runs)</th></tr>"
        f"{rows}</table>")


def _coverage_html(info):
    tot = max(info["total"], 1)
    words = max(info["words_total"], 1)
    cur_w, old_w = len(info["current_idx"]), len(info["earlier_idx"])
    all_w = len(info["current_idx"] | info["earlier_idx"])
    rows = [
        ("Searchable phrases in this manuscript", f'{info["total"]}'),
        ("Searched in this run", f'{info["searched"]} ({info["searched"] / tot:.0%} '
                                  f'of all; seed {info["seed"]})'),
        ("Used in earlier runs", f'{info["earlier"]}'),
        ("Cumulative over all runs",
         f'{info["cumulative"]} of {info["total"]} ({info["cumulative"] / tot:.0%}), '
         f'{info["runs"]} run(s) logged'),
        ("Words covered by searched phrases (this run)",
         f"{cur_w} of {words} ({cur_w / words:.0%})"),
        ("Words covered cumulatively", f"{all_w} of {words} ({all_w / words:.0%})"),
        ("Skip phrases from earlier runs", "yes" if info["skip_used"] else "no"),
    ]
    tr = "".join(f"<tr><td class='k'>{_e(k)}</td><td>{_e(v)}</td></tr>"
                 for k, v in rows)
    return (
        "<div class='module info'><h3>Search coverage</h3>"
        "<p>Only the searched phrases can find <b>online</b> sources; the "
        "literature folder and local files are always compared with the whole "
        "text. A phrase is a 9-word excerpt (one per sentence at most three "
        "per sentence), searched as an exact word sequence. Re-run with "
        "<i>skip phrases from earlier runs</i> to check different passages; "
        "every run is logged (phrase_log.json, which stores phrase hashes, not text).</p>"
        f"<table class='meta'>{tr}</table></div>")


def build_report(r):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    tl = r["traffic_light"]
    doc = r["doc"]
    sources = r["sources"]
    counted = [s for s in sources if not s["same_work"]]
    cards = (
        f'<div class="card"><div class="big">{r["score"]:.1%}</div>'
        '<div class="lbl">text overlap (all sources)</div></div>'
        f'<div class="card"><div class="big">{r["score_uncited"]:.1%}</div>'
        '<div class="lbl">overlap with sources not in reference list</div></div>'
        f'<div class="card"><div class="big">{len(counted)}</div>'
        '<div class="lbl">sources compared in full</div></div>'
        f'<div class="card"><div class="big">{r["n_phrases"]} / {r["phrase_info"]["total"]}</div>'
        '<div class="lbl">phrases searched online / available</div></div>'
        f'<div class="card"><div class="big">{doc.quote_words}</div>'
        '<div class="lbl">quoted words excluded</div></div>')

    src_html = "".join(_src_card(i, s) for i, s in enumerate(sources, 1)) or \
        "<p>No source with a verifiable full text was found.</p>"

    unv = ""
    if r["unverified"]:
        items = "".join(
            f'<li><a href="{_e(w.get("url", ""))}" target="_blank">{_e(w["title"])}</a> '
            f'({_e(w.get("year") or "")}; {_e(w.get("source"))}) - '
            f'{len(w["phrases"])} phrase hit(s), e.g. "{_e(w["phrases"][0]["phrase"])}"</li>'
            for w in r["unverified"][:40])
        unv = ("<h2 class='cat'>Unverified candidates</h2>"
               "<p class='note'>These works contain at least one searched phrase, "
               "but their open full text could not be downloaded (or the "
               "per-run limit was reached). Open them and look manually.</p>"
               f"<ul>{items}</ul>")

    ls = r.get("lib_stats")
    if ls:
        r["notes"] = list(r["notes"]) + [
            f"Library folder {ls['dir']}: {ls['files']} files scanned, "
            f"{ls['matched']} with matching passages, {ls['unreadable']} "
            "without extractable text (e.g. scanned PDFs)."]
    notes = "".join(f"<p class='note'>{_e(n)}</p>" for n in r["notes"])
    method = (
        "<div class='module info'><h3>How this check works</h3>"
        "<p>No commercial database or licence is used. (1) Distinctive 9-word "
        "phrases from the manuscript were searched as exact phrases in the full "
        "text of open scholarly sources (Europe PMC open access, OpenAlex). "
        "(2) The open full text of the best candidates, plus any local files you "
        "added, was compared with the whole manuscript using 6-word shingles; "
        "matches of 8+ consecutive words are reported. Quoted passages and "
        "(Author, year) citations are excluded; the reference list is not "
        "scored.</p>"
        "<p><b>Limits:</b> paywalled publisher content, theses, books and "
        "most websites are not searched, and paraphrase without shared word "
        "runs is not detected. High overlap with a source that is properly "
        "cited or with the authors' own earlier version is often legitimate "
        "(methods text of a direct replication, for instance). The score is a "
        "pointer for a human to inspect, not a verdict.</p></div>")

    info = r["phrase_info"]
    coverage = _coverage_html(info)
    sections = _sections_html(doc, sources, info)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Plagiarism Check - {_e(r['title'])}</title>
<style>{_CSS}{_EXTRA_CSS}</style></head>
<body>
<header><div class="header-left"><img class="logo" src="{sticker_uri('plagcheck_logo_small.png', LOGO_MUCOS)}" alt="">
<div><h1>Plagiarism Check</h1>
<p class="sub">{_e(r['title'])} &middot; {now}</p></div></div></header>
<div class="layout"><div class="content">
<div class="banner">Not affiliated with metacheck or any commercial plagiarism
service. Overall: <b>{LABEL.get(tl, tl)}</b> &mdash; {_e(r['summary_text'])}</div>
<div class="cards">{cards}</div>
{method}{coverage}{notes}
<h2 class="cat">Sources</h2>{src_html}{unv}
{sections}
</div></div>
<script>
(function(){{ var r=document.documentElement;
 if(window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches)
   r.dataset.theme='dark'; }})();
</script></body></html>"""
