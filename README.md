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

## GitHub Pages

在仓库的 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。推送到默认分支会触发发布，首次配置后也可以在 **Actions → Publish Vemo to GitHub Pages** 手动运行。
In the repository, set the Pages source to **GitHub Actions**. Push to the default branch or run the publishing workflow manually from **Actions**.

预期地址 / Expected URL: `https://vemodalen-x.github.io/vemo_blog/`.

如果换域名或托管地址，请在构建时传入 `python3 build.py --site-url https://your-domain.example`，以更新 RSS、站点地图和规范链接。
For a different host, pass the public URL to `--site-url` to update RSS, the sitemap, and canonical links.
