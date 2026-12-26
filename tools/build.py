#!/usr/bin/env python3
"""Writes the pages of Zoria's site.

    python3 tools/build.py [docs folder]    # index.html, privacy/, privacy-mac/, support/, and ?v=<hash> on the CSS and JS

The landing's words are in tools/text/<language>.json, the same keys for every language: index.html is English, the others
are in ru/, uk/ and de/. Russian and Ukrainian have no "refine" chapter, because Apple Intelligence does not write in them, and
the German dictation has no "um" to cross out, because the Mac app takes it out of Russian, Ukrainian and English only. The Mac's
own window stays English: the app is. The privacy and support texts come from ../WhisperNotes/docs/*.md. Edit those, never the generated HTML.

In the texts " / " breaks a headline by hand. In a spoken line *words* are loud, _words_ are quiet and ~words~ are the
"um" and the doubled words that dictation takes out: only what the app's own SpeechCleaner takes out of that sentence. Every bar on the page comes from those words: a loud word is a tall
bar, a full stop is a pause (`voice`).
"""
import hashlib, html, json, math, pathlib, re, sys

SITE = pathlib.Path(__file__).resolve().parent.parent
DOCS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else SITE.parent / "WhisperNotes/docs"
STORE = "https://apps.apple.com/app/id6840309621"
HOME = "https://ogphantom.github.io/zoria-site/"
# The Mac app as a download (WhisperNotes D51), made by WhisperNotes/Scripts/release-mac-site.sh; each version is a release of this repository.
MAC = "https://github.com/OGPhantom/zoria-site/releases/latest/download/Zoria.dmg"
LANGS = {"en": "English", "ru": "Русский", "uk": "Українська", "de": "Deutsch"}
OUT = False  # True once Zoria is on sale: Apple's own badge and credit line take the place of the "Coming soon" plate.
PITCH = 12   # px from one bar to the next, as in assets/site.js


def v(name):
    return f"{name}?v={hashlib.sha1((SITE / name).read_bytes()).hexdigest()[:8]}"


def esc(t):
    return html.escape(t.replace("'", "\u2019"), quote=False)


def attr(t):
    return html.escape(t.replace("'", "\u2019"), quote=True)


def broken(t):
    """A headline with its hand-made line breaks."""
    return " ".join(f"<span>{esc(line.strip())}</span>" for line in t.split(" / "))


# ------------------------------------------------------------------------------------- voices: words, loudness, bars

def parse(t):
    """[(word, level)]: level 0 quiet, 1 normal, 2 loud, 3 an "um" or a false start."""
    out, level = [], 1
    for raw in t.split():
        opens, word = re.match(r"([*_~]?)(.*)", raw).groups()
        if opens:
            level = {"_": 0, "*": 2, "~": 3}[opens]
        closes = word[-1] in "*_~"
        out.append((word.rstrip("*_~"), level))
        if closes:
            level = 1
    return out


def voice(t):
    """The bars of a spoken text (heights 0 to 100) and the bar each word starts at."""
    bars, starts = [], []
    for i, (word, level) in enumerate(parse(t)):
        loud = (0.42, 0.68, 1, 0.46)[level]
        n = max(2, round(len(word.strip(".,?!:")) * 0.8))
        starts.append(len(bars))
        for j in range(n):
            swell = math.sin(math.pi * (j + 0.8) / (n + 0.6)) ** 0.6
            grain = 0.76 + 0.24 * math.sin(i * 2.3 + j * 2.1)
            bars.append(round(100 * loud * swell * grain))
        bars += [5] * (4 if word[-1] in ".?!:" else 2 if word[-1] == "," else 1)
    return bars, starts


def spoken(t, cls="w"):
    """A spoken line as words at their own size and height."""
    out = []
    for i, (word, level) in enumerate(parse(t)):
        pitch = math.sin(i * 1.9) * 0.6 + math.sin(i * 0.7 + 1) * 0.4 + (0.35 if level == 2 else 0)
        out.append(f'<span class="{cls} l{level}" style="--p:{pitch:.2f}">{esc(word)}</span>')
    return " ".join(out)


