# Roles and onboarding

Who can do what, and the workflows a volunteer and a project go through. The
[solution architecture](solution-architecture.md) has the state diagrams and the permission
matrix; the [demo guide](demo-guide.md) lists an account in every state described here.

## Roles

| Role | Scope | Can |
|---|---|---|
| System `admin` | everything | everything below, in every organisation; grant and revoke all roles, system roles included; create organisations; projection health and replay; the whole graph; the whole audit trail (sign-ins included); see every account's email |
| System `moderator` | all volunteers | the screening queue: approve, request more information, decline, suspend, reinstate (never their own account) |
| `org_admin` | one organisation | what a system admin can do, held to that organisation: review its project suggestions; withdraw projects and assign project leads; list and remove its volunteers; everything a project lead can do, for any of its projects; edit its onboarding workflow (steps and email templates) and confirm volunteers' steps; grant and revoke its three roles; see the accounts of its volunteers and role holders, with their emails; its part of the graph; its part of the audit trail, with the checks and the audit assistant |
| `reviewer` | one organisation | review its project suggestions and see coverage; withdraw active projects |
| `team_coordinator` | one organisation | assign project leads; everything a project lead can do, for any of its projects (invite, accept, suspend, remove); list its volunteers. No reviewing, and no removing volunteers from the organisation |
| Project lead | one project (the author by default; team coordinators and org admins assign it) | invite or pass over candidates; run the project's own team onboarding and confirm its steps; accept volunteers onto the team; suspend, reinstate or remove team members; mark the project completed and rate how each engagement went |
| Volunteer | themselves | profile, joining organisations, submitting for vetting, answering invitations, leaving teams, suggesting projects once active (as a private draft first, if they wish), choosing which organisations may see a summary of their history |

Roles come only from the seed, a system admin (API or console), an org admin for the roles of
their own organisation, or `python -m app.cli grant-reviewer`. Signup never grants a role. Every
check happens on the server, against the organisation or project named in the request. An org
admin holds the reviewer and team coordinator roles of their organisation without a separate
grant; a reviewer is not a team coordinator, and a team coordinator is not a reviewer.

### What an org admin shares with a system admin

An org admin has a system admin's access, with one restriction: it stops at their own
organisation. In the admin console they have the same *Users and roles*, *Audit* and *Graph*
sections, each with a *Scope* that offers only the organisations they administer; over the API
the same routes sit under `/admin/orgs/{org}/…`.

| A system admin | An org admin, in their organisation |
|---|---|
| lists every account, with emails and all roles (`GET /admin/users`) | lists its opted-in volunteers and role holders, with emails and the roles they hold in it (`GET /admin/orgs/{org}/users`) |
| grants and revokes every role | grants and revokes `org_admin`, `reviewer` and `team_coordinator` for it (`PUT/DELETE /admin/orgs/{org}/roles/{user}/{role}`); cannot remove their own `org_admin` role, as a system admin cannot remove their own |
| reads the whole audit trail, role snapshot, usage and checks | reads the rows filed under it: its role changes, requests to its routes (refusals included) and assistant runs about it (`/admin/orgs/{org}/audit/*`) |
| asks the audit assistant about the system | asks it about the organisation (`POST /agents/audit` with `org_id`) |
| sees the whole graph, as counts and as a drawing | sees the organisation, its projects, onboarding steps, current volunteers and the engagements on its projects, with the shared catalogue of skills and causes (`/admin/orgs/{org}/graph`, `/graph/view`). Nothing that joins a volunteer to another organisation is in it |

What has no organisation stays with system admins: system roles, creating organisations, the
projection (its health and replay), sign-in events, and the list of every account. Vetting is
done once for the whole network, so it stays with moderators and system admins.

## Volunteer onboarding

### Step 1: vetting

A volunteer fills in the profile form, then *Submit for vetting* moves them from `draft` to
`screening`, and moderators are notified. A moderator then sets one of: `active`,
`info_requested` (the volunteer adds detail and resubmits), `declined`, or later `suspended`
(which can be reinstated). Only `active` volunteers get `VOLUNTEERS_WITH` edges in Relate, so
the graph itself makes sure no one is matched before they have been vetted.

