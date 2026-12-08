"""Build the bilingual Vemo Journal as static HTML using the standard library."""

import argparse
import json
import os
import re
import shutil
from datetime import date
from email.utils import formatdate
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as XML

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
SITE = "https://vemostudio.vemodalen.chatgpt.site/blog"
LOCALES = ("zh", "en")
CONTENT = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
POSTS = CONTENT["posts"]
CATEGORIES = CONTENT["categories"]
NEWSLETTER_URL = os.getenv("VEMO_NEWSLETTER_URL") or CONTENT.get("newsletter_url", "")
SOURCE_URL = "https://github.com/vemodalen-x/vemo_blog"
LABELS = {
    "zh": {
        "home": "首页", "articles": "文章", "about": "关于", "search": "搜索",
        "search_input": "搜索标题、主题或文章内容", "close": "关闭", "menu": "菜单",
        "empty": "没有找到相关文章。试试其他关键词。", "skip": "跳转到正文",
        "intro_label": "AI 影像技术博客", "intro_html": '探索 <em>AI</em> 影像的制作方法',
        "intro": "从提示词、关键帧到成片。记录生成式影像制作里可复用的方法。",
        "featured": "精选文章", "read": "阅读文章", "latest": "文章索引", "more": "更多文章", "topics": "按主题浏览", "toc": "本文目录", "all": "全部",
        "back": "返回文章列表", "next": "继续阅读", "illustration": "AI 生成示意图",
        "newsletter": ["订阅 Vemo Journal", "通过 Buttondown 订阅 Vemo 的文章。可随时退订。", "订阅", "邮箱地址", "打开订阅页面"],
        "studio": "返回工作室",
        "about_copy": [
            "Vemo Journal 关注 AI 影像的制作方法。这里讨论怎样描述一个镜头、怎样维持画面连续性，以及怎样判断生成的片段能否用进剪辑。",
            "文章以可复用的练习为主，涵盖图生视频工作流、提示词和画质评估。封面是为文章创作的 AI 生成示意图。"
        ],
    },
    "en": {
        "home": "Home", "articles": "Articles", "about": "About", "search": "Search",
        "search_input": "Search titles, topics, or article text", "close": "Close", "menu": "Menu",
        "empty": "No matching articles. Try a different keyword.", "skip": "Skip to content",
        "intro_label": "AI IMAGING JOURNAL", "intro_html": 'How <em>AI</em> images move',
        "intro": "From prompts and keyframes to the final cut. Practical methods for making generative imagery.",
        "featured": "Featured article", "read": "Read article", "latest": "Article index", "more": "More articles", "topics": "Browse by topic", "toc": "On this page", "all": "All",
        "back": "All articles", "next": "Keep reading", "illustration": "AI-generated illustration",
        "newsletter": ["Subscribe to Vemo Journal", "Get Vemo’s articles by email through Buttondown. Unsubscribe anytime.", "Subscribe", "Email address", "Open signup page"],
        "studio": "Back to Studio",
        "about_copy": [
            "Vemo Journal covers practical techniques for making AI imagery. Explore how to describe a shot, maintain continuity, and decide whether a generated clip belongs in an edit.",
            "Articles focus on repeatable exercises in image-to-video workflows, prompting, and quality review. The cover images are AI-generated illustrations made for the articles."
        ],
    },
}


def locale_path(lang, route=""):
    return f"{'en/' if lang == 'en' else ''}{route}"


def post_path(post):
    return f"posts/{post['slug']}/"


def published(post, lang):
    day = date.fromisoformat(post["date"])
    formatted = f"{day.year}年{day.month}月{day.day}日" if lang == "zh" else f"{day:%b} {day.day}, {day.year}"
    return f'<time datetime="{e(post["date"])}">{formatted}</time>'