def timed(t):
    """A text whose words know the bar they are said at."""
    _, starts = voice(t)
    out, inside = "", False
    for k, ((word, level), s) in enumerate(zip(parse(t), starts)):
        # the words of one false start stay on one line, so that one stroke crosses them out
        out += ("</span>" if inside and level != 3 else "") + (" " if k else "") + ('<span class="nb">' if level == 3 and not inside else "")
        inside = level == 3
        out += f'<span class="t{" um" if inside else ""}" data-b="{s}">{esc(word)}</span>'
    return out


def bars(heights, scale, cls="", down=False, start=0):
    """Bars standing on the horizon (or hanging from it): one path, drawn again by site.js when they move."""
    d = "".join(f"M{start + i * PITCH} 0v{h * scale / 100 * (1 if down else -1):.0f}" for i, h in enumerate(heights) if h)
    return f'<svg class="bars {cls}" aria-hidden="true" data-h="{",".join(map(str, heights))}" data-scale="{scale}"><path d="{d}"/></svg>'


# ---------------------------------------------------------------------------------------------------- shared pieces

def tabs(labels, name, group, cls=""):
    b = "".join(f'<button type="button" aria-pressed="{"true" if i == 0 else "false"}" data-i="{i}">{esc(l)}</button>'
                for i, l in enumerate(labels))
    return f'<div class="tabs {cls}" role="group" aria-label="{attr(group)}" data-tabs="{name}">{b}</div>'


def plate(T):
    s, up = T["store"], T["up"]
    if OUT:
        return (f'<a class="plate out" href="{STORE}"><img src="{up}img/download-badge.svg" alt="{attr(s["badge"])}" width="176" height="60"></a>')
    return (f'<div class="plate"><img src="{up}img/icon-180.png" alt="" width="76" height="76">'
            f'<p><b>{esc(s["soon"])}</b><span>{esc(s["where"])}</span><a href="{MAC}">{esc(s["mac"])}</a></p></div>')


SUN = '<span class="half"></span>'
RINGS = '<span class="rings" aria-hidden="true"><i></i><i></i><i></i></span>'
COMMAND = ('<svg class="cmd" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 9V6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3v12a3 3 0 1 0 3-3H6'
           'a3 3 0 1 0 3 3z"/></svg>')
PLANE = ('<svg class="plane" viewBox="0 0 24 24" aria-hidden="true"><path d="M21.5 15.6v-1.9l-7.9-5V3.5a1.6 1.6 0 0 0-3.2 0v5.2l-7.9 5v1.9'
         'l7.9-2.5v4.9l-2.1 1.6v1.5l3.7-1.1 3.7 1.1v-1.5l-2.1-1.6v-4.9z"/></svg>')


# A cloud is what the sun is: half circles standing on a line.
CLOUD = '<svg class="cloud" viewBox="-3 -3 446 186"><path d="M0 180a78 78 0 0 1 100-75a124 124 0 0 1 226-16a92 92 0 0 1 114 91z"/></svg>'
HOOK = '<svg class="hook" viewBox="0 0 300 330"><path d="M42 142a108 108 0 1 1 166 91q-58 36-58 97"/></svg>'


def header(T, up="", here=""):
    """`here` is the text page that is open; on a landing it is empty, and the name leads to the landing's own top."""
    t = T["header"]
    link = lambda key: f'<a href="{up}{key}/"' + (' aria-current="page"' if key == here else "") + f">{esc(t[key])}</a>"
    langs = "" if here else (f'<details class="lang"><summary aria-label="{attr(t["language"])}: {LANGS[T["lang"]]}">{"UA" if T["lang"] == "uk" else T["lang"].upper()}</summary><ul>'
                             + "".join(f'<li><a href="{up}{"" if l == "en" else l + "/"}{"" if up or l != "en" else "./"}" lang="{l}" hreflang="{l}"'
                                       + (' aria-current="page"' if l == T["lang"] else "") + f">{name}</a></li>" for l, name in LANGS.items()) + "</ul></details>")
    return (f'<header class="wrap top"><a class="brand" href="{up if here else "./"}" aria-label="{attr(t["home"])}">{SUN}<b>Zoria</b></a>'
            f'<nav>{link("privacy")}{link("support")}{langs}</nav></header>')


