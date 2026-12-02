"""Viketh (071) | Typed Pydantic v2 Schemas for the RAG Research Agent."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator

AUTHOR = "Viketh"


class Finding(BaseModel):
    """A single substantiated finding from PDF documentation or live web research."""

    claim: str = Field(description="Concrete fact or key takeaway discovered during research.")
    source: str = Field(description="Source citation, e.g. 'sample.pdf (Page 2)' or 'https://...'")

    @field_validator("claim", "source")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        cleaned = (v or "").strip()
        if not cleaned:
            raise ValueError("Finding claim and source must not be empty.")
        return cleaned


class ResearchReport(BaseModel):
    """Structured report produced by the Pydantic AI RAG Agent with strict validation."""

    topic: str = Field(description="The original topic or question researched.")
    summary: str = Field(description="Executive summary synthesizing both PDF context and live web findings.")
    key_findings: list[Finding] = Field(description="List of concrete findings with specific citations.")
    pdf_sources_used: list[str] = Field(default_factory=list, description="Pages or sections retrieved from local PDF/documents.")
    web_sources_used: list[str] = Field(default_factory=list, description="External websites or URLs queried.")
    confidence: float = Field(default=0.9, description="Estimated confidence score between 0.0 and 1.0.")
    open_questions: list[str] = Field(default_factory=list, description="Remaining questions or gaps not answered.")
    author: str = Field(default=AUTHOR, description="Author signature for the generated report.")

    @field_validator("confidence")
    @classmethod
    def validate_confidence_range(cls, v: float) -> float:
        """Normalize percentage values (e.g. 85 -> 0.85) and clamp to [0.0, 1.0]."""
        if v > 1.0 and v <= 100.0:
            v = v / 100.0
        return round(max(0.0, min(1.0, float(v))), 3)

    @model_validator(mode="after")
    def deduplicate_sources(self) -> "ResearchReport":
        """Deduplicate citation lists while preserving order."""
        self.pdf_sources_used = list(dict.fromkeys(s.strip() for s in self.pdf_sources_used if s and s.strip()))
        self.web_sources_used = list(dict.fromkeys(s.strip() for s in self.web_sources_used if s and s.strip()))
        self.author = (self.author or AUTHOR).strip() or AUTHOR
        if not self.key_findings:
            self.key_findings = [
                Finding(
                    claim=self.summary or f"Synthesized findings for {self.topic}.",
                    source=self.pdf_sources_used[0] if self.pdf_sources_used else "Local RAG Index",
                )
            ]
        return self

