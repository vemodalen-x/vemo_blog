# Vemo Codex Lab

一个为 Ghost 打造的中英文个人博客主题，记录 Vemo 使用 Codex 和本地模型做项目时遇到的问题、证据和检查方法。文章与下载免费；订阅与课程尚未开放，咨询先通过邮件沟通。

## 本地已实现（不代表线上服务已开通）

- `/`：作者简介、已发表文章和咨询说明入口
- `/zh/`：中文资源库，支持本页分类筛选与搜索
- `/en/`：English resource library with localized interface copy
- Ghost Members 订阅模板保留作未来接入；当前站点关闭订阅，不显示可提交表单
- 文章目录、代码复制、双语版本链接、作者、评论和下载
- 响应式图片、键盘焦点、跳过导航、减弱动态效果和移动端菜单
- Rollup 构建、GScan 校验与 GitHub Actions 自动部署

## 双语内容模型

这个主题在一个 Ghost 站点内使用两个互斥 collection：

| 内容 | URL | Ghost 私有标签 |
| --- | --- | --- |
| 中文文章 | `/zh/{slug}/` | 不添加 `#en` |
| English post | `/en/{slug}/` | 添加 `#en` |

`#en` 是 Ghost 私有标签，在后台显示为 `#en`，slug 为 `hash-en`，不会暴露在公开标签列表中。英文文章仍应把公开主题标签（例如 `Prompting`）设为 primary tag，资源卡片才能正确分类。

> Ghost 官方对长期维护多个语言站点的首选方案是每种语言独立安装一个 Ghost；本项目采用单站点双 collection，适合个人创作者在同一后台管理双语内容。随着团队、SEO 本地化或邮件运营复杂度上升，可以再拆成两个站点。

## 第一次启用

1. 在 Ghost Admin 的 **Settings → Labs → Routes** 上传 [`routes.yaml.example`](routes.yaml.example)，上传前将文件名改成 `routes.yaml`。
2. 只有准备好实际发信服务、隐私说明与退订机制后，才在 **Settings → Membership → Newsletters** 创建 newsletter。当前不需要创建：
   - `中文周报`
   - `English Weekly`
3. 配置 primary navigation：中文文章 `/zh/`、English `/en/`、关于 `/about/`、咨询 `/consulting/`。
5. 建立公开标签，推荐 slug：
   - `getting-started`
   - `prompting`
   - `workflows`
   - `knowledge-business`
6. 英文文章添加私有标签 `#en`；中文文章不要添加。将一篇中文文章标记为 Featured 后，它会自动出现在首页重点位。文章页的主题链接会回到对应语言的资源库，并以 `?topic=标签 slug` 预选筛选，避免把读者带到混合语言的公开标签归档。
7. 创建并发布 `/consulting/` 页面，说明真实联系渠道、适用范围、交付、时长、报价方式与退款/改期规则。不要以占位邮箱或未经验证的客户结果代替这些信息。
8. 核对首页与文章文案，区分已完成的个人项目、示意记录和下一步计划。

## 中英文对应文章与 SEO

Ghost 会自动生成 canonical、Open Graph、Twitter Cards、XML sitemap 和结构化数据。为了让搜索引擎理解某篇中文文章与英文译文的对应关系，建议在每一对文章的 **Code Injection → Post header** 中手动添加：

```html
<link rel="alternate" hreflang="zh-CN" href="https://yourdomain.com/zh/chinese-slug/">
<link rel="alternate" hreflang="en" href="https://yourdomain.com/en/english-slug/">
<link rel="alternate" hreflang="x-default" href="https://yourdomain.com/zh/chinese-slug/">
```

不要把同一篇文章同时放进两个 collection；Ghost 的 collection 必须互斥。详细规则见 [Ghost dynamic routing](https://docs.ghost.org/themes/routing/)。

## Newsletter 与付费产品

未来启用订阅时，表单使用 Ghost 官方 `data-members-form="subscribe"` 和 `data-members-newsletter`，状态由 Ghost Members 驱动。当前 `@site.members_enabled` 为 false，因此不会渲染表单。

当前商业状态：

1. 双语文章与下载：免费，无需注册。
2. 邮件订阅与课程：尚未开放，不展示可提交入口。
3. 咨询：先邮件描述具体问题；书面确认范围、交付、时间和报价后，客户再决定是否继续。

正式售卖前需要补上真实定价、退款说明、隐私政策、服务边界和专家内容授权。

截至 2026-09-10 的本地审查没有验证 Ghost 生产后台、支付、确认邮件或 Newsletter 送达。`pnpm test:ci` 验证主题兼容性，不能代替真实订阅与付款验收。部署静态 MVP 不会自动发布本地文章、上传路由或创建 Newsletters。

网站主题与 Newsletter 邮件模板分别由主题文件和 Ghost 邮件设置控制。原生群发要求见 [Ghost Newsletter 文档](https://docs.ghost.org/newsletters)：自托管需要配置 Mailgun 群发，登录确认邮件使用单独的事务邮件配置。购买托管套餐前核对自定义主题、多 Newsletter 与付费会员是否包含在所选套餐中。

## 本地开发

需要 Node.js 和仓库指定的 pnpm 版本。

```bash
pnpm install --frozen-lockfile
pnpm dev
```

把仓库链接到本地 Ghost 的 `content/themes/vemo-codex-lab` 后，在 Ghost Admin 激活主题即可预览真实内容。

生产检查：

```bash
pnpm build
pnpm test:ci
pnpm zip
```

生成的主题压缩包为 `vemo-codex-lab.zip`。

## GitHub 自动部署

`.github/workflows/deploy-theme.yml` 会在 `main` 分支更新后先运行完整校验，再部署主题。需要在 GitHub 仓库中设置：

- `GHOST_ADMIN_API_URL`
- `GHOST_ADMIN_API_KEY`

密钥来自 Ghost Admin 的自定义集成。不要把密钥写入仓库。

## 设计与实现依据

- [Ghost Starter](https://github.com/TryGhost/Starter)：构建、GScan 与部署基础
- [Ghost theme structure](https://docs.ghost.org/themes/structure)：模板结构
- [Ghost Members](https://docs.ghost.org/themes/members)：订阅与会员状态
- [Ghost dynamic routing](https://docs.ghost.org/themes/routing/)：双语 collection
- [Ghost SEO](https://ghost.org/help/seo/)：平台内建 SEO
- [Ghost theme best practices](https://ghost.org/themes/submit/)：语义 HTML、键盘访问、对比度、图片 alt 与 fallback

## License

MIT。基础构建结构来自 Ghost Starter；主题设计与业务组件由本项目独立实现。