def footer(T, up=""):
    t = T["footer"]
    credit = f'<p>{esc(t["credit"])}</p>' if OUT else ""
    langs = "<ul>" + "".join(f'<li><a href="{up}{"" if l == "en" else l + "/"}{"" if up or l != "en" else "./"}" lang="{l}" hreflang="{l}"'
                             + (' aria-current="page"' if up == T["up"] and l == T["lang"] else "") + f">{name}</a></li>" for l, name in LANGS.items()) + "</ul>"
    return (f'<footer class="wrap foot"><b>Zoria</b><nav><a href="{up}privacy/">{esc(t["privacy"])}</a>'
            f'<a href="{up}privacy-mac/">{esc(t["privacyMac"])}</a><a href="{up}support/">{esc(t["support"])}</a></nav>'
            f'<span>{esc(t["copy"])}</span>{langs}{credit}</footer>')


# ---------------------------------------------------------------------------------------------------- the chapters

def hero(T):
    t = T["hero"]
    h, _ = voice(t["note"])
    ridge = [round(x * (1 - 0.5 * min(i, 90) / 90)) for i, x in enumerate(reversed(h[:-4]))]  # without the pause at the end
    return f"""
<section class="ch hero" id="hero" data-stop="{attr(t["stop"])}" data-again="{attr(t["again"])}" data-press="{attr(t["press"])}">
  <div class="field butter">
    {header(T, T["up"])}
    <div class="wrap"><h1>{broken(t["h"])}</h1></div>
    <div class="at">{bars(ridge, 200, "right", start=0)}{bars(ridge, 200, "left", start=0)}{RINGS}
      <button type="button" class="sun" aria-label="{attr(t["pressLabel"])}" data-labels="{attr("|".join([t["pressLabel"], t["stopLabel"], t["againLabel"]]))}">
        <span class="face"><span class="ask"><b>{esc(t["press"])}</b><small>{esc(t["what"])}</small></span><span class="clock"><i></i><span>0:00</span></span></span></button></div>
  </div>
  <div class="wrap under">
    <p class="written pitch">{esc(t["p"])}</p>
    {plate(T)}
    <div class="note"><div class="head"><p class="sample">{esc(t["sample"])}</p><h2 class="title">{esc(t["title"])}</h2></div>
      <p class="written">{timed(t["note"])}</p></div>
    <p class="sr" role="status" data-done="{attr(t["done"])}"></p>
  </div>
</section>"""


