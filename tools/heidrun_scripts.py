#!/usr/bin/env python3
"""heidrun-scripts' one tool: check scripts, start a new one, and build the catalogue.

Plain Python 3, no packages, so it runs the same on a contributor's computer and in CI.

    python tools/heidrun_scripts.py lint                  check every script
    python tools/heidrun_scripts.py lint --base origin/main
                                                          also check a pull request's rules:
                                                          one script changed, version raised
    python tools/heidrun_scripts.py new <name>            start scripts/<name>.hex from the template
    python tools/heidrun_scripts.py build <folder>        index.json, the scripts and their pages
        [--css-href ../style.css] [--home ../]           to share the Heidrun site's stylesheet

The metadata is a block of `; @key value` comments at the top of each script, before any code,
so it travels with the script itself. See CONTRIBUTING.md.
"""
import hashlib
import html
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
REMOVED = ROOT / "removed.json"
MAX_BYTES = 64 * 1024
NAME = re.compile(r"^[a-z0-9_]{1,32}$")
VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
REQUIRED = ["name", "version", "summary", "description", "author", "license"]
KNOWN = set(REQUIRED) | {"category", "commands", "uses", "homepage", "option", "help", "minheidrun"}
# What a script is, as `@category` names it, and how it's shown; a script can be in more than one.
CATEGORIES = {
    "fun": "Fun",
    "games": "Games",
    "text": "Text effects",
    "tools": "Tools",
    "channel": "Channel moderation",
    "media": "Music and media",
}
# An option: a switch (on or off), a number (number=5) or text (text="Hello"), then its label.
OPTION = re.compile(r'^%?[A-Za-z_]\w*\s+(on|off|number=-?\d+|text(="[^"]*")?)\s+\S', re.I)
# Only open-source licences, by SPDX id.
LICENSES = {
    "GPL-2.0-or-later", "GPL-3.0-only", "GPL-3.0-or-later", "LGPL-2.1-or-later", "LGPL-3.0-or-later",
    "AGPL-3.0-or-later", "MPL-2.0", "Apache-2.0", "MIT", "ISC", "BSD-2-Clause", "BSD-3-Clause",
    "0BSD", "Unlicense", "CC0-1.0",
}
# What a script can reach beyond itself, as `@uses` names it, and how it's found in the code.
USES = {
    "http": ("Contacts the internet", re.compile(r"\b(?:http\.(?:get|post)|media\.upload)\b")),
    "files": ("Opens a file you pick", re.compile(r"\bmedia\.pick\b")),
    "notify": ("Posts notifications", re.compile(r"(?:^|[|{])\s*notify\b", re.M)),
    "raw": ("Sends raw IRC lines", re.compile(r"(?:^|[|{])\s*raw\b", re.M)),
    "age": ("Uses encrypted game messages", re.compile(r"\bage\.[a-z]+\b")),
}

# The script `new` starts from: templates/script.hex, with NAME replaced.
TEMPLATE = ROOT / "templates" / "script.hex"


# ---- reading a script ----------------------------------------------------------------------

def parse(text):
    """The metadata block: a dict of lists, by key, from the comments before the first code."""
    meta = {}
    for line in text.splitlines():
        t = line.strip()
        if not t:
            continue
        if not t.startswith(";"):
            break
        m = re.match(r"^;+\s*@([a-z]+)\b\s*(.*)$", t)
        if m:
            meta.setdefault(m.group(1), []).append(m.group(2).strip())
    return meta


def code_of(text):
    """The script without its comments, for finding what it uses. As in Heidrun, a `;` starts a
    comment only at the start of a line or after a space; `one; http.get` is all code."""
    return "\n".join(re.split(r"(?:^|(?<=\s));", line, maxsplit=1)[0] for line in text.splitlines())


def one(meta, key):
    v = meta.get(key) or [""]
    return v[0]


def words(meta, key):
    return " ".join(meta.get(key, [])).split()


