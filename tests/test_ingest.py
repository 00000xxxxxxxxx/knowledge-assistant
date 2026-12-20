"""切分逻辑的单测：不调模型、不读真实语料，只验证文本处理的边界。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.ingest import (  # noqa: E402
    build_chunks,
    code_aware_units,
    is_table_block,
    split_fence,
    split_long,
    split_sections,
    split_table,
    strip_noise,
)


def test_strip_noise_keeps_link_text():
    text = "示例：[在演练场中尝试一下](https://play.vuejs.org/#eNp9abc) 结束"
    assert strip_noise(text) == "示例：在演练场中尝试一下 结束"


def test_strip_noise_removes_standalone_url():
    text = "正文\nhttps://play.vuejs.org/#eNp9abc\n后文"
    assert "play.vuejs.org" not in strip_noise(text)
    assert "正文" in strip_noise(text) and "后文" in strip_noise(text)


def test_code_aware_units_keeps_fence_whole():
    text = "说明段落\n\n```js\nconst a = 1;\n\nconst b = 2;\n```\n\n后续段落"
    units = code_aware_units(text)
    fences = [u for u in units if u.startswith("```")]
    assert len(fences) == 1
    assert "\n\n" in fences[0]  # 代码块内的空行没有把块拆开
    assert [u for u in units if u.startswith("说明")] and [u for u in units if u.startswith("后续")]


def test_split_long_keeps_oversized_fence_balanced():
    """超长代码块按行切，每段都带完整围栏，且保留语言标记。"""
    code = "```js\n" + "\n".join(f"const v{i} = {i};" for i in range(20)) + "\n```"
    text = "前面的解释段落，需要保证和代码落在同一段或相邻段。" * 3 + "\n\n" + code
    parts = split_long(text, max_chars=300, min_chars=0)
    assert len(parts) > 1
    fence_parts = [p for p in parts if "```" in p]
    assert len(fence_parts) >= 2
    for part in fence_parts:
        assert part.count("```") % 2 == 0, "片段里出现了未闭合的代码块"
        assert part.lstrip().startswith("```js")


def test_split_fence_preserves_all_lines():
    code = "```ts\n" + "\n".join(f"const v{i} = {i};" for i in range(30)) + "\n```"
    parts = split_fence(code, max_chars=120)
    assert len(parts) > 1
    assert all(p.count("```") == 2 and p.startswith("```ts") for p in parts)
    for i in range(30):
        assert any(f"const v{i} = {i};" in p for p in parts), "切分不能丢代码行"


def test_split_fence_keeps_long_single_line_whole():
    code = "```js\n" + "x" * 400 + "\n```"
    parts = split_fence(code, max_chars=100)
    assert len(parts) == 1, "单行无法再按行切，保持完整比强行劈开更好"
    assert parts[0].count("```") == 2


def test_split_long_respects_max_chars():
    text = "\n\n".join(f"第{i}段：" + "内容" * 30 for i in range(8))
    parts = split_long(text, max_chars=200, min_chars=0)
    assert all(len(p) <= 200 for p in parts)


def test_split_sections_ignores_heading_in_fence():
    md = "# 一级\n\n正文一\n\n## 二级\n\n```bash\n# 这是代码注释\n```\n\n正文二"
    sections = split_sections(md)
    paths = [" > ".join(t for t in titles) for titles, _ in sections]
    assert "一级" in paths
    assert "一级 > 二级" in paths
    assert all("这是代码注释" not in p for p in paths)


def test_frontmatter_is_not_indexed(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "fm.md").write_text(
        "---\noutline: deep\n---\n\n# 简介\n\n这是正文内容。", encoding="utf-8"
    )
    chunks = build_chunks([raw / "fm.md"], raw, {"chunking": {"max_chars": 800, "min_chars": 120}})
    assert chunks, "正文应正常切出片段"
    assert all("outline: deep" not in c.text for c in chunks)
    assert all("---" not in c.text.splitlines()[0] for c in chunks)
    assert chunks[0].title_path == "简介"


def test_build_chunks_prefixes_title_path(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "demo.md").write_text("# 指南\n\n正文内容\n\n## 安装\n\n运行命令即可。", encoding="utf-8")
    chunks = build_chunks([raw / "demo.md"], raw, {"chunking": {"max_chars": 800, "min_chars": 120}})
    assert chunks, "至少应切出一个片段"
    assert all(c.text.startswith("标题：") for c in chunks)
    assert any("指南 > 安装" in c.title_path for c in chunks)
    assert all(c.chunk_id.count("-") >= 2 for c in chunks)


def test_is_table_block():
    assert is_table_block("| 参数 | 说明 |\n|---|---|\n| a | 1 |")
    assert not is_table_block("说明文字写在这里\n\n| a | 1 |\n|---|---|")


def test_split_table_repeats_header():
    header = "| 参数 | 说明 |\n|---|---|"
    rows = [f"| p{i} | 第{i}个参数的说明文字 |" for i in range(40)]
    parts = split_table(header + "\n" + "\n".join(rows), max_chars=200)
    assert len(parts) > 1
    for part in parts:
        assert part.splitlines()[0] == "| 参数 | 说明 |", "每段都要带表头"
        assert part.splitlines()[1] == "|---|---|", "每段都要带分隔行"
    joined = "\n".join(parts)
    for i in range(40):
        assert f"| p{i} |" in joined, "切分不能丢行"


def test_split_long_routes_long_table_to_table_split():
    table = "| 列A | 列B |\n|---|---|\n" + "\n".join(f"| {i} | {'值' * 15} |" for i in range(30))
    text = "前置说明段落。" * 40 + "\n\n" + table
    parts = split_long(text, max_chars=300, min_chars=0)
    table_parts = [p for p in parts if "|---|---|" in p]
    assert len(table_parts) >= 2
    assert all("| 列A | 列B |" in p for p in table_parts)