def phone(T):
    t = T["find"]
    cards = "".join(
        f'<article class="card" data-k="{i}"><div class="tile {c["hue"]}">{SUN}</div><time>{c["time"]}</time><h3>{esc(c["title"])}</h3>'
        f'<p>{esc(c["text"])}</p></article>' for i, c in enumerate(t["cards"]))
    svg = lambda d: f'<svg viewBox="0 0 24 24"><path d="{d}"/></svg>'
    opened = ""
    for i, w in enumerate(t["words"]):
        c = t["cards"][w["card"]]
        h, _ = voice(w["before"] + " " + w["line"] + " " + w["after"])
        n, step = 58, len(h) / 58
        mini = [max(5, h[int(k * step)]) for k in range(n)]
        d = lambda a, b: "".join(f"M{k * 5 + 2} 60v{-mini[k] * 0.56:.0f}" for k in range(a, b))
        cut = round(n * w["at"])
        opened += (f'<div class="open{" on" if i == 0 else ""}"><div class="lid {c["hue"]}"><span class="rounds"><i>{svg("m14.5 6-6 6 6 6")}</i>'
                   f'<i>{svg("m5 19 1-4L16 5l3 3L9 18z")}</i><i>{svg("M6 12h.01M12 12h.01M18 12h.01")}</i></span>'
                   f'<h3>{esc(c["title"])}</h3><small>{esc(w["saved"])}</small>'
                   f'<div class="player"><b><i></i><i></i></b><span><svg viewBox="0 0 290 60" preserveAspectRatio="none"><path d="{d(0, cut)}"/><path class="rest" d="{d(cut, n)}"/></svg>'
                   f'<em style="left:{w["at"] * 100:.0f}%">{SUN}</em></span></div></div>'
                   f'<div class="times"><time>{w["now"]}</time><time>{c["time"]}</time></div>'
                   f'<div class="modes"><span>{esc(t["note"])}</span><span class="on">{esc(t["transcript"])}</span></div>'
                   f'<p>{esc(w["before"])} <mark>{esc(w["line"])}</mark> {esc(w["after"])}</p></div>')
    glass = '<svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/></svg>'
    return f"""<div class="phone" aria-hidden="true"><div class="screen">
      <div class="status"><b>{t["clock"]}</b><i></i></div>
      <div class="bar"><div class="search">{glass}<span class="typed"></span><i class="caret"></i><svg class="x" viewBox="0 0 24 24"><path d="m7 7 10 10M17 7 7 17"/></svg></div></div>
      <div class="cards">{cards}</div>{opened}</div></div>"""


def find(T):
    t = T["find"]
    words = "".join(f'<button type="button" aria-pressed="{"true" if i == 0 else "false"}" data-i="{i}" data-card="{w["card"]}"'
                    f' data-hue="{t["cards"][w["card"]]["hue"]}" data-word="{attr(w["word"])}">{esc(w["word"])}</button>' for i, w in enumerate(t["words"]))
    big = lambda s: s[0].upper() + s[1:]
    lines = "".join(f'<p class="hit{" on" if i == 0 else ""}">'
                    + re.sub(re.escape(w["word"]), lambda m: f"<mark>{m[0]}</mark>", esc(big(w["line"])), flags=re.I) + "</p>" for i, w in enumerate(t["words"]))
    return f"""
<section class="ch find" id="find">
  <div class="field apricot">
    <div class="wrap"><h2>{broken(t["h"])}</h2>
      <div class="tabs big" role="group" aria-label="{attr(t["group"])}">{words}</div>
      {phone(T)}</div>
  </div>
  <div class="wrap under"><p class="lead">{esc(t["p"])}</p><div class="hits" aria-live="polite">{lines}</div></div>
</section>"""


def refine(T):
    t = T["refine"]
    results = "".join(f'<div class="result{" on" if i == 0 else ""}">' + "".join(f'<p{" class=li" if p[0] == "•" else ""}>{esc(p)}</p>' for p in r) + "</div>"
                      for i, r in enumerate(t["results"]))
    return f"""
<section class="ch refine" id="refine">
  <div class="field sky"><div class="wrap">
    <h2>{broken(t["h"])}</h2>
    <div class="ramble"><p class="said">{spoken(t["said"])}</p></div>
  </div></div>
  <div class="wrap under">
    <p class="lead">{esc(t["p"])}</p>
    <div class="out">{tabs(t["tabs"], "refine", t["group"])}<div class="results" aria-live="polite">{results}</div></div>
  </div>
</section>"""


