# -*- coding: utf-8 -*-
"""프롬프트 안의 고정 숫자(개수·분량·기간·기준값)를 입력칸으로 바꾼다.

예) "관점마다 2개씩" → "관점마다 [예 2]개씩", "20단어 안팎" → "[예 20]단어 안팎"
입력칸은 {"f": "예 2", "ln": "2개"} 꼴이다. 같은 항목 안에서 ln이 같은 칸은 화면에서 함께 바뀐다
(한 프롬프트에 '질문 3개'가 두 번 나오면 한 곳만 고쳐도 둘 다 바뀐다).

바꾸지 않는 것
- 1개·1줄·1장처럼 하나를 뜻하는 수(범위 1~2줄은 바꾼다)
- 단계 수(6단계·교정 4단계): 방법 자체의 구조다
- 바로 옆 괄호나 콜론 뒤에 항목을 하나하나 적은 수: '□ 2개(중요성·시급성)', '4가지: ① … ④'
- '예:'·'예)'·따옴표 안의 예시 문장, 날짜·소수·식(×·÷·=) 속 수
- 아래 KEEP 에 적은 문구

사용
- 기업용: python3 tools/paramize.py corp/prompts.js   (corp/prompts.js 를 직접 고친다. 다시 돌려도 결과가 같다)
- 공공용·맞춤형: build_public.py·build_custom.py 가 데이터를 쓰기 직전에 paramize_items()를 부른다
"""
import json
import re
import sys

UNITS = ("개월|개씩|개|단어|줄씩|줄|글자|자|쪽|페이지|장|문장|가지|곳|분|초|건|회|명|시간|"
         "영업일|일|주|년|배|단락|문단|문항|항목|열|행|칸|쌍|안|종|색|점|로트|℃|%p|%")
# 기간·기준값 단위는 1이어도 값이다(1년 이상, 1영업일 전). 나머지 단위의 1은 '하나'라서 두지 않는다
VALUE_UNITS = {"개월", "영업일", "일", "주", "년", "시간", "분", "초", "%", "%p", "점", "℃"}
AFTER = ("씩|이내|안팎|이상|이하|내외|정도|까지|미만|초과|으로|로|를|을|와|과|가|이|는|은|의|만|"
         "짜리|에|도|마다|당|전|후|간|째|분|치|씩만|도록")
NUM = re.compile(
    r"(?<![\w.\-~∼×÷=/+:'’])(\d+(?:\s?[~∼\-]\s?\d+)?)(" + UNITS + r")(?=$|[^가-힣A-Za-z]|(?:" + AFTER + r"))")

# 사례 문장·고정 개념이라 바꾸지 않는 문구(부분 문자열)
KEEP = [
    "1.2줄짜리는 1줄로 줄이거나 근거를 보태 2줄로",   # 한 줄 반 규칙
    "원고지 8~9장",                                 # 분량 환산 사실
    "(약 800자)",
    "3분 ≈",
    "4분면",
    "3개 업체",                                     # 견적 비교 업체 수(규정)
    "역상지출 4줄",                                 # 역할·상황·지시·출력 네 요소
    "질문 6개를 한 번에",                           # 다음 줄 ①~⑥ 질문 순서
    "4가지 사유", "8가지 관점",                     # 아래 줄에 ①~④, 1~8로 나열
    "헤드라인 4줄", "Step3 1~2줄", "Step4 3~4줄",   # 4줄 = Step1~4, 1~2줄·3~4줄은 줄 위치
    "근거 3개 묶음(대강성 1 + 구체성 2)",
    "2줄이 필요하면 2줄째",                         # '2줄째'는 순서
    "2개 이하면 *", "3개 이상이면 1)",              # 주석 기호 관례
    "힘의 80%", "80%가 몰린",                       # 비유·파레토 개념
    "4% → 04%", "구역당 10개", "구역당 최소 10개", "13개 개발", "400개, 63%",
    "10명 이상)", "약 20명", "아이디어 20개",        # 괄호 속 예시 값
    "1매·2~3쪽", "5분 안건이면 1~2쪽",              # 분량 보기·환산 예
    "이유 3줄(□ 1개 + ○ 2~3개",                     # 3줄 = □ 1 + ○ 2~3
    "20년 넘게",                                    # 역할 설정 문구
    "밖 1점", "연속 8점", "하락 6점", "3점 중 2점",  # 관리도 판정 규칙(통계 표준)
    "4요소 중",                                     # Form 4요소(바로 앞 줄에 ①~④)
    "1주차", "1개월차", "1일차",
]

