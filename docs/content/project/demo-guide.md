# Demo accounts and walkthrough

The demo is a seeded, disposable copy of the application: three organisations, 41 fictional
people and 26 project suggestions, arranged so that every state the application can reach is
there to look at, and to act on, from the first sign-in.

Every demo account uses the password **`demo-password-1`**. The accounts exist only in the
disposable local demo. They are seeded by `uv run task reset`, or by a first start with
`APP_ENV=test`, and never when `APP_ENV=production`.

To put the demo back to its starting state at any time:

```sh
uv run task reset            # uv
docker compose down -v       # Compose: removes the volume; the next `up` seeds again
```

## The accounts the walkthrough uses

| Email | Role | Volunteers with | Shows |
|---|---|---|---|
| `sam@cyberscallywags.uk` | **System admin** | — | access to everything: users and roles, every organisation, projection, graph, audit |
| `mo@cyberscallywags.uk` | **Moderator** | — | the volunteer screening queue |
| `rhiannon@datakind.uk` | **Org admin**, DataKind UK | DataKind UK | the right reviewer for the pending suggestion; manages DataKind UK's volunteers and roles, and sees its audit and graph |
| `nicole@datakind.uk` | **Org admin**, DataKind UK | — | a second admin for the same organisation, who does not volunteer |
| `zoe@datakind.uk` | **Team coordinator**, DataKind UK | — | assigns project leads and decides who joins DataKind UK's teams; cannot review suggestions or remove volunteers |
| `ella@datakind.uk` | **Reviewer**, DataKind UK | — | reviews DataKind UK's suggestions and sees coverage; cannot invite candidates or assign a lead |
| `kofi@cyberscallywags.uk` | **Org admin**, Cyber Scallywags | Cyber Scallywags | admin and volunteer in the same organisation: its users and roles, audit and graph in the console; no standing in DataKind UK |
| `nia@cyberscallywags.uk` | volunteer, **in screening** | Cyber Scallywags | not matchable until vetted; her first aid fills a gap once Mo approves her |
| `asha@cyberscallywags.uk` | volunteer; lead of Winter Outreach Kitchen | DataKind UK, Cyber Scallywags | one profile across two organisations; author of the pending suggestion and of a private draft |
| `bryn@cyberscallywags.uk` | volunteer | Cyber Scallywags, InterLinkRCT | on the Winter Outreach team; author of a rejected suggestion; part-way through InterLinkRCT's own onboarding workflow (one step done, waiting for the welcome call to be confirmed) |
| `cerys@cyberscallywags.uk` | volunteer; lead of Food Bank Demand Dashboard | DataKind UK | no cause preference, so matched on skills alone; her project has a two-step team onboarding ready to switch on |
| `gwen@cyberscallywags.uk` | volunteer | Cyber Scallywags | a hard exclusion: offers cooking and driving but excludes *active listening* |
| `dev@cyberscallywags.uk`, `farah@cyberscallywags.uk` | volunteers | DataKind UK | preferred-cause ranking; Farah's first aid is outside Cyber Scallywags |

## The wider cast

The rest of the cast fills in the states the walkthrough does not reach. Every address is
`<name>@cyberscallywags.uk`.

