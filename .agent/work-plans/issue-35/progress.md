---
issue: 35
---

# Issue #35 — Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs

## Issue Review
**Status**: complete
**When**: 2026-12-04 13:49 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)

**Issue**: #35

### Scope Assessment

**Well-scoped?** Partly. The investigation (to-do 1 and 2) and the fix (3) are separate pieces of work, and the fix cannot be sized until the measurements are in. To-do 4 (the `map_tide` transform failure) is a separate cause. It appeared in 1 of the 3 runs at 5000 ms, and a discovery change may not touch it. Suggest treating 1-2 as this issue's first phase and splitting 4 into its own issue unless the measurements show a common cause.
**Right repo?** Undecided, and this is the main question. The stall shows in ben_project11 (`config/nav2_params.yaml` sets `wait_for_service_timeout: 1000`), but the candidate fixes live in three places:
- ben_project11: the timeout and other params, or activation order in its launch files.
- unh_marine_simulation: `simulator_launch.py` (marine_simulation), where simulation#96 was fixed and the 4-boat demo also launches.
- Workspace or environment level: `ROS_AUTOMATIC_DISCOVERY_RANGE`, the Fast DDS discovery server, or the RMW settings. These apply to every project, not only ben.
The measurements decide this. If a discovery setting fixes it, the fix goes at the widest level it works at (environment or launch setup shared by both sims), not in ben's params. Raising the timeout in ben's params would only hide it, and 5000 ms already failed. Suggest the plan names the owning repository after the measurements, and files a linked issue in that repository if it is not ben_project11.
**Serves**: none stated. ben_project11 records no goals or design document that `project_setting.sh` could find (the project is not registered). Context: the ben sim on Rolling is goal 1, per the owner's sim-target decision.
**Design picture?** No change expected. If the fix moves discovery settings into the launch setup, or changes how the launch manager treats a delegated Nav2 group, that touches launch_manager.md (unh_marine_autonomy `docs/launch_manager.md`). It would need a separate question to the owner.
**Dependencies**: rolker/unh_marine_navigation#127 part 2 (builds the Nav2 packages on Rolling; the fixes there are already tested). rolker/unh_marine_simulation#96 (closed, related failure) and the launch manager design (a ladder that restarts a group would hide this stall, not fix it). Out of scope and correctly left out: the `done_hover` timing, which belongs to the deferred mission_manager command review.

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| Verify before claiming | Action needed | The cause is an unproven guess (Fast DDS 3.6.3 against 2.x, load around 7). The plan should treat discovery timing as a hypothesis, give each measurement a command and a recorded result, and not choose a fix before they exist. The load average (about 7) is also a variable: record it for every run. |
| Know whether it works | Action needed | "5 of 5 runs" cannot tell a fix from luck for a failure that is intermittent (see Recommendations). The plan needs a run count, the load during the runs, and the number of runs kept as evidence. |
| Put each thing at the level it applies to | Watch | Where the fix goes depends on the measurements (see Right repo). Avoid a ben-only workaround for a problem that also affects the 4-boat demo. |
| Small steps; step back when they stop converging | Watch | Four measurements plus three possible fixes plus a separate transform bug is a lot for one PR. Order the work by cost and stop at the first measurement that explains the stall. |
| Leave in a project only what it chose to carry | Watch | Run logs, scratch params and measurement tables should not be committed to ben_project11 unless the project chose to carry them. |
| Only what's needed | OK | Retry activation or activation order should be built only if the measurements leave a stall that settings do not remove. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| 0013 | Yes | Entries go to progress.md through `review_progress.sh persist`. |
| 0014 | Yes | Phase handoff through run-issue. |
| 0001 / 0017 | Maybe | Only if the fix changes how the parts fit (a discovery setup shared by workspace and sims); then the design document changes, not a new ADR. |
| Others | No | |

### Consequences

- If the fix is an environment or launch-level discovery setting, the 4-boat demo and the launch manager's `launch_manager_proto` tests should be run with it; simulation#96 should get a pointer to the result.
- If the timeout changes, check the other Nav2 param files that carry the same `wait_for_service_timeout`.

