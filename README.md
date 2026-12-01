# Vemo Journal

中英双语 AI 影像技术博客，收录图生视频工作流、提示词与画质评估。
A bilingual AI imaging journal covering image-to-video workflows, prompting, and quality review.

## 本地预览 / Local preview

```sh
python3 build.py
python3 -m http.server 3000 --directory dist
```

在浏览器打开 `http://localhost:3000/` 或 `http://localhost:3000/en/`。编辑 `content.json` 中的中英文内容并重新运行构建命令。
Open the root for Chinese or `/en/` for English. Edit both translations in `content.json`, then rebuild.

## Vemo Studio Sites

计划在现有 Vemo Studio 的 `/blog/` 路径下加入中文博客正文，英文入口为 `/blog/en/`。GitHub 用于维护源码。Actions 会生成名为 `vemo-journal` 的静态构建产物，由 Sites 项目集成与发布。

The planned section is `/blog/` for Chinese and `/blog/en/` for English. GitHub stores the source and Actions produces a static artifact named `vemo-journal` for integration into the existing Sites project.

GitHub Actions 在推送后构建产物。要自动发布，需要在可编辑的 Sites 项目中确认仓库导入或部署接口，以及该接口所用的发布凭据和目标路径。
GitHub Actions builds on push. Automatic publication requires a repository integration or a deployment interface for the editable Sites project.

如果最终使用其他路径，请运行 `python3 build.py --site-url https://example.com/blog`，使规范链接、RSS 和站点地图指向实际地址。
If the final URL differs, pass it to `--site-url` when building.

## 邮件订阅 / Newsletter

把邮件服务商提供的公开 HTTPS 注册页填入 `content.json` 的 `newsletter_url`，或配置 GitHub Actions 变量 `VEMO_NEWSLETTER_URL`。构建时会在中英文页面加入订阅入口。邮件服务负责邮箱确认、订阅名单和退订。需要自动发信时，在邮件服务商后台配置 RSS 推送，中文订阅源是 `/blog/feed.xml`，英文订阅源是 `/blog/en/feed.xml`。

Set `newsletter_url` in `content.json` or the `VEMO_NEWSLETTER_URL` Actions variable to the public HTTPS signup page. The provider handles opt-in, list management, and unsubscribes. Configure the provider to send article updates, either manually or from one of the two RSS feeds.
