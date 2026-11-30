from persona_engine.classifier import classify_persona_record

def test_career_keywords_are_explainable():
    result=classify_persona_record({"occupation":"생산기술 엔지니어","skills_and_expertise":"공정 개선과 데이터 분석"})
    assert result["primary"] in {"process_production","data_ai"}
    assert result["method"]=="weighted_keyword_evidence"
    assert result["ranked"][0]["evidence"]

def test_unknown_text_stays_unclassified():
    result=classify_persona_record({"persona":"취미로 산책과 음악 감상을 즐김"})
    assert result["primary"]=="unclassified"