def entry(path):
    """A script's catalogue entry."""
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    meta = parse(text)
    options = []
    for o in meta.get("option", []):
        m = re.match(r'^%?([A-Za-z_]\w*)\s+(on|off|number=(-?\d+)|text(?:="([^"]*)")?)\s+(.+)$', o, re.I)
        if m:
            kind = "number" if m.group(2).lower().startswith("number") else "text" if m.group(2).lower().startswith("text") else "switch"
            entry_o = {"name": m.group(1), "label": m.group(5).strip(), "kind": kind}
            if kind == "switch":
                entry_o["on"] = m.group(2).lower() == "on"
            else:
                entry_o["value"] = m.group(3) if kind == "number" else (m.group(4) or "")
            options.append(entry_o)
    e = {
        "name": one(meta, "name"),
        "version": one(meta, "version"),
        "summary": one(meta, "summary"),
        "description": one(meta, "description"),
        "authors": meta.get("author", []),
        "license": one(meta, "license"),
        "commands": words(meta, "commands"),
        "uses": words(meta, "uses"),
        "categories": [c for c in words(meta, "category") if c in CATEGORIES],
        # What each command does, by command, from its @help.
        "help": {h.split(" ", 1)[0].lstrip("/"): h.split(" ", 1)[1].strip() for h in meta.get("help", []) if " " in h.strip()},
        "options": options,
        "path": "scripts/" + path.name,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "size": len(raw),
    }
    if one(meta, "homepage"):
        e["homepage"] = one(meta, "homepage")
    if one(meta, "minheidrun"):
        e["minheidrun"] = one(meta, "minheidrun")
    return e


def scripts():
    return sorted(SCRIPTS.glob("*.hex"), key=lambda p: p.name)


# ---- lint ----------------------------------------------------------------------------------

def lint_file(path):
    """Problems with one script: (errors, warnings)."""
    errors, warnings = [], []
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        errors.append(f"is {len(raw)} bytes; the most is {MAX_BYTES}")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return [f"isn't UTF-8"], []
    if "\r" in text:
        errors.append("has Windows line endings; use LF")
    if "\t" in text:
        warnings.append("has tabs; indent with spaces")
    meta = parse(text)
    for key in REQUIRED:
        if not meta.get(key) or not meta[key][0]:
            errors.append(f"has no @{key}")
    for key in meta:
        if key == "game":
            errors.append("has @game; say @category games instead")
        elif key not in KNOWN:
            errors.append(f"has @{key}, which isn't a metadata key")
    cats = words(meta, "category")
    if not cats:
        errors.append(f"has no @category; one or more of: {', '.join(CATEGORIES)}")
    for c in cats:
        if c not in CATEGORIES:
            errors.append(f"@category {c} isn't one of: {', '.join(CATEGORIES)}")
    for key in ("name", "version", "summary", "description", "license", "homepage", "minheidrun"):
        if len(meta.get(key, [])) > 1:
            errors.append(f"has @{key} more than once")
    name = one(meta, "name")
    if name and not NAME.match(name):
        errors.append(f"@name {name} isn't 1 to 32 of a-z, 0-9 and _")
    if name and name != path.stem:
        errors.append(f"@name {name} doesn't match its file name, {path.name}")
    version = one(meta, "version")
    if version and not VERSION.match(version):
        errors.append(f"@version {version} isn't major.minor.patch, such as 1.0.0")
    summary = one(meta, "summary")
    if summary and len(summary) > 60:
        errors.append(f"@summary is {len(summary)} characters; the most is 60")
    if summary and summary.endswith("."):
        warnings.append("@summary ends with a full stop; it's a phrase, shown after the name")
    desc = one(meta, "description")
    if desc and len(desc) > 200:
        errors.append(f"@description is {len(desc)} characters; the most is 200")
    lic = one(meta, "license")
    if lic and lic not in LICENSES:
        errors.append(f"@license {lic} isn't one of the open-source licences allowed: {', '.join(sorted(LICENSES))}")
    declared = set(words(meta, "uses"))
    for u in declared - USES.keys():
        errors.append(f"@uses {u} isn't one of: {', '.join(USES)}")
    code = code_of(text)
    for u, (_, pattern) in USES.items():
        found = bool(pattern.search(code))
        if found and u not in declared:
            errors.append(f"uses {u} without saying so: add it to @uses")
        if u in declared and not found:
            warnings.append(f"says @uses {u}, but nothing in it seems to")
    for o in meta.get("option", []):
        if not OPTION.match(o):
            errors.append(f"@option {o} isn't %name, then on, off, number=5 or text=\"...\", then its label")
    for h in meta.get("help", []):
        cmd = h.split(" ", 1)[0].lstrip("/")
        if not h.strip() or " " not in h.strip():
            errors.append(f"@help {h} needs the command, then what it does")
        elif cmd not in words(meta, "commands"):
            errors.append(f"@help is for /{cmd}, which isn't in @commands")
    for c in words(meta, "commands"):
        if not re.search(r"(?m)^\s*alias\s+" + re.escape(c) + r"\b", code):
            errors.append(f"@commands names {c}, but it has no alias {c}")
    if not re.search(r"(?m)^\s*(?:on|alias)\b", code):
        errors.append("has no `on` or `alias` block")
    return errors, warnings