# 단위가 없거나 식·금액·시각이라 위 규칙으로 못 잡는 기준값: (정규식, 각 묶음의 이름). 묶음이 칸이 된다
FORCE = [
    (r"잘된 점 (\d+), 안 된 점 (\d+)", ["잘된점", "안된점"]),
    (r"이번 주 ≥ \S+주 전 × (\d+(?:\.\d+)?)", ["상승배수"]),
    (r"이번 주 ≤ \S+주 전 × (\d+(?:\.\d+)?)", ["하락배수"]),
    (r"이번 주 출하 × (\d+) −", ["재고주수목표"]),
    (r"가격 (\d+) / 납기 (\d+) / 품질·이력 (\d+) / 결제 (\d+)", ["가격", "납기", "품질", "결제"]),
    (r"(\d{1,3}(?:,\d{3})+)원", [None]),
    (r"심야 (\d\d:\d\d~\d\d:\d\d)", ["심야"]),
    (r"근무 시간: (\d\d:\d\d~\d\d:\d\d)", ["근무시간"]),
    (r"박스 (\d+~\d+) \+", ["박스"]),
    (r"Top (\d+)", ["Top"]),
    (r"\((\d+)단계 기본, 필요하면 (\d+)단계\)", ["기본단계", "최대단계"]),
    (r"첫 (\d+)단계", ["첫단계"]),
    (r"관찰\) (\d+)개 이상", ["사실수"]),
    (r"약한 (\d+)요소", ["약한요소"]),
    (r"\+(\d+)℃", ["온도편차"]),
    (r"±(\d+\.\d+)%", ["허용오차"]),
]

# 숫자를 칸으로 바꾸면 식이 어긋나는 곳은 먼저 말을 바꾼다
REWRITE = {
    "(최근 4주 출하 ÷ 4)": "(최근 4주 출하 ÷ 그 주 수)",
}


def _list_count(s):
    """'(가·나·다)' 같은 괄호 안 나열 항목 수."""
    parts = [p for p in re.split(r"[·/,]", s) if p.strip()]
    return len(parts)


def _skip(seg, m, n_lo, n_hi):
    a, b = m.start(), m.end()
    unit = m.group(2)
    if n_hi is None and n_lo == 1 and unit not in VALUE_UNITS:
        return True
    # 선택지 이름: '| 1안 | 2안 |', '1안·2안'
    if unit == "안" and (seg[b:b + 2].strip()[:1] in ("|", "·") or seg[:a].rstrip().endswith("|")):
        return True
    if unit == "단계":
        return True
    for k in KEEP:
        i = seg.find(k)
        while i != -1:
            if i <= a < i + len(k):
                return True
            i = seg.find(k, i + 1)
    # 예시 안: 가장 가까운 '예:'·'예)'·'예 :' 이후 괄호가 닫히지 않았으면 예시
    pre = seg[:a]
    for mark in ("(예:", "(예 :", "예:", "예)", "예시:", "e.g."):
        j = pre.rfind(mark)
        if j != -1:
            tail = pre[j:]
            if mark.startswith("(") and ")" not in tail[1:]:
                return True
            if not mark.startswith("("):
                return True
    # 따옴표 안(열린 따옴표 수가 홀수)
    for q in ("'", '"'):
        if pre.count(q) % 2 == 1:
            return "quote"
    for o, c in (("‘", "’"), ("“", "”")):
        if pre.count(o) > pre.count(c):
            return "quote"
    # 바로 뒤 괄호에 항목을 나열하고 그 수가 같으면 구조 수
    n = n_lo if n_hi is None else None
    rest = seg[b:]
    mm = re.match(r"\s?[가-힣\w]{0,6}\s?\(([^()]*)\)", rest)
    if n and mm and _list_count(mm.group(1)) == n and n > 1:
        return True
    mm = re.match(r"[^①\n]{0,20}[:：]\s*①", rest)
    if mm:
        return True
    # 바로 뒤 콜론에 항목을 나열하고 그 수가 같으면 구조 수: '총평 3줄: 잘된 점 · 문제 · 고칠 것'
    mm = re.match(r"\s?[:：]\s*([^.\n]*)", rest)
    if n and mm and len([p for p in re.split(r"\s[·/→]\s", mm.group(1)) if p.strip()]) == n:
        return True
    # 바로 앞 괄호 나열: '역상지출(역할·상황·지시·출력) 4줄'
    mm = re.search(r"\(([^()]*)\)\s?$", pre)
    if n and mm and _list_count(mm.group(1)) == n:
        return True
    return False


