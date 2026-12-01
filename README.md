# Vemo Journal

中英双语 AI 影像技术博客，收录图生视频工作流、提示词与画质评估。
A bilingual AI imaging journal covering image-to-video workflows, prompting, and quality review.

[中文博客](https://vemostudio.vemodalen.chatgpt.site/blog/) · [English Journal](https://vemostudio.vemodalen.chatgpt.site/blog/en/) · [Vemo Studio](https://vemostudio.vemodalen.chatgpt.site/) · [Buttondown 订阅](https://buttondown.com/junxian/)

## 编辑与发布 / Edit and publish

1. 在 `content.json` 更新中英文文章。封面和网页资源放在 `assets/`。
2. 运行 `python3 build.py`，然后用 `python3 -m http.server 3000 --directory dist` 预览 `/` 和 `/en/`。
3. 将修改合并到 `main`。[GitHub Actions](https://github.com/vemodalen-x/vemo_blog/actions/workflows/build.yml) 构建并发布 `site-dist`。Vemo Studio 从该分支读取发布记录，再读取对应的构建提交。Actions 成功后，缓存通常在几分钟内刷新。`site-dist` 由工作流维护。

1. Edit both languages in `content.json`. Put covers and web assets in `assets/`.
2. Run `python3 build.py`, then `python3 -m http.server 3000 --directory dist` to preview `/` and `/en/`.
3. Merge to `main`. [GitHub Actions](https://github.com/vemodalen-x/vemo_blog/actions/workflows/build.yml) builds and updates `site-dist`. Vemo Studio reads the release pointer and serves the matching immutable build. Allow a few minutes for caches to refresh after a successful run. The workflow maintains `site-dist`.

The generated `site-dist/release.json` identifies the `main` source commit and the commit containing its static build. To retry publication, run the workflow on `main` or rerun the latest failed workflow. A failed build keeps the previous release live.

## 邮件订阅 / Newsletter

博客表单直接提交到 Buttondown。Buttondown 管理确认邮件、订阅名单和退订。订阅地址取自 `content.json` 的 `newsletter_url`，也可由 GitHub Actions 的 `VEMO_NEWSLETTER_URL` 覆盖。

The newsletter form submits directly to Buttondown. Buttondown handles confirmation, subscriber management, and unsubscribes. The signup URL comes from `newsletter_url` in `content.json`, with an optional `VEMO_NEWSLETTER_URL` Actions variable override.

- [中文 RSS](https://vemostudio.vemodalen.chatgpt.site/blog/feed.xml)
- [English RSS](https://vemostudio.vemodalen.chatgpt.site/blog/en/feed.xml)

Sending editions is managed separately in Buttondown. Its Feeds settings can use the RSS feed for the chosen language.

## Ghost 主题 / Ghost theme

独立的双语 Ghost 主题位于 [themes/vemo-codex-lab](themes/vemo-codex-lab/README.md)。仓库在该目录发生改动时运行主题测试。主题的部署说明适用于独立的 Ghost 项目，Vemo Studio 继续从 `site-dist` 获取博客产物。

The standalone bilingual Ghost theme lives in [themes/vemo-codex-lab](themes/vemo-codex-lab/README.md). Changes there trigger a theme test. Its deployment instructions apply to a standalone Ghost project. Vemo Studio continues to use the blog artifact from `site-dist`.