| Sign in as | Role | Organisation | Starts with |
|---|---|---|---|
| `tomos` | **Reviewer** | Cyber Scallywags | two suggestions in the review queue: *Python Club Starter Kit*, and *Scam Awareness Talks*, which its author revised after Tomos asked for changes (revision 2); *Repair Café Tech Table* sent back for more detail; withdrew *Hack for Good Weekend* |
| `priya` | **Team coordinator** | Cyber Scallywags | can invite candidates and assign leads on every Cyber Scallywags project |
| `huw` | **Reviewer** | InterLinkRCT | reviewed InterLinkRCT's suggestions: one sent back for more detail, one rejected; withdrew *Food Festival First Aid Cover* |
| `sian` | **Team coordinator** | InterLinkRCT | candidates and teams of InterLinkRCT's five active projects |
| `owen` | volunteer; lead of *Small Charity Data Health Check* | DataKind UK | a team of two, an invitation Hana has not answered, one Idris declined, and a team member lost to an account suspension; *Volunteer Hours Tracker* sent back for more detail; led a completed project and has a rating to give |
| `leila` | volunteer; lead of *Regional Grant Outcomes Explorer* | DataKind UK | a **suspended** team member (Marek), an invitation Idris was **reminded** of, an untouched candidate (Owen); on Owen's team; a private **draft**; history with a rating |
| `hana` | volunteer | DataKind UK | an **invitation waiting** for her answer; her own project, *Open Data Training Day*, **withdrawn** |
| `marek` | volunteer | DataKind UK | **suspended from a team**; excludes *Education*, so *Small Charity Data Health Check* never reaches him; a **rejected** suggestion |
| `idris` | volunteer; lead of *Youth Charity Website Health Check* | DataKind UK, Cyber Scallywags | a **reminder** for an unanswered invitation, an invitation he declined, a candidate place; shares his Cyber Scallywags history with DataKind UK; on his own project: someone who **left**, someone he **removed**, a candidate he passed over and an invitation he withdrew |
| `yusuf` | volunteer, **suspended** | DataKind UK | cannot be matched; the suspension took him off Owen's team |
| `carys` | volunteer, **more information requested** | DataKind UK | the moderator's question on her profile; she can answer and resubmit |
| `ben` | volunteer, **not approved** | DataKind UK | the moderator's reason; he can apply again |
| `tegan` | volunteer, **not yet submitted** | Cyber Scallywags | has a skill but offers none, so the profile cannot be sent for screening yet |
| `efa` | volunteer; lead of *Youth Club Online Safety Sessions* | Cyber Scallywags | a project with its **own team onboarding switched on**: Jamal on his first step, Rhys waiting for Efa to confirm a step, Anwen finished and **waiting to be accepted**, Dylan accepted; on Idris's team; her *Hack for Good Weekend* withdrawn |
| `jamal` | volunteer | Cyber Scallywags | a team onboarding step that is his to tick off; an invitation that was withdrawn; a suggestion **in review** |
| `rhys` | volunteer | Cyber Scallywags | onboarding for one team, **removed** from another, with the reason given; a suggestion he **revised** after changes were requested, back in review |
| `anwen` | volunteer | Cyber Scallywags | finished her onboarding steps and waits to be accepted; a suggestion in **scoping** (more detail requested) |
| `dylan` | volunteer | Cyber Scallywags | on a team after going through its onboarding |
| `lowri` | volunteer | Cyber Scallywags | **left** a team; has *Cyber security awareness* but does not offer it, so the project that needs it does not list her as a candidate |
| `mair` | volunteer; lead of *Community Pantry Funding Bid* | InterLinkRCT | one team member; a candidate whose invitation lapsed when he left the organisation; led a completed project |
| `seren` | volunteer; lead of *Reading Buddies* | InterLinkRCT | one team member, Deian invited (he must finish InterLinkRCT's onboarding before he can say yes), Elin still a candidate |
| `gethin` | volunteer; lead of *Warm Hub Lunch Club* | InterLinkRCT | two candidates nobody has invited yet; his *Food Festival First Aid Cover* withdrawn |
| `aled` | volunteer | InterLinkRCT | on Mair's team; a title-only **draft**; a low first rating with a note |
| `nerys` | volunteer | InterLinkRCT | on Seren's team and a candidate for Gethin's; a **rejected** suggestion |
| `elin` | volunteer | InterLinkRCT | **finished** InterLinkRCT's onboarding; a suggestion in scoping |
| `deian` | volunteer | InterLinkRCT | on the first step of InterLinkRCT's onboarding, with an invitation he cannot accept until it is done |
| `ifan` | **left** InterLinkRCT | — | his onboarding was cancelled and his invitation closed when he left; he can join again |

## What the seed covers

| | States in the demo |
|---|---|
| Volunteer account | not yet submitted (Tegan), in screening (Nia), more information requested (Carys), active, not approved (Ben), suspended (Yusuf) |
| Suggestion / project | draft, in review (first and second revision), scoping, rejected, active, completed and withdrawn: at least one of each in every organisation, except that nothing waits for review at InterLinkRCT |
| Place on a project | candidate, invited, invited and reminded, declined by the volunteer, passed over, invitation withdrawn, onboarding for the team (three stages), on the team, suspended from the team, left, removed, no longer eligible, project completed |
| Organisation onboarding | in progress on the volunteer's step, in progress waiting for an admin, completed, cancelled |
| History | completed (rated and not yet rated), left, removed, project withdrawn |

A project is *approved* only for the moment between a reviewer's decision and its projection to
Relate, so the seed holds none in that state. InterLinkRCT has no org admin, which is the
finding the audit checks start with; a suggestion waiting there would raise that finding to
*high*, so its suggestions have all been decided.

### How the seed is built

The fixture is `data/fixtures/demo.json`: three organisations (two with their own org admins;
each with a reviewer and a team coordinator who are different people), a system admin, a
moderator, volunteers in two organisations, formed teams, overlapping project skills, one hard
exclusion (Gwen), unfilled skills (*First aid* for Winter Outreach Kitchen among them) and three
to five active projects per organisation.

People, organisations and suggestions are loaded first. Everything after that is played through
the application's own services (`app.runtime.seed_demo`): invitations, answers, team onboarding,
suspensions, removals, revisions, withdrawals, departures and the moderator's decisions. Each
state therefore comes with the events, notifications and history it would really have, and
`tests/test_seed_states.py` fails if a state the schema allows is missing from the seed.

## Walkthrough

Asha's active organisation is Cyber Scallywags when she first signs in.

1. Sign in as **Asha**. The home page shows both of her organisations. Open the organisation
   menu in the header and choose *DataKind UK* under *Switch to*. Switching does not sign her in
   again, and it is a separate action from joining.
2. *My suggestions* (under the account menu) shows **Outreach Data Audit** as *In review* and
   **Password Manager Clinic** as a *Draft*. Open the draft: it can be saved again, discarded, or
   completed and submitted for review. Nobody else sees it until then.
3. Sign in as **Kofi**. He is org admin for Cyber Scallywags, so the DataKind UK review queue
   gives him a 403 and the suggestion gives him a 404.
4. Sign in as **Rhiannon**, open *Review queue* from the DataKind UK menu, open the suggestion
   and choose *Approve and activate*. The approval records her name, the revision and the time.
   It is projected to Relate and the suggestion becomes an active project. Its author is
   notified at each step.
5. As Rhiannon, follow *View the published project and its matches*. Asha, as the author, is the
   project's lead and is on its team, so she covers both required skills. Dev is listed as a
   candidate for *Spreadsheet and data analysis*, and the *Close* column lists volunteers who
   offer an adjacent skill. There are no gaps. **Zoe**, the team coordinator, sees the same
   candidates and *Assign the project lead* on that page, and gets a 403 on the review queue;
   **Ella**, the reviewer, sees the queue and the coverage but not the candidates.
6. As **Asha**, open *Profile* and set *Active listening* to **Exclude**. *All matches and
   filters* on her home page now lists Winter Outreach Kitchen and Outreach Data Audit under
   *Hidden by your exclusions*, with the reason; only she sees it. In Rhiannon's view, Outreach
   Data Audit shows a coverage gap for *Active listening*. As Kofi, Cyber Scallywags' coverage
   shows gaps for *Active listening* and *Community cooking* (Gwen, the other cook, also excludes
   active listening), as well as the existing *First aid* gap.
7. In the admin console, sign in as **Mo** and approve **Nia** from *Volunteer screening*. Nia is
   notified that she is active. Relate now finds her eligible for Winter Outreach Kitchen, so
   she appears as a candidate for *First aid* on the lead's list. She is not told about the
   match yet. As **Asha**, the lead, choose *Invite* on the project page; Nia is notified, and
   says yes on *Opportunities* (web or mobile). She is on the team at once, stored in Relate as
   `(:Volunteer)-[:ON_TEAM]->(:Project)`, and *First aid* is covered.

The [demo video script](demo-script.md) is a timed version of steps 1 to 7.

## More to try

- **A project's own team onboarding.** Food Bank Demand Dashboard has two steps ready, switched
  off. Sign in as Cerys, switch them on under *Team onboarding* on the project page, invite Dev,
  and follow it through as Dev. Youth Club Online Safety Sessions has it switched on already,
  with volunteers at every stage: sign in as Efa.
- **An organisation's onboarding workflow.** InterLinkRCT's is switched on. Bryn is part-way
  through it, Deian is on his first step and Elin has finished. The other two organisations'
  workflows are switched off.
- **Reminders and expiry.** Idris has an invitation he was reminded of; Hana has one waiting.
- **History and ratings.** Owen led a completed project and has a rating to give. Leila and Aled
  can see ratings about them on their profiles.
- **The audit checks.** As Sam, open the admin console's *Audit* section, or run
  `uv run python -m app.cli audit`: InterLinkRCT having no org admin is the first finding.
- **The graph, drawn.** As Sam, the console's *Graph* section draws the model and the nodes.

[Roles and onboarding](roles-and-onboarding.md) explains each of these workflows.
