# HAI-HKUST

香港科技大学前沿人工智能社区（HKUST Frontier AI Community）的双语网站，提供学术分享、社区活动、飞跃手册、项目与合作、实用链接及共建信息。

[访问网站](https://hai-hkust.github.io/) · [发布仓库](https://github.com/HAI-HKUST/HAI-HKUST.github.io) · [推荐资源](https://hai-hkust.github.io/links.html)

## 本地开发

在源码仓库根目录运行：

```powershell
py -3 preview.py
```

默认地址为 <http://127.0.0.1:8765/>。保存页面或资源后自动重建，刷新浏览器即可查看。可用 `--port 8766` 指定端口，按 Ctrl+C 停止。

```powershell
py -3 -m unittest discover -s tests -p 'test_*.py' -v
py -3 preview.py --build-only
py -3 tests/browser_smoke.py # 可选，首次需先运行 py -3 -m pip install playwright 与 py -3 -m playwright install chromium
```

macOS 和 Linux 用 `python3` 代替 `py -3`。网站使用原生 HTML、CSS 和 JavaScript，构建与预览使用 Python 标准库。

## 构建与发布

```mermaid
sequenceDiagram
    participant S as Source main
    participant A as GitHub Actions
    participant P as Published main
    participant W as GitHub Pages
    S->>A: 推送或手动触发
    A->>A: 测试并构建 _site/
    alt 产物有变化
        A->>P: 使用 GitHub App 安装令牌同步产物
        P->>W: 从分支根目录部署
    else 产物相同
        A->>A: 跳过发布
    end
```

PR 运行检查。发布 App 只授权 Published 写入，发布流程由 [`deploy.yml`](.github/workflows/deploy.yml) 管理。[发布仓 README 模板](PUBLISHED_README.md) 随产物同步，线上 [`build-info.json`](https://hai-hkust.github.io/build-info.json) 记录本次发布所用的源码提交和 Actions 运行。

## 内容维护

| 更新内容 | 文件与入口 |
| --- | --- |
| 往期讲座、近期活动与录播 | [`talks-data.js`](assets/js/talks-data.js)。保留已有 Talk ID，按 `past` 或 `upcoming` 设置状态。 |
| 资源与团队成员 | [`links.html`](links.html) · [`team.html`](team.html)。资源按主要用途归类，成员资料以已确认的信息为准。 |
| 双语文案与页面元信息 | [`i18n.js`](assets/js/i18n.js) 与对应 HTML。修改字典或页面标题、描述后运行 `py -3 scripts/build.py --sync`。 |
| 样式、导航与站点资源 | [`site.css`](assets/css/site.css) · [`site.js`](assets/js/site.js) · [`assets/`](assets/)。复用共享样式，构建时自动附加资源指纹，勿手动添加 `?v=`。 |
