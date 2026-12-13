# -*- coding: utf-8 -*-
"""통합 검색 색인(search-index.js) 생성기.

기업용(corp/prompts.js)과 공공용(public/prompts.js)을 한 색인으로 묶는다(맞춤형은 제외). 프롬프트를 고친 뒤에는 이 스크립트도 다시 돌린다.
사용: python3 tools/build_search.py
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "search-index.js"

# 맞춤형 페이지: (slug, 표시 이름)
CUSTOM_PAGES = [("child-center", "지역아동센터"), ("welfare-center", "복지센터")]


def load_prompts(path):
    s = path.read_text(encoding="utf-8")
    i = s.index("window.PROMPT_DATA")
    s = s[s.index("[", i):]
    s = s[:s.rstrip().rstrip(";").rindex("]") + 1]
    return json.loads(s)


def seg_text(v):
    return " ".join(x if isinstance(x, str) else x.get("f", "") for line in v for x in line)


def from_prompts(branch, data):
    out = []
    for ch in data:
        for it in ch["items"]:
            text = " ".join([
                it.get("title", ""), it.get("sub", ""), it.get("core", ""), it.get("tip", ""),
                " ".join(a + " " + b for a, b in it.get("points", [])),
                " ".join(r["k"] + " " + seg_text(r["v"]) for r in it.get("rows", [])),
                " ".join(it.get("notes", [])),
            ])
            out.append({"b": branch, "t": it["title"], "c": ch["title"],
                        "u": f"{branch}/index.html#/{it['id']}", "x": text})
    return out


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", " ", s))


def from_custom():
    out = []
    for slug, name in CUSTOM_PAGES:
        p = ROOT / "custom" / f"{slug}.html"
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        for m in re.finditer(r'<section class="card ex" id="(ex\d+)"[^>]*>(.*?)</section>', s, re.S):
            sid, body = m.group(1), m.group(2)
            if sid == "ex0":
                continue
            h2 = re.search(r"<h2>(.*?)</h2>", body, re.S)
            tag = re.search(r'<span class="tag">(.*?)</span>', body, re.S)
            title = strip(h2.group(1)).strip() if h2 else sid
            out.append({"b": "custom", "t": title, "c": name,
                        "u": f"custom/index.html#/page/{slug}/{sid}",
                        "x": " ".join([title, name, strip(tag.group(1)) if tag else "", strip(body)])})
    return out


def main():
    idx = (from_prompts("corp", load_prompts(ROOT / "corp" / "prompts.js"))
           + from_prompts("public", load_prompts(ROOT / "public" / "prompts.js")))
    for e in idx:
        e["x"] = re.sub(r"\s+", " ", e["x"]).strip()
    OUT.write_text("// tools/build_search.py 로 생성(직접 고치지 말 것)\nwindow.SEARCH_INDEX = "
                   + json.dumps(idx, ensure_ascii=False) + ";\n", encoding="utf-8")
    from collections import Counter
    print(dict(Counter(e["b"] for e in idx)), "->", OUT)


if __name__ == "__main__":
    main()
