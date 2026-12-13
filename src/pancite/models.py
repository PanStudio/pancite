"""Provider-independent records. Missing data stays missing."""

from datetime import UTC, datetime
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    PrivateAttr,
    model_validator,
)


def now() -> str:
    return datetime.now(UTC).isoformat()


def nonblank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


# A string that must hold more than whitespace; a blank title would match a blank record.
Text = Annotated[str, AfterValidator(nonblank)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Author(Model):
    name: str
    given: str | None = None
    family: str | None = None
    orcid: str | None = None


class Source(Model):
    provider: str
    record_id: str
    url: str
    retrieved_at: str = Field(default_factory=now)


class Metric(Model):
    provider: str
    count: int = Field(ge=0)
    observed_at: str = Field(default_factory=now)
    scope: str = "provider citation index"


class AccessLocation(Model):
    url: str
    provider: str
    is_open: bool | None = None
    version: str | None = None
    license: str | None = None


class Paper(Model):
    id: str
    title: str
    identifiers: dict[str, str] = Field(default_factory=dict)
    authors: list[Author] = Field(default_factory=list)
    authors_complete: bool = True
    year: int | None = None
    publication_date: str | None = None
    venue: str | None = None
    publisher: str | None = None
    type: str = "other"
    volume: str | None = None
    issue: str | None = None
    pages: str | None = None
    abstract: str | None = None
    abstract_missing_reason: str | None = None
    url: str | None = None
    is_retracted: bool | None = None
    access: list[AccessLocation] = Field(default_factory=list)
    metrics: list[Metric] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    field_sources: dict[str, list[str]] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _no_authors_is_not_complete(self) -> Self:
        # An empty author list is missing data, never a complete list.
        if not self.authors:
            self.authors_complete = False
        return self


class ProviderIssue(Model):
    provider: str
    code: str
    message: str
    retry_after: float | None = None


class SearchResult(Model):
    query: str
    papers: list[Paper]
    providers: list[str]
    issues: list[ProviderIssue] = Field(default_factory=list)
    returned: int
    next_offsets: dict[str, int] = Field(default_factory=dict)
    next_cursors: dict[str, str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    # Serialize without default-valued fields (detail=minimal); not part of the schema.
    _slim: bool = PrivateAttr(default=False)


class Resolution(Model):
    identifier: str
    paper: Paper
    issues: list[ProviderIssue] = Field(default_factory=list)


class CitationResult(Model):
    format: Literal["bibtex", "ris", "csl-json"]
    citation: str
    paper: Paper
    warnings: list[str] = Field(default_factory=list)


class VerificationResult(Model):
    status: Literal["verified", "mismatch", "ambiguous", "not_found", "unavailable"]
    match: Literal["identifier", "metadata"] | None = None
    claim_support: Literal["not_checked"] = "not_checked"
    identifier: str | None = None
    paper: Paper | None = None
    candidates: list[Paper] = Field(default_factory=list)
    differences: list[str] = Field(default_factory=list)
    issues: list[ProviderIssue] = Field(default_factory=list)
    explanation: str


class ProviderInfo(Model):
    id: str
    name: str
    access: str
    description: str
    available: bool
    default: bool
    required_env: list[str]
    capabilities: list[str]
    documentation: str


class ProvidersResult(Model):
    providers: list[ProviderInfo]
    policy: str


class GraphResult(Model):
    identifier: str
    direction: Literal["citations", "references"]
    provider: str
    papers: list[Paper]
    returned: int
    next_offset: int | None = None
    warnings: list[str] = Field(default_factory=list)


class MetricsResult(Model):
    paper: Paper
    metrics: list[Metric]
    issues: list[ProviderIssue] = Field(default_factory=list)
    interpretation: str = (
        "Counts reflect each provider's coverage and observation time. "
        "Do not sum counts across providers or use them alone to assess research quality."
    )


class AccessResult(Model):
    paper: Paper
    locations: list[AccessLocation]
    issues: list[ProviderIssue] = Field(default_factory=list)


class BatchItem(Model):
    identifier: str
    citation: CitationResult | None = None
    error: str | None = None


class BatchResult(Model):
    items: list[BatchItem]
    completed: int
    failed: int


class EnhancementResult(Model):
    bibtex: str
    warnings: list[str]


class ImpactEntry(Model):
    key: Text | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="Caller's label for the entry, such as a BibTeX key; echoed in the result.",
    )
    identifier: Text | None = Field(
        default=None,
        min_length=1,
        max_length=2000,
        description="DOI or namespaced ID (doi:…, arXiv ID, pmid:…, PMC…, s2:…, OpenAlex W…). "
        "Preferred over title.",
    )
    title: Text | None = Field(
        default=None,
        min_length=1,
        max_length=1000,
        description="Title to match when there is no identifier; a match must agree with it.",
    )
    year: int | None = Field(
        default=None,
        ge=1000,
        le=2200,
        description="Publication year; a title match more than one year away is ambiguous.",
    )

    @model_validator(mode="after")
    def require_identity(self) -> Self:
        if not self.identifier and not self.title:
            raise ValueError("Each paper needs an identifier or a title.")
        return self


class ImpactItem(Model):
    key: str | None = None
    status: Literal["matched", "ambiguous", "not_found", "unavailable"]
    provider: str | None = None
    identifier: str | None = None
    title: str | None = None
    year: int | None = None
    citation_count: int | None = Field(default=None, ge=0)
    influential_citation_count: int | None = Field(default=None, ge=0)
    observed_at: str | None = None
    paper: Paper | None = None
    issues: list[ProviderIssue] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ImpactResult(Model):
    items: list[ImpactItem]
    matched: int
    ambiguous: int
    not_found: int
    unavailable: int
    interpretation: str = (
        "Each count is one provider's observation at observed_at. citation_count is the "
        "provider's total; influential_citation_count is Semantic Scholar's own estimate of "
        "citations in which this work strongly shaped the citing paper, and is null from other "
        "providers. Do not sum or compare counts across providers, or use them alone to judge "
        "quality. An ambiguous item carries the closest candidate, not an identity match; "
        "not_found means a provider answered without a record, unavailable that none could answer."
    )
