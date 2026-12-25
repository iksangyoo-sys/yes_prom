# -*- coding: utf-8 -*-
"""프롬프트마다 '함께 쓸 스킬' 안내(skill 필드)를 붙인다.

화면에는 프롬프트 카드 위에 세 줄로 보인다(복사 문안에는 들어가지 않는다).
  🧩 함께 쓸 스킬: <use> (<why>)
  ➡ 다음 단계: <next> [nextId 프롬프트 링크]
  💡 <noneLabel>: <none> [noneId 프롬프트 링크]

- 기업용: corp/prompts.js가 원본이라 이 파일로 직접 고친다(같은 결과가 나오므로 여러 번 돌려도 된다).
      python3 tools/skill_guide.py corp/prompts.js
  요청 줄의 스킬도 여기서 바꾼다(CORP_REQ). 일을 기획·초안·장표로 만들면 koreport-skill,
  이미 있는 초안·메일을 진단·점검·고쳐 쓰면 koreport-revise.
- 공공용: build_public.py가 public_guide()를 부른다. 요청 줄은 바꾸지 않는다(어느 AI에서나 쓰는 화면).
- 맞춤형: build_custom.py가 depart_guide()를 부른다.
"""
import json
import re
import sys
from pathlib import Path

SKILL = "koreport-skill"
REVISE = "koreport-revise"

# ── 기업용 ────────────────────────────────────────────────────────
# 요청 줄을 koreport-revise로 바꾸는 프롬프트(이미 있는 초안을 진단·점검·고쳐 쓰는 일)
CORP_REQ = {
    6: "/koreport-revise로 이 메일을 받는 사람 관점(YOU)으로 다시 써 줘.",
    17: "/koreport-revise로 팀원 초안을 평가만 하고, 그 결과로 질문형 피드백을 준비해 줘. 초안은 고치지 마.",
    30: "/koreport-revise로 내 보고서의 피라미드 구조를 점검해 줘.",
    40: "/koreport-skill로 앞 장의 배경·현실태·추진방향에 이어 추진내용과 실행계획을 쓰고, 전체 정합성을 점검해 줘.",
    43: "/koreport-revise로 결재권자가 반문할 곳을 찾아 줘. 고치지 말고 찾기만.",
    44: "/koreport-revise로 초안을 결·근·방·과로 다시 배열해 줘.",
    45: "/koreport-revise로 이 장표를 OREO 구조로 다시 짜 줘.",
    65: "/koreport-revise로 한두 단어 줄바꿈과 쿠션 문구를 정리해 줘.",
    1091: "/koreport-revise로 이 문서의 용어를 점검해 표준 용어집을 만들고 통일해 줘.",
    1222: "/koreport-revise로 이 메일 초안의 어조와 인사를 받는 사람에 맞게 점검해 줘.",
}

# 스킬 없이 어느 AI에서나 그대로 쓰는 프롬프트
CORP_NONE = {1261}

# 챕터별 koreport-skill 쓰임
CH_WHY = [
    ("제1화", "독자 니즈·작업 기획"), ("제2화", "독자 니즈·작업 기획"),
    ("제3화", "메시지 찾기"), ("제4화", "스토리라인·목차 설계"),
    ("제5화", "헤드라인·묶고–풀기 구성"), ("제6화", "논리 세우기"), ("제7화", "근거 세우기"),
    ("제8화", "장표 레이아웃"), ("제9화", "간결한 문장 만들기"), ("제10화", "명료한 문장 만들기"),
    ("제11화", "시각화·장표 디자인"), ("제12화", "검토 준비"),
    ("[실전10]", "메일 초안 쓰기"), ("[실전14]", "이미지 프롬프트 만들기"), ("[실전", "보고서 초안 쓰기"),
]
WHY_ID = {
    1012: "프롬프트 설계", 1123: "리뷰 요청 메시지 쓰기", 10: "잘 쓴 보고서에서 규칙 찾기",
    56: "장표 교정·PPT 만들기", 54: "장표 형식 정하기", 1241: "작성 계획 세우기", 1242: "스토리라인·쪽 배분",
}
DIAG = re.compile(r"고치지 말고|고치지 마|진단|평가만|찾기만|짚어|점검해 줘|찾아 줘")
# 다음 단계를 따로 정한 프롬프트
NEXT_ID = {
    1012: "만든 프롬프트를 새 대화에 그대로 보내 씁니다",
    1123: "팀원 의견을 받으면 /koreport-revise로 반영해 고칩니다",
    56: "만든 장표의 문장은 /koreport-revise로 점검합니다",
}
# 다음 단계 링크로 잇지 않을 프롬프트(앞 프롬프트와 쓰임이 다름)
NO_LINK = {17, 84}
# 다음 단계가 장표(PPTX)로 바로 가는 챕터
VISUAL = ("제8화", "제11화")


