"""Grounded language for visual evidence, deliberately separate from identity claims."""
from heritage_ai.rag.knowledge import load_knowledge


def visual_explanation(result: dict, language: str = "en") -> dict:
    artifacts, _ = load_knowledge()
    candidates = result.get("candidates", [])
    references = result.get("similar", [])
    if candidates:
        first = candidates[0]
        name = artifacts[first["artifact_id"]].name_ar if language == "ar" else first["name"]
        text = ((f"رصد النموذج منطقة تشبه فئة {name}. "
                 "هذه نتيجة مرشحة وليست إثباتًا لهوية القطعة.") if language == "ar"
                else (f"The detector found a region resembling {name}. "
                      "This is a candidate class, not a confirmed identity."))
    elif references:
        text = ("لم يجد الكاشف فئة مطابقة بثقة كافية. الصور المعروضة متشابهة بصريًا فقط؛ "
                "لا يمكن تحديد هوية أو مادة أو قراءة نقش من هذا التشابه." if language == "ar" else
                "The detector found no class above its threshold. Reference photos have "
                "visual resemblance only; identity, material and inscriptions remain unknown.")
    else:
        text = (("الأدلة البصرية غير كافية لتحديد القطعة. "
                 "يمكن استكشاف المجموعة يدويًا.") if language == "ar"
                else ("Visual evidence is insufficient to identify the artifact. "
                      "Browse the catalog."))
    return {"text": text, "verified_fact_count": sum(len(c.get("facts", [])) for c in candidates),
            "identity_confirmed": False}
