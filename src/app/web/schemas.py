"""The JSON API's contract: every request body and every response shape.

Responses are declared, not whatever a query happens to return: a column added to a table is
published only when it is added here. The OpenAPI document (/api/openapi.json) is generated from
these models (`python -m app.cli openapi` writes it to a file), and tests/test_api_contract.py
checks the mobile app's types against it, so the three cannot drift apart unnoticed.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app import services

VolunteerStatus = Literal["draft", "screening", "info_requested", "active", "declined", "suspended"]
SubmissionState = Literal[
    "draft",
    "submitted",
    "changes_requested",
    "rejected",
    "approved",
    "published",
    "completed",
    "withdrawn",
]
PlacementState = Literal[
    "eligible",
    "onboarding",
    "team",
    "suspended",
    "declined",
    "lapsed",
    "removed",
    "left",
    "completed",
]
SkillState = Literal["none", "has", "offers", "exclude"]
CauseStance = Literal["neutral", "prefer", "exclude"]
Answer = Literal["yes", "no"]
# The one scale for a skill and for an engagement: 1 needs support, 2 works independently,
# 3 can guide others, 4 could lead a project (app.services.engagements.LEVELS).
Level = Literal[1, 2, 3, 4]


# ------------------------------------------------------------------ request bodies
class SignIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=256)


class SignUp(SignIn):
    display_name: str = Field(max_length=60)


class ActiveOrg(BaseModel):
    org_id: str = Field(max_length=64)


class ProfileIn(BaseModel):
    display_name: str = Field(max_length=60)
    version: int
    skills: dict[str, str] = Field(max_length=200)  # skill_id -> none|has|offers|exclude
    # skill_id -> 1..4, for skills I have. Left out: my levels stay as they are.
    levels: dict[str, Level] | None = Field(default=None, max_length=200)
    # Skills I want to get better at. Left out: they stay as they are.
    learning: list[str] | None = Field(default=None, max_length=200)
    causes: dict[str, str] = Field(max_length=50)  # cause_id -> neutral|prefer|exclude


class DraftIn(BaseModel):
    title: str = Field(max_length=200)
    summary: str = Field(max_length=4000)
    cause_id: str = Field(max_length=64)
    required: list[str] = Field(max_length=50)
    optional: list[str] = Field(default=[], max_length=50)

    def draft(self) -> services.Draft:
        return services.Draft(self.title, self.summary, self.cause_id, self.required, self.optional)


class SubmissionIn(DraftIn):
    org_id: str = Field(max_length=64)


class RevisionIn(DraftIn):
    version: int


class DraftSaveIn(DraftIn):
    """A draft suggestion: only the title and the organisation are needed until it is submitted."""

    org_id: str = Field(max_length=64)
    summary: str = Field(default="", max_length=4000)
    cause_id: str = Field(default="", max_length=64)
    required: list[str] = Field(default=[], max_length=50)


class DraftUpdateIn(DraftSaveIn):
    version: int


class VersionIn(BaseModel):
    version: int


class DecisionIn(BaseModel):
    action: Literal["changes_requested", "rejected", "approved"]
    reason: str = Field(max_length=2000)
    private_note: str = Field(default="", max_length=4000)
    revision: int
    version: int


class ReasonIn(BaseModel):
    reason: str = Field(max_length=2000)


class WithdrawIn(ReasonIn):
    version: int


class LeadIn(BaseModel):
    user_id: str = Field(max_length=64)


class AnswerIn(BaseModel):
    answer: Answer
    version: int
    # Lead side only: an optional reason, kept on record and shown to the volunteer when an
    # invitation is withdrawn.
    reason: str = Field(default="", max_length=1000)


class VetIn(BaseModel):
    action: Literal["approve", "request_info", "decline", "suspend", "reinstate"]
    note: str = Field(default="", max_length=2000)
    private_note: str = Field(default="", max_length=4000)
    version: int


class OrganisationIn(BaseModel):
    key: str = Field(max_length=64)
    name: str = Field(max_length=120)
    description: str = Field(default="", max_length=1000)


# ------------------------------------------------------------------ auth + me
class Token(BaseModel):
    token: str


class SignedUp(Token):
    user_id: str


class UserRef(BaseModel):
    id: str
    display_name: str


class Organisation(BaseModel):
    id: str
    key: str
    name: str
    description: str
    opted_in: bool
    reviewer: bool
    team_coordinator: bool
    org_admin: bool


class Me(BaseModel):
    user: UserRef
    status: VolunteerStatus
    status_label: str
    system_roles: list[str]
    organisations: list[Organisation]
    active_org_id: str | None
    unread_notifications: int


class ActiveOrgOut(BaseModel):
    active_org_id: str


class ProfileSkill(BaseModel):
    id: str
    name: str
    category: str
    state: SkillState
    level: Level | None = None  # how far I say I can go with it
    wants_to_learn: bool = False


class SkillGroup(BaseModel):
    category: str
    skills: list[ProfileSkill]


class ProfileCause(BaseModel):
    id: str
    name: str
    stance: CauseStance


class ProfileProject(BaseModel):
    id: str
    title: str
    organisation: str
    org_id: str
    relation: Literal["suggested", "matched"]
    state: SubmissionState
    state_label: str
    detail: str | None


class ProfileProjects(BaseModel):
    active: list[ProfileProject]
    past: list[ProfileProject]
    matches_withheld: str | None


class Profile(BaseModel):
    display_name: str
    version: int
    skills: list[ProfileSkill]
    skill_groups: list[SkillGroup]  # the same skills, grouped by category in catalogue order
    skill_states: dict[SkillState, str]  # state -> label, in display order
    cause_stances: dict[CauseStance, str]
    causes: list[ProfileCause]
    projects: ProfileProjects
    levels: dict[str, str] = {}  # level -> label, in order
    status: VolunteerStatus
    status_label: str
    can_submit_for_vetting: bool


class StatusOut(BaseModel):
    status: VolunteerStatus


class Notification(BaseModel):
    id: int
    kind: str
    message: str
    link: str
    created_at: str
    read_at: str | None


class ReadOut(BaseModel):
    read: int


# ------------------------------------------------------------------ organisations
class MembershipOut(BaseModel):
    opted_in: bool


class Match(BaseModel):
    project: str
    title: str
    organisation: str
    cause: str
    preferred_cause: bool
    matched_skills: list[str]
    optional_skills: list[str]
    remaining_skills: list[str]
    # Where I stand on this project, once it is more than a match: invited, team, declined,
    # left or removed. None while I am only a candidate.
    placement: str | None = None
    placement_label: str | None = None


class Exclusion(BaseModel):
    project: str
    title: str
    reasons: list[str]


class Matches(BaseModel):
    withheld: str | None
    matches: list[Match]
    excluded: list[Exclusion]


class Project(BaseModel):
    project: str
    title: str
    summary: str
    cause: str
    required_skills: list[str]
    optional_skills: list[str]


class LearningOpportunity(BaseModel):
    """A project in one of my organisations that uses a skill I want to learn."""

    org_id: str
    organisation: str
    project: str
    title: str
    skill: str
    mentors: int  # people on its team who say they can guide others in the skill
    on_team: bool


class Opportunity(BaseModel):
    """An organisation I have not joined that needs a skill I offer. Never a person."""

    org_id: str
    organisation: str
    skill: str
    cause: str
    preferred_cause: bool
    projects: int  # how many of its projects need the skill and have nobody covering it


class Needed(BaseModel):
    withheld: str | None
    opportunities: list[Opportunity]


class CandidateExperience(BaseModel):
    """Earlier work on causes of the same theme. Counts and a band only: never which
    organisation or project. `elsewhere` is non-zero only if the volunteer shares it."""

    theme: str
    engagements: int
    same_cause: int
    elsewhere: int
    led: int
    best_readiness: Level | None
    best_readiness_label: str | None
    summary: str


class CoverageCandidate(BaseModel):
    volunteer: str
    name: str
    preferred_cause: bool
    status: str  # candidate, invited, declined, left, removed or lapsed
    status_label: str
    experience: CandidateExperience | None = None


class SkillLevel(BaseModel):
    id: str
    name: str
    level: Level
    level_label: str


class Engagement(BaseModel):
    """One spell on a project's team, as the volunteer themselves sees it."""

    id: str
    project_id: str
    title: str
    org_id: str
    org_name: str
    role: Literal["contributor", "lead"]
    role_label: str
    started_at: str
    ended_at: str | None
    outcome: Literal["completed", "left", "removed", "withdrawn"] | None
    outcome_label: str
    readiness: Level | None
    readiness_label: str | None
    rated_by_name: str | None
    rated_at: str | None
    note_for_volunteer: str
    skills: list[SkillLevel]


