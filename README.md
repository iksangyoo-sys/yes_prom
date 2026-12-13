# yes_prom 3분기 정적 사이트 (Agent Store 산출물)

홈에서 **기업용 / 공공용 / 맞춤형** 중 하나를 고른 뒤, 각 갈래 안에서 본편·실전 TIP·프롬프트를 사용한다.

## 트리

```
yes-prom-site/
├── index.html          # 3분기 진입
├── corp/               # 기업용 (기존 본편·실전 TIP, 문구 불변)
│   ├── index.html
│   └── prompts.js      # 원본 yes_prom/prompts.js와 바이트 동일
├── public/             # 공공용 (신규)
│   ├── index.html
│   └── prompts.js      # tools/build_public.py 로 생성
├── custom/             # 맞춤형 (기존 페이지 재배치)
│   ├── index.html
│   └── child-center.html
└── README.md
```

## 원칙

| 갈래 | 내용 | 양식 기본 |
|------|------|-----------|
| 기업용 | 기존 yes_prom 문구 그대로, 경로만 `/corp/` | 가로형 장표 (`/koreport-skill`) |
| 공공용 | `공공기관보고서` MD + goreport-skill 구조로 **신규** | A4 **세로** 개조식 (`/goreport-skill`) |
| 맞춤형 | 기존 custom 페이지 그대로, 경로만 `/custom/` | (페이지별) |

공공용은 기업용 문장·예시를 복사하지 않는다. 소스 매핑은 `../public-md-mapping.md`.

## 로컬에서 보기

정적 파일이므로 아무 HTTP 서버로 루트(`yes-prom-site/`)를 열면 된다.

```bash
python3 -m http.server 8765 --directory /cursor/stores/self/docs/yes-prom-site
# → http://127.0.0.1:8765/
```

## GitHub Pages 동기화

이 트리는 Agent Store 산출물이다. `iksangyoo-sys/yes_prom`에 push·Pages 반영하려면 해당 저장소 **write access**가 필요하다. 접근이 생기면 이 트리를 저장소 루트(또는 `docs/`)에 맞춰 옮기면 된다.

## 딥링크 변경

| 이전 (Pages) | 이후 (이 트리) |
|--------------|----------------|
| `/#/4` (기업 프롬프트) | `/corp/index.html#/4` |
| `/#/page/child-center` | `/custom/index.html#/page/child-center` 또는 `/custom/child-center.html` |
| (없음) | `/public/index.html#/<id>` |

## 공공용 프롬프트 고치기

`public/prompts.js`는 직접 고치지 않는다. `tools/build_public.py`(원본)를 고친 뒤

```bash
python3 tools/build_public.py
```

로 다시 만들고, `public/index.html`의 `prompts.js?v=...` 꼬리표를 올린다. 구성: 시작하기(기본정보·지시 해석·사실 시트) → 쓰는 법 10단계 → 유형별 실전 12 → 교정·결재 대비. 프롬프트마다 작성 원칙을 넣어 스킬 없이도 어떤 AI에서나 작동한다. 공개 사이트이므로 교정 원문·실명·기관 식별정보는 싣지 않는다.
