---
issue: 39
---

# Issue #39 — Remove the sim start script after it moves to marine_simulation (unh_marine_simulation#133)

## Issue Review
**Status**: complete
**When**: 2026-12-07 13:00 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)

**Issue**: #39

### Scope Assessment

**Well-scoped?** Yes. Pure deletion plus one message change, one PR. The move merged (unh_marine_simulation#134, 2026-12-07 17:54Z), so the "merge after" condition is met.
**Right repo?** Yes. ben_project11 owns the files being removed.
**Serves**: none stated in the project (no goals file consulted); it removes a stopgap that now lives beside simulator_launch.py in marine_simulation.
**Design picture?** No change.
**Dependencies**: unh_marine_simulation#133/#134 (merged). Nothing waits on this.

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| Only what's needed | OK | Removes a duplicate of the script that now lives in marine_simulation. |
| Consequences (also update) | Action needed | The issue names launch/ben_core_launch.py lines 79 and 88 only. The name also appears at lines 69, 73 and 166 (docstring, comment) and in tests at test/test_launch_and_config.py lines 826 and 875 (`'start_ben_sim.bash' in message`) and the comment at 896; all must name `ros2 run marine_simulation simulator.bash` (or drop the name in comments). |
| Consequences (also update) | Action needed | README.md references the script at lines 12 and 62 (`ros2 run ben_project11 start_ben_sim.bash`, `ben_sim_env.bash`); package.xml line 40 has a comment; CMakeLists.txt line 10 has the install line. Rewrite the README to point to marine_simulation. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| none | No | No architectural decision involved. |

### Consequences

- Script tests are test/test_launch_and_config.py lines 450-819 (`SCRIPTS` list and the section after it); RMW-warning tests from 820 stay. After deleting, check that imports and helpers used only by the script tests are removed, and that those the remaining tests use stay.
- Old work plans under .agent/work-plans/issue-35 and issue-36 mention the scripts; they are history and are left alone.

### Recommendations

- Delete scripts/start_ben_sim.bash, scripts/ben_sim_env.bash and the `install(PROGRAMS ...)` line in CMakeLists.txt (check the line also installs nothing else).
- Delete the script tests (lines 450-819 of test/test_launch_and_config.py), then remove imports and helpers left unused.
- In launch/ben_core_launch.py change lines 69, 73, 79, 88 and 166 to name `ros2 run marine_simulation simulator.bash`, and update the tests at lines 826, 875 and 896 to assert that string.
- Drop the package.xml comment (line 40) and the README sections about the script (lines 12, 62), pointing to marine_simulation.
- Run the remaining test file and a build with at most 2 jobs; never launch the simulator.


### Actions
- [ ] The issue names launch/ben_core_launch.py lines 79 and 88 only. The name also appears at lines 69, 73 and 166 (docstring, comment) and in tests at test/test_launch_and_config.py lines 826 and 875 (`'start_ben_sim.bash' in message`) and the comment at 896; all must name `ros2 run marine_simulation simulator.bash` (or drop the name in comments). 
- [ ] README.md references the script at lines 12 and 62 (`ros2 run ben_project11 start_ben_sim.bash`, `ben_sim_env.bash`); package.xml line 40 has a comment; CMakeLists.txt line 10 has the install line. Rewrite the README to point to marine_simulation. 
- [ ] Delete scripts/start_ben_sim.bash, scripts/ben_sim_env.bash and the `install(PROGRAMS ...)` line in CMakeLists.txt (check the line also installs nothing else).
- [ ] Delete the script tests (lines 450-819 of test/test_launch_and_config.py), then remove imports and helpers left unused.
- [ ] In launch/ben_core_launch.py change lines 69, 73, 79, 88 and 166 to name `ros2 run marine_simulation simulator.bash`, and update the tests at lines 826, 875 and 896 to assert that string.
- [ ] Drop the package.xml comment (line 40) and the README sections about the script (lines 12, 62), pointing to marine_simulation.
- [ ] Run the remaining test file and a build with at most 2 jobs; never launch the simulator.

## Checkpoint
**Status**: complete
**When**: 2026-12-07 13:49 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: issue-actions
**Decision**: proceed

Owner chose "Accept, plan next" for the Issue Review's Actions (rename every start_ben_sim.bash mention in ben_core_launch.py and its tests to ros2 run marine_simulation simulator.bash; README, package.xml comment, CMake install line; delete both scripts; delete script tests 450-819 and unused helpers, keep the RMW-warning tests; build and test with at most 2 jobs, no sim launch).

## Plan Authored
**Status**: complete
**When**: 2026-12-07 14:05 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-39/plan.md` at `8a6ff46`

Seven steps: delete both scripts, the CMake install block and the package.xml comment; point ben_core_launch.py (five mentions) and its three test assertions at `ros2 run marine_simulation simulator.bash`; delete the script tests (lines 450-819) but keep `SIM_URI`, which the RMW-warning tests use; prune unused imports and docstring; rewrite the README to point to marine_simulation; build and test with 2 jobs, never launching the sim. No open questions.

## Plan Review
**Status**: complete
**When**: 2026-12-07 13:51 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready

**Issue**: #39 — Remove the sim start script after it moves to marine_simulation (unh_marine_simulation#133)
**Plan**: `.agent/work-plans/issue-39/plan.md` at `8a6ff46`
**Branch**: `feature/issue-39`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Six files plus two deletions, one PR; pure removal and renames. |
| Issue alignment | Good | Every Issue Review action is covered (five launch-file mentions, three test mentions, README, package.xml, CMake, script tests, build/test with 2 jobs, no sim launch). Serves: "none (the project states no goals file); removes a stopgap now living beside simulator_launch.py." Accepted: the project keeps no goals. |
| File targeting | Good | Grep of the worktree finds the scripts' names only in the files listed (plus old work plans, kept as history). Line numbers checked: CMake 8-11, package.xml 40, launch 69/73/79/88/166, tests 450-819, 826, 875, 896, docstring 40-62 all match. |
| Consequences | Good | `SIM_URI` kept for the RMW-warning tests (used at 842, 843, 892, 896); it is identical to `SIM_CYCLONEDDS_URI` in marine_simulation's simulator.bash and `__simulator_uri` in simulator_env.bash. Imports: outside 450-819, `signal`, `subprocess`, `time` are unused; `os`, `pathlib`, `sys`, `ET` stay used (lines 94, 132-133, 174, 232). Cross-repo: no other repository under ~/project11/rolling/*/src names start_ben_sim.bash or ben_sim_env.bash except marine_simulation's README (line 48-49, a history note that they moved, still correct afterwards). The nightly scripts (unh_marine_autonomy/nightly) do not call them; tier 2 (ben sim smoke test) is not implemented yet (#457 Part 3). |
| Principle alignment | Good | Only what's needed; consequences listed; no new behaviour, so no new test beyond the retargeted assertions. Design picture: none kept, stated. |
| ADR compliance | Good | None triggered. |
| ROS conventions | Good | Removes an install(PROGRAMS) rule; no topics, QoS or parameters change. |

### Findings

1. **[File targeting]** — Step 1 says "the scripts directory then holds nothing". It still holds `start_tmux_operator_core.bash`, `start_tmux_operator_rqt.sh` and `start_tmux_operator_ui.bash` (not installed by CMake). Harmless to the change: delete only the two named files, never the directory.
2. **[Principle alignment]** — Step 3 drops the package.xml comment but keeps `<exec_depend>rmw_cyclonedds_cpp</exec_depend>` with no stated reason. marine_simulation's package.xml already exec_depends on it (line 45), and the launch warning only names it as a string. Either drop the dependency too (only what's needed), or keep it with a one-line comment saying why (e.g. the sim this package's launch files are built for runs on it). Implementer's choice; do not leave it unexplained.
3. **[Consequences]** — Note for later, not this PR: when nightly tier 2 (ben sim smoke test, unh_marine_autonomy #457 Part 3) is written, it should start the sim with `ros2 run marine_simulation simulator.bash`. Nothing to change now.

### Summary

The plan is accurate against the code and complete; the only cross-repo mention left (marine_simulation README) is a correct history note, and nothing in the nightly scripts or other repositories breaks when the scripts disappear. Ready for implementation with the two small notes above.

### Recommended Actions

- [ ] Delete only the two named scripts; leave the tmux scripts in scripts/.
- [ ] Decide on the `rmw_cyclonedds_cpp` exec_depend: drop it, or keep it with a comment giving the reason.

## Checkpoint
**Status**: complete
**When**: 2026-12-07 14:07 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: plan
**Decision**: proceed

Owner chose "Approve, drop the dep": implement the plan at 8a6ff46 with Plan Review F1 (delete only the two named scripts; scripts/ keeps the three tmux operator scripts) and F2 resolved by removing the rmw_cyclonedds_cpp exec_depend from package.xml (marine_simulation depends on it now; the boat does not need it). F3 (nightly tier 2 should use ros2 run marine_simulation simulator.bash) is for uma#457 Part 3, not this PR.

## Implementation
**Status**: complete
**When**: 2026-12-07 14:08 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-39 at `22a1bd7`

- Deleted `scripts/start_ben_sim.bash` and `scripts/ben_sim_env.bash` only; `scripts/` keeps the three tmux operator scripts (Plan Review F1).
- CMakeLists.txt: removed the `install(PROGRAMS ...)` block and its comment.
- package.xml: removed the `rmw_cyclonedds_cpp` exec_depend and its comment (F2, owner).
- launch/ben_core_launch.py: both warnings name `ros2 run marine_simulation simulator.bash`; docstring and comment updated. Warning logic unchanged.
- test/test_launch_and_config.py: deleted the script tests and helpers; kept `SIM_URI` (moved before the RMW-warning tests, commented as the URI marine_simulation's simulator.bash sets); three mentions retargeted to `ros2 run marine_simulation simulator.bash`; removed the unused `signal`, `subprocess` and `time` imports and the docstring bullets about the scripts.
- README.md: the sim section now points to `ros2 run marine_simulation simulator.bash` and `simulator_env.bash` (rolker/unh_marine_simulation#133). It keeps the Fast DDS/zenoh rationale and the ben_core_launch.py warning.

Tests:
- `python3 -m pyflakes test/test_launch_and_config.py launch/ben_core_launch.py`: clean
- `./build.sh --packages-select ben_project11 --parallel-workers 2`: Summary: 1 package finished
- `./test.sh --packages-select ben_project11 --parallel-workers 2`: Summary: 93 tests, 0 errors, 0 failures, 0 skipped (90 + 1 pytest; 100% tests passed out of 2)
- `grep -rln "start_ben_sim\|ben_sim_env" . --exclude-dir=.git`: only files under `.agent/work-plans/` (issue-35, -36, -39 history)

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-07 14:11 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-39 at `514c2e8`
**Base**: origin/rolling
**Depth**: Deep (reason: 987 changed lines, mostly deletions of the two scripts and their tests)
**Must-fix**: 0 | **Suggestions**: 2
**Round**: 1 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Specialists: static analysis (pyflakes clean; flake8 indentation warnings are the file's pre-existing 2-space style; xmllint clean), governance (no project principles/ADRs; workspace principles pass), plan drift, Claude adversarial, cross-model gemini + codex (both complete).

Rejected: gemini F1 / codex F1 (must-fix: restore `rmw_cyclonedds_cpp` exec_depend in package.xml, per plan step 3) — false positive: the owner's plan checkpoint (2026-12-07 14:07) chose to drop it; marine_simulation's package.xml line 45 now depends on it and this package only compares the name as a string. Gemini F3 (unused imports) — pyflakes clean. Gemini F4 (coordination dependency) — rolker/unh_marine_simulation#134 is merged and installs both scripts. Gemini F2 (SIM_URI hardcoded) — verified identical to simulator.bash's URI; accepted duplication.

Note (not this branch): the hosted ~/project11/rolling/platforms install holds symlinks `lib/ben_project11/start_ben_sim.bash` and `ben_sim_env.bash`, which dangle after this merges and is pulled; the port session should remove them or rebuild ben_project11 clean.

### Findings
- [x] (suggestion) Joining instructions no longer say the other shell needs the sim's `ROS_DOMAIN_ID` (old README did; simulator_env.bash leaves it as-is) — `README.md:15`
- [x] (suggestion) "Why not the others:" now follows the scripts sentence, so "others" reads ambiguously; say "Why not other RMWs:" — `README.md:25`

## Checkpoint
**Status**: complete
**When**: 2026-12-07 14:12 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: publish
**Decision**: address

Owner chose "Fix F1 and F2, publish": README.md:15, say the joining shell must use the sim's ROS_DOMAIN_ID (simulator_env.bash leaves it as it is); README.md:25, "Why not the others:" becomes "Why not other RMWs:". Then a quick re-review and publish.

## Implementation
**Status**: complete
**When**: 2026-12-07 14:13 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Dispatch**: resumed (agent ac8a1b9689bfb4a6d, resume 1 of 3)

**Branch**: feature/issue-39 at `d407023`
**Addressed**: Local Review (Pre-Push) at `514c2e8` (2026-12-07 14:11 -05:00)
**Commits**: d8a3adf, d407023

### Actions
- [x] The joining instructions now say the other shell needs the sim's `ROS_DOMAIN_ID` (simulator.bash prints the domain; simulator_env.bash does not set it, checked in its source), following marine_simulation's README ("join with the same `ROS_DOMAIN_ID` and") — `README.md:15`
- [x] "Why not the others:" is now "Why not other RMWs:" — `README.md:26`

Tests:
- `./build.sh --packages-select ben_project11 --parallel-workers 2`: Summary: 1 package finished
- `./test.sh --packages-select ben_project11 --parallel-workers 2`: Summary: 93 tests, 0 errors, 0 failures, 0 skipped

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-07 14:15 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Dispatch**: resumed (agent a90c720b8c2a49619, resume 1 of 3)
**Verdict**: approved

**Branch**: feature/issue-39 at `758e54e`
**Base**: origin/rolling
**Depth**: Deep (reason: whole-diff classification, 987+ changed lines; fix round classified on the whole diff, not lowered)
**Must-fix**: 0 | **Suggestions**: 2
**Round**: 2 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Round-1 findings: both addressed (d8a3adf ROS_DOMAIN_ID; d407023 "Why not other RMWs:"). Verified against marine_simulation source: simulator.bash prints ROS_DOMAIN_ID (line 188); simulator_env.bash only echoes it, never sets it. Tests per implementation entry: 93, 0 failures.

Specialists: static analysis (README only changed since round 1; nothing to lint), governance (pass), plan drift (fixes match the owner's checkpoint), Claude adversarial, cross-model gemini + codex (both complete).

Rejected: gemini F1 / codex F1 again (restore `rmw_cyclonedds_cpp` exec_depend) — owner decision at the plan checkpoint; marine_simulation declares it. Gemini F2-F4 repeat round 1's rejected points (pyflakes clean; SIM_URI verified identical; #134 merged). Codex F2 (older simulation underlay) — the manifest pins both repos to rolling and #134 is merged there. Adversarial S3 (README:37 "otherwise Cyclone's traffic goes out on the LAN") — wording predates this branch.

### Findings
- [ ] (suggestion) The joining sentence ends in "and" and runs into the code block; the next paragraph then starts lowercase. End it with a colon or "and sourcing:" — `README.md:15`
- [ ] (suggestion) "marine_simulation's README describes both scripts and their limits" overstates: that README defers the limits to the header of `scripts/simulator.bash` (its README lines 33-34); name the header too — `README.md:23`

## Checkpoint
**Status**: complete
**When**: 2026-12-07 14:53 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: publish
**Decision**: publish

Owner chose "Fix both, then publish" for round 2's two README suggestions (README.md:15 sentence ends in "and" before the code block; README.md:23 names marine_simulation's README but the limits are in scripts/simulator.bash's header), on the understanding that there is no third pre-push round: publish now, and the two wording fixes go through the post-publish triage and fix round.

## Integrated Review
**Status**: complete
**When**: 2026-12-07 14:54 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #40 at `617b2db`
**Sources**: 3 (Local Review (Pre-Push) @ `514c2e8` (round 1, all closed), Local Review (Pre-Push) @ `758e54e` (covers 617b2db via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: none

No PR reviews or conversation comments (no Copilot review requested; none expected). No check-runs on the head (`gh pr checks`: "no checks reported"); ci_wait is `never`. Round 1's two findings were fixed in d8a3adf and d407023. The owner's publish checkpoint (14:53) chose to fix round 2's two suggestions on this PR; they stay open for the fix round.

### Findings
- [x] (suggestion, Local Review (Pre-Push) @ `758e54e`, covers `617b2db` via bookkeeping) The joining sentence ("...`simulator_env.bash` does not set it) and") ends in "and" and runs into the code block; the following paragraph starts lowercase. End it with a colon, e.g. "...and source:" — `README.md:15`
- [x] (suggestion, Local Review (Pre-Push) @ `758e54e`, covers `617b2db` via bookkeeping) "marine_simulation's README describes both scripts and their limits" overstates: that README defers the limits to the header of `scripts/simulator.bash`; name the header too (e.g. "marine_simulation's README and the header of its `scripts/simulator.bash` describe both scripts and their limits") — `README.md:23`

### False positives
- (gemini F1 / codex F1, cross-model, rounds 1 and 2) Restore the `rmw_cyclonedds_cpp` exec_depend in `package.xml` — rejected by owner decision at the plan checkpoint; marine_simulation's package.xml declares it, its script is what selects the RMW, and this package only compares the RMW name as a string, so dropping the dependency cannot leave the sim without Cyclone.

## Checkpoint
**Status**: complete
**When**: 2026-12-07 14:54 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: findings
**Decision**: address

The two open findings are the round-2 README suggestions the owner already answered "Fix both, then publish" (README.md:15 sentence ends in "and" before the code block; README.md:23 should name scripts/simulator.bash's header as where the limits are). This records that answer for the fix round. CI on 617b2db: none (no check-runs).

## Implementation
**Status**: complete
**When**: 2026-12-07 14:55 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Dispatch**: resumed (agent ac8a1b9689bfb4a6d, resume 2 of 3)

**PR**: #40 at `a3bb220`
**Addressed**: Integrated Review at `617b2db` (2026-12-07 14:54 -05:00)
**Commits**: c42f94c, a3bb220

### Actions
- [x] The joining sentence now ends "...does not set it) and sources:" before the code block — `README.md:17`
- [x] The README now says marine_simulation's README describes both scripts and the header of its `scripts/simulator.bash` gives their known limits (its "Known limits:" section, checked) — `README.md:23`

Tests:
- `./build.sh --packages-select ben_project11 --parallel-workers 2`: Summary: 1 package finished
- `./test.sh --packages-select ben_project11 --parallel-workers 2`: Summary: 93 tests, 0 errors, 0 failures, 0 skipped

## Local Review
**Status**: complete
**When**: 2026-12-07 14:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Dispatch**: resumed (agent a90c720b8c2a49619, resume 2 of 3)
**Verdict**: approved

**PR**: #40 at `9a00fcd`
**Depth**: Deep (reason: whole-diff classification, ~1100 changed lines; fix round classified on the whole PR diff, not lowered)
**Must-fix**: 0 | **Suggestions**: 1

Both open README findings are fixed (c42f94c, a3bb220). Checked against marine_simulation's source: simulator.bash's header has a "Known limits:" section; simulator.bash prints ROS_DOMAIN_ID, simulator_env.bash does not set it. No PR comments or reviews; no CI on this PR. Tests per implementation entry: 93, 0 failures.

Specialists: static analysis (only README changed in the fix round), governance (pass), plan drift (fixes match the owner's checkpoint), Claude adversarial, cross-model gemini + codex (both complete).

Rejected: gemini F1 / codex F1 a third time (restore `rmw_cyclonedds_cpp` exec_depend): owner decision, settled in triage. Gemini F2/F3 and codex F2 repeat earlier rejected points (SIM_URI verified identical; pyflakes clean; #134 merged and both repos on rolling). Adversarial notes on the joining sentence's subject and on README:34-38 ("still works", "Cyclone's traffic goes out on the LAN") are wording nits or text that predates this PR.

### Findings
- [ ] (suggestion) "the header of its `scripts/simulator.bash` gives their known limits": the header's "Known limits" list covers simulator.bash only, so "their" claims too much; "its known limits" or "the known limits" would be exact — `README.md:24`

## Integrated Review
**Status**: complete
**When**: 2026-12-07 14:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Dispatch**: resumed (agent aad85071e0d6e600f, resume 1 of 3)
**Reviews-read**: none

**PR**: #40 at `9a00fcd`
**Sources**: 2 (Local Review @ `9a00fcd` (covers `679c8e6` via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

No PR reviews or conversation comments. CI: one check-run, `build-and-test (jazzy)` on `9a00fcd`, not yet concluded ([run](https://github.com/rolker/ben_project11/actions/runs/47905637689/job/146929287955)); ci_wait is `never`. The previous Integrated Review's two README findings (Local Review (Pre-Push) @ `758e54e`, now stale) are fixed in c42f94c and a3bb220: README.md:16 ends "...and sources:" before the code block, and README.md:23-24 names the header of `scripts/simulator.bash`.

### Findings
- [x] (suggestion, Local Review @ `9a00fcd`) "the header of its `scripts/simulator.bash` gives their known limits": that header's "Known limits" list covers simulator.bash only, so "their" claims too much; change to "its known limits" — `README.md:24` (deferred: owner chose Merge, leave F1 (one-word README wording nit))

### False positives
- (gemini F1 / codex F1, cross-model, rounds 1-3) Restore the `rmw_cyclonedds_cpp` exec_depend in `package.xml` — rejected by owner decision at the plan checkpoint; marine_simulation's package.xml declares it and its script selects the RMW, while this package only compares the RMW name as a string.

## Checkpoint
**Status**: complete
**When**: 2026-12-07 14:58 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: findings
**Decision**: merge

Owner chose "Merge, leave F1": the one open finding (README.md:24 "their known limits" should be "its known limits") is deferred, not fixed. The cold read runs before the merge. CI at the time: build-and-test (jazzy) in progress on 9a00fcd (run 47905637689).

## Local Review
**Status**: complete
**When**: 2026-12-07 14:59 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #40 at `9a00fcd`
**Depth**: Standard (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 0 | **Suggestions**: 1

### Findings
- [ ] (suggestion) plan.md step 3 still says to keep the `rmw_cyclonedds_cpp` exec_depend; the owner chose to drop it, so the plan text contradicts the change (codex raised the drop as must-fix from it; judged the owner's decision, not a defect) — `.agent/work-plans/issue-39/plan.md:15`

## Integrated Review
**Status**: complete
**When**: 2026-12-07 15:00 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Dispatch**: resumed (agent aad85071e0d6e600f, resume 2 of 3)
**Reviews-read**: none

**PR**: #40 at `9a00fcd`
**Sources**: 2 (Local Review (cold read, codex) @ `9a00fcd` (covers `df16849` via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

No PR reviews or conversation comments. CI: `build-and-test (jazzy)` on `9a00fcd` still not concluded ([run](https://github.com/rolker/ben_project11/actions/runs/47905637689/job/146929287955)); ci_wait is `never`. The README.md:24 "their/its known limits" nit was deferred by the owner at the 14:58 checkpoint ("Merge, leave F1") and is not re-listed.

### Findings
- [x] (suggestion, records-only, Local Review (cold read) @ `9a00fcd`) plan.md step 3 still says to keep the `rmw_cyclonedds_cpp` exec_depend, which contradicts the owner's later decision recorded at the plan checkpoint to drop it. Shipped code is unaffected; the owner decides whether to amend the plan text or leave it, since the checkpoint already records the decision — `.agent/work-plans/issue-39/plan.md:15` (deferred: owner chose Merge now; the plan checkpoint records the decision to drop the dependency)

### False positives
- (codex, cold read; gemini F1 / codex F1 in earlier rounds) Must-fix: restore the `rmw_cyclonedds_cpp` exec_depend in `package.xml` — rejected by owner decision at the plan checkpoint; marine_simulation's package.xml declares it and its script selects the RMW, while this package only compares the RMW name as a string.

## Checkpoint
**Status**: complete
**When**: 2026-12-07 15:31 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: findings
**Decision**: merge

Owner chose "Merge now": the cold read's records-only note (plan.md step 3 still says keep rmw_cyclonedds_cpp; the plan checkpoint records the later decision to drop it) is deferred. CI at the time: build-and-test (jazzy) in progress on 9a00fcd (run 47905637689); ci_wait=never.
