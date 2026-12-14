# HAI-HKUST

香港科技大学前沿人工智能社区（HKUST Frontier AI Community）的双语网站。本站汇集学术分享、近期活动、协作指南和推荐资源。

[访问网站](https://hai-hkust.github.io/) · [发布仓库](https://github.com/HAI-HKUST/HAI-HKUST.github.io) · [推荐资源](https://hai-hkust.github.io/links.html)

## 网站内容

| 页面 | 内容 |
| --- | --- |
| [学术分享](https://hai-hkust.github.io/talks.html) | 往期讲座、讲者介绍、摘要与录播 |
| [社区活动](https://hai-hkust.github.io/events.html) | 即将举办的讲座和活动 |
| [飞跃手册](https://hai-hkust.github.io/handbook.html) | 社区积累的经验与资料 |
| [项目与合作](https://hai-hkust.github.io/collaboration.html) | 项目成果与合作机会 |
| [实用链接](https://hai-hkust.github.io/links.html) | 学生必备、学术与科研、经验指南 |
| [共建与联系](https://hai-hkust.github.io/team.html) | 成员、招募与联系方式 |

## 项目结构

网站使用原生 HTML、CSS 和 JavaScript。Python 构建与预览均使用标准库。Playwright 用于 CI 的 Chromium 冒烟测试。

| 位置 | 职责 |
| --- | --- |
| 根目录 HTML 页面 | 页面地址、语义内容、锚点与页面级元信息 |
| [`assets/css/site.css`](assets/css/site.css) | 共享视觉样式与响应式布局 |
| [`assets/js/site.js`](assets/js/site.js) · [`i18n.js`](assets/js/i18n.js) | 共享导航、页脚、交互与双语词条 |
| [`assets/js/talks-data.js`](assets/js/talks-data.js) · [`talks.js`](assets/js/talks.js) | 讲座数据、详情与录播 |
| [`assets/images/`](assets/images/) · [`assets/favicon/`](assets/favicon/) | 站点图片、图标与 manifest |
| [`preview.py`](preview.py) · [`scripts/build_site.py`](scripts/build_site.py) | 本地预览、源文件校验和静态产物构建 |
| [`tests/`](tests/) · [`static.yml`](.github/workflows/static.yml) | 工程契约测试、浏览器检查与发布 |
| [`PUBLISHED_README.md`](PUBLISHED_README.md) | Published 仓库 README 的生成模板 |

## 本地开发

在源码仓库根目录运行：

```powershell
py -3 preview.py
```

打开 <http://127.0.0.1:8765/>。端口占用时以终端显示的地址为准，也可用 `py -3 preview.py --port 8766` 指定端口。保存页面或资源后会自动重新构建，刷新浏览器查看结果。按 Ctrl+C 停止。

```powershell
py -3 -m unittest discover -s tests -p 'test_*.py' -v
py -3 preview.py --build-only
```

macOS 和 Linux 用 `python3` 代替 `py -3`。`--build-only` 校验并生成 `_site/`，供 CI 和发布使用。浏览器测试覆盖中英文、导航、Talks 和桌面及移动端布局。

## 构建与发布

[Source](https://github.com/HAI-HKUST/HAI-HKUST) 维护源码与构建配置。[Published](https://github.com/HAI-HKUST/HAI-HKUST.github.io) 保存生成文件，由 GitHub Pages 直接从 `main` 根目录部署。

1. Pull request 运行检查。Source 的 `main` 有推送或手动触发工作流时，Actions 运行测试、构建并验证 `_site/`。
2. 产物有变化时，发布 App 取得短期安装令牌，同步到 Published 的 `main`，同时移除陈旧文件。
3. 线上 [`build-info.json`](https://hai-hkust.github.io/build-info.json) 记录当前版本的源码仓库、提交、构建时间和 Actions 运行。产物相同的重跑沿用上一发布记录。

发布 App 只安装到 Published，授权仓库 `Contents: Read and write`。Source 使用 Actions variables `PUBLISHED_REPOSITORY` 和 `PUBLISH_APP_CLIENT_ID`，以及 Actions secret `PUBLISH_APP_PRIVATE_KEY`。

## 内容维护

### 学术分享与近期活动

编辑 [`assets/js/talks-data.js`](assets/js/talks-data.js)。保留已有 ID，详情使用 `talk.html?id=...`。将 `status` 设为 `past` 可列入往期分享，设为 `upcoming` 可列入近期活动。

- 更新 `presenter`、`affiliation`、`bio`、`title`、`abstract` 和 `tags` 时，保留可确认的原始信息。
- `video.driveUrl` 接受 Google Drive 分享链接或文件 ID，视频应设为「知道链接的任何人可查看」。`video.tencentUrl` 接受腾讯会议录制分享链接。更新后检查站内回放和外部打开入口。未补充链接时显示「待回放」。
- `cover` 可填本地横版讲座海报，省略时使用主题封面。`photo` 用于详情页讲者照片，按原比例显示。

### 推荐资源

在 [`links.html`](links.html) 的现有分类中添加静态卡片，并在 [`i18n.js`](assets/js/i18n.js) 加入对应的中英文名称和简介。按资源的主要用途只收录一次，同一资源的备用链接放在同一卡片。先核对公开地址、适用人群、内容说明及付费或注册要求，标明非官方资源。

外部链接保留域名和简短简介，使用 `target="_blank" rel="noopener noreferrer"`。主入口和备用入口使用独立链接，避免嵌套。站内的「通过 GitHub 推荐资源」会打开 Source 的 Issue 表单。维护者核对后手动收录。

### 团队与视觉资源

在 [`team.html`](team.html) 更新招募和成员名单。初创团队与社区团队分组展示，只收录已确认的成员资料。学位身份使用共享翻译键。缺少照片时显示姓名缩写，提供个人主页时添加链接。

图片按品牌、背景、讲者和团队分类，分别存放在 `assets/images/` 下的 `brand/`、`backgrounds/`、`speakers/` 和 `team/`。文件名使用小写英文与短横线，源码使用相对路径，资源缓存指纹由构建生成。

布局尺度集中在 [`site.css`](assets/css/site.css)。桌面、平板、手机区块留白分别为 56、40、32px，标题与内容间距为 24、24、20px，卡片网格为 16px。1050px 及以下使用共享阅读尺度，并给固定导航留出空间。团队头像统一为 36px，移动端按钮至少 44px。新增内容后检查 320px、768px 和桌面下的中英文换行。

### 双语与搜索元信息

站点默认显示英文并记住语言偏好。可用 `?lang=en` 或 `?lang=zh` 覆盖。修改字典或页面标题与描述后运行 `py -3 scripts/build_site.py --sync`，并提交更新的静态英文正文和元信息。

首页的 canonical 和 Open Graph 图片定义站点地址与共享图。各页 title 和 description 定义页面语义。构建校验 canonical、Open Graph、Twitter Card、JSON-LD、CSP 哈希和静态资源引用，生成 `robots.txt` 中的站点地图声明与 `sitemap.xml`。带有效 ID 的 Talk 详情在运行时更新元信息，详情抓取需要客户端执行 JavaScript。中英文共用 URL。
