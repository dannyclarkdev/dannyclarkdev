"""Write the latest posts from dannyclark.dev/blog into README.md between the posts markers."""
import datetime
import html
import json
import re
import sys
import urllib.request

BLOG = "https://dannyclark.dev/blog"
START, END = "<!-- posts:start -->", "<!-- posts:end -->"


def posts_from(page):
    # The blog is an Inertia app: the page props sit in a JSON script tag.
    m = re.search(r'<script data-page="app" type="application/json">(.*?)</script>', page, re.S)
    if not m:
        raise SystemExit("No Inertia page data on the blog index. Did the site markup change?")
    posts = json.loads(m.group(1))["props"]["posts"]
    return sorted(posts, key=lambda p: p["date"], reverse=True)


def render(posts, limit=5):
    rows = []
    for p in posts[:limit]:
        date = datetime.date.fromisoformat(p["date"]).strftime("%b %-d, %Y")
        rows.append(
            f'<a href="{BLOG}/{p["slug"]}"><b>{html.escape(p["title"], quote=False)}</b></a> <sub>· {date}</sub><br>\n'
            f'<sub>{html.escape(p["excerpt"], quote=False)}</sub>'
        )
    return "\n\n".join(rows)


def splice(readme, block):
    head, rest = readme.split(START, 1)
    _, tail = rest.split(END, 1)
    return f"{head}{START}\n{block}\n{END}{tail}"


def selftest():
    page = '<script data-page="app" type="application/json">{"props":{"posts":[' \
        '{"slug":"a","title":"Old & gold","date":"2026-01-02","excerpt":"x"},' \
        '{"slug":"b","title":"New","date":"2026-10-26","excerpt":"<y>"}]}}</script>'
    out = splice(f"top\n{START}\nstale\n{END}\nbottom", render(posts_from(page)))
    assert out.index("/blog/b") < out.index("/blog/a"), "newest post must come first"
    assert "Old &amp; gold" in out and "&lt;y&gt;" in out, "titles and excerpts must be escaped"
    assert "stale" not in out and out.startswith("top\n") and out.endswith("\nbottom")
    assert "Oct 26, 2026" in out
    print("selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit()
    req = urllib.request.Request(BLOG, headers={"User-Agent": "profile-readme-bot"})
    page = urllib.request.urlopen(req, timeout=30).read().decode()
    with open("README.md") as f:
        readme = f.read()
    with open("README.md", "w") as f:
        f.write(splice(readme, render(posts_from(page))))
