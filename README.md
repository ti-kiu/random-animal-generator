# Random Animal Generator — W1 实现包

英文界面的静态站点。本目录是实现包，不是设计真源。请不要改 `../pipeline/design/`。

**本站尚未上线。** 公开域名 `randomanimalgenerator.one` 尚未指向本站点。不要把本地预览当成生产发布。

上线前必须先运行下面的断言，并且必须通过（退出码 0）。检查失败时**不得部署**。

```bash
python3 docs/assert-no-unverified-marker.py
```

该脚本会：

- 扫描本实现包，确认不存在未核实标记 `PLACEHOLDER`（含 HTML 注释与 JSON）。`README.md` 与断言脚本自身因需要写明这条规则而被排除。
- 检查 `data/animals.json` 中每一条都有 `fact_text`、`https` 出处（`fact_source_url`）、图片作者（`credit.author`）和许可（`credit.license`），以及 Commons 文件页（`credit.filePage`）。缺出处、缺作者或缺许可会直接构建失败，不能靠页面静默写成 “Unknown author” 或 “licence not recorded”。

发布步骤（必须按顺序，断言返回 0 才可进入后续构建或部署准备）：

```bash
python3 docs/assert-no-unverified-marker.py   # 必须退出码 0，否则不得部署
python3 docs/build-dist.py
```

GitHub Actions 工作流 `.github/workflows/build-check.yml` 会在 pull request 和 `main` 上先跑同一条断言（非 0 即终止），再构建设 `dist/`。工作流**不会**自动部署到生产，也不会改 DNS。

## 构建输出目录 `dist/`

`python3 docs/build-dist.py` 会生成 `dist/`，只包含必须公开的文件：`index.html`、`404.html`、`privacy.html`、`terms.html`、`css/`、`js/`、`fonts/`、`assets/`、`data/`、`robots.txt`、`sitemap.xml`，以及目录页 `wheel/`、`mammals/`、`birds/`、`ocean/`、`reptiles/`、`extinct/`、`animals/`（各含 `index.html`）。目录页由 `python3 docs/build-pages.py` 从动物库和 `docs/essays/` 生成；改库或改说明后先跑它，再构建 `dist/`。

下列内容留在仓库里，**不要**打进 `dist/`：`docs/`、`screenshots/`、`README.md`、`_headers.preview-example`、`_source-images/`（原图）。`dist/` 只是构建产物，可由脚本随时重建。

在 Cloudflare Pages 中（配置时再填，现在不要部署）：

- 构建命令：`python3 docs/assert-no-unverified-marker.py && python3 docs/build-dist.py`
- **构建输出目录应设为 `dist`**

`dist/` 被 `.gitignore` 忽略，必须在 Pages 构建步骤里现场生成。`docs/build-dist.py` 只把仓库里已有的公开文件复制进 `dist/`，**不会重新压图**。发布用 WebP 已提交在 `assets/animals/`，`og:image` JPEG 已提交在 `assets/og/`。因此 Pages 构建镜像**不需要安装 cwebp 或 sharp**。新项目默认的 Pages 构建镜像 v3 已预装 Python 3.13（v2 为 3.11），这两条脚本只用标准库。重新压图只在本地运行 `python3 docs/compress-images.py`（需要 cwebp），再把结果提交进仓库。

现在不要配置正式域名、不要部署、不要提交 sitemap 或 GSC，除非另有授权。

## 图片

原图在 `_source-images/animals/`，不进 `dist/`。发布用图由 `docs/compress-images.py` 生成：宽最多 1200px 的 WebP，单张目标 ≤150KB，写到 `assets/animals/`。另为 `og:image` 生成压缩 JPEG `assets/og/red-fox-alaska-smith.jpg`（尽量 ≤150KB）。重新压图：

```bash
python3 docs/compress-images.py
```

## 预览域名 noindex

部署到 `*.pages.dev` 或等价预览域名时，响应必须带上 `X-Robots-Tag: noindex`。配置示例见 `_headers.preview-example`。不要把该文件复制成会随正式站一起上线的 `_headers`，也不要给正式域名 `randomanimalgenerator.one` 加全局 meta robots `noindex` 或全局 `X-Robots-Tag: noindex`。

## 范围（W1）

- 页面：`/`、`/wheel/`、`/mammals/`、`/birds/`、`/ocean/`、`/reptiles/`、`/extinct/`、`/animals/`、`/privacy`、`/terms`
- W1 最初写过不做独立 `/wheel`。站主后来明确要求该页，以及上面的分类页和总表，以这次要求为准
- 不做：`/hybrid-animal-generator`、Credits、登录、上传、支付、广告
- 在独立核对完成前：不要配置 DNS、不要部署、不要提交 sitemap 或 GSC

## 本地预览

推荐直接运行预览服务器（把 `/privacy`、`/terms` 映射到对应 HTML，未知路径返回硬 404）：

```bash
python3 docs/preview-server.py --port 8080
```

然后打开：

- http://127.0.0.1:8080/
- http://127.0.0.1:8080/wheel/
- http://127.0.0.1:8080/mammals/
- http://127.0.0.1:8080/birds/
- http://127.0.0.1:8080/ocean/
- http://127.0.0.1:8080/reptiles/
- http://127.0.0.1:8080/extinct/
- http://127.0.0.1:8080/animals/
- http://127.0.0.1:8080/privacy
- http://127.0.0.1:8080/terms

## 数据合同

- 合同与库：`data/animals.schema.json`、`data/animals.json`
- 逐张授权台账：`data/image-attribution.md`（适配说明只留在台账，不在页面显示）
- 必备冷知识字段：`fact_text`、`fact_source_url`、`fact_checked_date`
- 当前库：102 条，均有 Commons 授权台账，且每条冷知识都有来源（mammals 40、birds 20、ocean 18、reptiles 12、extinct 12）
- 冷知识只用定性描述（英文维基首段改写，禁止逐字照抄）或来源一致的单一数值；已灭绝动物不用体重、寿命等数值事实，不用 Habitat，改用 Lived in 或 Range
- 默认条目：阿拉斯加红狐（`red-fox`），页面图片 `assets/animals/red-fox-alaska-smith.webp`；`og:image` 使用压缩 JPEG `assets/og/red-fox-alaska-smith.jpg`（部分社交平台不认 WebP）
- 页面图注格式：`Photo: [Author] / [License] (Wikimedia Commons)`，作者名和许可都链到该图 Commons 文件页

图片采集脚本（会访问 Wikimedia Commons，可能需要数分钟）。已写入的冷知识不要被此脚本覆盖：

```bash
python3 docs/build-library.py
```

## 字体

自托管 Newsreader 与 Source Sans 3（`fonts/` 下的 woff2，TTF 作回退）。不要改用 Google Fonts、Typekit 或 Inter。