def dictate(T):
    t = T["dictate"]
    said = "".join(f'<p class="raw{" on" if i == 0 else ""}">{timed(s["said"])}</p>' for i, s in enumerate(t["samples"]))
    typed = "".join(f'<div class="doc{" on" if i == 0 else ""}"><p class="app">{esc(s["app"])}</p><p class="to">{esc(s["to"])}</p>'
                    f'<p class="written"><span class="by" aria-hidden="true">{SUN}</span><span class="ty">{esc(s["typed"])}</span><i class="caret"></i></p></div>' for i, s in enumerate(t["samples"]))
    data = json.dumps([voice(s["said"])[0] for s in t["samples"]], separators=(",", ":"))
    return f"""
<section class="ch dictate" id="dictate" data-voices='{data}'>
  <div class="field pool"><div class="wrap">
    <h2>{broken(t["h"])}</h2>
    <div class="raws">{said}</div>
    <div class="desk">{bars(list(reversed(voice(t["samples"][0]["said"])[0])), 150, "left")}
      <button type="button" class="key" aria-label="{attr(t["keyLabel"])}">{COMMAND}<span class="cue" data-hold="{attr(t["hold"])}" data-keep="{attr(t["keep"])}" data-go="{attr(t["go"])}">{esc(t["hold"])}</span><b>{esc(t["key"])}</b></button></div>
  </div></div>
  <div class="wrap under">
    <p class="lead">{esc(t["p"])}</p>
    <div class="win" aria-live="polite"><span class="dots" aria-hidden="true"><i></i><i></i><i></i></span>{typed}</div>
  </div>
</section>"""


def calls(T):
    t = T["calls"]
    me, them, turns, end = [], [], "", 0
    for k, (at, who, text) in enumerate(t["lines"] * 2):
        if k < len(t["lines"]):
            name = f'<b>{esc(t["tabs"][1 if who == "me" else 2])}</b><time>{at}</time>'
            # the first flag of each side shows only that side; the later ones just stand there
            turns += (f'<button type="button" class="turn {who}" aria-pressed="false" data-i="{1 if who == "me" else 2}" style="--n:{len(me)}">{name}</button>' if k < 2
                      else f'<span class="turn {who}" style="--n:{len(me)}">{name}</span>')
        h, _s = voice(re.sub(r"(\w{6,})", r"*\1*", text))
        me += h if who == "me" else [2] * len(h)
        them += h if who == "them" else [2] * len(h)
        end = len(me) if k < len(t["lines"]) else end
    rows = "".join(f'<li class="{w}{" playing" if i == 0 else ""}"><time>{c}</time><b>{esc(t["tabs"][1 if w == "me" else 2])}</b><p>{esc(x)}</p></li>' for i, (c, w, x) in enumerate(t["lines"]))
    # said later in the call: only one side shown leaves room for them
    rows += "".join(f'<li class="{w} later" hidden><time>{c}</time><b>{esc(t["tabs"][1 if w == "me" else 2])}</b><p>{esc(x)}</p></li>' for c, w, x in t["later"])
    w = t["window"]
    nav = "".join(f'<p{" class=on" if i == 1 else ""}>{esc(a)}<b>{b}</b></p>' for i, (a, b) in enumerate(w["nav"]))
    items = "".join(f'<div class="item{" on" if i == 0 else ""}"><span class="tile {hue}">{SUN}</span><p><b>{esc(name)}</b>{esc(when)}</p><time>{length}</time></div>'
                    for i, (hue, name, when, length) in enumerate(w["list"]))
    side = (f'<div class="side" aria-hidden="true">{nav}<div class="new"><b>{esc(w["new"])}</b><p><i class="me">{esc(t["tabs"][1])}</i>{esc(w["mic"])}</p>'
            f'<p><i>{esc(t["tabs"][2])}</i>{esc(w["system"])}</p><span class="rec">{SUN}{esc(w["record"])}</span></div></div>'
            f'<div class="list" aria-hidden="true"><h3>{esc(w["head"])}</h3><p class="find-in">{esc(w["search"])}</p>{items}</div>')
    return f"""
<section class="ch calls" id="calls">
  <div class="field butter">
    <div class="wrap"><h2>{broken(t["h"])}</h2></div>
    <div class="two" data-end="{end}">{bars(me[:end + 12], 225, "me")}{bars(them[:end + 12], 175, "them", down=True)}{turns}<span class="now" role="slider" tabindex="0" aria-label="{attr(t["move"])}" aria-valuemin="1" aria-valuemax="{len(t["lines"])}" aria-valuenow="1">{SUN}</span></div>
  </div>
  <div class="wrap under">
    <p class="lead">{esc(t["p"])}</p><p class="lead">{esc(t["legal"])}</p>
    <div class="mac"><span class="dots" aria-hidden="true"><i></i><i></i><i></i></span>{side}
      <div class="detail"><div class="call"><h3>{esc(t["title"])}</h3><small>{esc(t["meta"])}</small></div>
      {tabs(t["tabs"], "calls", t["group"])}<ol>{rows}</ol></div></div>
  </div>
</section>"""


