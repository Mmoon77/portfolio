# 沈琦 · 个人网站

求职作品集 + 近况更新。纯静态站点，内容用 Markdown 维护，无第三方依赖（Python 3 标准库构建）。

## 目录

```
content/
  now.md                  # 「近况」页
  projects/*.md           # 项目案例（首页卡片 + 详情页）
  updates/*.md            # 更新记录（首页最近 3 条 + 列表页）
static/
  style.css
  script.js
  favicon.svg
  assets/resume.pdf       # 简历 PDF
build.py                  # 构建脚本
dist/                     # 构建产物（部署这个目录）
```

## 日常更新

- **改近况**：编辑 `content/now.md`。
- **发一条更新**：在 `content/updates/` 新建 `YYYY-MM-DD-slug.md`，例如：

  ```markdown
  ---
  date: 2026-12-01
  title: 标题
  summary: 一句话摘要（可选）
  ---

  正文，支持标题、列表、加粗、链接、引用。
  ```

- **加项目**：在 `content/projects/` 新建 md，frontmatter 里配 `title / summary / company / role / period / cover / metrics / order`。`cover` 可选 `lawn`、`grid`、`robot`。
- **换简历**：替换 `static/assets/resume.pdf`。
- **改联系方式 / 首页文案**：编辑 `build.py` 顶部的常量或 `home()` 里的文案。

改完后运行：

```bash
python3 build.py          # 重新生成 dist/
python3 build.py --serve  # 构建并本地预览 http://localhost:8000
```

## 部署

`dist/` 是完整静态站点，可免费部署到：

- **GitHub Pages**：把 `dist/` 推到仓库的 `gh-pages` 分支，或让它作为 Pages 发布目录。
- **Netlify Drop**：打开 https://app.netlify.com/drop，把 `dist/` 拖进去即可得到公开链接。
- **Cloudflare Pages / Vercel**：选择静态站点、发布目录填 `dist/`。

以后每次更新：重新 `python3 build.py`，再上传/推送 `dist/`。