class HistorySharing(BaseModel):
    org_id: str
    org_name: str
    share_history: bool


class History(BaseModel):
    engagements: list[Engagement]
    sharing: list[HistorySharing]
    levels: dict[str, str]


class SharingIn(BaseModel):
    share: bool


class SharingOut(BaseModel):
    share_history: bool


class TeamEngagement(Engagement):
    """The same, as the project's lead side sees it."""

    volunteer_id: str
    display_name: str
    private_note: str
    can_rate: bool


class SkillRef(BaseModel):
    id: str
    name: str


class CompletedProject(BaseModel):
    id: str
    title: str
    completed_at: str
    skills: list[SkillRef]
    engagements: list[TeamEngagement]


class RatingIn(BaseModel):
    readiness: Level
    skills: dict[str, Level] = Field(default={}, max_length=50)
    note: str = Field(default="", max_length=2000)
    private_note: str = Field(default="", max_length=2000)


class RatedOut(BaseModel):
    readiness: Level


class CoverageClose(BaseModel):
    """A volunteer who lacks the skill but offers one adjacent to it in the skills ontology.
    Not a candidate: they cannot be invited on the strength of it."""

    volunteer: str
    name: str
    via: list[str]  # names of the adjacent skills they offer
    wants_to_learn: bool = False  # they have said they want to learn the missing skill