def version_tuple(v):
    m = VERSION.match(v or "")
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def lint(base=None):
    failed = False
    names = {}
    for path in scripts():
        errors, warnings = lint_file(path)
        name = one(parse(path.read_text(encoding="utf-8", errors="replace")), "name")
        if name in names:
            errors.append(f"has the same @name as {names[name]}")
        names[name] = path.name
        for w in warnings:
            print(f"warning: {path.name} {w}")
        for e in errors:
            print(f"error: {path.name} {e}")
            failed = True
    others = [p for p in ROOT.iterdir() if p.suffix == ".hex"]
    for p in others:
        print(f"error: {p.name} belongs in scripts/")
        failed = True
    failed |= lint_removed(names)
    if base:
        failed |= lint_change(base)
    print("lint: " + ("failed" if failed else f"{len(names)} scripts fine"))
    return 1 if failed else 0


def lint_removed(names):
    if not REMOVED.exists():
        return False
    try:
        items = json.loads(REMOVED.read_text(encoding="utf-8"))
    except ValueError as e:
        print(f"error: removed.json isn't JSON: {e}")
        return True
    bad = False
    for r in items:
        if not isinstance(r, dict) or not r.get("name") or not r.get("reason"):
            print(f"error: removed.json: each entry needs a name and a reason: {r}")
            bad = True
        elif r["name"] in names:
            print(f"error: removed.json lists {r['name']}, which is still in scripts/")
            bad = True
    return bad


def lint_change(base):
    """A pull request's rules: one script, its version raised."""
    changed = [l for l in git("diff", "--name-only", f"{base}...HEAD", "--", "scripts").splitlines() if l.strip()]
    bad = False
    if len(changed) > 1:
        print(f"error: a pull request changes one script; this one changes {len(changed)}: {', '.join(changed)}")
        bad = True
    for rel in changed:
        path = ROOT / rel
        if not path.exists():
            if not any(r.get("name") == pathlib.Path(rel).stem for r in json.loads(REMOVED.read_text(encoding="utf-8")) if REMOVED.exists()):
                print(f"error: {rel} is removed; say why in removed.json")
                bad = True
            continue
        try:
            before = git("show", f"{base}:{rel}")
        except subprocess.CalledProcessError:
            continue  # a new script
        old, new = one(parse(before), "version"), one(parse(path.read_text(encoding="utf-8")), "version")
        if version_tuple(new) <= version_tuple(old):
            print(f"error: {rel} changes without a higher @version than {old}")
            bad = True
    return bad


# ---- new -----------------------------------------------------------------------------------

def new(name):
    if not NAME.match(name):
        print(f"{name} isn't 1 to 32 of a-z, 0-9 and _")
        return 1
    path = SCRIPTS / f"{name}.hex"
    if path.exists():
        print(f"{path.relative_to(ROOT)} is there already")
        return 1
    path.write_text(TEMPLATE.read_text(encoding="utf-8").replace("NAME", name), encoding="utf-8", newline="\n")
    print(f"Started {path.relative_to(ROOT)}: fill in its header, then run lint.")
    return 0


# ---- build ---------------------------------------------------------------------------------

