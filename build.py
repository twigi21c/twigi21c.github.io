#!/usr/bin/env python3
"""Generate the static site from data/site.json + data/projects.json.

    python3 build.py

Writes: index.html, about/index.html, <slug>/index.html for every project,
404.html, sitemap.xml, robots.txt. Never edit those generated files by hand —
edit the JSON (or this file) and rebuild.
"""
import glob
import html
import json
import os
import re
import struct

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = json.load(open(os.path.join(ROOT, "data/site.json"), encoding="utf-8"))
PROJECTS = json.load(open(os.path.join(ROOT, "data/projects.json"), encoding="utf-8"))
BASE_URL = SITE["url"].rstrip("/")
SMALL = 960
ASSET_VERSION = "5"  # bump to bust browser caches of style.css/main.js

esc = html.escape


# ---------------------------------------------------------------- helpers

def jpeg_size(path):
    """Return (width, height) of a JPEG without external libraries."""
    with open(path, "rb") as f:
        f.read(2)
        while True:
            marker, = struct.unpack(">H", f.read(2))
            length, = struct.unpack(">H", f.read(2))
            if 0xFFC0 <= marker <= 0xFFCF and marker not in (0xFFC4, 0xFFC8, 0xFFCC):
                f.read(1)
                h, w = struct.unpack(">HH", f.read(4))
                return w, h
            f.read(length - 2)


def plain(text, limit=160):
    t = re.sub(r"<[^>]+>", "", text).replace("&nbsp;", " ")
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= limit:
        return t
    return t[: limit - 1].rsplit(" ", 1)[0].rstrip(",.;:—-") + "…"


def img_tag(rel_path, alt, prefix, sizes, eager=False):
    """<img> with width/height, srcset (if a -960 copy exists) and lazy loading."""
    full = os.path.join(ROOT, rel_path)
    w, h = jpeg_size(full)
    small = rel_path[:-4] + "-%d.jpg" % SMALL
    attrs = ['src="%s%s"' % (prefix, rel_path)]
    if os.path.exists(os.path.join(ROOT, small)) and w > SMALL:
        attrs.append('srcset="%s%s %dw, %s%s %dw"' % (prefix, small, SMALL, prefix, rel_path, w))
        attrs.append('sizes="%s"' % sizes)
    attrs.append('width="%d" height="%d"' % (w, h))
    attrs.append('alt="%s"' % esc(alt))
    attrs.append('loading="eager" fetchpriority="high"' if eager else 'loading="lazy" decoding="async"')
    return "<img %s>" % " ".join(attrs)


def list_images(folder):
    files = sorted(glob.glob(os.path.join(ROOT, folder, "*.jpg")))
    return [os.path.relpath(f, ROOT) for f in files
            if not f.endswith("-%d.jpg" % SMALL) and os.path.basename(f) != "thumb.jpg"]


def vimeo(video_id, title, ratio=56.25):
    src = ("https://player.vimeo.com/video/%s?autopause=0&amp;player_id=0&amp;app_id=58479"
           "&amp;autoplay=1&amp;muted=1" % video_id)
    return ('<div class="block video" style="padding-top:%s%%"><iframe src="%s" loading="lazy" frameborder="0" '
            'allow="autoplay; fullscreen; picture-in-picture; clipboard-write; encrypted-media; web-share" '
            'referrerpolicy="strict-origin-when-cross-origin" title="%s"></iframe></div>'
            % (ratio, src, esc(title)))


def loop_video(rel_path, alt, prefix):
    poster = rel_path[:-4] + ".jpg"
    return ('<video class="loop" muted loop playsinline preload="none" poster="%s%s" data-src="%s%s" '
            'aria-label="%s"></video>' % (prefix, poster, prefix, rel_path, esc(alt)))


# ---------------------------------------------------------------- page shell