def languages(T):
    t = T["languages"]
    rows = "".join(f'<div class="band {l["hue"]}"><p class="wrap"><span class="a" lang="{l["lang"]}">{broken(l["said"])}</span>'
                   + (f'<span class="b" lang="en">{broken(l["english"])}</span>' if l["said"] != l["english"] else "") + "</p></div>" for l in t["lines"])
    return f"""
<section class="ch languages" id="languages">
  <div class="butter name"><div class="wrap"><h2>{broken(t["h"])}</h2></div></div>
  <div class="bands" aria-live="polite">{rows}</div>
  <div class="wrap under"><div>{tabs(t["tabs"], "languages", t["group"])}</div><p class="lead">{esc(t["p"])}</p></div>
</section>"""


def airplane(T):
    t = T["airplane"]
    h, _ = voice(t["note"])
    return f"""
<section class="ch airplane" id="airplane">
  <div class="field sky"><div class="wrap">
    <h2>{broken(t["h"])}</h2>
    <button type="button" class="switch" role="switch" aria-checked="false" aria-label="{attr(t["switch"])}"><span class="knob">{PLANE}</span><b>{broken(t["label"])}</b></button>
    <p class="same" aria-live="polite">{broken(t["same"])}</p>
  </div>
    <div class="clouds" aria-hidden="true">{CLOUD}{CLOUD}</div>
    <span class="half" data-h="{",".join(map(str, h))}"></span>
  </div>
  <div class="wrap under"><p class="written">{timed(t["note"])}</p>
    <p class="lead">{esc(t["p"])}</p></div>
</section>"""


def questions(T):
    t = T["questions"]
    items = "".join(f'<details name="questions"{" open" if i == 0 else ""}><summary><h3>{esc(q)}</h3>{SUN}</summary><p>{esc(a)}</p></details>' for i, (q, a) in enumerate(t["list"]))
    return f"""
<section class="ch questions" id="questions">
  <div class="field apricot"><div class="wrap"><h2>{broken(t["h"])}</h2><div class="ask-mark" aria-hidden="true">{HOOK}{SUN}</div></div></div>
  <div class="wrap qs">{items}</div>
</section>"""


def closing(T):
    t = T["closing"]
    h, _ = voice(T["airplane"]["note"])
    return f"""
<section class="ch closing" id="closing">
  <div class="field butter"><h2 class="risen"><a href="#hero">{broken(t["h"])}</a></h2>
    <div class="at">{bars(h[:130], 170, "right", start=0)}{bars(h[:130], 170, "left", start=0)}</div>
  </div>
  <div class="wrap under">{plate(T)}<p class="lead">{esc(t["p"])}</p></div>
</section>"""


# ---------------------------------------------------------------------------------------------------------- pages

def page(T, title, description, body, up="", js=True, head=""):
    script = f'\n<script defer src="{up}{v("assets/site.js")}"></script>' if js else ""
    cls = '\n<script>document.documentElement.classList.add("js")</script>' if js else ""
    preload = "".join(f'\n<link rel="preload" href="{up}fonts/{f}.woff" as="font" type="font/woff" crossorigin>'
                      for f in ("GeologicaDisplay-ExtraBold", "Geologica-Regular"))
    return f"""<!doctype html>
<html lang="{T["lang"]}" data-store="{"out" if OUT else "soon"}">
<head>
<meta charset="utf-8">{cls}
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{attr(description)}">
<meta name="theme-color" content="#F2D56A">
<link rel="icon" type="image/png" sizes="32x32" href="{up}img/favicon-32.png">
<link rel="apple-touch-icon" href="{up}img/icon-180.png">{head}{preload}
<link rel="stylesheet" href="{up}{v("assets/site.css")}">{script}
</head>
<body>
{body}
</body>
</html>
"""


