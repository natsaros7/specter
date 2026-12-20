**In one line:** the README, PHILOSOPHY.md, the docs, the overview pages, the roadmap and the deck now show the operating model v150 put in the kit (ten roles, the ladder, two merge levels, the learning loop), all in the specter look, and a stale-docs pass fixed what had drifted from `main`.

- **For you:** one PR to read. Every picture and page shows the company you approved, with a "today" line wherever the code does not do it yet (#368, #369, #370).
- **For users:** a new reader learns how the factory is organised from the README and the overview pages, without opening the kit. Every project that installs the kit gets `kit/docs/org-chart.html` in the specter look.

| Area | `main` today | After this PR |
|---|---|---|
| README | no section on the roles; trust-layer picture | "The company": org chart and ladder, the two merge levels, the today caveats; stage table and Docs paragraph name the roster, charter and org chart |
| PHILOSOPHY.md | 12 principles; #11 says three fix rounds | #11: two rounds, then escalation; 13-16: work backwards from users, pay for judgement, problems climb a ladder, a repeated lesson becomes a gate |
| `docs/how-it-works.md` | no company section; stale Halt, egress and evidence lines | "The company" with org chart, ladder and learning loop; those lines fixed |
| Pictures | none for the org chart, ladder or loop; cast, flow and roadmap hand-drawn | `docs_diagrams.py` draws org chart, ladder, learning loop, cast, flow and roadmap from one ROSTER; `check` verifies them |
| `kit/docs/org-chart.html` | plain HTML | self-contained, specter look, readable at 390 px |
| Factory explainer and design page | "only three agents", "0 of 2 full runs", design page a draft | ten roles, the ladder, the loop, R2/R3/v150 cards, the next stories; design page "approved 2026-12-04, landed in v150" |
| Roadmap and deck | end before R2; kit row uses the retired names | end on 2026-12-04 with R3 run 2 and the next stories; a company slide; PDF rebuilt in a container |
| Stale docs | GO.md adopt path, guardrail cites, reference.md, upgrading.md out of date | fixed against `main` |
| Specs | v140 tasks 1-4 shipped but unticked; v151 open | v140 and v151 Done |

**See it in action:**

![The org chart](https://raw.githubusercontent.com/owner/specter/evidence/381/svg-org-chart-1280.png)
![The escalation ladder and the two merge levels](https://raw.githubusercontent.com/owner/specter/evidence/381/t4-ladder-1280.png)
![The learning loop](https://raw.githubusercontent.com/owner/specter/evidence/381/t4-learning-loop-1280.png)
![Who is who: the cast](https://raw.githubusercontent.com/owner/specter/evidence/381/t4-factory-cast-1280.png)
![One task through the factory](https://raw.githubusercontent.com/owner/specter/evidence/381/t4-factory-flow-1280.png)
![The roadmap on 2026-12-04](https://raw.githubusercontent.com/owner/specter/evidence/381/t7-roadmap-1280.png)
![The deck's company slide](https://raw.githubusercontent.com/owner/specter/evidence/381/t7-deck-company.png)

The org chart page at 390 px: [dark](https://raw.githubusercontent.com/owner/specter/evidence/381/org-chart-dark-390.png), [light](https://raw.githubusercontent.com/owner/specter/evidence/381/org-chart-light-390.png). Explainer chapter 4 at 390 px: [ladder scrolls sideways](https://raw.githubusercontent.com/owner/specter/evidence/381/t4-chap-c4-light-390.png).

**Not in this PR:** any change to kit or orchestrator behaviour. The terminal screenshots stay, because no CLI output changed. Follow-ups: #393 (final-review advisories; item 1 must land before the next release), #387 (installer adopt-mode text), #389 (`docs_diagrams.py check` in a gate), #361 (advisories).

### Where to look
- `docs/design/docs_diagrams.py`: every picture comes from here; hand edits to the SVGs fail `check`.
- README "The company" and PHILOSOPHY 13-16: the words you will be quoted on.
- `docs/guardrails.md`: about 140 cites re-pointed and checked by the deep review.

### Task PRs (each merged at the bar: gates and a clean review at its head, provenance)
#383 pictures · #384 org chart page · #386 README, PHILOSOPHY, how-it-works · #388 explainer, cast, flow · #385 stale docs (deep review) · #390 v140 ticks · #391 roadmap and deck · #392 close-out.

### Gates
- G1 Shell syntax of every shell file, and hygiene: pass (G1 rc=0)
- G2 Example specs lint and citations: pass (G2 rc=0)
- G3 Selftest: pass (G3 rc=0)
- G4 Specter's own specs and README: pass (G4 rc=0)
- G6 Orchestrator selftest: pass (G6 rc=0)
- commit: 43b70fe
- verdict: ready (5 passed)

### Review

VERDICT: CLEAN
- reviewed at: 43b70fec9cc95f819085e8c7b271f3d9153add7a

Scope: story PR #382, `git diff origin/main...43b70fe`: 30 files, docs, pictures, specs, and one kit doc (plus the installed `kit/docs/org-chart.html`). I found 0 blockers and 8 advisories.

## A. Provenance

| PR | headRefOid | `- reviewed at:` | equal | merge commit | merge parent 2 = head | `git merge-tree` of the parents = the merge tree |
|---|---|---|---|---|---|---|
| #383 | 4962b4e81e17 | 4962b4e81e17 | yes | 651b8b4 | yes | yes (9e3694adbf47) |
| #384 | ec73a31ef57c | ec73a31ef57c | yes | c99a35b | yes | yes (c9683c885e03) |
| #386 | f59175685586 | f59175685586 | yes | 8c48294 | yes | yes (5381dc8c5e3c) |
| #385 | 770f9013d3a6 | 770f9013d3a6 | yes | 66a3887 | yes | yes (d65741df897e) |
| #388 | 6fc8f6647576 | 6fc8f6647576 | yes | 6f42b98 | yes | yes (b591a2a57c9f) |
| #390 | 20519b273889 | 20519b273889 | yes | 9e63b18 | yes | yes (c2afead12937) |
| #391 | 391ba127dbd0 | 391ba127dbd0 | yes | 19eebae | yes | yes (28af9815c2f7) |
| #392 | 34564ae6c29a | 34564ae6c29a | yes | 43b70fe | yes | yes (5fc704cdfc89) |

All 8 PRs are MERGED with base `story/docs-operating-model/integration`, and every reviewed-at sha is the full 40-character head sha. `git log --first-parent origin/main..43b70fe` shows exactly the 8 merge commits plus 66dfbd6, the spec commit. 66dfbd6's parent is 89a953a, which is origin/main and the merge-base. Every merge is a clean merge: none has an evil-merge diff. The 14 non-merge commits are 66dfbd6 plus the 13 task commits that the PR heads reach. So the head tree is exactly the spec commit plus those 8 merges. **Provenance: PASS.**

## B. Whole-diff review

Checks run at 43b70fe, each with its exit code:
- `python3 tests/readme_check.py`: rc 0 (all checks PASS)
- `python3 docs/design/docs_diagrams.py check`: rc 0
- `spec_lint --specs .specs`: rc 0. With `--cites`: rc 0
- `org_check.py` with both configs: rc 0 (10 roles, 13 playbooks)
- Every relative link, image and anchor in the changed .md and .html files resolves.
- Every `path:symbol` and `path:line` cite in `docs/guardrails.md` and `docs/how-it-works.md` resolves. Each line cite lands on the `shortcut:` comment it describes.
- `kit/docs/org-chart.html` loads nothing from an external URL, and its 11 links to `roles/` resolve.
- The PDF has 15 pages, dated 2026-12-04, with the operating-model slide in it.
- `deck/public/diagrams/{org-chart,roadmap}.svg` are byte-identical to their sources.

These agree across README, how-it-works, PHILOSOPHY 11 and 13 to 16, CHARTER, `kit/roles/README.md`, `review-loop.md`, the org chart (svg and html), the cast, the flow, the ladder, factory.html, the deck, the roadmap and the CHANGELOG:
- tiers: Builder light, Inspector standard (deep on trust), the rest deep, Gates & tools script
- seats: 4 filled, Planner by hand plus the fix round in code, Board retros only, 4 empty
- fix rounds: two, the Builder's retry then the deep fix round, then the Build manager
- merge levels: task PR at the bar by a script, story PR by the Maintainer
- dates: R1 2026-11-30, R2 2026-12-02, R3 run 1 2026-12-03, v150 2026-12-04
- stage 3 shipped 0.6 to 0.8; issue numbers #329/#330/#331/#335/#339/#368/#369/#370/#371/#372/#389, each checked against its open issue's title
- the "today" caveats on #368, #369 and #370

On retired names: no backticked `generator`/`reviewer` and no `Architect`, `Foreman` or `controller` appears outside the CHANGELOG and upgrading.md lines that describe the alias and removal itself. On private names: no employer or private project name was added. "the maintainer" in the design page, "Gitea bot user / work repos" and the scratch copy's old name all predate this story (same counts on main).

### BLOCKER

None.

### ADVISORY

1. **The release-time G4 check no longer finds its marker.** `tests/gates.sh:67` requires `grep -q "today ($v)" docs/overview/roadmap.svg` whenever VERSION differs from BASE_VERSION. The old roadmap had `today (0.12.0)`. The redrawn one, from `docs/design/docs_diagrams.py:494` `roadmap()`, has no `today (` at all. Today's gates pass because the version did not change, but the next release PR will fail G4 until either the drawer prints `today (<version>)` or the gate's grep changes. Fix it or file it before the next release; it can go with #389.

2. **The #368 caveat is worded three different ways, and two of them contradict the ladder.**
   - `README.md:37` and `orchestrator/README.md:8` say the code "opens every PR against `main` (#368)". This is accurate, and it matches the issue title, "integration-branch publishing".
   - `docs/overview/deck/slides.md:217` and `deck/specter-overview.html:221` (and the PDF) say "the code still ... merges no task PR (#368)".
   - `docs_diagrams.py:515`, which feeds `roadmap.svg` and the PDF, says "Then #368 (task PRs merge at the bar)".

   The last two imply that task PRs do not merge at the bar today. `docs/img/ladder.svg` ("today: a local copy of the script, or the Maintainer"), roster note 4, and this very story, landed through merge-at-bar, all show that they do. Suggest "opens task PRs against `main` (#368)" in the deck and "#368 (task PRs open against the story branch)" in the roadmap. Then re-run `docs_diagrams.py`, copy the roadmap to the deck and re-export the PDF.

3. **A stale escalation path sits on the page marked "landed".** `docs/design/factory-operating-model.html:189`, in the Builders row: "A task that fails twice goes to a standard builder". The roster (Builder "also runs on deep"), `review-loop.md:43-46`, PHILOSOPHY 11 and `factory-flow.svg` all say that round 2 is the Planner's deep fix round. The text predates this story, but this story re-marked the page "approved, landed in v150" and updated its Today column. So it now reads as current.

4. **The deck contradicts itself on the roster.** `docs/overview/deck/slides.md:67` and `deck/specter-overview.html:101` describe `roles/` as "the roster: Planner (deep), Builder (light), Inspector (standard...), Gates & tools (scripts)", which is four roles. The operating-model slide, two slides later, says "Ten roles".

5. **Retired wording remains in rows this story edited.** `docs/guardrails.md:157,196-198` still say "the reviewer" for the Inspector. The rows were touched here, but only their cites were updated. This is legal under the alias patterns, but it is the only user-facing doc in the diff still on the old noun.

6. **No "today" caveat on the Build manager in reference.md.** `docs/reference.md:59` says "two reds go to the deep fix round, then the Build manager" without the "(today the orchestrator still stops it for a human, #369)" caveat. README:89, how-it-works:45 and the CHANGELOG all carry it. REQ-V151-06 asks for either a fix or a "today ..." note.

7. **`docs_diagrams.py check` does not cover the deck copies.** In `docs/design/docs_diagrams.py:649`, FILES omits `docs/overview/deck/public/diagrams/{org-chart,roadmap}.svg`. They match today but can drift silently. Fold this into #389.

8. **The deploy-impact line misses one installed file.** `.specs/features/v151-operating-model-docs/tasks.md:3` names only `kit/docs/org-chart.html`. But `kit/docs/upgrading.md` (task 6) is also installed into projects.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

