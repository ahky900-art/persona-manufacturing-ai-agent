from __future__ import annotations
import os
import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Career Persona Data API", version="1.0.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "https://ahky900-art.github.io").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins or ["*"], allow_credentials=False,
                   allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["*"])

# Official channel IDs verified from the companies' own recruiting channel pages.
OFFICIAL_CHANNELS = {
    "현대자동차": {"UCCxVmFzaBqtuYJjYPdJPhxQ"},
    "LG전자": {"UCb5R_dij33nJMLYywWU7YRg"},
}
YOUTUBE_API = "https://www.googleapis.com/youtube/v3/search"

@app.get("/health")
def health():
    return {"status": "ok", "service": "career-persona-data-api",
            "youtube_configured": bool(os.getenv("YOUTUBE_API_KEY")),
            "gemini_configured": bool(os.getenv("GEMINI_API_KEY"))}

@app.get("/api/youtube/search")
def youtube_search(company: str = Query(..., min_length=2, max_length=40),
                   query: str = Query(..., min_length=2, max_length=80)):
    key = os.getenv("YOUTUBE_API_KEY")
    if not key:
        raise HTTPException(status_code=503, detail="Render 환경변수 YOUTUBE_API_KEY가 설정되지 않았습니다.")
    params = {"key": key, "part": "snippet", "type": "video", "maxResults": 10,
              "q": f"{company} {query} 직무 인터뷰 채용", "regionCode": "KR", "relevanceLanguage": "ko"}
    try:
        r = requests.get(YOUTUBE_API, params=params, timeout=20)
        r.raise_for_status()
        data = r.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"YouTube Data API 요청 실패: {exc}") from exc
    allowed = OFFICIAL_CHANNELS.get(company, set())
    items = []
    for item in data.get("items", []):
        sn = item.get("snippet", {})
        channel_id = sn.get("channelId", "")
        items.append({
            "videoId": item.get("id", {}).get("videoId", ""),
            "title": sn.get("title", ""),
            "description": (sn.get("description", "") or "")[:1200],
            "channelTitle": sn.get("channelTitle", ""),
            "channelId": channel_id,
            "publishedAt": sn.get("publishedAt", ""),
            "official_channel_verified": channel_id in allowed,
        })
    return {"company": company, "query": query, "items": items,
            "note": "공식 채널 확인 여부는 채널 ID allowlist 기준입니다. 그 외 채널은 원문 확인 후 수동 승인하세요."}

class AnalyzeRequest(BaseModel):
    company: str = Field(min_length=1, max_length=80)
    job: str = Field(default="", max_length=100)
    text: str = Field(min_length=80, max_length=30000)

@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise HTTPException(status_code=503, detail="Render 환경변수 GEMINI_API_KEY가 설정되지 않았습니다.")
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    prompt = f"""너는 대기업 직무 인터뷰를 근거 중심으로 분석하는 직무 온톨로지 분석가다.
회사: {req.company}
직무: {req.job or '미지정'}
아래 제공된 원문만 근거로 한국어로 분석하라. 추측한 역량은 '추론'이라고 표시하고, 원문에 없는 내용을 사실처럼 추가하지 마라.
1) 실제 업무활동(동사 중심)
2) 반복 핵심 키워드
3) 요구 역량(기술/인지/협업/실행으로 구분)
4) 업무 상황과 산출물
5) 페르소나 연결 후보(관찰 가능한 행동 특성으로 표현)
6) 취준생 면접 질문 5개
7) 각 항목의 근거가 된 원문 짧은 구절
원문:
{req.text}
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        r = requests.post(url, params={"key": key},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1800}},
            timeout=65)
        r.raise_for_status()
        data = r.json()
        answer = data["candidates"][0]["content"]["parts"][0]["text"]
        return {"analysis": answer, "model": model, "source_basis": "user-provided interview text"}
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Gemini API 요청 실패: {exc}") from exc
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(status_code=502, detail="Gemini 응답 형식을 해석하지 못했습니다.") from exc