### Step 2: from candidate to team

Once a volunteer is active, the projector asks Relate after each graph update which volunteers
match which active projects (the same matching query as everywhere else). Each new pair is a
candidate, shown to the project lead in ranked order: preferred cause, then required skills
covered, then optional skills. The volunteer is not told yet.

The lead (or a team coordinator or org admin of the organisation, whose answer counts the same)
invites the candidates they want, and each invited volunteer is notified. When the volunteer
says yes they are on the team, and Relate records an `ON_TEAM` edge. If the project has its own
team onboarding switched on, they start its steps first (see below). A no from either side
declines the pair, and the lead side can reopen it later. A candidate who stops matching lapses,
and comes back if they match again.

A few rules keep this honest:

- The project lead is on their own team automatically; nobody else decides on their own place.
- A volunteer who is suspended, or who leaves or is removed from the organisation, comes off its
  teams and loses any open invitation. A lead in that position loses the lead's powers, and the
  organisation's team coordinators and org admins are told.
- An invitation left unanswered gets one reminder (`INVITATION_REMINDER_DAYS`, default 7) and
  then closes (`INVITATION_EXPIRY_DAYS`, default 14), returning the volunteer to the candidate
  list.
- Every change is kept in `placement_events` with who made it.
- The coverage page counts a required skill as covered only once someone who offers it is on the
  team.

### After the project: history and ratings

Each spell on a team is recorded as an engagement. When the lead side marks a project
*completed*, it stops matching and stays in the graph as history. The lead side can then rate
how each engagement went, on the same four-level scale volunteers use for their own skills
(needs support, works independently, can guide others, could lead a project), and say which
skills they saw demonstrated.

A volunteer sees every rating about them, who gave it and the note written for them. Nobody
rates their own work. An organisation always sees its own record; a summary of work elsewhere
(counts and the best rating, never which organisation or project) is shown to another
organisation only while the volunteer has switched history sharing on for it. Sharing is off by
default.

## Each organisation's own onboarding

Vetting is done once, for the whole network. On top of it, every organisation has its own
workflow for the volunteers who join it: ordered steps, each ticked off either by the volunteer
or by one of the organisation's admins, and each optionally announced by an email. Org admins
edit all of it in the admin console's *Onboarding* section: the steps and their order, the email
templates, and the switch that turns the workflow on. The same section shows where each
volunteer is and which emails went out. A new organisation starts with a two-step starter
workflow, switched off.

- Switching a workflow on applies to volunteers who join from then on. Current members are not
  enrolled. Leaving, or being removed, cancels an unfinished run; joining again starts a new one.
- A volunteer sees their steps on the web app's *Onboarding* page (and at `GET /me/onboarding`)
  and is notified in-app at each one. Steps are taken in order.
- A template is plain text with placeholders from a fixed list (`{{ volunteer_name }}`,
  `{{ organisation_name }}`, `{{ project_title }}`, `{{ step_title }}`, `{{ step_description }}`,
  `{{ steps_done }}`, `{{ steps_total }}`, `{{ onboarding_url }}`). Anything else in curly
  brackets is refused when the template is saved, so a template cannot reach other data.
  *Preview* fills it with sample values and *Send a test to me* queues it to the admin's own
  address.
