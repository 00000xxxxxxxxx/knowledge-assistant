"""文档解析与切分：Markdown -> 结构化 Chunk。

设计要点（面试可讲）：
1. 按标题层级切段，而不是固定长度切分——保证每个片段有完整语义边界，且引用可定位到章节。
2. 把标题路径拼进正文，提升检索命中率（相同正文在不同章节语义不同）。
3. 代码块内的 # 不视为标题，避免代码注释被误判为章节。
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from .config import resolve

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
FENCE_RE = re.compile(r"^\s*```")
# Vue 文档的标题普遍带锚点和徽章：`## app.config.x <sup ...> {#app-config-x}`
ANCHOR_RE = re.compile(r"\s*\{#[^}]*\}\s*$")
BADGE_RE = re.compile(r"<sup[^>]*?/>|<sup[^>]*>.*?</sup>|<span[^>]*>|</span>")
# 文档自身构建脚本混进正文的噪声（如 testing.md 顶部的组件导入）
SCAFFOLD_RE = re.compile(r"@vue/theme|VTCodeGroup")
# 演练场链接里是一整段 base64 代码，对检索没有语义价值，还会把 chunk 撑大
PLAYGROUND_LINK_RE = re.compile(r"\[([^\]]*)\]\(https?://(?:play|sfc)\.vuejs\.org/[^)]*\)")
PLAYGROUND_URL_RE = re.compile(r"^\s*https?://(?:play|sfc)\.vuejs\.org/\S+\s*$", re.MULTILINE)
FENCE_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)
# Vue 文档每个文件顶部的 YAML frontmatter（outline/pageClass 等），不属于正文
FRONTMATTER_RE = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.DOTALL)


def strip_frontmatter(text: str) -> str:
    return FRONTMATTER_RE.sub("", text, count=1)


def strip_noise(text: str) -> str:
    text = PLAYGROUND_LINK_RE.sub(r"\1", text)
    return PLAYGROUND_URL_RE.sub("", text)



def clean_title(title: str) -> str:
    title = ANCHOR_RE.sub("", title)
    title = BADGE_RE.sub("", title)
    # 标题里的 `<script setup>` 常被转义成 \<script setup>，还原后再去掉实验标记 \*
    return title.replace("\\<", "<").replace("\\>", ">").replace("\\*", "").strip()


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    source: str
    title_path: str
    kind: str
    text: str


def discover_docs(raw_dir: Path, patterns: list[str]) -> list[Path]:
    files: list[Path] = []
    for pat in patterns:
        files.extend(sorted(raw_dir.glob(pat)))

    seen: set[Path] = set()
    out: list[Path] = []
    for f in files:
        rp = f.resolve()
        if rp not in seen and f.is_file():
            seen.add(rp)
            out.append(f)
    return out


def split_sections(md_text: str) -> list[tuple[list[str], str]]:
    """按标题层级切段，返回 [(标题路径, 正文)]。"""
    sections: list[tuple[list[str], str]] = []
    stack: list[tuple[int, str]] = []
    buf: list[str] = []
    in_fence = False

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            sections.append(([t for _, t in stack], body))
        buf.clear()

    for line in md_text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            buf.append(line)
            continue

        m = None if in_fence else HEADING_RE.match(line)
        if m:
            flush()
            level = len(m.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, clean_title(m.group(2))))
            continue

        buf.append(line)

    flush()
    return sections


def code_aware_units(text: str) -> list[str]:
    """把正文拆成单元：代码块整体不可拆，段落按空行拆。

    之前直接在空行上切，会把一个代码块从中间劈开，或者让说明段落和它
    对应的示例落到两个片段里——检索命中其一，回答就缺一半。
    """
    units: list[str] = []
    pos = 0
    for m in FENCE_BLOCK_RE.finditer(text):
        units.extend(p for p in re.split(r"\n\s*\n", text[pos : m.start()]) if p.strip())
        units.append(m.group(0))
        pos = m.end()
    units.extend(p for p in re.split(r"\n\s*\n", text[pos:]) if p.strip())
    return units


def split_fence(block: str, max_chars: int) -> list[str]:
    """超长代码块按行切，并给每一段补上开头/结尾围栏。

    直接按字符硬切会产出不闭合的围栏（模型看到半段代码就会编），
    也会丢掉语言标记。这里逐行装箱，每段都重新带上 opener 和 closer。
    """
    lines = block.splitlines()
    if len(lines) < 2:
        return [block]
    opener = lines[0]
    body = lines[1:]
    closer = body.pop() if body and body[-1].strip().startswith("```") else "```"

    parts: list[str] = []
    cur: list[str] = []
    for line in body:
        if cur and len("\n".join([opener, *cur, line, closer])) > max_chars:
            parts.append("\n".join([opener, *cur, closer]))
            cur = [line]
        else:
            cur.append(line)
    if cur or not parts:
        parts.append("\n".join([opener, *cur, closer]))
    return parts


def is_table_block(text: str) -> bool:
    """判断一个单元是不是 Markdown 表格：绝大多数非空行都以 | 开头。"""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2:
        return False
    return sum(1 for ln in lines if ln.lstrip().startswith("|")) / len(lines) > 0.8


def split_table(block: str, max_chars: int) -> list[str]:
    """超长表格按行切，并在每一段重复表头 + 分隔行。

    表格被硬切后，后半段没有列名，模型无法把「值」对回「列」，这是表格类
    问题答错的主要原因。这里保留表头，代价是每段多两行。
    """
    lines = [ln for ln in block.splitlines() if ln.strip()]
    if len(lines) < 3:
        return [block]
    header, rows = lines[:2], lines[2:]

    parts: list[str] = []
    cur: list[str] = []
    for row in rows:
        if cur and len("\n".join(header + cur + [row])) > max_chars:
            parts.append("\n".join(header + cur))
            cur = [row]
        else:
            cur.append(row)
    if cur or not parts:
        parts.append("\n".join(header + cur))
    return parts


def split_long(text: str, max_chars: int, min_chars: int) -> list[str]:
    """超长段落按空行再切，并把过短的尾块并回上一块，避免碎片。"""
    if len(text) <= max_chars:
        return [text]

    # 单个段落本身超长时：代码块按行切并补围栏、表格按行切并重复表头，
    # 普通文本才做字符硬切兜底
    units: list[str] = []
    for para in code_aware_units(text):
        if len(para) <= max_chars:
            units.append(para)
        elif para.lstrip().startswith("```"):
            units.extend(split_fence(para, max_chars))
        elif is_table_block(para):
            units.extend(split_table(para, max_chars))
        else:
            units.extend(para[i : i + max_chars] for i in range(0, len(para), max_chars))

    parts: list[str] = []
    cur = ""
    for para in units:
        if cur and len(cur) + len(para) + 2 > max_chars:
            parts.append(cur.strip())
            cur = para
        else:
            cur = f"{cur}\n\n{para}" if cur else para
    if cur.strip():
        parts.append(cur.strip())

    merged: list[str] = []
    for part in parts:
        if merged and len(part) < min_chars:
            merged[-1] = merged[-1] + "\n\n" + part
        else:
            merged.append(part)
    return merged


def detect_kind(text: str) -> str:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return "text"
    table_ratio = sum(1 for ln in lines if ln.lstrip().startswith("|")) / len(lines)
    if table_ratio > 0.4:
        return "table"
    if "```" in text:
        return "code"
    return "text"


def build_chunks(files: list[Path], raw_dir: Path, cfg: dict) -> list[Chunk]:
    max_chars = cfg["chunking"]["max_chars"]
    min_chars = cfg["chunking"]["min_chars"]
    chunks: list[Chunk] = []

    for f in files:
        rel = f.relative_to(raw_dir).as_posix()
        doc_id = hashlib.sha1(rel.encode("utf-8")).hexdigest()[:12]
        text = f.read_text(encoding="utf-8", errors="ignore")

        for sec_idx, (titles, body) in enumerate(split_sections(strip_frontmatter(text))):
            if SCAFFOLD_RE.search(body):
                continue
            title_path = " > ".join(t for t in titles if t) or f.stem
            for sub_idx, piece in enumerate(split_long(strip_noise(body), max_chars, min_chars)):
                chunks.append(
                    Chunk(
                        chunk_id=f"{doc_id}-{sec_idx}-{sub_idx}",
                        doc_id=doc_id,
                        source=rel,
                        title_path=title_path,
                        kind=detect_kind(piece),
                        text=f"标题：{title_path}\n\n{piece}",
                    )
                )
    return chunks


def run_ingest(cfg: dict) -> list[Chunk]:
    raw_dir = resolve(cfg["corpus"]["raw_dir"])
    parsed_dir = resolve(cfg["corpus"]["parsed_dir"])
    parsed_dir.mkdir(parents=True, exist_ok=True)

    files = discover_docs(raw_dir, cfg["corpus"]["patterns"])
    if not files:
        raise SystemExit(f"未在 {raw_dir} 找到任何文档，请先放入语料或用 git clone 拉取。")

    chunks = build_chunks(files, raw_dir, cfg)
    out = parsed_dir / "chunks.jsonl"
    with open(out, "w", encoding="utf-8") as fh:
        for c in chunks:
            fh.write(json.dumps(asdict(c), ensure_ascii=False) + "\n")
    return chunks