def _req_text(it):
    for r in it.get("rows", []):
        if r["k"] == "요청":
            return "".join(s if isinstance(s, str) else s.get("f", "") for s in r["v"][0])
    return ""


def _set_req(it, text):
    for r in it["rows"]:
        if r["k"] == "요청":
            r["v"] = [[text]]
            return


def _ch_why(title):
    for key, why in CH_WHY:
        if title.startswith(key):
            return why
    return "보고서 기획·초안"


def _drop_token(req):
    """요청 줄 맨 앞의 스킬 호출 부분('/koreport-revise로' 등)."""
    m = re.match(r"(/koreport-[a-z]+(?:로|의)?)", req)
    return m.group(1) if m else ""


def corp_guide(data):
    flat = [(ch, it) for ch in data for it in ch["items"]]
    for i, (ch, it) in enumerate(flat):
        if it["id"] in CORP_REQ:
            _set_req(it, CORP_REQ[it["id"]])
        req = _req_text(it)
        it.pop("skill", None)
        if it.get("label") == "기본정보 블록":
            continue
        if it["id"] in CORP_NONE or not req.startswith("/koreport-"):
            it["skill"] = {"use": "없음", "why": "어느 AI에서나 그대로 씁니다"}
            continue
        use = REVISE if req.startswith("/" + REVISE) else SKILL
        s = {"use": use}
        if use == REVISE:
            s["why"] = "초안 진단만, 고치지 않음" if DIAG.search(req) and "고쳐" not in req else "초안 검토·첨삭"
            if it["id"] in (6, 1222):
                s["why"] = "메일 초안 고쳐 쓰기" if it["id"] == 6 else "메일 초안 점검"
            if it["id"] == 17:
                s["next"] = "팀원이 고친 문안을 장표로 만들 때는 /koreport-skill"
            elif it["id"] in (6, 1222):
                s["next"] = "고친 메일은 보내기 전에 받는 사람 이름과 기한을 다시 확인"
            elif s["why"].startswith("초안 진단만"):
                s["next"] = "진단 결과로 고칠 때도 /koreport-revise, 고친 문안을 장표로 만들 때는 /koreport-skill"
            else:
                s["next"] = "고친 문안을 장표(PPTX)로 만들 때는 /koreport-skill"
        else:
            s["why"] = WHY_ID.get(it["id"]) or _ch_why(ch["title"])
            # 같은 챕터 바로 다음 프롬프트가 교정이면 그쪽으로 잇는다
            nxt = flat[i + 1] if i + 1 < len(flat) else None
            if it["id"] in NEXT_ID:
                s["next"] = NEXT_ID[it["id"]]
            elif ch["title"].startswith("[실전10]"):
                s["next"] = "보내기 전에 /koreport-revise로 어조 점검 →"
                s["nextId"] = 1222
            elif (nxt and nxt[0] is ch and nxt[1]["id"] not in NO_LINK
                  and _req_text(nxt[1]).startswith("/" + REVISE)):
                diag = DIAG.search(_req_text(nxt[1])) and "고쳐" not in _req_text(nxt[1])
                s["next"] = "초안이 나오면 /koreport-revise로 " + ("진단 →" if diag else "교정 →")
                s["nextId"] = nxt[1]["id"]
            elif ch["title"].startswith(VISUAL) or it["id"] == 1262:
                s["next"] = "문안이 확정되면 같은 /koreport-skill로 회사 양식 장표(PPTX)까지 만듭니다"
            else:
                s["next"] = "이 결과로 초안을 쓴 뒤에는 /koreport-revise로 진단 →"
                s["nextId"] = 5
        tok = _drop_token(req)
        s["noneLabel"] = "스킬이 없다면"
        s["none"] = f"요청 줄에서 ‘{tok}’만 지우고 쓰세요."
        it["skill"] = s
    return data


