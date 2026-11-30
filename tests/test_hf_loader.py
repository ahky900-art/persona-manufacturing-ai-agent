import pandas as pd
from persona_engine.hf_loader import sanitize_persona_frame

def test_career_sanitizer_keeps_age_and_job_fields_only():
    frame=pd.DataFrame({"age":[24],"occupation":["공정기술 엔지니어"],
      "professional_persona":["공정 개선과 데이터 분석"],"sex":["여자"],
      "blood_pressure_status":["정상"],"income_bracket":["상"]})
    clean=sanitize_persona_frame(frame)
    assert list(clean.columns)==["age","occupation","professional_persona"]

def test_sanitizer_drops_names_health_and_demographics():
    frame=pd.DataFrame({"age":[22],"first_name":["홍"],"last_name":["길동"],
      "skills_and_expertise":["품질 데이터 분석"],"family_type":["부모 동거"]})
    clean=sanitize_persona_frame(frame)
    assert "age" in clean and "skills_and_expertise" in clean
    assert "first_name" not in clean and "family_type" not in clean
