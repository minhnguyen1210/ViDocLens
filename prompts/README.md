# Prompt registry

| Prompt | Use | Status |
|---|---|---|
| `student_vqa_v1.txt` | Student image + question (Phase 3–6) | Frozen in every training plan and serving |
| `teacher_vqa_v2.txt` | Phase 2 OpenAI benchmark | Historical (ADR-P5-004), cache replay only |
| `teacher_vqa_v1.txt` | Early draft | Historical, unused |

The local fallback teacher prompts (`raw_single_v1`, image + OCR) are defined in code
(`verify/fallback.py`, `teacher/raw_labels.py`) and bound by the fallback implementation
hash. A changed prompt is a new version. Keep audit/test gold out of prompts and
examples. Model self-reported confidence is not calibrated confidence.