def rewrite_corp(path):
    p = Path(path)
    out = []
    lines = p.read_text(encoding="utf-8").split("\n")
    # 줄 단위(항목 1개 = 1줄) 형식을 그대로 둔다
    items, idx = [], []
    for n, ln in enumerate(lines):
        t = ln[:-1] if ln.endswith(",") else ln
        if t.startswith('{"id"'):
            items.append(json.loads(t))
            idx.append(n)
    # 챕터 경계: 챕터 머리줄 사이의 항목
    data, cur = [], None
    for n, ln in enumerate(lines):
        if ln.startswith('{"title"'):
            cur = {"title": json.loads(ln[:ln.rindex('"items"')].rstrip(", ") + "}")["title"], "items": []}
            data.append(cur)
        elif ln.startswith('{"id"'):
            cur["items"].append(items[idx.index(n)])
    corp_guide(data)
    for n, it in zip(idx, items):
        comma = "," if lines[n].endswith(",") else ""
        lines[n] = json.dumps(it, ensure_ascii=False) + comma
    p.write_text("\n".join(lines), encoding="utf-8")
    cnt = {}
    for it in items:
        u = it.get("skill", {}).get("use", "-")
        cnt[u] = cnt.get(u, 0) + 1
    print(path, "스킬 안내:", cnt, "요청 줄 변경:", len(CORP_REQ))


# ── 공공용 ────────────────────────────────────────────────────────
GO = "goreport-skill"
PUB_REVISE = {9004, 9005, 9006, 9010, 9012, 9013, 9015, 9016, 9019, 9030, 9034, 9038, 9039, 9058, 9059}
PUB_WHY = {9014: "개조식 A4 정리", 9061: "형식 바꿔 쓰기", 9060: "결재 대비", 9003: "보고 기획", 9002: "보고 기획",
           9035: "자료 정리"}
GO_NONE = "Claude에 goreport-skill을 설치했다면 요청 줄 앞에 ‘/goreport-skill로’를 붙이세요. 설치하지 않았으면 그대로 쓰면 됩니다."


def public_guide(data):
    for ch in data:
        for it in ch["items"]:
            it.pop("skill", None)
            if it.get("label") == "기본정보 블록":
                continue
            i = it["id"]
            s = {"use": GO}
            if i in PUB_REVISE:
                s["why"] = PUB_WHY.get(i, "보고서 첨삭·교정")
            else:
                s["why"] = PUB_WHY.get(i, "공무원 보고서 기획·작성")
            if i == 9019:
                s["next"], s["nextId"] = "고친 뒤 제출 전 최종 점검 →", 9034
            elif i in PUB_REVISE or i in (9014, 9060, 9061):
                s["next"] = "문안이 확정되면 /goreport-skill로 개조식 A4 보고서(DOCX)를 만듭니다"
            else:
                s["next"], s["nextId"] = "초안이 나오면 교정 4단계로 첨삭 →", 9019
            s["noneLabel"] = "스킬을 쓰려면"
            s["none"] = GO_NONE
            it["skill"] = s
    return data


# ── 맞춤형(부서별 업무 스킬) ───────────────────────────────────────
def depart_guide(items, no, dept, skill):
    """items: dp-<no>-run / -param / -review / -make 네 항목."""
    ids = {it["id"].rsplit("-", 1)[1]: it["id"] for it in items}
    for it in items:
        kind = it["id"].rsplit("-", 1)[1]
        if kind in ("run", "param"):
            for r in it["rows"]:
                if r["k"] == "요청" and not (isinstance(r["v"][0][0], str) and r["v"][0][0].startswith("/")):
                    r["v"][0] = [f"/{skill}로 "] + r["v"][0]
            it["skill"] = {"use": skill, "why": f"{dept} 부서 업무 스킬",
                           "next": "결과를 지난 결과와 비교해 보고할 때는 성과 리뷰 →", "nextId": ids["review"],
                           "noneLabel": "스킬이 없다면", "none": "설치할 수 없으면 이 부서 스킬을 먼저 직접 만드세요 →",
                           "noneId": ids["make"]}
        elif kind == "review":
            for r in it["rows"]:
                if r["k"] == "요청" and not (isinstance(r["v"][0][0], str) and r["v"][0][0].startswith("/")):
                    r["v"][0] = ["/koreport-skill로 "] + r["v"][0]
            it["skill"] = {"use": SKILL, "why": "성과 리뷰 장표",
                           "next": "리뷰 문안을 결재 전에 다듬을 때는 /koreport-revise",
                           "noneLabel": "스킬이 없다면", "none": "요청 줄에서 ‘/koreport-skill로’만 지우고 쓰세요."}
        elif kind == "make":
            it["skill"] = {"use": "없음", "why": "이 프롬프트로 스킬을 새로 만듭니다",
                           "next": "만든 스킬은 새 채팅에서 바로 요청 프롬프트로 확인 →", "nextId": ids["run"]}
    return items


if __name__ == "__main__":
    for a in sys.argv[1:]:
        rewrite_corp(a)