class CoverageSkill(BaseModel):
    skill: str
    team: list[str]  # display names of team members who cover this skill
    candidates: list[CoverageCandidate]  # everyone else who could
    close: list[CoverageClose] = []


class CoverageProject(BaseModel):
    project: str
    title: str
    gaps: list[str]  # required skills no candidate can cover
    team_gaps: list[str]  # required skills nobody on the team covers yet
    per_skill: list[CoverageSkill]


class Coverage(BaseModel):
    withheld: str | None
    projects: list[CoverageProject]


class OrgVolunteer(BaseModel):
    id: str
    display_name: str
    status: VolunteerStatus
    joined_at: str
    offers: list[str]
    teams: int


class RemovedOut(BaseModel):
    removed: bool


# ------------------------------------------------------------------ project onboarding
class SubmissionSummary(BaseModel):
    id: str
    title: str
    state: SubmissionState
    state_label: str
    org_name: str
    current_revision: int
    updated_at: str


class SubmissionCreated(BaseModel):
    id: str
    state: SubmissionState


class SubmissionStateOut(BaseModel):
    state: SubmissionState


class Revision(BaseModel):
    revision: int
    title: str
    summary: str
    cause_id: str | None  # None only while the suggestion is a draft
    created_at: str
    required: list[str]
    optional: list[str]


class Review(BaseModel):
    revision: int
    action: str
    reason_for_author: str
    private_note: str  # empty unless the caller reviews for the organisation
    created_at: str
    reviewer_name: str


class Submission(BaseModel):
    id: str
    org_id: str
    org_name: str
    author_id: str
    author_name: str
    lead_id: str | None
    state: SubmissionState
    current_revision: int
    version: int
    approved_revision: int | None
    approved_at: str | None
    approved_by_name: str | None
    published_at: str | None
    withdrawn_at: str | None
    created_at: str
    updated_at: str
    current: Revision
    reviews: list[Review]
    is_author: bool
    is_reviewer: bool
    can_edit: bool  # the author's own draft
    can_review: bool
    can_revise: bool
    can_withdraw: bool


class QueueItem(BaseModel):
    id: str
    title: str
    state: SubmissionState
    current_revision: int
    updated_at: str
    author_id: str
    author_name: str


class LeadOut(BaseModel):
    lead_id: str


