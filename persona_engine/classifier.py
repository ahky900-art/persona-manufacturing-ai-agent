from __future__ import annotations
from typing import Any
from persona_engine.role_taxonomy import ROLE_DEFINITIONS, FIELD_WEIGHTS

def classify_persona_record(row: dict[str, Any]) -> dict[str, Any]:
    """Explainable keyword-based career-context tagging; not a psychometric or hiring test."""
    scores={role:0 for role in ROLE_DEFINITIONS}
    evidence={role:[] for role in ROLE_DEFINITIONS}
    for field,weight in FIELD_WEIGHTS.items():
        value=row.get(field,"")
        if value is None: continue
        if isinstance(value,(list,tuple,set)): value=" ".join(map(str,value))
        text=str(value).lower()
        for role,definition in ROLE_DEFINITIONS.items():
            for keyword in definition["keywords"]:
                if keyword.lower() in text:
                    scores[role]+=weight
                    evidence[role].append({"field":field,"keyword":keyword,"weight":weight})
    ranked=sorted((k for k,v in scores.items() if v>0),key=lambda k:scores[k],reverse=True)
    total=sum(scores.values())
    return {"primary":ranked[0] if ranked else "unclassified",
            "ranked":[{"role":k,"label":ROLE_DEFINITIONS[k]["label"],"score":scores[k],
                       "share":round(scores[k]/total,3) if total else 0,
                       "focus":ROLE_DEFINITIONS[k]["focus"],"evidence":evidence[k]} for k in ranked],
            "scores":scores,"evidence":evidence,"method":"weighted_keyword_evidence"}
