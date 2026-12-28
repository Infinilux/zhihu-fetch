import json
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import zhihu  # noqa: E402


def test_parse_urls():
    a = zhihu.parse_zhihu_url("https://www.zhihu.com/question/1/answer/2")
    assert a["kind"] == "answer" and a["question_id"] == "1"
    q = zhihu.parse_zhihu_url("zhihu.com/question/3")
    assert q["kind"] == "question"
    p = zhihu.parse_zhihu_url("https://zhuanlan.zhihu.com/p/4")
    assert p["kind"] == "article" and p["article_id"] == "4"
    w = zhihu.parse_zhihu_url("https://example.com/post/1")
    assert w["kind"] == "web"


def test_entities_answer():
    data = {"initialState": {"entities": {
        "questions": {"1": {"id": 1, "title": "问题标题", "detail": "<p>题干</p>"}},
        "answers": {"2": {"id": 2, "author": {"name": "答主"},
                          "voteupCount": 10, "commentCount": 3,
                          "content": "<p>第一段</p><p><b>加粗</b></p>",
                          "question": {"id": 1}}},
        "articles": {}, "users": {},
    }}}
    info = zhihu.parse_zhihu_url("https://www.zhihu.com/question/1/answer/2")
    r = zhihu.result_from_entities(info, data, 20)
    assert r["title"] == "问题标题"
    assert r["answers"][0]["author"] == "答主"
    assert "第一段" in r["answers"][0]["content_markdown"]


def test_extract_initial_data():
    payload = {"initialState": {"entities": {}}}
    page = ('<script id="js-initialData" type="text/json">'
            + json.dumps(payload) + "</script>")
    assert zhihu.extract_initial_data(page) == payload


def test_generic_extract():
    page = ("<html><head><title>测试页</title></head><body>"
            "<nav>导航链接一堆</nav><article><h1>标题</h1>"
            + "<p>这是正文段落，内容足够长。</p>" * 30
            + "</article><footer>页脚</footer></body></html>")
    r = zhihu.extract_generic(page, "https://example.com/x", "direct")
    assert r["title"] == "测试页"
    assert "这是正文段落" in r["content_markdown"]
    assert "导航链接" not in r["content_markdown"]


def test_exports():
    result = {"kind": "article", "url": "https://example.com/x",
              "backend": "direct", "title": "导出测试",
              "content_markdown": "# 导出测试\n\n## 小节\n\n正文一段，中文。"}
    with tempfile.TemporaryDirectory() as tmp:
        for fmt in ("md", "txt", "html", "json", "docx"):
            out = Path(tmp) / f"out.{fmt}"
            zhihu.export_result(result, fmt, out, 30)
            assert out.stat().st_size > 0, fmt
        with zipfile.ZipFile(Path(tmp) / "out.docx") as z:
            assert z.testzip() is None
            assert "导出测试" in z.read("word/document.xml").decode()


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
