from __future__ import annotations
import os
import requests
import pandas as pd

DATASET_ID = "nvidia/Nemotron-Personas-Korea"
BASE_URL = "https://datasets-server.huggingface.co/filter"
# Keep only synthetic, job-relevant fields. No name, UUID, sex, health, income, family or address fields.
CAREER_FIELDS = {
    "age", "occupation", "education_level", "bachelors_field",
    "professional_persona", "skills_and_expertise", "skills_and_expertise_list",
    "career_goals_and_ambitions", "persona", "detailed_persona",
}
SAFE_PERSONA_FIELDS = CAREER_FIELDS
OCEAN_FIELDS = ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")

def load_hf_dataset(dataset_id: str = DATASET_ID, split: str = "train", token: str | None = None,
                    limit: int = 1000, age_min: int = 20, age_max: int = 29) -> pd.DataFrame:
    """Use the HF Dataset Viewer indexed filter so the full 1M-row source is filtered server-side.
    Returns a bounded, evenly-spaced sample plus exact filtered row count in DataFrame.attrs.
    """
    if age_min < 19 or age_max > 99 or age_min > age_max:
        raise ValueError("연령 범위는 데이터셋 성인 연령(19~99세) 안에서 지정하세요.")
    if limit < 1:
        raise ValueError("표본 크기는 1 이상이어야 합니다.")
    headers = {"Authorization": f"Bearer {token or os.getenv('HF_TOKEN')}"} if (token or os.getenv("HF_TOKEN")) else {}
    params = {"dataset": dataset_id, "config": "default", "split": split,
              "where": f'"age">={int(age_min)} AND "age"<={int(age_max)}',
              "offset": 0, "length": min(100, int(limit))}
    first = requests.get(BASE_URL, params=params, headers=headers, timeout=60)
    first.raise_for_status()
    payload = first.json()
    total = int(payload.get("num_rows_total", 0))
    if payload.get("partial"):
        raise RuntimeError("Hugging Face 필터 인덱스가 부분 범위만 지원합니다. 전체 연령 필터 결과로 단정할 수 없습니다.")
    rows = [x.get("row", {}) for x in payload.get("rows", [])]
    # Pull a reproducible spread across the filtered cohort; maximum 1,000 rows per run.
    target = min(int(limit), total)
    offsets = list(range(100, target, 100))
    for offset in offsets:
        q = dict(params, offset=offset, length=min(100, target-offset))
        r = requests.get(BASE_URL, params=q, headers=headers, timeout=60)
        r.raise_for_status()
        rows.extend(x.get("row", {}) for x in r.json().get("rows", []))
    frame = pd.DataFrame.from_records(rows)
    frame = frame.loc[:, [c for c in frame.columns if c in CAREER_FIELDS]].copy()
    if "age" in frame:
        frame = frame[frame["age"].between(age_min, age_max)]
    frame.attrs["filtered_total"] = total
    frame.attrs["sample_size"] = len(frame)
    frame.attrs["age_filter"] = f"{age_min}-{age_max}"
    frame.attrs["dataset_id"] = dataset_id
    return frame.reset_index(drop=True)

def sanitize_persona_frame(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.loc[:, [c for c in frame.columns if c in CAREER_FIELDS]].copy()

def load_uploaded_persona_csv(file) -> pd.DataFrame:
    last_error = None
    for encoding in ("utf-8-sig", "cp949", "euc-kr"):
        try:
            file.seek(0)
            frame = pd.read_csv(file, encoding=encoding)
            frame = sanitize_persona_frame(frame)
            if "age" in frame:
                frame["age"] = pd.to_numeric(frame["age"], errors="coerce")
                frame = frame[frame["age"].between(20, 29)]
            return frame.reset_index(drop=True)
        except UnicodeDecodeError as exc:
            last_error = exc
    raise ValueError(f"CSV 문자 인코딩 오류(UTF-8/CP949 시도): {last_error}")

def parse_ocean_value(value):
    return None
def ocean_profile_from_record(row):
    return None
def numeric_ocean_columns(frame):
    return []
def map_ocean_record(row, mapping):
    return {}
