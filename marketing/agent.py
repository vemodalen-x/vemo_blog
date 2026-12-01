#!/usr/bin/env python3
"""Vemo Growth Agent: evidence-first, approval-gated marketing operator.

Stdlib-only. It reads Vemo Journal's content.json; it never alters published
articles, sends emails, buys ads, or posts to social networks.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://vemostudio.vemodalen.chatgpt.site/blog/"
DEFAULT_OUT = ROOT / "marketing-out"
SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def load_posts(path: Path | None = None) -> list[dict]:
    source = path or ROOT / "content.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    posts = data["posts"]
    for item in posts:
        if not SLUG_PATTERN.fullmatch(item["slug"]):
            raise ValueError("Unsafe article slug: " + item["slug"])
        for lang in ("zh", "en"):
            if not all(key in item[lang] for key in ("title", "description", "sections")):
                raise ValueError("Missing localized fields in " + item["slug"])
    return posts


def article_url(slug: str, lang: str = "zh") -> str:
    if not SLUG_PATTERN.fullmatch(slug) or lang not in ("zh", "en"):
        raise ValueError("Invalid slug or language")
    return SITE + ("en/" if lang == "en" else "") + "posts/" + slug + "/"


def tracked_url(slug: str, lang: str, source: str, medium: str = "social") -> str:
    url = article_url(slug, lang)
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query))
    query.update({
        "utm_source": source,
        "utm_medium": medium,
        "utm_campaign": "vemo_" + slug.replace("-", "_"),
        "utm_content": lang,
    })
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))


def find_post(posts: list[dict], slug: str | None) -> dict:
    if slug is None or slug == "latest":
        return max(posts, key=lambda post: (post["date"], -posts.index(post)))
    for post in posts:
        if post["slug"] == slug:
            return post
    raise ValueError("Article not found: " + slug)


def ensure_new(directory: Path, force: bool) -> None:
    if directory.exists() and any(directory.iterdir()) and not force:
        raise FileExistsError(f"{directory} already contains files; pass --force to overwrite")
    directory.mkdir(parents=True, exist_ok=True)


def markdown_first_point(post: dict, lang: str) -> str:
    sections = post[lang]["sections"]
    if not sections:
        return post[lang]["description"]
    return sections[0][1].strip()


def channel_drafts(post: dict) -> dict[str, str]:
    slug = post["slug"]
    zh = post["zh"]
    en = post["en"]
    ln = tracked_url(slug, "en", "linkedin")
    xx = tracked_url(slug, "en", "x")
    xhs = tracked_url(slug, "zh", "xiaohongshu")
    nm_zh = tracked_url(slug, "zh", "buttondown", "email")
    nm_en = tracked_url(slug, "en", "buttondown", "email")
    return {
        "linkedin": (
            f"{en['title']}\n\n{en['description']}\n\n"
            f"One practical question worth debating: {en['sections'][-1][0]}?\n\n"
            f"I wrote up the reasoning, the constraints, and what remains to be validated. "
            f"Read the full experiment: {ln}\n\n"
            "#ComputerVision #AIAgents #GenerativeAI"
        ),
        "x": (
            f"{en['title']}\n\n{en['description']}\n\n"
            f"My notes and open questions: {xx}"
        ),
        "xiaohongshu": (
            f"{zh['title']}\n\n{zh['description']}\n\n"
            f"我最关心的点：{zh['sections'][-1][0]}。\n"
            f"完整拆解：{xhs}\n\n"
            "#AI影像 #计算摄影 #AI智能体"
        ),
        "newsletter_zh": (
            f"{zh['description']}\n\n{markdown_first_point(post, 'zh')}\n\n"
            f"阅读原文：{nm_zh}\n\n"
            "如果你有不同的判断，欢迎回复这封邮件。"
        ),
        "newsletter_en": (
            f"{en['description']}\n\n{markdown_first_point(post, 'en')}\n\n"
            f"Read the original: {nm_en}\n\n"
            "Have a different take? Reply to this email."
        ),
    }


def llm_rewrite(post: dict, drafts: dict[str, str], model: str) -> dict[str, str]:
    """Optional creative rewriting through the OpenAI Responses API.

    The model does not acquire publishing permissions. Outputs remain drafts.
    """
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is required for --llm")
    prompt = {
        "brand": "Vemo Journal: independent bilingual AI Agent and AI imaging lab",
        "audience": "AI engineers, computer vision researchers, creative technologists, photographers",
        "article": post,
        "initial_drafts": drafts,
        "constraints": [
            "Return ONLY a valid JSON object with exactly the same five keys as initial_drafts",
            "Maintain Chinese on xiaohongshu and newsletter_zh; English on linkedin, x and newsletter_en",
            "Keep the existing tracked URLs verbatim and keep one CTA per draft",
            "Do not invent benchmarks, customers, experiment results, prices, or endorsements",
            "Distinguish future experiments from measured results",
            "Avoid clickbait, empty hype, fabricated quotes, and artificial controversy",
            "Add a specific debatable question grounded in the actual article",
            "Preserve technical nuance and readability",
        ],
    }
    body = json.dumps({
        "model": model,
        "store": False,
        "input": [
            {"role": "system", "content": "You are a rigorous technical editorial and marketing agent. Output strict JSON only."},
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
        ],
    }).encode("utf-8")
    req = Request(
        "https://api.openai.com/v1/responses", data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=90) as resp:
            result = json.load(resp)
    except (HTTPError, URLError) as exc:
        raise RuntimeError("LLM request failed; no marketing files published") from exc
    fragments = [
        content["text"] for output in result.get("output", [])
        if output.get("type") == "message"
        for content in output.get("content", [])
        if content.get("type") == "output_text" and "text" in content
    ]
    parsed = json.loads("\n".join(fragments))
    if set(parsed) != set(drafts) or not all(isinstance(v, str) and v.strip() for v in parsed.values()):
        raise ValueError("Unexpected LLM output keys or values")
    for channel, original in drafts.items():
        url = re.search(r"https://\S+", original)
        if url and url.group(0) not in parsed[channel]:
            raise ValueError("LLM removed attribution URL for " + channel)
    return parsed


def campaign(posts: list[dict], slug: str | None, out: Path, force: bool = False,
             llm: bool = False, model: str = "gpt-5.5") -> Path:
    post = find_post(posts, slug)
    folder = out / post["slug"]
    ensure_new(folder, force)
    drafts = channel_drafts(post)
    if llm:
        drafts = llm_rewrite(post, drafts, model)
    brief = (
        f"# Campaign brief — {post['slug']}\n\n"
        f"Source: {article_url(post['slug'])}\n\n"
        f"Chinese: {post['zh']['title']}\n\nEnglish: {post['en']['title']}\n\n"
        "Goal: relevant readers -> article engagement -> voluntary newsletter subscription.\n\n"
        "Channels: LinkedIn, X, Xiaohongshu, Buttondown (ZH/EN).\n\n"
        "Evidence: only claims supported by the original article. The topic's popularity "
        "and channel performance are hypotheses, not measured data.\n\n"
        "Review: verify factual statements, tone, link destinations, permissions and "
        "newsletter locale before staging any external draft.\n\n"
        "Status: DRAFT — no social post or newsletter has been published.\n"
    )
    (folder / "brief.md").write_text(brief, encoding="utf-8")
    for name, content in drafts.items():
        (folder / f"{name}.md").write_text(content + "\n", encoding="utf-8")
    manifest = {
        "slug": post["slug"], "article_date": post["date"], "status": "draft",
        "human_approved": False, "generator": "openai:" + model if llm else "template",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "cta": "newsletter_signup", "channels": sorted(drafts),
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return folder


def load_ideas(path: Path | None = None) -> list[dict]:
    ideas = json.loads((path or ROOT / "marketing" / "ideas.json").read_text(encoding="utf-8"))
    required = {"title", "angle", "audience", "evidence_needed", "impact", "feasibility", "originality", "discussion"}
    for idea in ideas:
        if not required.issubset(idea):
            raise ValueError("Invalid idea record")
        if any(not 1 <= idea[k] <= 5 for k in ("impact", "feasibility", "originality", "discussion")):
            raise ValueError("Idea score out of range")
    return ideas


def ranked_ideas(ideas: list[dict], posts: list[dict]) -> list[dict]:
    published = {item[lang]["title"].strip().casefold() for item in posts for lang in ("zh", "en")}
    candidates = []
    for idea in ideas:
        if idea["title"].strip().casefold() in published:
            continue
        score = (idea["impact"] * 0.3 + idea["originality"] * 0.3 +
                 idea["discussion"] * 0.25 + idea["feasibility"] * 0.15)
        candidates.append({**idea, "priority": round(score, 2)})
    return sorted(candidates, key=lambda x: (-x["priority"], x["title"]))


def plan(posts: list[dict], out: Path, ideas: list[dict] | None = None) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    entries = ranked_ideas(ideas if ideas is not None else load_ideas(), posts)
    report = [
        "# Vemo weekly editorial opportunities",
        "",
        "Scores are editorial hypotheses (1–5), NOT search volume or measured audience demand.",
        "Verify interest, source material and a differentiating experiment before writing.",
        "",
        "| Priority | Article idea | Score / 5 | Core audience |",
        "| --- | --- | ---: | --- |",
    ]
    for index, idea in enumerate(entries, 1):
        report.append(f"| {index} | {idea['title']} | {idea['priority']:.2f} | {idea['audience']} |")
    report.append("\n## Editorial briefs\n")
    for idea in entries:
        report.extend([
            f"### {idea['title']}", "",
            f"Thesis / angle: {idea['angle']}", "",
            f"Original evidence to collect: {idea['evidence_needed']}", "",
            f"Score assumptions: impact={idea['impact']}, originality={idea['originality']}, "
            f"discussion={idea['discussion']}, feasibility={idea['feasibility']}.", "",
        ])
    target = out / "weekly-plan.md"
    target.write_text("\n".join(report) + "\n", encoding="utf-8")
    return target


def metrics(events: Path, out: Path) -> Path:
    if not events.is_file():
        raise FileNotFoundError("Events CSV not found; cannot invent traffic or conversions")
    counters: Counter[tuple[str, str]] = Counter()
    with events.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not {"event", "source"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV must contain event,source columns")
        for row in reader:
            counters[(row["source"].strip(), row["event"].strip())] += 1
    out.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Observed marketing event counts", "",
        "These are raw event totals, not unique users or attributed causal conversions.",
        "Instrument privacy/consent requirements before collecting identifiers.", "",
        "| Source | Event | Count |", "| --- | --- | ---: |",
    ]
    for (source, event), count in sorted(counters.items()):
        lines.append(f"| {source} | {event} | {count} |")
    if not counters:
        lines.append("| (none) | (none) | 0 |")
    target = out / "metrics.md"
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def buttondown_draft(folder: Path, lang: str, approve: bool) -> str:
    """Only creates a remote DRAFT after a local explicit approval flag."""
    if not approve:
        raise PermissionError("Review first; use --approve to create a remote draft")
    key = os.getenv("BUTTONDOWN_API_KEY")
    if not key:
        raise RuntimeError("BUTTONDOWN_API_KEY is required")
    if lang not in ("zh", "en"):
        raise ValueError("Unsupported language")
    manifest_path = folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "draft":
        raise ValueError("Only local draft campaigns are eligible")
    receipt = folder / f"buttondown-{lang}-receipt.json"
    if receipt.exists():
        raise FileExistsError("Draft already created for this locale; check " + str(receipt))
    body = (folder / f"newsletter_{lang}.md").read_text(encoding="utf-8")
    if not body.strip():
        raise ValueError("Empty newsletter")
    post = find_post(load_posts(), manifest["slug"])
    payload = json.dumps({
        "subject": post[lang]["title"], "body": body, "status": "draft",
        "canonical_url": article_url(post["slug"], lang),
    }).encode("utf-8")
    req = Request(
        "https://api.buttondown.com/v1/emails", data=payload,
        headers={"Authorization": "Token " + key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=30) as response:
            result = json.load(response)
    except (HTTPError, URLError) as exc:
        raise RuntimeError("Buttondown draft creation failed; verify in Buttondown before retry") from exc
    if not result.get("id") or result.get("status") != "draft":
        raise RuntimeError("Unexpected Buttondown response; verify manually before retry")
    receipt.write_text(json.dumps({"id": result["id"], "status": result["status"]}, indent=2) + "\n",
                       encoding="utf-8")
    return result["id"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", type=Path, help="Optional content.json path")
    subs = parser.add_subparsers(dest="command", required=True)
    p = subs.add_parser("plan", help="Rank topic hypotheses and create a weekly plan")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    c = subs.add_parser("campaign", help="Create reviewed-channel drafts for an article")
    c.add_argument("--slug", default="latest")
    c.add_argument("--out", type=Path, default=DEFAULT_OUT)
    c.add_argument("--force", action="store_true")
    c.add_argument("--llm", action="store_true")
    c.add_argument("--model", default=os.getenv("OPENAI_MODEL", "gpt-5.5"))
    m = subs.add_parser("metrics", help="Summarize CSV events without inventing analytics")
    m.add_argument("--events", type=Path, required=True)
    m.add_argument("--out", type=Path, default=DEFAULT_OUT)
    b = subs.add_parser("buttondown-draft", help="Create a Buttondown draft, never send")
    b.add_argument("--folder", type=Path, required=True)
    b.add_argument("--lang", choices=["zh", "en"], required=True)
    b.add_argument("--approve", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "buttondown-draft":
        print("Created Buttondown draft: " + buttondown_draft(args.folder, args.lang, args.approve))
    elif args.command == "metrics":
        print(metrics(args.events, args.out))
    elif args.command == "plan":
        print(plan(load_posts(args.content), args.out))
    else:
        print(campaign(load_posts(args.content), args.slug, args.out, args.force, args.llm, args.model))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
