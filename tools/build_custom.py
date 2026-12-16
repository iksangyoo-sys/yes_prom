# -*- coding: utf-8 -*-
"""맞춤형(custom/prompts.js) 데이터 생성기.

맞춤형 페이지는 기업용(corp)과 같은 '골라 쓰는 프롬프트' 화면이다. 묶음(본편 12화와 같은 계층)은 셋이다.
  - 부서별 업무 스킬: koreport-depart 10개 스킬을 쓰는 프롬프트(바로 쓰기·기준 바꿔 쓰기·직접 만들기)
  - 지역아동센터: custom/child-center.html 의 아티팩트 프롬프트 15개
  - 사회복지관·복지센터: custom/welfare-center.html 의 아티팩트 프롬프트 16개

사용: python3 tools/build_custom.py <00_스킬만들기_시연프롬프트_모음집.txt>
  모음집에서 [공통 규칙]과 부서별 [① 스킬 만들기]만 읽는다. [③ 강사 확인]은 읽지도 싣지도 않는다.
  부서별 '바로 쓰기'·'기준 바꿔 쓰기' 문안과 매개변수 기본값은 아래 DEPTS에 있다
  (koreport-depart 각 SKILL.md 맨 앞 매개변수 표와 같게 맞출 것).
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "custom" / "prompts.js"

REPO = "iksangyoo-sys/koreport-depart"

# (번호, 부서, 스킬, 바로 쓰기 요청 [앞, 빈칸, 뒤], 작동 문구, 산출물 요약, [(기준 이름, 기본값)])
DEPTS = [
    ("01", "기획", "depart-planning-onepage",
     ["이 회의자료, ", ("보고 받는 사람", "대표"), " 보고용 원페이지로 정리해 줘."],
     ["회의자료 요약해 줘", "원페이지로 정리해 줘", "대표 보고용으로 줄여 줘"],
     "세로 A4 원페이지 1장(헤드라인·핵심 지표 3개·잘된 점/안 된 점·결정 요청·다음 방향)",
     [("방향·장 수", "세로(col) A4 1장"), ("핵심 지표 수", "3개"), ("잘된 점 / 안 된 점", "각 2줄"), ("다음 방향", "최대 3줄")]),
    ("02", "자재", "depart-material-requirement",
     ["", ("기간", "12월"), " 생산계획 기준으로 자재 소요량이랑 발주 필요량 뽑아 줘."],
     ["자재 소요량 뽑아 줘", "발주 필요량 계산해 줘", "부족한 자재 찾아 줘"],
     "자재소요량·발주요청서 시트, 공급처별 발주 메일, 채팅 3줄",
     [("부족량", "필요량 + 안전재고 − (현재고 + 입고예정)"), ("마감 임박", "발주 마감일이 기준일로부터 7일 이내")]),
    ("03", "재고", "depart-inventory-grade",
     ["", ("기간", "이번 주"), " 재고 진단해서 악성재고랑 처리 방안 정리해 줘."],
     ["재고 진단해 줘", "악성재고 찾아 줘", "장기재고 정리 방안 줘"],
     "재고진단·요약 시트(정상·주의·장기·악성 등급과 처리), 채팅 3줄",
     [("장기 기준", "단종(EOP)일이 기준일보다 1년 이상 앞섬"), ("악성", "장기이면서 최근 4주 출하 0"),
      ("처리", "정상 유지 / 주의 감량 보상 협의 / 장기 A/S 부품 전환 / 악성 스크랩·매각 검토")]),
    ("04", "물류", "depart-logistics-shipping",
     ["", ("언제", "오늘 아침"), " 들어온 납품요청, 출하지시서로 정리해 줘."],
     ["납품요청 정리해 줘", "출하지시서 만들어 줘", "오늘 출하 메일 정리해 줘"],
     "출하지시·재고부족 배분·기타요청 세 시트, 요청처별 회신 초안, 채팅 3줄",
     [("배분 순위", "라인 정지 긴급 → 희망 도착일 빠른 순 → 고객 공장 납품 → 외부창고 이관"),
      ("수량 단위", "파일에 적힌 단위(랙 등). 없으면 확인 필요")]),
    ("05", "무역", "depart-trade-docs-check",
     ["", ("서류 범위", "이번 선적"), " 서류, PO랑 CI, PL 대조해서 틀린 거 찾아 줘."],
     ["선적서류 검증해 줘", "PO CI PL 대조해 줘", "통관 전에 서류 확인해 줘"],
     "검증결과 시트(OK·NG·금액 영향), 협력사 영문 재발행 요청 메일, 관세사 메일, 채팅 3줄",
     [("대조 키", "품번(Part No.)"), ("통화", "파일의 통화. 통화를 섞어 더하지 않음"),
      ("회신 기한", "파일에 있을 때만. 없으면 확인 필요")]),
    ("06", "영업", "depart-sales-weekly",
     ["", ("주차", "W47"), " 주간 출하 분석하고, 증산할 품번 추천해 줘."],
     ["주간 출하 분석해 줘", "증산할 품번 뽑아 줘", "이번 주 납품 실적 보고해 줘"],
     "분석·증산감산 시트, 회의용 가로 장표 3~4장 문안",
     [("상승", "이번 주 ≥ 4주 전 × 1.3"), ("하락", "이번 주 ≤ 4주 전 × 0.7"), ("리드타임", "3주"),
      ("감산·서비스 전환", "하락이면서 재고주수 10주 이상"),
      ("추천 수량", "이번 주 출하 × 6 − 총재고, 100개 단위 올림"), ("방향·장 수", "가로(row) 4장")]),
    ("07", "소싱", "depart-sourcing-quote",
     ["", ("품목", "배터리 마운팅 브래킷"), " 견적 ", ("업체 수", "세 곳"), ", 어디랑 할지 추천해 줘."],
     ["견적 비교해 줘", "업체 선정 도와 줘", "도착단가로 견적 맞춰 줘"],
     "견적비교표(도착 원화 단가·배점·순위), 팀장 보고 5줄, 2순위 재협상 메일",
     [("환산 기준", "자사 공장 도착 원화 단가"), ("평가 배점", "가격 40 / 납기 25 / 품질·이력 20 / 결제 15"),
      ("발주일 가정", "회신 마감 다음 날")]),
    ("08", "품질", "depart-quality-audit",
     ["", ("기간", "11월"), " 협력사 공정감사, 협력사별 개선요청서로 만들어 줘."],
     ["공정감사 협력사별로 정리해 줘", "개선요청서 만들어 줘", "심사 결과 회신문 써 줘"],
     "협력사별 개선요청서(워드 1쪽씩), 담당자 안내 3줄, 합계 순위표",
     [("재감사", "합계 70점 미만(파일 기준이 우선)"), ("긴급 회신", "유출·혼입·성적서 오류는 24시간"),
      ("설비", "조명·금형·설비 파손은 설비보전 이관")]),
    ("09", "인사", "depart-hr-interview",
     ["이번 ", ("채용 포지션", "생산기술 경력직"), " 1차 면접, 평가 정리하고 2차에 올릴 사람 추천해 줘."],
     ["면접 평가 정리해 줘", "2차 면접 누구 올릴지 추천해 줘", "면접 메모 취합해 줘"],
     "면접 평가 취합표, 2차 추천과 근거, 2차 안내·불합격 안내 메일",
     [("항목 차이 표시", "면접관 사이 같은 항목 2점 이상"), ("합계 차이 표시", "면접관별 합계 3점 이상"),
      ("2차 인원", "공고·메모의 상한. 없으면 2명")]),
    ("10", "재무", "depart-finance-card",
     ["", ("기간", "11월"), " 법인카드 사용내역, 규정 위반 점검해 줘."],
     ["법인카드 점검해 줘", "경비 규정 위반 찾아 줘", "이번 달 카드 소명 대상 뽑아 줘"],
     "점검결과·부서별 요약 시트, 사용자별 소명 요청 메일",
     [("식대 한도", "1인 30,000원"), ("심야", "23:00~06:00"), ("고액 단건", "300,000원 이상"),
      ("제한 업종", "주점·유흥·백화점 명품관·골프"), ("정규 퇴근 시각", "18:00")]),
]


def F(ph, d=None, opt=False):
    o = {"f": ph}
    if d is not None:
        o["d"] = d
    if opt:
        o["opt"] = True
    return o


def line_of(parts):
    out = []
    for p in parts:
        if isinstance(p, tuple):
            out.append(F(p[0] + " · 예: " + p[1], d=p[1]))
        elif p:
            out.append(p)
    return out


# ---------- 모음집 읽기 ----------
def read_book(path):
    s = Path(path).read_text(encoding="utf-8")
    bar = "=" * 30
    # 공통 규칙
    m = re.search(r"\n\[공통 규칙\]\n(.*?)\n={30,}", s, re.S)
    common = m.group(1).rstrip()
    # 부서 블록
    blocks = {}
    for m in re.finditer(r"={30,}\n(\d\d)\. (.+?)\n={30,}\n(.*?)(?=\n={30,}\n\d\d\. |\Z)", s, re.S):
        no, head, body = m.group(1), m.group(2).strip(), m.group(3)
        reader = re.search(r"^독자: (.*?)$", body, re.M)
        mk = re.search(r"\[① 스킬 만들기\]\n(.*?)\n\[② 실행\]", body, re.S)
        blocks[no] = {"head": head, "reader": reader.group(1).strip() if reader else "",
                      "make": mk.group(1).strip() if mk else ""}
    assert "[③" not in common
    for b in blocks.values():
        assert "[③" not in b["make"] and "강사 확인" not in b["make"]
    return common, blocks


def make_rows(text):
    """[①] 본문을 ■ 소제목 단위의 rows로 나눈다."""
    rows, k, lines = [], "요청", []
    for ln in text.split("\n"):
        if ln.startswith("■ "):
            if lines:
                rows.append({"k": k, "v": [[x] for x in lines]})
            k, lines = ln[2:].strip(), []
        elif ln.strip():
            lines.append(ln.rstrip())
    if lines:
        rows.append({"k": k, "v": [[x] for x in lines]})
    return rows


def depart_section(common, blocks):
    chaps = []
    start = {
        "title": "00. 시작하기", "goals": ["부서 스킬 10개를 설치하고, 어떤 스킬이 무슨 일을 하는지 확인한다."],
        "items": [
            {"id": "dp-00-install", "label": "설치", "title": "부서 스킬 10개를 한 번에 설치한다",
             "sub": "Claude Code·Codex·Cursor는 명령 한 줄, claude.ai는 부서별 zip 업로드",
             "core": "설치 방법", "points": [
                 ["01 한 번에", "npx skills add 한 줄로 10개가 설치되고, 설치 중 목록에서 일부만 고를 수도 있다"],
                 ["02 claude.ai", "저장소 zips/ 폴더의 depart-*.zip을 받아 설정 → 기능 → 스킬에서 업로드한다. zip 하나가 스킬 하나"],
                 ["03 함께 쓰면 좋은 스킬", "koreport-revise(보고 문장 기준), koreport-skill(회사 양식 장표, 01·06에서 사용)"]],
             "rows": [
                 {"k": "Claude Code·Codex·Cursor", "v": [[f"npx skills add {REPO}"]]},
                 {"k": "Claude Code 플러그인", "v": [[f"/plugin marketplace add {REPO}"], ["/plugin install koreport-depart@koreport-depart"]]},
                 {"k": "claude.ai", "v": [[f"https://github.com/{REPO}/tree/main/zips 에서 필요한 부서의 depart-*.zip을 받아 업로드"]]}],
             "tip": "설치하면 스킬 이름을 부르지 않아도 됩니다. 부서 파일을 올리고 '자재 소요량 뽑아 줘'처럼 말하면 맞는 스킬이 작동합니다.",
             "link": f"https://github.com/{REPO}"},
            {"id": "dp-00-check", "label": "프롬프트", "title": "설치한 부서 스킬과 작동 문구를 확인한다",
             "sub": "처음 한 번, 스킬이 제대로 깔렸는지와 우리 부서 기준값을 표로 받아 본다",
             "core": "확인할 것", "points": [
                 ["01 스킬 10개", "depart-로 시작하는 스킬이 모두 보이는지"],
                 ["02 작동 문구", "스킬 이름 없이 말해도 작동하는 문구"],
                 ["03 기준값", "한도·주수·가중치 같은 매개변수 기본값이 우리 회사와 맞는지"]],
             "rows": [{"k": "요청", "v": [["설치된 스킬 중 depart-로 시작하는 스킬을 모두 찾아 표로 보여 줘."]]},
                      {"k": "표", "v": [["부서 / 스킬 이름 / 맡는 일 / 작동 문구 / 매개변수 기본값"]]},
                      {"k": "조건", "v": [["SKILL.md 맨 앞 매개변수 표에 적힌 값만 쓰고, 없는 값은 만들지 마라."],
                                         [F("우리 부서 · 비워 두면 10개 전부", opt=True), "부서 스킬만 자세히 보여 줘."]]}]},
            {"id": "dp-00-rules", "label": "공통 규칙", "title": "부서 스킬 10개가 함께 지키는 공통 규칙",
             "sub": "숫자는 자료에 있는 것만, 원본은 그대로, 계산은 수식으로, 보고 문장은 koreport-revise 기준으로",
             "core": "이렇게 쓰세요", "points": [
                 ["01 스킬을 직접 만들 때", "각 부서의 '스킬 직접 만들기' 프롬프트를 복사하면 이 공통 규칙이 끝에 자동으로 붙는다"],
                 ["02 결과가 어긋날 때", "이 규칙을 붙여 보내며 '이 규칙대로 다시 해 줘'라고 말한다"],
                 ["03 고칠 때", "저장소의 shared/common-rules.md 한 곳만 고치고 build.py를 다시 돌린다"]],
             "rows": [{"k": "공통 규칙", "v": [[x] for x in common.split("\n") if x.strip()]}]},
        ]}
    chaps.append(start)
    for no, dept, skill, run, triggers, outs, params in DEPTS:
        b = blocks[no]
        reader = b["reader"]
        rd = re.match(r"(.*?)\. 결정: (.*)$", reader)
        who, decide = (rd.group(1), rd.group(2)) if rd else (reader, "")
        who = who.replace("독자: ", "")
        ch = {"title": f"{no}. {b['head']}", "goals": [f"독자: {who}", f"결정: {decide}"] if decide else [reader]}
        tip_trig = "스킬 이름을 부르지 않아도 작동합니다. 이렇게 말해도 됩니다: " + " · ".join(f"“{t}”" for t in triggers)
        run_line = line_of(run)
        items = [
            {"id": f"dp-{no}-run", "label": "프롬프트", "title": f"{dept} 파일을 올리고 바로 요청한다",
             "sub": f"{skill} · {outs}", "core": "이 스킬이 하는 일",
             "points": [["01 독자", who], ["02 결정", decide or "-"], ["03 결과", outs]],
             "rows": [{"k": "요청", "v": [run_line]},
                      {"k": "덧붙일 조건", "v": [[F("덧붙일 조건 · 비워 두면 빠짐", opt=True)]]}],
             "tip": tip_trig, "notes": ["결과 끝에는 항상 '확인 필요' 목록이 붙습니다. 자료에 없는 숫자·이름·날짜는 만들지 않으니, 목록을 보고 빠진 자료를 채워 다시 요청하세요."]},
            {"id": f"dp-{no}-param", "label": "프롬프트", "title": f"{dept} 기준값을 우리 회사에 맞게 바꿔 돌린다",
             "sub": "한도·주수·가중치 같은 기준만 바꾸고 계산 규칙은 그대로 쓴다. 바꿀 기준만 채우고 나머지는 비워 둔다",
             "core": "기준값 바꾸는 법",
             "points": [["01 이번만", "이 프롬프트로 바꾼 기준은 이번 작업에만 쓴다"],
                        ["02 비워 둔 칸", "복사할 때 빠진다. 파일에 기준 문구가 있으면 그 문구, 없으면 스킬 기본값을 쓴다"],
                        ["03 계속 쓰려면", "SKILL.md 맨 앞 '매개변수' 표의 값만 고친다. 규칙 문장은 다시 쓰지 않는다"]],
             "rows": [{"k": "요청", "v": [run_line]},
                      {"k": "기준", "v": [["이번 작업에는 아래 기준을 쓴다. 적지 않은 기준은 파일에 적힌 기준, 없으면 스킬 기본값을 쓴다."]]
                                         + [[f"· {n}: ", F(f"기본값 {d}", opt=True)] for n, d in params]},
                      {"k": "저장", "v": [[F("이 기준을 스킬에도 저장하려면 '예'", opt=True), " → 이 기준으로 SKILL.md 매개변수 표만 고친 수정본도 만들어 줘."]]}],
             "tip": f"매개변수 기본값은 {skill} 스킬의 SKILL.md 맨 앞 표와 같습니다."},
            {"id": f"dp-{no}-make", "label": "프롬프트", "title": f"{dept} 스킬을 직접 만든다",
             "sub": "부서 파일 1개 + 이 프롬프트 → 같은 부서가 다음 달·다른 파일에도 쓰는 스킬 1개. 복사하면 공통 규칙이 끝에 붙는다",
             "core": "직접 만들 때",
             "points": [["01 함께 보내기", "부서 파일을 올리고 이 프롬프트를 보낸다. 공통 규칙은 복사할 때 자동으로 붙는다"],
                        ["02 새 채팅에서 확인", "새 채팅에 같은 종류의 파일을 올리고 '바로 요청' 프롬프트만 보내 작동하는지 본다"],
                        ["03 고칠 때", "품번을 규칙에 박지 말고 '○○ 유형도 잡게 스킬을 고쳐 줘'처럼 조건으로 고친다"]],
             "rows": make_rows(b["make"]), "append": "common",
             "tip": "이미 저장소의 스킬을 설치했다면 이 프롬프트는 필요 없습니다. 수업에서 스킬 만들기를 실습하거나, 우리 회사 방식으로 새로 만들 때 씁니다."},
        ]
        ch["items"] = items
        chaps.append(ch)
    return {"key": "depart", "name": "부서별 업무 스킬", "desc": "제조회사 10개 부서의 반복 업무를 koreport-depart 스킬로 처리하는 프롬프트",
            "chapters": chaps, "common": common}


# ---------- 맞춤형 HTML 읽기 ----------
def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def bracket_line(ln):
    out, pos = [], 0
    for m in re.finditer(r"\[([^\]]+)\]", ln):
        inner = m.group(1).strip()
        if not inner:
            continue
        if m.start() > pos:
            out.append(ln[pos:m.start()])
        out.append(F(inner, d="[" + inner + "]"))
        pos = m.end()
    if pos < len(ln):
        out.append(ln[pos:])
    return out or [""]


def artifact_section(key, prefix, file, name, unit, people, example_org, desc):
    s = (ROOT / "custom" / file).read_text(encoding="utf-8")
    intro = re.search(r'<section class="card ex" id="ex0".*?</section>', s, re.S).group(0)
    warn = re.search(r'<div class="note warn"><b>.*?</b><div>(.*?)</div></div>', intro, re.S)
    privacy = strip(warn.group(1)) if warn else ""
    steps = [strip(x) for x in re.findall(r"<li>(.*?)</li>", intro, re.S)]
    edit_ex = re.search(r'"([^"]+)"', next((x for x in steps if "이어서" in x), ""))
    edit_ex = edit_ex.group(1) if edit_ex else "결재란을 3칸으로 늘려 줘"
    chaps = []
    chaps.append({"title": "00. 사용법", "goals": [desc], "items": [{
        "id": f"{prefix}-00", "label": "덧붙이는 문장", "title": f"프롬프트 끝에 우리 {unit} 이름과 가상 데이터 조건을 붙인다",
        "sub": "어떤 프롬프트든 이 문장을 끝에 붙이면 우리 기관 이름으로 예시까지 채워 준다",
        "core": "이렇게 쓰세요", "points": [
            ["01 골라서 복사", "왼쪽 목차에서 프롬프트를 고르고 복사 버튼을 눌러 AI Agent 채팅창에 붙여 넣는다"],
            ["02 빈칸 채우기", f"점선 박스(기관명·날짜·사업명)를 우리 {unit} 상황에 맞게 채운다. 비워 두면 예시 그대로 복사된다"],
            ["03 이어서 말하기", f"마음에 들지 않으면 같은 대화창에서 “{edit_ex}”처럼 이어서 말한다"]],
        "rows": [{"k": "덧붙이는 문장", "v": [[F("기관명", d="[" + example_org + "]"), f" 기준으로, 예시 데이터는 가상의 {people} 이름으로 채워줘."]]}],
        "notes": ["개인정보 주의 — " + privacy] if privacy else []}]})
    parts = re.split(r'(<div class="part"[^>]*>.*?</div>)', s, flags=re.S)
    cur = None
    for chunk in parts:
        pm = re.match(r'<div class="part"[^>]*><span>(.*?)</span><h3>(.*?)</h3><p>(.*?)</p></div>', chunk, re.S)
        if pm:
            mark = strip(pm.group(1)).replace(" TYPE", "")
            h3 = strip(pm.group(2))
            tname, tdesc = (h3.split(" — ", 1) + [""])[:2]
            cur = {"title": f"{mark} {tname}", "goals": [tdesc + " — " + strip(pm.group(3))], "items": [], "_t": tname}
            chaps.append(cur)
            continue
        if cur is None:
            continue
        for m in re.finditer(r'<section class="card ex" id="ex(\d+)"[^>]*>(.*?)</section>', chunk, re.S):
            n, body = int(m.group(1)), m.group(2)
            if n == 0:
                continue
            title = strip(re.search(r"<h2>(.*?)</h2>", body, re.S).group(1))
            tag = strip(re.search(r'<span class="tag">(.*?)</span>', body, re.S).group(1))
            pre = html.unescape(re.sub(r"<[^>]+>", "", re.search(r'<pre class="prompt"[^>]*>(.*?)</pre>', body, re.S).group(1))).strip()
            lines = [bracket_line(ln) for ln in pre.split("\n") if ln.strip()]
            cur["items"].append({
                "id": f"{prefix}-{n:02d}", "label": "프롬프트", "title": title, "sub": f"{cur['_t']} · {tag}",
                "core": "이렇게 쓰세요", "points": [
                    ["01 붙여넣기", "AI Agent 채팅창에 그대로 붙여 넣으면 아티팩트가 만들어진다"],
                    ["02 이어서 말하기", f"마음에 들지 않으면 같은 대화창에서 “{edit_ex}”처럼 이어서 말한다"],
                    ["03 가명·가상 데이터", f"{people}의 실명·연락처·건강·가정 정보는 넣지 않는다. 실제 내용은 내려받은 파일에 직접 입력"]],
                "rows": [{"k": "", "v": lines}], "legacy": f"ex{n}"})
    for c in chaps:
        c.pop("_t", None)
    return {"key": key, "name": name, "desc": desc, "chapters": chaps, "legacy": file.replace(".html", "")}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    common, blocks = read_book(sys.argv[1])
    data = [
        depart_section(common, blocks),
        artifact_section("child-center", "cc", "child-center.html", "지역아동센터", "센터", "아동", "○○지역아동센터",
                         "회의록·공문·결과보고서부터 정산 계산기·현황판까지, 센터 업무용 아티팩트 프롬프트"),
        artifact_section("welfare-center", "wc", "welfare-center.html", "사회복지관·복지센터", "복지관", "이용자", "○○종합사회복지관",
                         "사업계획서·결과보고서·사례회의록부터 재원별 정산 계산기·사례관리 보드까지, 복지관 업무용 아티팩트 프롬프트"),
    ]
    ids = [it["id"] for sec in data for ch in sec["chapters"] for it in ch["items"]]
    assert len(ids) == len(set(ids)), "id 중복"
    OUT.write_text("// tools/build_custom.py 로 생성(직접 고치지 말 것)\nwindow.CUSTOM_DATA = "
                   + json.dumps(data, ensure_ascii=False, indent=0) + ";\n", encoding="utf-8")
    for sec in data:
        print(sec["name"], len(sec["chapters"]), "묶음,", sum(len(c["items"]) for c in sec["chapters"]), "항목")


if __name__ == "__main__":
    main()
