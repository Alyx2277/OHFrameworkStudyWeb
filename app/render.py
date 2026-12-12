"""Markdown → HTML / 目录 / 纯文本，并重写站内相对链接。

只做渲染，不访问数据库，方便后续替换渲染器。
"""

import html as html_lib
import posixpath
import re

import markdown
import nh3

EXTENSIONS = [
    "extra",
    "sane_lists",
    "toc",
    "admonition",
    "pymdownx.superfences",
    "pymdownx.highlight",
    "pymdownx.tasklist",
]

EXTENSION_CONFIGS = {
    "toc": {"permalink": False, "toc_depth": "2-3"},
    "pymdownx.highlight": {"css_class": "highlight"},
}

# 白名单：保留排版与代码高亮所需的标签/属性，剔除 script、iframe、style 与事件属性。
ALLOWED_TAGS = {
    "a", "abbr", "b", "blockquote", "br", "caption", "code", "col", "colgroup",
    "dd", "del", "details", "div", "dl", "dt", "em", "figcaption", "figure",
    "h1", "h2", "h3", "h4", "h5", "h6", "hr", "i", "img", "input", "ins", "kbd",
    "li", "mark", "ol", "p", "pre", "s", "small", "span", "strong", "sub",
    "summary", "sup", "table", "tbody", "td", "th", "thead", "tr", "u", "ul",
}
ALLOWED_ATTRIBUTES = {
    "*": {"class", "id", "title"},
    "a": {"href", "title", "class", "id"},
    "img": {"src", "alt", "title", "width", "height", "class"},
    "input": {"type", "checked", "disabled"},
    "td": {"align", "colspan", "rowspan"},
    "th": {"align", "colspan", "rowspan"},
    "ol": {"start"},
}

IMAGE_RE = re.compile(r"(!\[[^\]]*\]\()([^)\s]+)")
LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)")
TAG_RE = re.compile(r"<[^>]+>")


def _rewrite(url: str, source_path: str, kind: str, media_prefix: str, link_prefix: str) -> str | None:
    if url.startswith(("/", "#", "http://", "https://", "mailto:", "data:")):
        return None
    target = posixpath.normpath(posixpath.join(posixpath.dirname(source_path), url))
    if target.startswith(".."):
        return None
    if kind == "image":
        return f"{media_prefix}/{target}"
    if target.endswith("/index.md"):
        return f"{link_prefix}/{target[: -len('/index.md')]}"
    if target.endswith(".md"):
        return f"{link_prefix}/{target[: -len('.md')]}"
    return None


def rewrite_links(
    text: str,
    source_path: str,
    media_prefix: str = "/media/posts",
    link_prefix: str = "/post",
) -> str:
    """把 ./assets/a.png 改成 media_prefix，把 ./other.md 改成 link_prefix。"""
    text = IMAGE_RE.sub(
        lambda m: m.group(1)
        + (_rewrite(m.group(2), source_path, "image", media_prefix, link_prefix) or m.group(2)),
        text,
    )
    text = LINK_RE.sub(
        lambda m: f"[{m.group(1)}]"
        f"({_rewrite(m.group(2), source_path, 'link', media_prefix, link_prefix) or m.group(2)}",
        text,
    )
    return text


def to_text(html: str) -> str:
    return re.sub(r"\s+", " ", html_lib.unescape(TAG_RE.sub(" ", html))).strip()


def render(
    md_text: str,
    source_path: str,
    toc_depth: str = "2-3",
    media_prefix: str = "/media/posts",
    link_prefix: str = "/post",
) -> dict:
    """source_path 为相对内容根目录的路径，用于解析文内相对链接。"""
    configs = {**EXTENSION_CONFIGS, "toc": {"permalink": False, "toc_depth": toc_depth}}
    md = markdown.Markdown(extensions=EXTENSIONS, extension_configs=configs)
    raw_html = md.convert(
        rewrite_links(md_text, source_path, media_prefix=media_prefix, link_prefix=link_prefix)
    )
    clean_html = nh3.clean(raw_html, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES)
    plain = to_text(clean_html)
    return {
        "html": clean_html,
        "toc": md.toc_tokens,
        "plain": plain,
        "word_count": len(re.sub(r"\s+", "", plain)),
    }
