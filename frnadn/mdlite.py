"""Small Markdown → HTML for changelogs (2.40, MCP): headings, paragraphs, lists (nested by indentation), **bold**, *italic*,
`code`, [links](https://…), plain URLs, > quotes, --- lines, tables (as plain rows) and fenced code. The result always goes through
htmlsafe.clean afterwards – this module escapes everything itself and never passes HTML through.
"""
from __future__ import annotations

import html
import re
from typing import List

LINK = re.compile(r"\[([^\]\n]{1,300})\]\((https?://[^\s)]{1,500}|mailto:[^\s)]{1,200})\)")
REL = re.compile(r"\[([^\]\n]{1,300})\]\(((?![a-zA-Z][a-zA-Z0-9+.-]*:)[A-Za-z0-9._~/#-]{1,300})\)")   # relative: docs/x.md, #anchor
BASE = {"url": ""}                                  # set by to_html(base=…) – where relative links point (e.g. the repository)
URL = re.compile(r"(?<![\"'=>])\b(https?://[^\s<]{3,500}[^\s<.,;:!?)])")


def inline(text: str) -> str:
    out, last = [], 0
    codes = []

    def keep_code(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"
    text = re.sub(r"`([^`\n]{1,300})`", keep_code, text)
    links = []

    def keep_link(m):
        links.append((m.group(1), m.group(2)))
        return f"\x01{len(links) - 1}\x01"
    text = LINK.sub(keep_link, text)
    base = BASE["url"]
    text = REL.sub(lambda m: keep_link(type("M", (), {"group": lambda self, i: (m.group(0), m.group(1), base + m.group(2).lstrip("/"))[i]})())
                   if base and not m.group(2).startswith("#") else m.group(1), text)
    s = html.escape(text, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<i>\1</i>", s)
    s = re.sub(r"(?<![~\w])~~(.+?)~~", r"<s>\1</s>", s)
    s = URL.sub(lambda m: f'<a href="{html.escape(m.group(1))}">{m.group(1)}</a>', s)
    back = lambda t: re.sub(r"\x00(\d+)\x00", lambda m: "`" + codes[int(m.group(1))] + "`", t)  # noqa: E731 – code in a link text
    s = re.sub(r"\x01(\d+)\x01", lambda m: f'<a href="{html.escape(links[int(m.group(1))][1])}">{inline(back(links[int(m.group(1))][0]))}</a>', s)
    s = re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{html.escape(codes[int(m.group(1))], quote=False)}</code>", s)
    del out, last
    return s


def to_html(md: str, shift: int = 0, base: str = "") -> str:
    """shift: lower heading levels so a changelog „##“ fits below the news title (## → h3 with shift=1).
    base: https address relative links (docs/x.md) point to, e.g. https://github.com/owner/repo/blob/HEAD/ – without: text only."""
    BASE["url"] = base if re.match(r"^https://[^\s\"'<>]+/$", base or "") else ""
    lines = str(md or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: List[str] = []
    para: List[str] = []
    stack: List[tuple] = []           # (indent, tag)
    i = 0

    def flush_para():
        if para:
            out.append("<p>" + "<br>".join(inline(x) for x in para) + "</p>")
            para.clear()

    def close_lists(to: int = -1):
        while stack and stack[-1][0] > to:
            out.append(f"</li></{stack.pop()[1]}>")

    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        if line.strip().startswith("```"):
            flush_para(); close_lists()
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i]); i += 1
            out.append("<pre><code>" + html.escape("\n".join(code), quote=False) + "</code></pre>")
            i += 1
            continue
        if not line.strip():
            flush_para()
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            flush_para(); close_lists()
            lvl = min(6, max(2, len(m.group(1)) + shift))
            out.append(f"<h{lvl}>{inline(m.group(2).strip())}</h{lvl}>")
            i += 1
            continue
        if re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", line):
            flush_para(); close_lists(); out.append("<hr>"); i += 1
            continue
        m = re.match(r"^(\s*)([-*+]|\d{1,3}[.)])\s+(.*)$", line)
        if m:
            flush_para()
            ind, tag = len(m.group(1).replace("\t", "    ")), ("ol" if m.group(2)[0].isdigit() else "ul")
            if stack and ind <= stack[-1][0]:
                close_lists(ind)
                if stack and stack[-1][0] == ind:
                    if stack[-1][1] == tag:
                        out.append("</li>")
                    else:
                        out.append(f"</li></{stack.pop()[1]}>")
                        out.append(f"<{tag}>"); stack.append((ind, tag))
                else:
                    out.append(f"<{tag}>"); stack.append((ind, tag))
            else:
                out.append(f"<{tag}>"); stack.append((ind, tag))
            text = [m.group(3)]
            # continuation lines of this item (indented more, not a new item)
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^\s*([-*+]|\d{1,3}[.)])\s+", lines[i + 1]) \
                    and len(lines[i + 1]) - len(lines[i + 1].lstrip()) > ind and not lines[i + 1].lstrip().startswith("#"):
                i += 1
                text.append(lines[i].strip())
            out.append("<li>" + inline(" ".join(text)))
            i += 1
            continue
        if line.lstrip().startswith(">"):
            flush_para(); close_lists()
            q = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                q.append(lines[i].lstrip()[1:].strip()); i += 1
            out.append("<blockquote>" + "<br>".join(inline(x) for x in q) + "</blockquote>")
            continue
        if line.lstrip().startswith("|"):
            flush_para(); close_lists()
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(" · ".join(inline(c) for c in cells if c))
                i += 1
            out.append("<ul>" + "".join(f"<li>{r}</li>" for r in rows) + "</ul>")
            continue
        close_lists()
        para.append(line.strip())
        i += 1
    flush_para(); close_lists()
    return "\n".join(out)
