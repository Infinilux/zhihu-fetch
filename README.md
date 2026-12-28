# zhihu-fetch：自写免费网页抓取导出

抓知乎**问题 / 回答 / 专栏文章**及任意网页，导出 **PDF / Word(.docx) / TXT / Markdown / PNG 长图 / HTML / JSON**。

抓取与导出代码全部自写，**不依赖任何第三方抓取服务或库**：Python 标准库 + 本机 Chrome/Chromium 无头浏览器。

## 在线用（GitHub）

入口页：https://infinilux.github.io/zhihu-fetch/

1. 填链接、选格式，点「去抓取」（链接自动复制）。
2. 在 GitHub Actions 页点 **Run workflow**，粘贴链接，format 选同一格式，再点绿色 **Run workflow**。
3. 等约 1 分钟，点进这次运行，页面下方 **Artifacts** 区下载（zip，保留 7 天）。

为什么多一步：GitHub Pages 是静态页，浏览器直连知乎会被跨域与风控挡住；抓取在 GitHub Actions 里用自写代码 + Chrome 完成。运行与下载需要登录 GitHub。

## 命令行用

```bash
# 知乎回答 -> Markdown
python3 zhihu.py 'https://www.zhihu.com/question/23210965/answer/23958976'

# 问题 / 文章 / 任意网页 -> 指定格式
python3 zhihu.py 'https://www.zhihu.com/question/19805218' --format pdf -o out/
python3 zhihu.py 'https://zhuanlan.zhihu.com/p/696916846' --format docx -o out/
python3 zhihu.py 'https://example.com/article' --format png -o out/
```

## 原理

两个自写后端（`--backend auto` 依次尝试）：

1. **direct**：urllib 直连 HTML，解析知乎页面内嵌的 `js-initialData` JSON（作者、赞同、评论数、正文）；普通网页走自写正文提取。
2. **browser**：驱动本机 Chrome/Chromium 无头模式（`--dump-dom`）让页面自己的 JS 跑完，再解析 DOM。知乎对数据中心 IP 的直连返回 403 风控页，Actions 里靠这个后端。需要本机有 Chrome，或用 `CHROME_BIN` 指定路径。

导出：md/txt/html/json/docx 由本文件直接生成；pdf/png 由同一 Chrome 把生成的 HTML 打印/截图，中文不乱码。

带自己的知乎登录 Cookie 直连（可选）：

```bash
ZHIHU_COOKIE='你的 Cookie' python3 zhihu.py URL --backend direct
# 或存文件，不要把 Cookie 发到聊天里
python3 zhihu.py URL --cookie-file ~/.zhihu-cookie
```

## 已知限制

- 问题页只拿到第一屏回答，不是全部；要某条全文单独传回答链接。
- 盐选付费、仅登录可见、已删除的内容拿不到，不绕付费墙。
- 只抓公开内容，频率别太高；转载需作者授权。

## 测试

```bash
python3 tests/test_zhihu.py
```

## 给其他 AI / 程序调用（API）

- **HTTP API**：`python3 server.py --port 8765` 后，其他 AI 可 `GET /fetch?url=<链接>&format=md` 或 `POST /fetch {"url":"...","format":"pdf"}`，直接拿到导出文件；可选 `API_KEY` 鉴权。接口描述见 `openapi.json`。
- **MCP**：`mcp_server.py`，给支持 MCP 的 AI 客户端提供 `fetch_webpage` 工具。
- **GitHub Actions API**：用 Token 触发 workflow 再下 artifact，不用自己跑服务器。

详细说明见 [docs/API.md](docs/API.md)。
