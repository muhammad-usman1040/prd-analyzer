from typing import Literal

from pydantic import BaseModel, Field


class ReaderInput(BaseModel):
    document_text: str
    unreadable_parts: list[str] = Field(default_factory=list)


class Requirement(BaseModel):
    id: str
    source_location: str
    original_text: str
    cleaned_text: str
    type: Literal["FR", "NFR"]
    nfr_subtype: str | None = None
    moscow: Literal["Must", "Should", "Could", "Won't (this release)", "TBD"]
    moscow_reason: str
    confidence: float = Field(ge=0, le=1)


class ReaderOutput(BaseModel):
    document_meta: dict
    requirements: list[Requirement]
    unreadable_parts: list[str]
    non_requirement_text_summary: str


class Finding(BaseModel):
    requirement_id: str
    defect_type: str
    offending_words: str
    severity: Literal["Critical", "Major", "Minor"]
    reason: str


class QualityChecks(BaseModel):
    clear: bool
    complete: bool
    correct: bool
    consistent: bool
    feasible: bool
    verifiable: bool
    necessary: bool
    atomic: bool
    traceable: bool
    prioritized: bool
    smart: bool
    what_not_how: bool
    exceptions: bool


class RefinedRequirement(BaseModel):
    id: str
    parent_id: str | None = None
    original_text: str
    refined_text: str
    modal: Literal["shall", "should"] | None = None
    moscow: Literal["Must", "Should", "Could", "Won't (this release)", "TBD"]
    type: Literal["FR", "NFR"]
    nfr_subtype: str | None = None
    source_location: str
    tbd_items: list[str]
    clarification_questions: list[str]
    change_reason: str
    quality_checks: QualityChecks


class RefinerOutput(BaseModel):
    findings: list[Finding]
    refined_requirements: list[RefinedRequirement]
    out_of_scope: list[dict]
    design_notes: list[str]
    glossary: list[dict]
    conflicts: list[str]
    missing_requirement_areas: list[str]


class StructureIssue(BaseModel):
    heading: str
    issue: str
    reason: str


class OutlineItem(BaseModel):
    heading: str
    sub_points: list[str] = Field(default_factory=list)
    requirement_ids: list[str] = Field(default_factory=list)


class StructureOutput(BaseModel):
    readable_text: str
    sequence_verdict: Literal["Valid Sequence", "Needs Reordering", "Partially Misordered"]
    summary: str
    structural_issues: list[StructureIssue]
    recommended_heading_sequence: list[str]
    reordered_outline: list[OutlineItem]


class StructureInput(BaseModel):
    source_text: str
    headings: list[dict[str, str]]
    agent_2_requirement_ids: list[str]


class ConsolidatedRequirement(BaseModel):
    id: str
    requirement: str
    modal: Literal["shall", "should"] | None
    moscow: str
    type: Literal["FR", "NFR"]
    source: str
    verification_method: Literal["Test", "Inspection", "Demonstration", "Analysis"]
    tbd: bool


class ChangeLogEntry(BaseModel):
    id: str
    original: str
    final: str
    reason: str


class OpenItem(BaseModel):
    id: str
    item: str
    clarification_question: str


class ConsolidatedOutput(BaseModel):
    title: str
    version: str
    status: str
    date: str
    scope_note: str
    executive_summary: str
    sections: list[dict]
    requirements: list[ConsolidatedRequirement]
    open_items: list[OpenItem]
    change_log: list[ChangeLogEntry]
    traceability: list[dict]
    unresolved_conflicts: list[str]
    readiness_note: str


class ConsolidationInput(BaseModel):
    agent_1: ReaderOutput
    agent_2: RefinerOutput
    agent_3: StructureOutput
