# Demo video script (about 1 min 45 s)

**Status: the narrated video is not recorded yet.** Recording and uploading are left to the
project owner. On 30 November 2026 the steps below were run through in a browser against a
freshly seeded instance, as a silent screen recording, to check the script against the
application; the notes after the table say what that showed. The recording is not in the
repository. The [demo guide](demo-guide.md) has the same steps untimed, and every account.

**Before recording:**

1. Run `uv run task reset && uv run task web`. Use two browser profiles, or one normal window and
   one private window, so you can switch between Asha and the reviewers quickly.
2. Keep a terminal open in the repository for the closing shot.
3. Every demo account uses the password `demo-password-1`.

| Time | On screen | Say (roughly) |
|---|---|---|
| 0:00–0:10 | The landing page | "Volunteers usually need a separate account for every charity they help. This is one account and one skills profile across organisations, with matches that explain themselves, decided by a Relate graph." |
| 0:10–0:30 | Sign in as `asha@cyberscallywags.uk`. The home page shows both organisations. Open the *Cyber Scallywags* menu in the header (her active organisation on a fresh demo) and choose *DataKind UK* under *Switch to*. | "Asha volunteers with two organisations. Switching between them doesn't sign her in again, and it's a separate action from joining. Her opportunities come from both." |
| 0:30–0:40 | *My suggestions*: **Outreach Data Audit** shows *In review*; **Password Manager Clinic** shows *Draft*. | "She suggested a project to DataKind UK. Until a reviewer approves it, only Asha and DataKind UK's reviewers can see it. The draft below it isn't finished, so only she can see that one until she submits it." |
| 0:40–1:00 | Private window: sign in as `rhiannon@datakind.uk` (DataKind UK org admin, so also a reviewer). Open the *DataKind UK* menu, then *Review queue*, then the suggestion. Choose *Approve and activate*, enter a reason, submit. Point at "revision 1 approved by Rhiannon … published to the matching graph". | "Rhiannon reviews for DataKind UK. Kofi reviews for the other organisation and would get a 403 here. The approval records who verified which revision and when. The project is matchable once it has been written to Relate." |
| 1:00–1:15 | Click *View the published project*. Under *Candidates and coverage*, Asha is on the team for both skills (as the author she is the project's lead), and Dev is a candidate for data analysis. There are no gaps. | "Coordinators see who covers what, skill by skill: who is on the team, who is a candidate, and who is close through a related skill. Anything nobody can cover would show as a gap." |
| 1:15–1:35 | Back as Asha: *Profile* → set **Active listening** to **Exclude** → Save. On *Home*, follow *All matches and filters*: "Hidden by your exclusions …". Switch to Rhiannon's window and refresh the project: **Active listening** is now a coverage gap; Asha still covers data analysis, with Dev as a candidate. | "Volunteers control what they're matched on. Asha excludes active listening. Exclusions always win, so she drops out of every project that needs it, even though her other skills fit. Only she sees why. On the coordinator's side, Relate now reports active listening as a gap." |
| (optional, +20 s) | Admin console (`:8501`), signed in as `mo@cyberscallywags.uk`: *Volunteer screening* → Nia → *approve*. As Kofi, *Coverage* lists Nia as a candidate for First aid on Winter Outreach Kitchen. As Asha (the lead), *Invite* her on the project page; as Nia, *Opportunities* now has a yes button, and once she says yes First aid is covered by the team. | "New volunteers are vetted by a moderator first. The moment Nia is active, Relate finds her eligible and she joins the lead's ranked candidate list. The lead invites her, she says yes, and she's on the team, as an ON_TEAM edge in the graph." |
| 1:35–1:45 | Terminal: `uv run task inspect`, showing the org → project → cause / skill → eligible volunteers table. | "All of this is one real single-file Relate store, bundled in the repo. Judges can run `uv run task inspect`, or query `data/demo.rl` with the Relate CLI." |

**Closing card text:**

> Inspect the bundled graph: `uv run task inspect`
> or `relate --database data/demo.rl --read-only "MATCH (n) RETURN labels(n)[0] AS label, count(n) AS nodes"`

**Optional extra shot (sign in as `kofi@cyberscallywags.uk`):** Cyber Scallywags → *Coverage*. After Asha's exclusion, Winter Outreach Kitchen shows gaps for Active listening, Community cooking (Gwen, the other cook, excludes active listening) and First aid.

**Fallback if a projection is still pending:** the page shows "still being applied to the graph".
Refresh after a second. The background projector retries every 5 seconds.

## Notes from the run-through of 30 November 2026

- The steps from 0:00 to 1:35, the terminal shot and the closing card took a little over two
  minutes at an unhurried pace without narration. The optional admin-console segment was not
  included in the recording; its steps were checked through the API instead.
- A ★ marks a candidate who prefers the project's cause. Outreach Data Audit has no starred
  candidate after approval: Asha, who prefers its cause, is already on the team as its lead.
- `uv run task inspect` prints 23 rows, some of them wide. Widen the terminal, or show
  `uv run python -m app.cli matches --org datakind-uk --store data/demo.rl` for the closing shot.