def read_time(post, lang):
    localized = post[lang]
    words = " ".join([localized["description"]] + [" ".join(section) for section in localized["sections"]])
    units = len(words) if lang == "zh" else len(words.split())
    pace = 350 if lang == "zh" else 170
    minutes = max(1, (units + pace - 1) // pace)
    return f"{minutes} 分钟阅读" if lang == "zh" else f"{minutes} min read"


def metadata(post, lang):
    return f'{published(post, lang)}<span aria-hidden="true">·</span><span>{read_time(post, lang)}</span>'


def brand(url):
    return f'<a href="{e(url)}" class="brand" aria-label="Vemo Journal"><span>Vemo Studio</span><span class="brand-journal">Journal</span></a>'


def newsletter(lang):
    if not NEWSLETTER_URL:
        return ""
    title, description, action, email_label, signup_label = LABELS[lang]["newsletter"]
    signup = urlsplit(NEWSLETTER_URL)
    username = signup.path.strip("/")
    if signup.hostname == "buttondown.com" and re.fullmatch(r"[A-Za-z0-9_-]+", username):
        controls = f"""<div class="newsletter-controls">
    <form action="https://buttondown.com/api/emails/embed-subscribe/{e(username)}" method="post">
      <label for="newsletter-email" class="sr-only">{e(email_label)}</label>
      <input id="newsletter-email" type="email" name="email" autocomplete="email" placeholder="{e(email_label)}" required>
      <input type="hidden" name="embed" value="1">
      <button class="read-button" type="submit">{e(action)}</button>
    </form>
    <a href="{e(NEWSLETTER_URL)}">{e(signup_label)}</a>
  </div>"""
    else:
        description = "留下邮箱，接收 Vemo 的文章。" if lang == "zh" else "Get Vemo’s articles by email."
        controls = f'<a class="read-button" href="{e(NEWSLETTER_URL)}">{e(signup_label)}</a>'
    return f"""
<section class="frame newsletter" id="subscribe" aria-labelledby="newsletter-title">
  <div>
    <h2 id="newsletter-title">{e(title)}</h2>
    <p>{e(description)}</p>
  </div>
  {controls}
</section>"""


def shell(lang, route, title, description, body, site, image=None):
    labels = LABELS[lang]
    here = locale_path(lang, route)
    base = "../" * here.count("/")
    home = base + locale_path(lang)
    other_lang = "en" if lang == "zh" else "zh"
    canonical = site + "/" + here
    share_image = f'<meta property="og:image" content="{e(site)}/assets/{e(image)}">' if image else ""
    current_home = ' aria-current="page"' if not route else ""
    current_articles = ' aria-current="location"' if route.startswith('topics/') else ""
    current_about = ' aria-current="page"' if route == "about/" else ""
    studio_home = urlsplit(site)._replace(path="/en/" if lang == "en" else "/", query="", fragment="").geturl()
    page_title = f"{title} · Vemo Journal" if title else "Vemo Journal — " + labels["intro_label"]
    return f"""<!DOCTYPE html>
<html lang="{'zh-Hans' if lang == 'zh' else 'en'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#ffffff">
<title>{e(page_title)}</title>
<meta name="description" content="{e(description)}">
<meta property="og:title" content="{e(page_title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:type" content="{'article' if route.startswith('posts/') else 'website'}">
<meta property="og:url" content="{e(canonical)}">
{share_image}
<link rel="canonical" href="{e(canonical)}">
<link rel="alternate" hreflang="zh-Hans" href="{e(site)}/{e(locale_path('zh', route))}">
<link rel="alternate" hreflang="en" href="{e(site)}/{e(locale_path('en', route))}">
<link rel="alternate" hreflang="x-default" href="{e(site)}/{e(locale_path('zh', route))}">
<link rel="alternate" type="application/rss+xml" title="Vemo Journal" href="{home}feed.xml">
<link rel="icon" href="{base}assets/favicon.png" type="image/png">
<link rel="stylesheet" href="{base}assets/style.css">
<script src="{base}assets/site.js" defer></script>
</head>
<body data-index="{home}search.json" data-home="{home or './'}">
<a class="skip-link" href="#main">{labels['skip']}</a>
<header class="topbar">
  <div class="frame header-row">
    {brand(home or './')}
    <nav class="nav" aria-label="{labels['menu']}" id="navigation">
      <a href="{home or './'}"{current_home}>{labels['home']}</a>
      <a href="{home}topics/"{current_articles}>{labels['articles']}</a>
      <a href="{home}about/"{current_about}>{labels['about']}</a>
      <a href="{e(studio_home)}">{labels['studio']}</a>
    </nav>
    <div class="header-tools">
      <button class="icon-button search-toggle" type="button" aria-label="{labels['search']}" title="{labels['search']} (Ctrl / ⌘ K)"><span class="magnifier" aria-hidden="true"></span></button>
      <a class="language" href="{base + locale_path(other_lang, route) or './'}" lang="{'en' if other_lang == 'en' else 'zh-Hans'}">{'EN' if other_lang == 'en' else '中文'}</a>
      <button class="icon-button menu-toggle" type="button" aria-expanded="false" aria-controls="navigation" aria-label="{labels['menu']}"><span aria-hidden="true">☰</span></button>
    </div>
  </div>
</header>
{body}
{newsletter(lang)}
<footer class="footer">
  <div class="frame footer-row">
    {brand(home or './')}
    <span class="copyright">© {max(post['date'][:4] for post in POSTS)} Vemo Journal</span>
    <div class="footer-links"><a href="{home}feed.xml">RSS</a><a href="{SOURCE_URL}">GitHub</a></div>
  </div>
</footer>
<dialog class="search-dialog" aria-labelledby="search-title" data-empty="{labels['empty']}">
  <div class="search-head"><h2 id="search-title">{labels['search']}</h2><form method="dialog"><button class="icon-button" aria-label="{labels['close']}">×</button></form></div>
  <label class="sr-only" for="search-query">{labels['search_input']}</label>
  <input id="search-query" type="search" placeholder="{labels['search_input']}" autocomplete="off">
  <p class="search-status" role="status" hidden></p>
  <ul class="search-results"></ul>
</dialog>
</body>
</html>
"""


def card(lang, post, base, home):
    localized = post[lang]
    category = post["category"]
    return f"""
    <article class="story-card" data-category="{category}">
      <a class="story-link" href="{home}{post_path(post)}" aria-labelledby="card-{e(post['slug'])}">
        <img src="{base}assets/{e(post['image'])}" alt="" loading="lazy" decoding="async" width="960" height="640">
        <div class="story-content">
          <span class="category-tag {category}">{e(CATEGORIES[category][lang])}</span>
          <h3 id="card-{e(post['slug'])}">{e(localized['title'])}</h3>
          <p>{e(localized['description'])}</p>
          <div class="story-bottom"><div class="metadata">{metadata(post, lang)}</div></div>
        </div>
      </a>
    </article>"""


def topic_path(key):
    return f"topics/{key}/"


def article_index(lang, route="", topic=None):
    labels = LABELS[lang]
    home = "../" * route.count("/")
    base = "../" * locale_path(lang, route).count("/")
    posts = sorted(POSTS, key=lambda post: post["date"], reverse=True)
    counts = {key: sum(post["category"] == key for post in posts) for key in CATEGORIES}
    choices = [(None, labels["all"], len(posts))]
    choices.extend((key, value[lang], counts[key]) for key, value in CATEGORIES.items() if counts[key])
    links = []
    for key, label, count in choices:
        href = home + (topic_path(key) if key else "topics/")
        current = ' aria-current="page"' if route and topic == key else ""
        links.append(f'<a href="{href}" data-filter="{key or "all"}"{current}>{e(label)} <span>{count}</span></a>')
    if topic:
        posts = [post for post in posts if post["category"] == topic]
    elif not route:
        posts = [post for post in posts if post != POSTS[0]]
    heading = "h1" if route else "h2"
    title = CATEGORIES[topic][lang] if topic else labels["latest"]
    if not route:
        title = labels["more"]
    return f"""
  <section class="articles" id="articles" aria-labelledby="articles-title">
    <div class="section-header">
      <{heading} id="articles-title">{e(title)}</{heading}>
      <nav class="filters" aria-label="{labels['topics']}">{''.join(links)}</nav>
    </div>
    <div class="story-grid">{''.join(card(lang, post, base, home) for post in posts)}</div>
  </section>"""


def topic_page(lang, topic, site):
    route = topic_path(topic) if topic else "topics/"
    title = CATEGORIES[topic][lang] if topic else LABELS[lang]["latest"]
    body = f'<main id="main" class="frame topic-archive">{article_index(lang, route, topic)}</main>'
    return shell(lang, route, title, title + " · Vemo Journal", body, site)


def home_page(lang, site):
    labels = LABELS[lang]
    feature = POSTS[0]
    localized = feature[lang]
    base = "../" if lang == "en" else ""
    body = f"""
<main id="main" class="frame home">
  <section class="intro" aria-labelledby="intro-title">
    <h1 id="intro-title">{labels['intro_html']}</h1>
    <p class="intro-copy">{labels['intro']}</p>
  </section>
  <section class="feature" aria-labelledby="feature-title">
    <img class="feature-image" src="{base}assets/{e(feature['image'])}" alt="{e(localized['alt'])}" fetchpriority="high">
    <div class="feature-content">
      <p class="feature-tag">{labels['featured']} · {e(CATEGORIES[feature["category"]][lang])}</p>
      <h2 id="feature-title">{e(localized['title'])}</h2>
      <p class="feature-description">{e(localized['description'])}</p>
      <a class="read-button" href="{post_path(feature)}">{labels['read']}<span aria-hidden="true">↗</span></a>
      <div class="feature-meta metadata">{metadata(feature, lang)}</div>
    </div>
  </section>
  {article_index(lang)}
</main>"""
    return shell(lang, "", "", labels["intro"], body, site, feature["image"])


MATCH_CUT = {
    "zh": {
        "title": "20 秒剪辑盲测",
        "instructions": "A、B 都会先播放同一个前镜头。各看一遍，再选哪条接得更自然。",
        "reference": "前镜头",
        "play": "播放前镜头 +",
        "vote": "哪条接得更自然？",
        "tie": "差不多",
        "recorded": "已计入你的匿名选择",
        "unavailable": "投票暂时无法提交。可以重试，也可以直接查看拆解。",
        "privacy": "投票会保存匿名浏览器标识、选项和推广来源。",
        "reveal": "查看剪辑拆解",
        "rationale": "如果目标是延续同一方向的运动，B 更符合设定。A 在约 3 秒的切点后反向，B 延续前镜头的位移方向。A 在需要制造顿挫或回望时也可以成立。",
        "counts": "匿名投票",
        "no_script": "播放演示和投票需要 JavaScript。下方可以直接阅读拆解。",
    },
    "en": {
        "title": "A 20-second edit test",
        "instructions": "Both versions start with the same shot. Watch A and B, then choose the smoother cut.",
        "reference": "Lead-in shot",
        "play": "Play lead-in +",
        "vote": "Which cut feels more natural?",
        "tie": "About the same",
        "recorded": "Your anonymous vote was counted",
        "unavailable": "Voting is temporarily unavailable. Try again or open the breakdown.",
        "privacy": "Voting stores an anonymous browser identifier, your choice, and the referral channel.",
        "reveal": "See the edit breakdown",
        "rationale": "B fits the brief if the goal is to keep the motion going in the same direction. Around the three-second cut, A reverses direction and B continues the lead-in motion. A can work if the edit calls for a jolt or a look back.",
        "counts": "Anonymous votes",
        "no_script": "Playback and voting require JavaScript. The written breakdown is available below.",
    },
}


def match_cut(lang, post, base):
    labels = MATCH_CUT[lang]
    return f"""
<section class="match-cut" data-match-cut data-reference="{e(labels['reference'])}"
    data-recorded="{e(labels['recorded'])}" data-unavailable="{e(labels['unavailable'])}"
    data-counts="{e(labels['counts'])}" data-tie="{e(labels['tie'])}"
    aria-labelledby="match-cut-title">
  <h2 id="match-cut-title">{e(labels['title'])}</h2>
  <p>{e(labels['instructions'])}</p>
  <div class="match-cut-stage">
    <img src="{base}assets/{e(post['image'])}" alt="{e(post[lang]['alt'])}" fetchpriority="high">
    <span data-stage-label>{e(labels['reference'])}</span>
  </div>
  <div class="match-cut-controls" data-match-cut-controls hidden>
    <button type="button" data-play="A">{e(labels['play'])} A</button>
    <button type="button" data-play="B">{e(labels['play'])} B</button>
  </div>
  <fieldset data-match-cut-voting hidden>
    <legend>{e(labels['vote'])}</legend>
    <div class="match-cut-controls">
      <button type="button" data-vote="a">A</button>
      <button type="button" data-vote="b">B</button>
      <button type="button" data-vote="tie">{e(labels['tie'])}</button>
    </div>
    <p class="match-cut-privacy">{e(labels['privacy'])}</p>
  </fieldset>
  <p data-vote-status role="status"></p>
  <noscript><p>{e(labels['no_script'])}</p></noscript>
  <details class="match-cut-answer">
    <summary>{e(labels['reveal'])}</summary>
    <p>{e(labels['rationale'])}</p>
  </details>
</section>
<script src="{base}assets/match-cut.js" defer></script>"""

def article_page(lang, post, site):
    labels = LABELS[lang]
    localized = post[lang]
    base = "../" * locale_path(lang, post_path(post)).count("/")
    category = post["category"]
    sections = []
    toc = []
    for number, (heading, text) in enumerate(localized["sections"], start=1):
        anchor = f"section-{number}"
        toc.append(f'<li><a href="#{anchor}">{e(heading)}</a></li>')
        sections.append(f'<section><h2 id="{anchor}" tabindex="-1">{e(heading)}</h2><p>{e(text)}</p></section>')
    next_post = POSTS[(POSTS.index(post) + 1) % len(POSTS)]
    diagram = shot_timeline(localized["timeline"], base, post["image"]) if "timeline" in localized else ""
    cover = match_cut(lang, post, base) if post.get("interactive") == "match-cut" else f"""
    <figure class="article-cover">
      <img src="{base}assets/{e(post['image'])}" alt="{e(localized['alt'])}" fetchpriority="high">
      <figcaption>{labels['illustration']}</figcaption>
    </figure>"""
    body = f"""
<main id="main" class="frame article">
  <a class="back-link" href="../../topics/"><span aria-hidden="true">←</span> {labels['back']}</a>
  <article>
    <header class="article-header">
      <a class="category-tag {category}" href="../../{topic_path(category)}">{e(CATEGORIES[category][lang])}</a>
      <h1>{e(localized['title'])}</h1>
      <p>{e(localized['description'])}</p>
      <div class="metadata">{metadata(post, lang)}</div>
    </header>
    <details class="article-toc">
      <summary>{labels['toc']}</summary>
      <nav aria-label="{labels['toc']}"><ol>{''.join(toc)}</ol></nav>
    </details>
    {cover}
    <div class="prose">{''.join(sections)}</div>
    {diagram}
  </article>
  <aside class="next-post">
    <a href="../{next_post['slug']}/"><span>{labels['next']}</span><strong>{e(next_post[lang]['title'])}</strong><span class="next-arrow" aria-hidden="true">↗</span></a>
  </aside>
</main>"""
    return shell(lang, post_path(post), localized["title"], localized["description"], body, site, post["image"])


def shot_timeline(timeline, base, image):
    stages = "".join(
        f'''<li>
          <div class="timeline-frame"><img src="{base}assets/{e(image)}" alt="" loading="lazy"></div>
          <p class="timeline-time">{seconds:02d}s</p>
          <h3>{e(title)}</h3>
          <p>{e(note)}</p>
        </li>'''
        for seconds, title, note in timeline["stages"]
    )
    return f"""
    <figure class="shot-timeline">
      <figcaption><h2>{e(timeline['title'])}</h2><p>{e(timeline['note'])}</p></figcaption>
      <ol>{stages}</ol>
    </figure>"""


def about_page(lang, site):
    labels = LABELS[lang]
    copy = "".join(f"<p>{e(paragraph)}</p>" for paragraph in labels["about_copy"])
    body = f"""
<main id="main" class="frame about">
  <a class="back-link" href="../"><span aria-hidden="true">←</span> {labels['home']}</a>
  <p class="eyebrow"><span aria-hidden="true"></span>Vemo Journal</p>
  <h1>{labels['about']}</h1>
  <div class="prose">{copy}</div>
  <a class="read-button" href="../#articles">{labels['articles']}<span aria-hidden="true">↗</span></a>
</main>"""
    return shell(lang, "about/", labels["about"], labels["about_copy"][0], body, site)


def write(path, content):
    output = DIST / path
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(content, encoding="utf-8")


def xml_text(root, tag, text):
    XML.SubElement(root, tag).text = text


def rss(lang, site):
    root = XML.Element("rss", version="2.0")
    channel = XML.SubElement(root, "channel")
    xml_text(channel, "title", "Vemo Journal")
    xml_text(channel, "link", f"{site}/{locale_path(lang)}")
    xml_text(channel, "description", LABELS[lang]["intro"])
    xml_text(channel, "language", "zh-CN" if lang == "zh" else "en")
    for post in sorted(POSTS, key=lambda post: post["date"], reverse=True):
        item = XML.SubElement(channel, "item")
        url = f"{site}/{locale_path(lang, post_path(post))}"
        xml_text(item, "title", post[lang]["title"])
        xml_text(item, "link", url)
        xml_text(item, "guid", url)
        xml_text(item, "description", post[lang]["description"])
        xml_text(item, "pubDate", formatdate((date.fromisoformat(post["date"]) - date(1970, 1, 1)).days * 86400, usegmt=True))
    return XML.tostring(root, encoding="unicode", xml_declaration=True)


def build(site):
    if NEWSLETTER_URL:
        signup = urlsplit(NEWSLETTER_URL)
        if signup.scheme != "https" or not signup.hostname or signup.username is not None:
            raise ValueError("The newsletter signup URL must be a public HTTPS address.")
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    write(".nojekyll", "")
    sitemap = XML.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for lang in LOCALES:
        write(locale_path(lang, "index.html"), home_page(lang, site))
        write(locale_path(lang, "about/index.html"), about_page(lang, site))
        write(locale_path(lang, "feed.xml"), rss(lang, site))
        write(locale_path(lang, "topics/index.html"), topic_page(lang, None, site))
        for key in CATEGORIES:
            write(locale_path(lang, topic_path(key) + "index.html"), topic_page(lang, key, site))
        search_index = []
        for post in POSTS:
            write(locale_path(lang, post_path(post) + "index.html"), article_page(lang, post, site))
            localized = post[lang]
            search_index.append({
                "path": post_path(post),
                "title": localized["title"],
                "description": localized["description"],
                "category": CATEGORIES[post["category"]][lang],
                "text": " ".join(" ".join(section) for section in localized["sections"]),
            })
        write(locale_path(lang, "search.json"), json.dumps(search_index, ensure_ascii=False))
        for route in ["", "about/", "topics/", *(topic_path(key) for key in CATEGORIES), *(post_path(post) for post in POSTS)]:
            xml_text(XML.SubElement(sitemap, "url"), "loc", f"{site}/{locale_path(lang, route)}")
    write("sitemap.xml", XML.tostring(sitemap, encoding="unicode", xml_declaration=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-url", default=SITE, help="URL used for canonical links, RSS, and the sitemap")
    build(parser.parse_args().site_url.rstrip("/"))
