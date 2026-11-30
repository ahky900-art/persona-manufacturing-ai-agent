"""Review helpers for evidence-backed company/job ontology extraction."""
def review_job_evidence(company: str, role: str, source_url: str, quote: str, extracted: dict) -> dict:
    required = bool(company and role and source_url.startswith("https://") and quote.strip())
    return {"company":company,"role":role,"source_url":source_url,"quote":quote,
            "extracted":extracted,"review_status":"needs_human_review" if required else "incomplete",
            "review_checks":["원문 출처가 기업 공식 채널인지 확인","키워드가 실제 인용문에서 도출됐는지 확인",
                             "업무활동과 역량을 분리","기업 공식 평가점수로 오인되지 않는지 확인"]}
