# 给其他 AI / 程序调用的 API

三种调用方式，抓取代码都是本仓库自写的 `zhihu.py`，不依赖第三方抓取服务。

## 方式一：HTTP API（推荐给其他 AI）

在任意一台机器上跑（云服务器、免费云、本地都行，零依赖）：

```bash
python3 server.py --port 8765
# 要加鉴权：API_KEY=你的密钥 python3 server.py --port 8765
```

调用：

```bash
# 健康检查
curl http://<host>:8765/health

# GET 抓取，format 可选 md/txt/html/json/docx/pdf/png
curl "http://<host>:8765/fetch?url=https://zhuanlan.zhihu.com/p/696916846&format=md" -o out.md

# POST 抓取
curl -X POST http://<host>:8765/fetch \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <API_KEY>' \
  -d '{"url":"https://www.zhihu.com/question/19805218","format":"pdf"}' -o out.pdf
```

- `format=json` 返回结构化 JSON（标题/作者/正文等）；其他格式直接返回文件字节，带下载文件名。
- 失败返回 HTTP 502 和 `{"error": "..."}`，不会假装成功。
- 接口描述文件：仓库根目录 `openapi.json`，可直接喂给支持 OpenAPI 的 AI 工具。
- 注意：知乎对机房 IP 有风控，直连可能 403；服务器上装 Chrome/Chromium 时会自动走浏览器后端（`backend=auto`）。

## 方式二：MCP（给支持 MCP 的 AI 客户端）

在 AI 客户端配置里加：

```json
{
  "mcpServers": {
    "zhihu-fetch": {
      "command": "python3",
      "args": ["/path/to/zhihu-fetch/mcp_server.py"]
    }
  }
}
```

提供工具 `fetch_webpage(url, format)`，format 可选 md/txt/html/json，内容以文本返回。
docx/pdf/png 是二进制文件，走方式一或命令行。

## 方式三：GitHub Actions API（不用自己跑服务器）

用 GitHub Token（需要该仓库 Actions 写权限）触发本仓库的 workflow，再下载 artifact：

```bash
# 1. 触发抓取
curl -X POST \
  -H "Authorization: Bearer <GITHUB_TOKEN>" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/Infinilux/zhihu-fetch/actions/workflows/fetch.yml/dispatches \
  -d '{"ref":"main","inputs":{"url":"https://zhuanlan.zhihu.com/p/696916846","format":"md"}}'

# 2. 查最新运行（等 status=completed、conclusion=success）
curl -H "Authorization: Bearer <GITHUB_TOKEN>" \
  "https://api.github.com/repos/Infinilux/zhihu-fetch/actions/runs?per_page=1"

# 3. 列该运行的 artifacts，拿到 archive_download_url 后带 Token 下载 zip
curl -H "Authorization: Bearer <GITHUB_TOKEN>" \
  https://api.github.com/repos/Infinilux/zhihu-fetch/actions/runs/<run_id>/artifacts
```

缺点：要等 Actions 跑完（通常 1–3 分钟），且 Token 不能给不可信的第三方。
只给自己信任的 AI 用。