def _force(line):
    out = []
    for seg in line:
        if not isinstance(seg, str):
            out.append(seg)
            continue
        for a, b in REWRITE.items():
            seg = seg.replace(a, b)
        parts = [seg]
        for pat, names in FORCE:
            nxt = []
            for p in parts:
                if not isinstance(p, str):
                    nxt.append(p)
                    continue
                pos = 0
                for m in re.finditer(pat, p):
                    for gi, name in enumerate(names, 1):
                        if m.start(gi) > pos:
                            nxt.append(p[pos:m.start(gi)])
                        v = m.group(gi)
                        nxt.append({"f": f"예 {v}", "ln": f"{name or ''}{v}"})
                        pos = m.end(gi)
                if pos < len(p):
                    nxt.append(p[pos:])
            parts = nxt
        out.extend(parts)
    return out


def paramize_line(line, linked=()):
    """linked: 같은 항목에서 이미 칸이 된 '수+단위'. 따옴표 안이라도 이것과 같으면 함께 칸으로 바꾼다."""
    out = []
    for seg in _force(line):
        if not isinstance(seg, str):
            out.append(seg)
            continue
        pos = 0
        for m in NUM.finditer(seg):
            num = m.group(1)
            nums = re.findall(r"\d+", num)
            n_lo = int(nums[0])
            n_hi = int(nums[1]) if len(nums) > 1 else None
            val = re.sub(r"\s?([~∼\-])\s?", "~", num)
            why = _skip(seg, m, n_lo, n_hi)
            if why and not (why == "quote" and f"{val}{m.group(2)}" in linked):
                continue
            if m.start(1) > pos:
                out.append(seg[pos:m.start(1)])
            out.append({"f": f"예 {val}", "ln": f"{val}{m.group(2)}"})
            pos = m.end(1)
        if pos < len(seg):
            out.append(seg[pos:])
    # 붙어 있는 문자열 합치기
    merged = []
    for s in out:
        if isinstance(s, str) and merged and isinstance(merged[-1], str):
            merged[-1] += s
        else:
            merged.append(s)
    return merged or [""]


# 같은 항목에 같은 '수+단위'가 나오지만 뜻이 달라 함께 바뀌면 안 되는 곳: (항목 id, 수+단위)
SPLIT = {
    (16, "3개"),    # 위치 대응 3개 / 물을 질문 3개
    (39, "2줄"),    # 중요성 2줄 / 시급성 2줄
    (114, "2줄"),   # how 2줄 / 끝맺음 2줄
    (116, "3줄"),   # 첫 3줄 / 고친 이유 3줄
    (118, "3줄"),   # 첫 3줄 / 점검 결과 3줄
    ("dp-01-make", "3개"), ("dp-06-make", "3주"), ("dp-08-make", "24시간"), ("dp-09-make", "3줄"),
    ("dp-12-make", "3회"), ("dp-17-make", "3회"), ("dp-20-make", "90일"),
}


def paramize_item(it):
    if "rows" not in it:
        return it
    for r in it["rows"]:
        r["v"] = [paramize_line(line) for line in r["v"]]
    linked = {seg["ln"].split("#")[0] for r in it["rows"] for line in r["v"] for seg in line
              if isinstance(seg, dict) and seg.get("ln")}
    if linked:
        for r in it["rows"]:
            r["v"] = [paramize_line(line, linked) for line in r["v"]]
    seen = {}
    for r in it["rows"]:
        for line in r["v"]:
            for seg in line:
                if isinstance(seg, dict) and seg.get("ln") and (it.get("id"), seg["ln"].split("#")[0]) in SPLIT:
                    base = seg["ln"].split("#")[0]
                    seen[base] = seen.get(base, 0) + 1
                    seg["ln"] = f"{base}#{seen[base]}"
    return it


def paramize_items(obj):
    """chapters/items 가 섞인 데이터 전체를 돈다."""
    if isinstance(obj, dict):
        if "rows" in obj and "id" in obj:
            paramize_item(obj)
        for v in obj.values():
            paramize_items(v)
    elif isinstance(obj, list):
        for v in obj:
            paramize_items(v)
    return obj


def _corp(path):
    src = open(path, encoding="utf-8").read()
    head, _, body = src.partition("window.PROMPT_DATA = [\n")
    lines = body.split("\n")
    out = []
    for ln in lines:
        s = ln.rstrip(",")
        comma = ln.endswith(",")
        if s.startswith('{"id"'):
            it = json.loads(s)
            paramize_item(it)
            ln = json.dumps(it, ensure_ascii=False) + ("," if comma else "")
        out.append(ln)
    open(path, "w", encoding="utf-8").write(head + "window.PROMPT_DATA = [\n" + "\n".join(out))


if __name__ == "__main__":
    _corp(sys.argv[1])
