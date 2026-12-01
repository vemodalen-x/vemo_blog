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

如果最终使用其他路径，请运行 `python3 build.py --site-url https://example.com/blog`，使规范链接、RSS 和站点地图指向实际地址。
If the final URL differs, pass it to `--site-url` when building.
