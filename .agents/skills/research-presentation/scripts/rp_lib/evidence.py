"""Evidence ledger, claim extraction, and claim-to-evidence mapping."""

from __future__ import annotations

import re
from typing import Any

NUMBER_RE = re.compile(
    r"(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>%|mmHg|mg|kg|cm|mm|ms|s|Hz|patients|participants|samples|例|人)?"
)
P_RE = re.compile(r"\b[pP]\s*[=<>]\s*0?\.\d+|\b[pP]\s*<\s*0\.0\d+")
CI_RE = re.compile(
    r"(?:95%\s*CI|CI)\s*[:\[]?\s*(-?\d+(?:\.\d+)?)\s*[-–,to]+\s*(-?\d+(?:\.\d+)?)",
    re.I,
)
N_RE = re.compile(r"\b[nN]\s*=\s*(\d+)")
EFFECT_RE = re.compile(
    r"\b(?:OR|RR|HR|SMD|MD|Cohen'?s d)\s*[=:]?\s*(-?\d+(?:\.\d+)?)",
    re.I,
)
FIG_RE = re.compile(r"\b(?:Figure|Fig\.|图)\s*([0-9]+[A-Za-z]?)", re.I)
TBL_RE = re.compile(r"\b(?:Table|表)\s*([0-9]+[A-Za-z]?)", re.I)
CAUSAL_RE = re.compile(
    r"\b(cause[sd]?|causes|导致|引起|证明了|proves that)\b",
    re.I,
)
CORR_RE = re.compile(r"\b(associat(?:ed|ion)|correlat(?:ed|ion)|相关)\b", re.I)
SENTENCE_RE = re.compile(r"(?<=[。.!?])\s+|\n+")


def _next_id(prefix: str, index: int) -> str:
    """生成固定宽度 ID。

    Args:
        prefix: 前缀。
        index: 从 1 起的序号。

    Returns:
        形如 EVD-001 的标识。
    """
    return f"{prefix}-{index:03d}"


def extract_evidence_ledger(ingest_result: dict) -> dict:
    """从解析结果构建证据台账。

    Args:
        ingest_result: ingest_many 的输出。

    Returns:
        符合 evidence schema 结构的台账。原文定位成功只表示 source_presence，
        不等于独立科学验证。
    """
    sources_out: list[dict] = []
    evidence: list[dict] = []
    claims: list[dict] = []
    mappings: list[dict] = []
    ev_i = 1
    cl_i = 1

    for source in ingest_result.get("sources", []):
        source_id = source.get("source_id") or _next_id("SRC", len(sources_out) + 1)
        sources_out.append(
            {
                "source_id": source_id,
                "path": source.get("path", ""),
                "media_type": source.get("media_type", ""),
                "status": source.get("status", "failed"),
                "pdf_kind": source.get("pdf_kind", "not_pdf"),
                "message": source.get("message", ""),
            }
        )
        text = source.get("text") or ""
        if source.get("status") == "failed":
            continue

        def add_evidence(**kwargs: Any) -> str:
            nonlocal ev_i
            evidence_id = _next_id("EVD", ev_i)
            ev_i += 1
            item = {
                "evidence_id": evidence_id,
                "source_id": source_id,
                "status": "verified",
                "verification_scope": "source_presence",
                **kwargs,
            }
            evidence.append(item)
            return evidence_id

        for match in NUMBER_RE.finditer(text):
            snippet_start = max(0, match.start() - 40)
            snippet = text[snippet_start : match.end() + 40].replace("\n", " ")
            add_evidence(
                kind="numeric",
                text=snippet.strip(),
                value=match.group("value"),
                unit=match.group("unit") or "",
                locator=f"char:{match.start()}",
            )
        for match in P_RE.finditer(text):
            add_evidence(
                kind="p_value",
                text=match.group(0),
                locator=f"char:{match.start()}",
            )
        for match in CI_RE.finditer(text):
            add_evidence(
                kind="confidence_interval",
                text=match.group(0),
                value=[match.group(1), match.group(2)],
                locator=f"char:{match.start()}",
            )
        for match in N_RE.finditer(text):
            add_evidence(
                kind="sample_size",
                text=match.group(0),
                value=match.group(1),
                locator=f"char:{match.start()}",
            )
        for match in EFFECT_RE.finditer(text):
            add_evidence(
                kind="effect_size",
                text=match.group(0),
                value=match.group(1),
                locator=f"char:{match.start()}",
            )
        for match in FIG_RE.finditer(text):
            add_evidence(
                kind="figure_ref",
                text=match.group(0),
                figure_id=f"Figure {match.group(1)}",
                locator=f"char:{match.start()}",
                figure_origin="original_figure",
            )
        for match in TBL_RE.finditer(text):
            add_evidence(
                kind="table_ref",
                text=match.group(0),
                table_id=f"Table {match.group(1)}",
                locator=f"char:{match.start()}",
            )
        for table in source.get("tables") or []:
            add_evidence(
                kind="table",
                text=str(table.get("headers")),
                table_id=table.get("table_id", ""),
                locator=table.get("sheet") or table.get("table_id", ""),
            )
        for image in source.get("images") or []:
            add_evidence(
                kind="figure",
                text=image.get("path") or image.get("figure_id", ""),
                figure_id=image.get("figure_id", ""),
                figure_origin=image.get("origin", "original_figure"),
                locator=image.get("path", ""),
            )

        source_evidence_ids = [
            item["evidence_id"] for item in evidence if item["source_id"] == source_id
        ]
        sentences = [s.strip() for s in SENTENCE_RE.split(text) if s.strip()]
        for sentence in sentences:
            if len(sentence) < 20:
                continue
            if not (
                NUMBER_RE.search(sentence)
                or P_RE.search(sentence)
                or sentence.lower().startswith(("we ", "this study", "本研究", "结果"))
            ):
                continue
            claim_id = _next_id("CLM", cl_i)
            cl_i += 1
            linked = []
            for item in evidence:
                if item["source_id"] != source_id:
                    continue
                token = str(item.get("value") or item.get("text") or "")
                if token and token in sentence:
                    linked.append(item["evidence_id"])
            status = "verified" if linked else "unverified"
            claim_type = "reported_result"
            if CORR_RE.search(sentence) and CAUSAL_RE.search(sentence):
                claim_type = "causal_language_needs_review"
                status = "partially_supported" if linked else "unverified"
            elif CORR_RE.search(sentence):
                claim_type = "association"
            claims.append(
                {
                    "claim_id": claim_id,
                    "text": sentence[:500],
                    "claim_type": claim_type,
                    "status": status,
                    "evidence_ids": linked[:12],
                    "verification_scope": "source_presence" if linked else "unverified",
                }
            )
            mappings.append({"claim_id": claim_id, "evidence_ids": linked[:12]})

        # Keep unused variable from looking accidental in reviews.
        _ = source_evidence_ids

    return {
        "sources": sources_out,
        "evidence": evidence,
        "claims": claims,
        "mappings": mappings,
        "notes": [
            "verified here means the span was located in the supplied source.",
            "Source presence is not independent scientific verification.",
            "Author interpretation is stored as a claim, not converted into fact.",
        ],
    }
