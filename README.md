# Random Animal Generator — W1 实现包

**Status: this site is not launched.** DNS for `randomanimalgenerator.one` is not pointed at this tree. Do not deploy, do not change DNS, and do not submit the sitemap or Google Search Console. While any `PLACEHOLDER` fact remains in the site (HTML, comments, or JSON), this tree must not be deployed. Before any future launch, run `python3 docs/assert-no-unverified-marker.py`.

英文界面的静态站点。本目录是实现包，不是设计真源。请不要改 `../pipeline/design/`。

**本站尚未上线。** 公开域名 `randomanimalgenerator.one` 尚未指向本站点。不要把本地预览当成生产发布。

若全站（含 HTML 注释与 JSON）仍出现未核实标记 `PLACEHOLDER`，**不得部署**。发布前请先运行：

```bash
python3 docs/assert-no-unverified-marker.py
```

断言脚本会扫描本实现包；`README.md` 与断言脚本自身因需要写明这条规则而被排除。检查失败时退出码为 1。

## 范围（W1）

- 页面：`/`、`/privacy`、`/terms`
- 不做：`/hybrid-animal-generator`、独立 `/wheel`、Credits、登录、上传、支付、广告
- 在独立核对完成前：不要配置 DNS、不要部署、不要提交 sitemap 或 GSC

## 本地预览

推荐直接运行预览服务器（把 `/privacy`、`/terms` 映射到对应 HTML，未知路径返回硬 404）：

```bash
python3 docs/preview-server.py --port 8080
```

然后打开：

- http://127.0.0.1:8080/
- http://127.0.0.1:8080/?view=wheel
- http://127.0.0.1:8080/?filter=mammals
- http://127.0.0.1:8080/privacy
- http://127.0.0.1:8080/terms

## 数据合同

- 合同与库：`data/animals.schema.json`、`data/animals.json`
- 逐张授权台账：`data/image-attribution.md`（适配说明只留在台账，不在页面显示）
- 必备冷知识字段：`fact_text`、`fact_source_url`、`fact_checked_date`
- 当前库：102 条，均有 Commons 授权台账，且每条冷知识都有来源（mammals 40、birds 20、ocean 18、reptiles 12、extinct 12）
- 冷知识只用定性描述（英文维基首段改写，禁止逐字照抄）或来源一致的单一数值；已灭绝动物不用体重、寿命等数值事实，不用 Habitat，改用 Lived in 或 Range
- 默认条目：阿拉斯加红狐（`red-fox`），图片 `assets/animals/red-fox-alaska-smith.jpg`
- 页面图注格式：`Photo: [Author] / [License] (Wikimedia Commons)`，作者名和许可都链到该图 Commons 文件页

图片采集脚本（会访问 Wikimedia Commons，可能需要数分钟）。已写入的冷知识不要被此脚本覆盖：

```bash
python3 docs/build-library.py
```

## 字体

自托管 Newsreader 与 Source Sans 3（`fonts/` 下的 woff2，TTF 作回退）。不要改用 Google Fonts、Typekit 或 Inter。