def page(*, rel, title, description, og_image, path, active, body, prefix):
    canonical = BASE_URL + "/" + path
    og = BASE_URL + "/" + og_image
    nav_work = ' aria-current="page"' if active == "work" else ""
    nav_about = ' aria-current="page"' if active == "about" else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(SITE['name'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{og}">
<link rel="icon" type="image/png" href="{prefix}favicon.png">
<link rel="apple-touch-icon" href="{prefix}favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:ital,wght@0,400;0,500;0,600;1,400&display=swap">
<link rel="stylesheet" href="{prefix}assets/css/style.css?v={ASSET_VERSION}">
</head>
<body id="top">
<header class="site-header">
  <a class="logo" href="{prefix}">{esc(SITE['logo'])}</a>
  <nav class="nav" aria-label="Main">
    <a href="{prefix}"{nav_work}>Work</a>
    <a href="{prefix}about/"{nav_about}>About</a>
    <a href="mailto:{SITE['email']}">{esc(SITE['navEmailLabel'])}</a>
  </nav>
</header>
<main>
{body}
</main>
<footer class="site-footer">
  <span>Copyright ©</span>
  <a href="#top">↑Back to Top</a>
  <a href="mailto:{SITE['email']}">{esc(SITE['email'])}</a>
</footer>
<script src="{prefix}assets/js/main.js?v={ASSET_VERSION}" defer></script>
</body>
</html>
"""


def write(rel_file, content):
    out = os.path.join(ROOT, rel_file)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(content)


# ---------------------------------------------------------------- blocks

GRID_SIZES = {1: "(max-width: 1188px) 92vw, 1100px",
              2: "(max-width: 640px) 92vw, (max-width: 1188px) 46vw, 540px",
              3: "(max-width: 640px) 92vw, (max-width: 1024px) 46vw, 360px"}


def render_block(b, p, prefix):
    slug, title = p["slug"], p["title"]
    img_dir = "images/%s/" % slug
    cols = b.get("columns", p.get("columns", 2))
    t = b["type"]
    if t == "vimeo":
        return vimeo(b["id"], b.get("title", title), b.get("ratio", 56.25))
    if t == "gallery":
        files = list_images(img_dir + b.get("dir", ""))
        alt = b.get("alt", "Style frame")
        items = "\n".join('<figure>%s</figure>' % img_tag(f, "%s — %s %d" % (title, alt, i), prefix, GRID_SIZES[cols])
                          for i, f in enumerate(files, 1))
        head = '<h2 class="section-heading">%s</h2>\n' % esc(b["heading"]) if b.get("heading") else ""
        return '<section class="block">%s<div class="grid cols-%d">\n%s\n</div></section>' % (head, cols, items)
    if t == "image":
        return '<figure class="block">%s</figure>' % img_tag(img_dir + b["src"], "%s — %s" % (title, b.get("alt", "")), prefix, GRID_SIZES[1])
    if t == "link-image":
        return ('<a class="block link-image" href="%s" target="_blank" rel="noopener">%s</a>'
                % (esc(b["href"]), img_tag(img_dir + b["src"], b.get("alt", title), prefix, GRID_SIZES[1])))
    if t == "feature":
        paras = "\n".join("<p>%s</p>" % x for x in b["paragraphs"])
        return ('<section class="block feature"><figure>%s</figure><div class="feature-text"><h2>%s</h2>\n%s</div></section>'
                % (img_tag(img_dir + b["src"], b.get("alt", title), prefix, GRID_SIZES[2]), esc(b["heading"]), paras))
    if t == "videos":
        files = sorted(glob.glob(os.path.join(ROOT, "videos", slug, "*.mp4")))
        items = "\n".join("<figure>%s</figure>" % loop_video(os.path.relpath(f, ROOT), "%s %d" % (b.get("alt", title), i), prefix)
                          for i, f in enumerate(files, 1))
        return '<section class="block"><div class="grid cols-%d">\n%s\n</div></section>' % (cols, items)
    if t == "series":
        items = b["items"]
        rows = [items[:2], items[2:]] if len(items) > 3 else [items]
        out = []
        for row in rows:
            cells = []
            for it in row:
                link = ('<p><a class="text-link" href="%s" target="_blank" rel="noopener">View on Vimeo →</a></p>'
                        % esc(it["vimeo"])) if it.get("vimeo") else ""
                cells.append('<article class="series-item"><figure>%s</figure><p>%s</p>%s</article>'
                             % (loop_video("videos/%s/%s" % (slug, it["video"]), it.get("alt", title), prefix), it["html"], link))
            out.append('<div class="grid cols-%d">%s</div>' % (len(row), "\n".join(cells)))
        head = '<h2 class="series-heading">%s</h2>' % esc(b["heading"]) if b.get("heading") else ""
        return '<section class="block series">%s%s</section>' % (head, "\n".join(out))
    if t == "text":
        return '<div class="block text">%s</div>' % b["html"]
    raise ValueError("Unknown block type %r in project %s" % (t, slug))


def default_blocks(p):
    blocks = []
    if p.get("vimeo"):
        blocks.append(dict(type="vimeo", **p["vimeo"]))
    blocks.append({"type": "gallery"})
    return blocks


# ---------------------------------------------------------------- pages

def build_project(p):
    prefix = "../"
    paras = "\n".join("<p>%s</p>" % x for x in p["description"])
    role = '<p><strong>Role</strong>: %s</p>' % esc(p["role"]) if p.get("role") else ""
    blocks = "\n".join(render_block(b, p, prefix) for b in p.get("blocks") or default_blocks(p))
    body = f"""<article class="project">
  <a class="back text-link" href="{prefix}">← Back</a>
  <h1 class="project-title">{esc(p['title'])}</h1>
  <div class="project-intro">
{paras}
{role}
  </div>
{blocks}
</article>"""
    write(p["slug"] + "/index.html", page(
        rel=p["slug"], prefix=prefix, path=p["slug"] + "/", active="work",
        title="%s — %s" % (p["title"], SITE["name"]),
        description=p.get("seoDescription") or plain(p["description"][0]),
        og_image="images/%s/thumb.jpg" % p["slug"], body=body))


def build_home():
    cards = []
    for i, p in enumerate(PROJECTS):
        label = p.get("cardTitle", p["title"])
        img = img_tag("images/%s/thumb.jpg" % p["slug"], "%s — %s" % (label, p["subtitle"]), "",
                      GRID_SIZES[2], eager=i < 2)
        cards.append(f"""<a class="card" href="{p['slug']}/">
  <figure>{img}</figure>
  <p class="card-title">{esc(label)}</p>
  <p class="card-subtitle">{esc(p['subtitle'])}</p>
</a>""")
    body = '<h1 class="headline">%s</h1>\n<div class="grid cols-2 work-grid">\n%s\n</div>' % (esc(SITE["headline"]), "\n".join(cards))
    write("index.html", page(rel="", prefix="", path="", active="work", title=SITE["title"],
                             description=SITE["description"], og_image=SITE["ogImage"], body=body))


def build_about():
    a = SITE["about"]
    prefix = "../"
    paras = "\n".join("<p>%s</p>" % esc(x) for x in a["paragraphs"])
    body = f"""<article class="about">
  <figure>{img_tag(a['image'], a['imageAlt'], prefix, "(max-width: 900px) 92vw, 820px", eager=True)}</figure>
  <h1 class="about-heading">{esc(a['heading'])}</h1>
{paras}
  <p><strong>Contact:</strong> <a class="text-link" href="mailto:{SITE['email']}">{esc(SITE['email'])}</a></p>
</article>"""
    write("about/index.html", page(rel="about", prefix=prefix, path="about/", active="about", title=a["title"],
                                   description=a["description"], og_image=a["image"], body=body))


def build_404():
    body = '<div class="notfound"><h1 class="headline">Page not found.</h1><p><a class="text-link" href="/">← Back to Work</a></p></div>'
    # 404.html is served from any URL depth, so it uses root-absolute paths.
    write("404.html", page(rel="", prefix="/", path="404.html", active="", title="Page not found — " + SITE["name"],
                           description=SITE["description"], og_image=SITE["ogImage"], body=body))


def build_meta():
    urls = [""] + [p["slug"] + "/" for p in PROJECTS] + ["about/"]
    sm = "\n".join("  <url><loc>%s/%s</loc></url>" % (BASE_URL, u) for u in urls)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % sm)
    write("robots.txt", "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE_URL)


def check():
    """Fail loudly on missing files so a broken project is never published."""
    problems = []
    slugs = set()
    for p in PROJECTS:
        for key in ("slug", "title", "subtitle", "description"):
            if not p.get(key):
                problems.append("%s: missing '%s'" % (p.get("slug", "?"), key))
        if p.get("slug") in slugs:
            problems.append("duplicate slug %s" % p["slug"])
        slugs.add(p.get("slug"))
        if not os.path.exists(os.path.join(ROOT, "images", p.get("slug", ""), "thumb.jpg")):
            problems.append("%s: images/%s/thumb.jpg not found" % (p.get("slug"), p.get("slug")))
    if problems:
        raise SystemExit("Build stopped:\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    check()
    build_home()
    build_about()
    for proj in PROJECTS:
        build_project(proj)
    build_404()
    build_meta()
    print("Built %d project pages + home, about, 404, sitemap." % len(PROJECTS))