# ------------------------------------------------------------------ placements
class _Placement(BaseModel):
    project_id: str
    volunteer_id: str
    state: PlacementState
    state_label: str
    volunteer_said: Answer | None
    lead_said: Answer | None
    matched_skills: list[str]
    optional_skills: list[str]
    preferred: bool  # the volunteer prefers the project's cause
    status: str  # `state`, with `eligible` split into candidate and invited
    invited_at: str | None
    version: int
    created_at: str
    updated_at: str


class MyPlacement(_Placement):
    """One of my own offers or teams."""

    title: str
    org_id: str
    org_name: str


class ProjectPlacement(_Placement):
    """A candidate or team member, as the project lead sees them (no contact details).
    Candidates are listed in ranked order."""

    display_name: str
    decided_by: str | None  # who gave the lead-side answer: the lead or an org admin
    lead_said_at: str | None
    lead_note: str
    # Still going through the project's onboarding: the steps they have left (0: ready to be
    # accepted onto the team). Null in every other state.
    steps_left: int | None
    is_lead: bool  # this is the project's lead, who is on the team automatically
    can_decide: bool  # false on my own row: someone else decides on my place


class PlacementStateOut(BaseModel):
    state: PlacementState


# ------------------------------------------------------------------ moderation
class VettingQueueItem(BaseModel):
    id: str
    display_name: str
    status: VolunteerStatus
    status_version: int
    created_at: str
    skills_offered: int


class VettingEvent(BaseModel):
    from_status: VolunteerStatus
    to_status: VolunteerStatus
    note_for_volunteer: str
    private_note: str
    created_at: str
    actor: str


class VettingRecord(BaseModel):
    id: str
    display_name: str
    email: str | None = None  # present for system admins only; omitted for moderators
    status: VolunteerStatus
    status_version: int
    created_at: str
    vetted_at: str | None
    skills: dict[str, SkillState]
    causes: dict[str, CauseStance]
    organisations: list[str]
    history: list[VettingEvent]


# ------------------------------------------------------------------ system admin
class OrgRole(BaseModel):
    org_id: str
    org: str
    role: Literal["org_admin", "reviewer", "team_coordinator"]


class AdminUser(BaseModel):
    id: str
    display_name: str
    email: str
    status: VolunteerStatus
    created_at: str
    system_roles: list[str]
    org_roles: list[OrgRole]


class OrgUser(BaseModel):
    """An account as its organisation's admins see it: the roles are that organisation's."""

    id: str
    display_name: str
    email: str
    status: VolunteerStatus
    created_at: str
    volunteer: bool  # currently opted in to the organisation
    roles: list[str]


class Granted(BaseModel):
    granted: str


class Revoked(BaseModel):
    revoked: str


class Created(BaseModel):
    id: str


class OutboxItem(BaseModel):
    id: int
    kind: str
    entity_id: str
    attempts: int
    last_error: str | None
    created_at: str
    next_attempt_at: str


class ProjectionStatus(BaseModel):
    pending: int
    failed: int
    items: list[OutboxItem]


class Replayed(BaseModel):
    done: int
    failed: int


class LabelCount(BaseModel):
    label: str
    nodes: int


class RelationshipCount(BaseModel):
    type: str
    relationships: int


class Inspection(BaseModel):
    organisation: str
    project: str
    cause: str
    skill: str
    eligible_volunteers: list[str]


class GraphOverview(BaseModel):
    labels: list[LabelCount]
    relationships: list[RelationshipCount]
    inspect: list[Inspection]


class GraphNode(BaseModel):
    key: str  # label and id together: an id is unique within its label only
    label: str
    id: str
    caption: str
    props: dict[str, Any]


class GraphEdge(BaseModel):
    source: str  # a GraphNode.key
    target: str
    type: str
    props: dict[str, Any]


class GraphModelEdge(BaseModel):
    source: str  # a label
    target: str
    type: str
    relationships: int


class GraphView(BaseModel):
    """What the admin console draws. `model` is always the whole graph (or, for an organisation's
    admins, the whole of its part); `nodes` and `edges` are the labels in `shown` only, and empty
    with `too_large` set when they pass `max_rows`."""

    labels: list[LabelCount]
    model: list[GraphModelEdge]
    shown: list[str]
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    too_large: bool
    max_rows: int
