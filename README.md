# yes_prom — AI시대의 보고서 리터러시 프롬프트 사이트

루트 주소는 기업용(`corp/`)으로 바로 이동한다. 각 페이지 상단의 **기업용 / 공공용 / 맞춤형** 버튼으로 갈래를 바꾼다. 옛 주소 `/#/번호`는 기업용, `/#/page/...`는 맞춤형으로 이어진다.

## 트리

```
yes-prom-site/
├── index.html          # corp/ 로 바로 이동(옛 딥링크 유지)
├── corp/               # 기업용 (기존 본편·실전 TIP, 문구 불변)
│   ├── index.html
│   └── prompts.js      # 원본 yes_prom/prompts.js와 바이트 동일
├── public/             # 공공용 (신규)
│   ├── index.html
│   └── prompts.js      # tools/build_public.py 로 생성
├── custom/             # 맞춤형 (기업용과 같은 골라 쓰는 화면)
│   ├── index.html
│   ├── prompts.js      # tools/build_custom.py 로 생성
│   ├── child-center.html    # 지역아동센터 원본(데이터 출처, 단독으로도 열림)
│   └── welfare-center.html  # 복지센터 원본(데이터 출처, 단독으로도 열림)
└── README.md
```

## 원칙

| 갈래 | 내용 | 양식 기본 |
|------|------|-----------|
| 기업용 | 기존 yes_prom 문구 그대로, 경로만 `/corp/` | 가로형 장표 (`/koreport-skill`) |
| 공공용 | `공공기관보고서` MD + goreport-skill 구조로 **신규** | A4 **세로** 개조식 (`/goreport-skill`) |
| 맞춤형 | 부서별 업무 스킬(koreport-depart 20개)·지역아동센터·복지센터를 기업용과 같은 목차·복사 화면으로 | (묶음별) |

공공용은 기업용 문장·예시를 복사하지 않는다. 

## 딥링크 변경

| 이전 (Pages) | 이후 (이 트리) |
|--------------|----------------|
| `/#/4` (기업 프롬프트) | `/corp/index.html#/4` |
| `/#/page/child-center` | `/custom/index.html#/cc-00` (옛 `#/page/<페이지>/exN` 주소는 새 항목으로 자동 이동) |
| (없음) | `/public/index.html#/<id>` |

## 맞춤형 프롬프트 고치기 (2026-12-16)

맞춤형은 묶음 셋(기업용의 '본편 12화'와 같은 계층)으로 된 골라 쓰는 화면이다.

- **부서별 업무 스킬**: [koreport-depart](https://github.com/iksangyoo-sys/koreport-depart) 20개 부서마다 ① 바로 요청 ② 기준값 바꿔 돌리기 ③ 스킬 직접 만들기(복사하면 공통 규칙 1~10이 끝에 붙음). 00. 시작하기에 설치·확인·공통 규칙.
- **지역아동센터 / 사회복지관·복지센터**: 원본 HTML의 아티팩트 프롬프트를 유형(문서형·체크리스트·계산기·보드)별 묶음으로. `[ ]`는 점선 빈칸이 되고, 비워 두면 원문 그대로 복사된다.

다시 만들기: `python3 tools/build_custom.py <00_스킬만들기_시연프롬프트_모음집.txt> <koreport-depart/shared/common-rules.md>` (모음집에 없는 11~20은 koreport-depart의 SKILL.md에서 [①]을 만든다. 모음집의 [공통 규칙]·[① 스킬 만들기]만 읽고 [③ 강사 확인]은 싣지 않는다). 부서별 바로 요청 문안과 매개변수 기본값은 스크립트의 `DEPTS` 표에 있고, koreport-depart 각 SKILL.md 매개변수 표와 맞춘다. 고친 뒤 `custom/index.html`의 `prompts.js?v=...` 꼬리표를 올린다.

## 공공용 프롬프트 고치기

`public/prompts.js`는 직접 고치지 않는다. `tools/build_public.py`(원본)를 고친 뒤

```bash
python3 tools/build_public.py
```

로 다시 만들고, `public/index.html`의 `prompts.js?v=...` 꼬리표를 올린다. 구성: 시작하기(기본정보·지시 해석·사실 시트) → 쓰는 법 10단계 → 유형별 실전 12 → 교정·결재 대비. 프롬프트마다 작성 원칙을 넣어 스킬 없이도 어떤 AI에서나 작동한다. 공개 사이트이므로 교정 원문·실명·기관 식별정보는 싣지 않는다.

## 통합 검색

사이드바 맨 위(갈래 버튼 바로 아래) 검색창은 기업용·공공용 프롬프트를 함께 찾는다(맞춤형 제외). 색인 `search-index.js`는 `python3 tools/build_search.py`로 만든다. 어느 쪽 프롬프트든 고친 뒤에는 이 스크립트도 다시 돌리고, 두 index.html의 `search-index.js?v=...` 꼬리표를 올린다.
