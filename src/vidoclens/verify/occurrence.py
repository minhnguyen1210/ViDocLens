"""Verifier-only OCR occurrences with digit-group boundaries (ADR-P5-003).

The frozen Phase 4 F1 keeps ``filtering.matching.candidates`` unchanged. This module only
relaxes *which neighbouring whitespace tokens* invalidate a numeric occurrence: a separate
token such as a date before a time no longer blocks support, while a neighbour that could
continue the same number (thousand group, decimal tail, leading digit group, sign or
percent) still does. Text is never edited here and digits are never fuzzy matched.
"""

import re

from vidoclens.filtering.matching import Candidate, normalize

SIGNS = frozenset({"-", "−", "–", "—", "﹣", "－", "+", "＋"})
_LEFT_GROUP = re.compile(r"^[+\-−–]?\d{1,3}([.,]\d{3})*[.,]?$")
_RIGHT_GROUP = re.compile(r"^[.,]?\d{3}([.,]\d{3})*([.,]\d+)?$")
_RIGHT_DECIMAL = re.compile(r"^[.,]\d+$")


def left_breaks_number(neighbor: str, first: str) -> bool:
    if neighbor in SIGNS:
        return True
    starts_numeric = bool(first) and (first[0].isdigit() or first[:1] in {".", ","})
    return starts_numeric and bool(_LEFT_GROUP.match(neighbor))


def right_breaks_number(last: str, neighbor: str) -> bool:
    if neighbor.startswith(("%", "％")):
        return True
    ends_numeric = bool(last) and (last[-1].isdigit() or last[-1] in {".", ","})
    return ends_numeric and bool(_RIGHT_GROUP.match(neighbor) or _RIGHT_DECIMAL.match(neighbor))


def candidates(ocr, *, max_document_tokens, max_span_tokens, max_lines, max_characters):
    rows = sorted(ocr.spans, key=lambda s: (s.reading_order, s.span_id))
    if len({s.span_id for s in rows}) != len(rows):
        raise ValueError("duplicate OCR span IDs")
    tokens = [
        (token, line, s.span_id)
        for line, s in enumerate(rows)
        for token in normalize(s.text_raw).split()
    ]
    if len(tokens) > max_document_tokens:
        raise ValueError("ocr_token_limit")
    output = []
    for start in range(len(tokens)):
        for end in range(start + 1, min(len(tokens), start + max_span_tokens) + 1):
            window = tokens[start:end]
            if window[-1][1] - window[0][1] >= max_lines:
                break
            text = " ".join(t[0] for t in window)
            if len(text) > max_characters:
                break
            left_ok = start == 0 or not left_breaks_number(tokens[start - 1][0], window[0][0])
            right_ok = end == len(tokens) or not right_breaks_number(window[-1][0], tokens[end][0])
            output.append(
                Candidate(
                    text,
                    tuple(dict.fromkeys(t[2] for t in window)),
                    start,
                    end,
                    left_ok and right_ok,
                )
            )
    return tuple(output)