CSS = """:root { color-scheme: light dark; --bg: #ffffff; --fg: #111111; --muted: #3d3d3d; --link: #0b4fa8;
  --visited: #5b2a86; --rule: #6b6b6b; --code-bg: #f1f1f1; --focus: #0b4fa8; --nav-bg: #f6f6f6; }
@media (prefers-color-scheme: dark) { :root { --bg: #121212; --fg: #f2f2f2; --muted: #d0d0d0;
  --link: #8fc1ff; --visited: #d3a8ff; --rule: #9a9a9a; --code-bg: #262626; --focus: #ffd34d; --nav-bg: #1c1c1c; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--fg); font: 1.125rem/1.6 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
a { color: var(--link); text-underline-offset: 0.15em; }
a:visited { color: var(--visited); }
:focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; }
.skip { position: absolute; left: -999px; top: 0; background: var(--bg); color: var(--fg); padding: 0.75rem 1rem; }
.skip:focus { left: 0.5rem; top: 0.5rem; }
header, main, footer { max-width: 48rem; margin: 0 auto; padding: 0 1rem; }
header { padding-top: 1.25rem; }
.site { font-size: 1.5rem; font-weight: 700; text-decoration: none; color: var(--fg); }
nav { background: var(--nav-bg); border: 1px solid var(--rule); border-radius: 6px; margin: 1rem 0 1.5rem; padding: 0.5rem 1rem; }
nav ul { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.25rem 1.25rem; }
nav a { display: inline-block; padding: 0.4rem 0; min-height: 44px; line-height: 1.8; }
h1 { font-size: 2rem; line-height: 1.25; margin: 0.5rem 0 1rem; }
h2 { font-size: 1.5rem; margin: 2rem 0 0.75rem; border-top: 1px solid var(--rule); padding-top: 1.25rem; }
code { font-family: ui-monospace, "Cascadia Mono", Consolas, monospace; font-size: 0.95em; background: var(--code-bg); padding: 0.1em 0.3em; border-radius: 3px; }
pre { background: var(--code-bg); padding: 0.75rem 1rem; overflow-x: auto; border-radius: 6px; }
pre code { background: none; padding: 0; }
dt { font-weight: 700; margin-top: 0.5rem; }
dd { margin: 0 0 0.5rem 1rem; }
footer { border-top: 1px solid var(--rule); margin-top: 3rem; padding: 1rem; color: var(--muted); font-size: 1rem; }
"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="{css}">
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header>
<a class="site" href="{home}">Heidrun</a>
<nav aria-label="Site">
<ul>
<li><a href="{home}">Home</a></li>
<li><a href="{home}docs/">Guides</a></li>
<li><a href="{scripts}"{current}>Scripts</a></li>
</ul>
</nav>
</header>
<main id="content" tabindex="-1">
{body}
</main>
<footer>
<p>Scripts are contributed by their authors, under the licence each names. <a href="https://github.com/CatsAreCool710/heidrun-scripts">Add yours, or report one, on GitHub</a>.</p>
</footer>
</body>
</html>
"""

INSTALL = """<p>In Heidrun, open <strong>Settings</strong>, then <strong>Extras</strong>, choose <strong>Manage</strong> under Scripts, and choose <strong>Browse scripts</strong>.
A script you install starts switched off, so you can read it first: turn it on from the Scripts screen.
You can also download a script below and import it with <strong>Import file</strong>.</p>"""


def esc(s):
    return html.escape(s, quote=True)


def page(title, desc, body, depth, css_href, home, current=False):
    up = "../" * depth
    css = css_href if css_href and depth == 0 else (up + css_href if css_href else up + "style.css")
    return PAGE.format(title=esc(title), desc=esc(desc), css=css, home=up + home, scripts=up or "./",
                       current=' aria-current="page"' if current else "", body=body)


def uses_list(e):
    if not e["uses"]:
        return "<p>It keeps to Heidrun: it doesn't contact the internet, open files or post notifications.</p>"
    return "<ul>" + "".join(f"<li>{esc(USES[u][0])}</li>" for u in e["uses"] if u in USES) + "</ul>"


