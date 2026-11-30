# Career Persona Intelligence

취준생의 20대 합성 페르소나와 대기업 공식 직무 인터뷰를 연결해 개인별 직무 탐색을 지원하는 연구용 MVP입니다.

## 제품 흐름

1. NVIDIA Nemotron-Personas-Korea 100만 레코드에서 `age >= 20 AND age <= 29` 조건으로 연령 코호트를 필터링합니다.
2. 직무 관련 필드(occupation, professional_persona, skills_and_expertise, career_goals_and_ambitions 등)만 분석합니다.
3. 직무 관련 문장과 행동 특성을 탐색하고, 검증 가능한 군집으로 정교화합니다.
4. 삼성전자·현대자동차·SK하이닉스·LG전자 등 기업의 공식 직무소개와 직무 인터뷰에서 업무 키워드와 요구 역량을 추출합니다.
5. 개인 설문을 통해 자기보고 페르소나를 구성하고, 기업 직무 요구 역량과 비교해 추천 직무 및 보완 역량을 제시합니다.

## 대시보드

- GitHub Pages: https://ahky900-art.github.io/persona-manufacturing-ai-agent/
- Streamlit: `streamlit run dashboard/app.py`
- Pages 화면과 Streamlit 앱은 동일한 목적의 별도 UI입니다.

## 데이터 처리 원칙

- 기본 데이터셋은 100만 레코드, 26개 필드이며 age는 정수형입니다.
- 20대 필터는 Hugging Face Dataset Viewer의 서버 측 `/filter` endpoint를 사용합니다. 20대 전체 일치 건수와 화면에서 분석하는 표본 수를 구분합니다.
- 기본 표본 추출은 최대 1,000건이며, 전체 20대 레코드를 모두 내려받았다는 뜻이 아닙니다.
- 직무 분석에 필요하지 않은 이름, UUID, 성별, 건강, 소득, 가족, 주거, 상세 주소 등은 사용하지 않습니다.
- Nemotron은 실제 취준생 패널이 아니라 합성 데이터입니다. 실제 지원자 집단의 분포로 일반화하지 않습니다.

## 기업 직무 자료

초기 공식 출처 레지스터:
- 현대자동차 직무소개: https://talent.hyundai.com/team/introduction.hc
- 현대자동차 직무 인터뷰: https://talent.hyundai.com/team/list.hc
- 현대자동차 채용 YouTube: https://www.youtube.com/@recruit_hyundai
- 삼성전자 직무소개: https://www.samsung.com/sec/about-us/careers/job-fields/kr/
- 삼성 커리어스 영상 콘텐츠: https://www.samsungcareers.com/insight/story
- SK하이닉스 직무소개: https://talent.skhynix.com/hub/ko/job/introduce
- LG전자 직무소개: https://www.lge-recruit.com/
- LG전자 채용 YouTube: https://www.youtube.com/@lge-careers
- LG Careers 직무 인터뷰: https://careers.lg.com/detail
- 포스코그룹 채용·직무소개: https://www.poscorecruit.com/index.html
- 한화첨단소재 Job & Interview: https://hwam.co.kr/kr/careers.do
- 한화그룹 Life at Hanwha: https://www.hanwhacorp.co.kr/hanwha/hrmanagement/lifeathanwha.jsp
- 한화생명 직무 인터뷰: https://www.recruit-hanwhalife.com/

확인된 공식 영상 예시:
- 현대자동차그룹 제조AI기술개발: https://www.youtube.com/watch?v=vJXHtfkIMKI
- LG전자 HW R&D: https://www.youtube.com/watch?v=AGHnmTlmTpA
- 한화생명 계리 직무: https://www.youtube.com/watch?v=YxYWhn8gpGA

직무 인터뷰는 원문·URL·기업·직무·추출 키워드·근거 문장·검토 상태를 한 레코드로 관리해야 합니다. YouTube Data API는 검색결과와 제목·설명·채널 메타데이터를 제공하지만 임의 영상의 자막을 자동 다운로드하지 않습니다. 확보한 자막/본문을 Gemini 분석 API에 제공하는 구조입니다.

## Render 환경변수

API 서비스 `persona-career-data-api`:
- `YOUTUBE_API_KEY`: Google Cloud Console에서 YouTube Data API v3 활성화 후 발급
- `GEMINI_API_KEY`: Google AI Studio API 키
- `GEMINI_MODEL`: 기본 `gemini-2.5-flash`
- `CORS_ORIGINS`: `https://ahky900-art.github.io`

API health:
- `/health`
- `/api/youtube/search?company=현대자동차&query=공정기술`
- `POST /api/analyze` (원문/자막을 제공)

API 키는 브라우저나 GitHub 저장소에 넣지 말고 Render 환경변수에만 저장합니다.

## 개인 진단의 한계

개인 설문은 자기보고 기반 직무 탐색 도구입니다. 심리검사, 임상진단, 채용 합격률, 인사평가를 대체하지 않습니다. 직무 적합도 점수는 인터뷰 근거와 직무 전문가 검토를 거쳐 보정해야 하며, 기업의 공식 평가 점수처럼 표현하지 않습니다.

## 실행

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```

## 조사 탭 구조 (2026-11-30)

대시보드는 조사 출처와 최종 통합 분석을 분리합니다.

1. **인터넷 기업 조사**: 기업 공식 직무자료 및 공개 웹 문서
2. **유튜브 기업 조사**: Gemini Work 분석 데이터와 추가 브이로그·직무소개 영상 분석
3. **인스타그램 기업 조사**: Muse 분석 기반 공식 릴스·직무소개 자료
4. **통합 조사**: 출처별 데이터를 직무군(Job Family) 기준으로 필터링·비교하고, 출처별 태스크 커버리지를 확인

### 출처별 원천 데이터
- 인터넷: `task_keywords.csv`, `task_sources.csv`
- 유튜브 기본 분석: `youtube_task_keywords.csv`, `youtube_task_sources.csv`
- 유튜브 추가 분석: `youtube_supplement_task_keywords.csv`, `youtube_supplement_task_sources.csv`
- 인스타그램: `instagram_task_keywords.csv`, `instagram_task_sources.csv`
- 영상·릴스 행동 페르소나 연결: `video_persona_clusters.csv`, `video_task_persona_links.csv`, `supplement_task_persona_links.csv`

### 데이터 해석 원칙
- 원천 탭은 조사 출처를 보존하며, 통합 탭은 직무군 중심으로 비교합니다.
- 직접 명시와 해석·세분화 근거를 구분합니다.
- 태스크-페르소나 연결은 업무 단서에서 도출한 가설이며 심리검사나 통계적으로 검증된 개인 성격 판정이 아닙니다.
- 인스타그램 릴스 7편의 31개 태스크 중 이 파일에 반영된 범위는 20개 태스크입니다. 첨부 분석자료의 31개 집계에는 유튜브 브이로그 4편의 11개 태스크가 함께 포함되어 있으므로, 출처별 집계 시 중복 합산하지 않습니다.
- 통합 화면의 출처별 태스크 수는 수집 데이터의 양을 나타낼 뿐 직무 중요도나 기업 채용 비중을 뜻하지 않습니다.