def landing(T):
    chapters = [hero, find, refine, dictate, calls, languages, airplane, questions, closing]
    url = lambda l: HOME + ("" if l == "en" else l + "/")
    head = f'\n<link rel="canonical" href="{url(T["lang"])}">' + "".join(
        f'\n<link rel="alternate" hreflang="{l}" href="{url(k)}">' for l, k in [*((l, l) for l in LANGS), ("x-default", "en")])
    return page(T, T["meta"]["title"], T["meta"]["description"],
                "<main>" + "".join(c(T) for c in chapters if c is not refine or "refine" in T) + "\n</main>\n" + footer(T, T["up"]),
                T["up"], head=head)


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"&lt;(https?://[^&]+)&gt;", r'<a href="\1">\1</a>', t)
    t = re.sub(r"&lt;([^&@ ]+@[^&]+)&gt;", r'<a href="mailto:\1">\1</a>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"(?<!\w)_([^_]+)_(?!\w)", r"<em>\1</em>", t)


def markdown(md):
    out, items, kind, para = [], [], None, []

    def flush():
        nonlocal items, kind, para
        if items:
            out.append(f"<{kind}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{kind}>")
        if para:
            q = re.fullmatch(r"\*\*(.+\?)\*\*", para[0])  # "**Question?**" on its own line, the answer below it
            if q:
                out.append(f"<h3>{inline(q[1])}</h3>")
                para = para[1:]
            if para:
                out.append(f"<p>{inline(' '.join(para))}</p>")
        items, kind, para = [], None, []

    for line in md.splitlines():
        if m := re.match(r"(#+) (.*)", line):
            flush()
            out.append(f"<h{len(m[1])}>{inline(m[2])}</h{len(m[1])}>")
        elif m := re.match(r"(- |\d+\. )(.*)", line):
            k = "ul" if m[1] == "- " else "ol"
            if kind != k:
                flush()
            kind = k
            items.append(m[2])
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
    flush()
    return "\n".join(out)


def text_page(T, name, title, description):
    md = re.sub(r"\A---\n.*?\n---\n", "", (DOCS / f"{name}.md").read_text(encoding="utf-8"), flags=re.S)
    heading, _, content = markdown(md).partition("\n")
    assert heading.startswith("<h1>"), name
    body = (f'<div class="field butter low">{header(T, "../", name)}<div class="wrap">{heading}</div><span class="corner">{SUN}</span></div>\n'
            f'<main class="wrap legal">\n{content}\n</main>\n{footer(T, "../")}')
    return page(T, title, description, body, "../", js=False)


if __name__ == "__main__":
    texts = {l: json.loads((SITE / f"tools/text/{l}.json").read_text(encoding="utf-8")) | {"up": "" if l == "en" else "../"} for l in LANGS}
    T = texts["en"]
    pages = {("" if l == "en" else l + "/") + "index.html": landing(t) for l, t in texts.items()} | {
        "privacy/index.html": text_page(T, "privacy", "Privacy Policy · Zoria",
                                        "What Zoria does with your recordings and notes: everything stays on your device."),
        "privacy-mac/index.html": text_page(T, "privacy-mac", "Privacy Policy for Mac · Zoria",
                                            "What Zoria for Mac does with your calls, notes and dictation: everything stays on your Mac."),
        "support/index.html": text_page(T, "support", "Support · Zoria",
                                        "Help with Zoria, the voice notes app that transcribes speech on the device."),
    }
    for path, text in pages.items():
        (SITE / path).parent.mkdir(exist_ok=True)
        (SITE / path).write_text(text, encoding="utf-8")
        print(path, len(text) // 1024, "KB")