def build(out, css_href=None, home="../"):
    out = pathlib.Path(out)
    (out / "scripts").mkdir(parents=True, exist_ok=True)
    if not css_href:
        (out / "style.css").write_text(CSS, encoding="utf-8")
    entries = []
    for path in scripts():
        errors, _ = lint_file(path)
        if errors:
            print(f"skipped {path.name}: run lint")
            continue
        e = entry(path)
        entries.append(e)
        (out / "scripts" / path.name).write_bytes(path.read_bytes())
        source = path.read_text(encoding="utf-8")
        cmds = " ".join(f"<code>/{esc(c)}</code>" for c in e["commands"]) or "none of its own"
        body = (f"<h1>{esc(e['name'])}</h1>\n<p>{esc(e['description'])}</p>\n<dl>\n"
                f"<dt>Version</dt><dd>{esc(e['version'])}</dd>\n"
                f"<dt>By</dt><dd>{esc(', '.join(e['authors']))}</dd>\n"
                f"<dt>Licence</dt><dd>{esc(e['license'])}</dd>\n"
                f"<dt>Category</dt><dd>{esc(', '.join(CATEGORIES[c] for c in e['categories']))}</dd>\n"
                f"<dt>Commands</dt><dd>{cmds}</dd>\n</dl>\n"
                f"<h2>What it uses</h2>\n{uses_list(e)}\n"
                + (f"<h2>Options</h2>\n<ul>" + "".join(f"<li>{esc(o['label'])}, {('on' if o['on'] else 'off') if o['kind'] == 'switch' else esc(o['value'] or 'empty')} to start with</li>" for o in e["options"]) + "</ul>\n" if e["options"] else "")
                + f"<h2>Installing it</h2>\n{INSTALL}\n<p><a href=\"../scripts/{esc(path.name)}\" download>Download {esc(path.name)}</a>, "
                f"{e['size']} bytes, SHA-256 <code>{e['sha256']}</code>.</p>\n"
                f"<h2>Source</h2>\n<pre><code>{esc(source)}</code></pre>\n")
        (out / e["name"]).mkdir(exist_ok=True)
        (out / e["name"] / "index.html").write_text(page(f"{e['name']}: Heidrun scripts", e["description"], body, 1, css_href, home), encoding="utf-8")
    removed = json.loads(REMOVED.read_text(encoding="utf-8")) if REMOVED.exists() else []
    index = {"format": 1, "scripts": entries, "removed": removed}
    (out / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    # Under a heading for each category, in the order they're listed; a script in two is under both.
    def items_in(c):
        return "\n".join(f"<li><a href=\"{esc(e['name'])}/\">{esc(e['name'])}</a>: {esc(e['summary'])}</li>"
                         for e in entries if c in e["categories"])
    items = "\n".join(f"<h3>{esc(label)}</h3>\n<ul>\n{items_in(c)}\n</ul>" for c, label in CATEGORIES.items()
                      if any(c in e["categories"] for e in entries))
    body = (f"<h1>Heidrun scripts</h1>\n<p>Scripts add commands and features to Heidrun: games, text effects, translations and more. "
            f"Each is checked before it's added, runs in Heidrun's sandbox, and says what it reaches beyond Heidrun, "
            f"such as the internet.</p>\n<h2>Installing</h2>\n{INSTALL}\n"
            f"<h2>All {len(entries)} scripts</h2>\n{items}\n"
            f"<h2>Writing your own</h2>\n<p>See <a href=\"{esc(home)}docs/scripting/\">Heidrun's scripting guide</a>, "
            f"then send yours by pull request to <a href=\"https://github.com/CatsAreCool710/heidrun-scripts\">heidrun-scripts</a>.</p>\n")
    (out / "index.html").write_text(page("Heidrun scripts", "Scripts for Heidrun, an accessible IRC client for Android.", body, 0, css_href, home, current=True), encoding="utf-8")
    print(f"Built {len(entries)} scripts into {out}")
    return 0


def main(argv):
    if len(argv) >= 1 and argv[0] == "lint":
        base = argv[argv.index("--base") + 1] if "--base" in argv else None
        return lint(base)
    if len(argv) == 2 and argv[0] == "new":
        return new(argv[1])
    if len(argv) >= 2 and argv[0] == "build":
        css = argv[argv.index("--css-href") + 1] if "--css-href" in argv else None
        home = argv[argv.index("--home") + 1] if "--home" in argv else "../"
        return build(argv[1], css, home)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