- Emails are written to an outbox in SQLite in the same transaction as the step they announce,
  and the web app sends them over SMTP (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`,
  `SMTP_PASSWORD`, `SMTP_STARTTLS`, `EMAIL_FROM`, `PUBLIC_URL`), retrying a failure five times
  with a growing delay. In the Compose stack the SMTP server is the `mail` sidecar
  ([Mailpit](https://mailpit.axllent.org/)), which catches every message and delivers none: read
  them at <http://localhost:8025>. Any SMTP relay can take its place. With no `SMTP_HOST`
  (`uv run task web`) nothing is sent and the console shows the messages as not sent.
- The list of sent emails names recipients; addresses are read only when a message is sent. (An
  org admin sees the addresses of their organisation's people in *Users and roles*.)
- The workflow is held in Relate as well as SQLite: each step is an `(:OnboardingStep)` node
  owned by its organisation and chained with `NEXT_STEP`, `onboarding_enabled` on the
  organisation says whether it is switched on, and a volunteer's place is an `AT_STEP` edge plus
  one `COMPLETED_STEP` edge per finished step. It is projected through the same outbox as
  everything else. Email templates and addresses stay in SQLite.
- The onboarding assistant follows the workflow from the graph. It tells a volunteer what an
  organisation asks of new joiners, which step they have reached and who completes it, and it
  can tick off a step that is theirs, after approval. It cannot skip ahead or confirm a step
  that belongs to the organisation: the tool checks the graph and the service checks again.
- The workflow does not decide who is matched: the matching query is unchanged.

In the demo, InterLinkRCT's workflow is switched on, with volunteers at each stage of it; the
other two organisations' workflows are switched off.

## Each project's own team onboarding

A project can have the same kind of workflow for the volunteers joining its team: ordered steps,
each ticked off by the volunteer or confirmed by the lead side, each optionally announced by an
email. With it switched on, an invited volunteer who says yes starts the steps instead of
joining at once. When the steps are done the lead side *accepts* them onto the team, and only
then does Relate record `ON_TEAM`. With it switched off (every project starts that way) saying
yes still joins the team directly.

The lead side is the project's lead and the organisation's team coordinators and org admins, and
nobody else. Team coordinators and org admins assign the lead: on the project's page (*Assign
the project lead*) or with `PUT /orgs/{org}/projects/{id}/lead`; org admins can also do it in the
admin console's *Organisations* section, which team coordinators do not see. The lead side can:

- edit the project's steps and switch them on, on the project's page (*Team onboarding*); org
  admins can also do it in the admin console (*Onboarding* → *Volunteers joining a project's
  team*);
- confirm a volunteer's step, and **accept** them once no step is left;
- **suspend** a team member, with a reason the volunteer is shown: they are off the team, and
  out of `ON_TEAM`, until **reinstated**;
- **remove** someone who is on the team, still onboarding or suspended.

The organisation's rules hold throughout:

- A project's workflow uses the organisation's email templates. Only org admins write them, and
  another organisation's template is refused.
- The organisation's own onboarding comes first. A volunteer who is still part-way through it
  cannot say yes to an invitation (the invitation stays open), and cannot be accepted or
  reinstated.
- Only an active volunteer of the organisation is accepted or reinstated. Leaving the
  organisation, being removed from it or being suspended from the network ends a place on a
  team in any of these states, and the project's onboarding with it.
- A lead who loses their standing loses these powers, a lead cannot hand the project on, and
  nobody accepts or suspends themselves. The lead is not suspended from their own team: a team
  coordinator or org admin assigns a new lead first.
- A project's steps are held in Relate like the organisation's:
  `(:Project)-[:HAS_TEAM_STEP]->(:OnboardingStep)`, `onboarding_enabled` on the project, and the
  same `NEXT_STEP`, `AT_STEP` and `COMPLETED_STEP` edges. The onboarding assistant reads them
  there and treats them the same way: it can tick off the volunteer's own current step after
  approval, and it has no tool to accept anyone onto a team.

In the demo, Youth Club Online Safety Sessions has its team onboarding switched on, and Food
Bank Demand Dashboard has two steps ready, switched off.

## Project onboarding

A suggestion moves through *Draft* (optional, private to its author) → *In review* →
(*Scoping: more detail requested* → revised) → *Approved (activating…)* → *Active* (visible and
matching once projected to Relate), with *Rejected* and *Withdrawn* as end states, and
*Completed* once its lead side marks it done.

Reviewers cannot decide on their own suggestions. Every decision checks the current state,
revision and a version counter, so a stale or replayed form cannot publish twice.

## Notifications

Every transition sends an in-app notification to the person it affects: the volunteer for
vetting and placement steps, the author for project steps, and the lead and admins for new
candidates and suggestions. The web app and the mobile app have *Notifications* and
*Opportunities* pages, and the Profile page shows the onboarding status on both.
