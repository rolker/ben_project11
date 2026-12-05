---
issue: 36
---

# Issue #36 — Ben sim on Rolling: missions do not complete

## Issue Review
**Status**: complete
**When**: 2026-12-05 12:00 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)

**Issue**: #36

### Scope Assessment

**Well-scoped?** Partly. It is an investigation of three suspected causes plus an end-to-end acceptance. The three "To find out" items are separable, and the fixes will land in other repositories, so expect this to be a tracking issue that spawns or links per-repo fixes. It is not a single PR.
**Right repo?** Yes for the acceptance and the sim scripts. The causes probably sit in unh_marine_navigation (s57_layer, planner, costmap), unh_marine_autonomy (mission_manager) or rmw_zenoh upstream; each fix goes to the repo that owns the code.
**Serves**: the project's milestone of the ben standalone sim on Rolling, which gates the default-branch switch. The project's own design document is not read here, so "none" is recorded for a design section.
**Design picture?** No change, as long as the NavigatorMutex finding stays a record and no redesign of the CAMP to mission_manager path is made.
**Dependencies**: #35 (done, PR #37); unh_marine_navigation#131 (TaskNavigator crash guard, separate); the owner's later review of the CAMP to mission_manager path.

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| Only what's needed | OK | The milestone is the goal. |
| Put each thing at the level it applies to | Watch | Fixes belong in the owning repos, not in ben_project11; file or link issues there only when a cause is confirmed. |
| Owner deferral: CAMP to mission_manager path | Watch | Record the NavigatorMutex evidence (real double request or false alarm); do not fix or file piecemeal. |
| Evidence before claims | Watch | Run 1 and run 2 failed differently, with n=1 each. Repeat runs are needed before naming a cause, and the stale-Zenoh-view idea is unproven. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| ADR-0013 (progress timeline) | Yes | Record findings in progress.md. |
| Others | No | No workspace infrastructure is changed. |

### Consequences

- If rmw_zenoh is at fault, an upstream issue and a workaround note in `scripts/start_ben_sim.bash` or its docs.
- Cross-repo fixes need the manifest pins updated (project11.manifest.yaml) after they merge.

### Recommendations

- Split the investigation into three steps (s57 get_datasets client, 0-pose plan, NavigatorMutex record), and run each several times, since the two failures differ.
- Reproduce the s57 client "not ready" with a client created at the same time as the server and with a delayed one, on Zenoh and again on another RMW if feasible, to separate s57_layer handling from rmw_zenoh.
- Define "done" as a concrete CAMP-commanded line mission, with N repeated completions and logs kept under `.agent/work-plans/issue-36/results/`, so the milestone is checkable.

### Actions
- [ ] Split the investigation into three steps (s57 get_datasets client, 0-pose plan, NavigatorMutex record), and run each several times, since the two failures differ.
- [ ] Reproduce the s57 client "not ready" with a client created at the same time as the server and with a delayed one, on Zenoh and again on another RMW if feasible, to separate s57_layer handling from rmw_zenoh.
- [ ] Define "done" as a concrete CAMP-commanded line mission, with N repeated completions and logs kept under `.agent/work-plans/issue-36/results/`, so the milestone is checkable.

## Checkpoint
**Status**: complete
**When**: 2026-12-05 04:42 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: the three Actions are approach, folded into the plan: stage the work with repeat runs; reproduce the s57 "not ready" with simultaneous and delayed clients; done = repeated line-mission completions with logs under results/. Agents command the mission through the same ROS interface CAMP uses; the owner's own CAMP run is the final acceptance and the default-branch gate.)
**After**: issue-actions
**Decision**: proceed