### Recommendations

- Name the owning repository in the plan after the measurements, not before; say in the plan that ben_project11, unh_marine_simulation and the environment are all candidates, and file a linked issue in another repository if the fix belongs there.
- The Jazzy baseline runs on deadpool, which this session cannot reach and which needs the owner's request. In the plan, mark it as an owner-requested step and keep it out of the critical path: do the three local measurements first (light load, `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, the Fast DDS discovery server) and write down the exact command, launch file and run count for deadpool so its agents can run it as given. A fix may be planned and implemented before the baseline returns, but the PR should say whether the baseline was run, not claim Rolling-only causes. simulation#96 (deadpool, Jazzy, load about 3, 4 of 6 passed) is already partial Jazzy evidence and should be cited as such, not as a baseline for this launch.
- Change the pass criterion from 5 of 5. At the observed rate of about 2 failures in 3 runs (3 of 3 failed at 1000 ms), 5 clean runs would pass by chance about 13% of the time at a 1-in-3 failure rate, and a fix that only cuts failures to 1 in 5 would pass 5 of 5 about a third of the time. Suggest 20 runs per configuration, all of which must reach "Managed nodes are active": a 1-in-3 failure rate would pass 20 of 20 with probability under 0.1%, and 20 clean runs bound the true failure rate below about 14% at 95% confidence (the rule of three). Use the same load for baseline and fix runs, since load is a suspect. If 20 runs per configuration are too costly for the measurement phase, use 10 to rule configurations out and keep 20 for the final fix.
- Split to-do 4 (`map_tide` transform) into its own issue unless a measurement shows the same cause.
- Record the load average, RMW version and run count with every result so the measurements can be compared with deadpool's.

### Actions
- [ ] The cause is an unproven guess (Fast DDS 3.6.3 against 2.x, load around 7). The plan should treat discovery timing as a hypothesis, give each measurement a command and a recorded result, and not choose a fix before they exist. The load average (about 7) is also a variable: record it for every run.
- [ ] "5 of 5 runs" cannot tell a fix from luck for a failure that is intermittent (see Recommendations). The plan needs a run count, the load during the runs, and the number of runs kept as evidence.
- [ ] Name the owning repository in the plan after the measurements, not before; say in the plan that ben_project11, unh_marine_simulation and the environment are all candidates, and file a linked issue in another repository if the fix belongs there.
- [ ] Jazzy baseline on deadpool: mark it in the plan as an owner-requested step outside the critical path; do the three local measurements first, write the exact command, launch file and run count for deadpool's agents, and have the PR say whether the baseline was run.
- [ ] Change the pass criterion from 5 of 5 to 20 runs per configuration, all reaching "Managed nodes are active" (10 per configuration to rule configurations out), at the same load for baseline and fix runs.
- [ ] Split to-do 4 (`map_tide` transform) into its own issue unless a measurement shows the same cause.
- [ ] Record the load average, RMW version and run count with every result so the measurements can be compared with deadpool's.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 13:49 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: proceed; no scope change. Decisions for owner veto: pass criterion 20/20 per configuration at recorded, matched load (10 runs enough to rule a configuration out); the owning repository is named after the measurements; the Jazzy baseline is written as a runnable step for deadpool, off the critical path, run only on the owner's request; the map_tide transform failure stays recorded and is measured alongside (count per run), split to its own issue only if the owner says so)
**After**: issue-actions
**Decision**: proceed

## Plan Authored
**Status**: complete
**When**: 2026-12-04 13:51 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-35/plan.md` at `7e5375e`

Two-stage plan. Stage 1 measures five configurations (baseline at matched load 7, idle, ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST, Fast DDS discovery server, optional Cyclone which is not installed) with a harness kept as Appendix A in the plan (scratch copy, not in scripts/), 10 runs to rule out and 20 of 20 to accept, about 2 hours wall, then stops for the owner's checkpoint; the Jazzy baseline is an owner-requested deadpool step. Stage 2 is a conditional fix table using real Nav2 9113449e lifecycle_manager and BT parameters, with the owning repository named after the results.
