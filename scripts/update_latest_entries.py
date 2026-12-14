#!/usr/bin/env python3
"""Regenerate the "Latest entries" block in README.md.

Reads the blog post files and project files from a checkout of
antoniamugisa/my-portfolio (checked out into ./portfolio by the workflow)
and rewrites everything between the markers
    <!-- latest-entries starts -->  ...  <!-- latest-entries ends -->
Standard library only.
"""
import os
import re
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTFOLIO = os.path.join(ROOT, "portfolio")
README = os.path.join(ROOT, "README.md")
SITE = "https://antoniamugisa.com"
MAX_POSTS = 3
MAX_PROJECTS = 2

START = "<!-- latest-entries starts -->"
END = "<!-- latest-entries ends -->"


# One JS/TS string literal: '...', "..." or `...`, allowing backslash escapes.
STR = r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`"""


def unquote(lit):
    body = lit[1:-1]
    return re.sub(r"\\(.)", lambda m: {"n": " ", "t": " "}.get(m.group(1), m.group(1)), body)


def field(text, name):
    # Values may be split across adjacent literals joined with '+',
    # e.g. description: "First part, " + "second part.", so capture the
    # whole chain and concatenate it.
    m = re.search(
        r"\b" + name + r"\s*:\s*((?:" + STR + r")(?:\s*\+\s*(?:" + STR + r"))*)",
        text,
        re.S,
    )
    if not m:
        return None
    value = "".join(unquote(lit) for lit in re.findall(STR, m.group(1), re.S))
    return re.sub(r"\s+", " ", value).strip()


def read_dir(path):
    if not os.path.isdir(path):
        return []
    out = []
    for fn in sorted(os.listdir(path)):
        if fn.endswith(".ts") and fn != "template.ts" and fn != "index.ts":
            with open(os.path.join(path, fn), encoding="utf-8") as f:
                out.append(f.read())
    return out


def parse_date(s):
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d")
    except Exception:
        return datetime.min


def pretty(d):
    return f"{d.day} {d.strftime('%b %Y')}" if d != datetime.min else ""


def main():
    items = []
    for t in read_dir(os.path.join(PORTFOLIO, "src", "data", "blog", "posts")):
        pid, title, date = field(t, "id"), field(t, "title"), field(t, "date")
        if pid and title:
            d = parse_date(date or "")
            items.append((d, f"- [{title}]({SITE}/blog/{pid}): {pretty(d)}".rstrip(": ")))
    posts = sorted([i for i in items], key=lambda x: x[0], reverse=True)[:MAX_POSTS]

    projects = []
    for t in read_dir(os.path.join(PORTFOLIO, "src", "data", "projects")):
        pid, title, date = field(t, "id"), field(t, "title"), field(t, "date")
        desc = field(t, "description") or ""
        if pid and title:
            projects.append((parse_date(date or ""), f"- [{title}]({SITE}/projects/{pid}): {desc}".rstrip(": ")))
    projects = sorted(projects, key=lambda x: x[0], reverse=True)[:MAX_PROJECTS]

    lines = [p[1] for p in projects] + [p[1] for p in posts]
    if not lines:
        print("No entries found; leaving README unchanged.")
        return 0

    with open(README, encoding="utf-8") as f:
        readme = f.read()
    if START not in readme or END not in readme:
        print("Markers not found in README.md", file=sys.stderr)
        return 1
    before = readme.split(START)[0]
    after = readme.split(END, 1)[1]
    new = before + START + "\n" + "\n".join(lines) + "\n" + END + after
    if new != readme:
        with open(README, "w", encoding="utf-8") as f:
            f.write(new)
        print("README.md updated")
    else:
        print("README.md already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
