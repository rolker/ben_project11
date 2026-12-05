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

## Plan Authored
**Status**: complete
**When**: 2026-12-05 04:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Plan**: `.agent/work-plans/issue-36/plan.md` at `fe1f9c5`

The work runs in three stages.

- **Stage 1** runs in this worktree, on a `-j 4` overlay build. It makes at least 5 sequential runs, each a CAMP-path line mission through `start_ben_sim.bash` on a private domain, with the shared router on 7447. Each run records:
  - the outcome and the error codes;
  - the s57 client's counts (pruned and not ready) and a fresh client's reply;
  - the plan pose counts against the local costmap window, from a narrow bag;
  - the NavigatorMutex lines, set next to the preempt and goal lines.
- **Also in Stage 1:** a client probe, simultaneous and delayed, on Zenoh and on Fast DDS. It separates s57_layer from rmw_zenoh.
- **An owner checkpoint** follows Stage 1.
- **Stage 2:** one fix per owning repo, in a package worktree on that repo's `rolling`, with a test, linked from #36.
- **Stage 3:** at least 9 of 10 completions, with the results under `results/`.

The s57 client is in rolker/s57_tools, not unh_marine_navigation. NavigatorMutex is logged by Nav2's NavigatorMuxer in bt_task_navigator. The likely cause is a same-navigator preempt, which is recorded only.

## Plan Review
**Status**: complete
**When**: 2026-12-05 04:46 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #36 — Ben sim on Rolling: missions do not complete (s57 client not ready, 0-pose plan, NavigatorMutex error)
**Plan**: `.agent/work-plans/issue-36/plan.md` at `fe1f9c5`
**Branch**: `feature/issue-36`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Staged investigation with an owner checkpoint; fixes go to owning repos as their own PRs. Matches the Issue Review's "tracking issue" reading. |
| Issue alignment | Good | All three Issue Review actions are folded in (three-way split with repeats, simultaneous and delayed client probe on two RMWs, done = repeated line completions logged under `results/`). Serves: "The project11 milestone: the ben standalone sim on Rolling, which gates the default-branch switch. Neither goals nor a design document are set for project11", consistent with the Issue Review. |
| File targeting | Needs work | Stage 1 sourcing (step 1) is incomplete; see finding 1. |
| Consequences | Good | Manifest pins, upstream rmw_zenoh draft, Jazzy backport as follow-up. |
| Principle alignment | Needs work | Evidence before claims: the probe's read-out over-concludes (finding 2). Owner deferrals respected. |
| ADR compliance | Good | ADR-0013 and ADR-0012 addressed. |
| ROS conventions | Good | No interface changes in Stage 1; fixes in owning packages with tests. |

Code claims checked in `~/project11/rolling`: s57_layer's client is in `core/src/s57_tools/s57_layer/src/s57_layer.cpp` (origin rolker/s57_tools), created with `rclcpp::create_client` and no callback group (lines 138-140); 5 s prune and `service_is_ready` gate confirmed (272-301). `NavigatorMuxer::startNavigating` is at `nav2_core/behavior_tree_navigator.hpp:124` and logs under `NavigatorMutex` (129); `onGoalReceived` calls it after `goalReceived` (365-368); Rolling `TaskNavigator::goalReceived` returns true at admission, preempts included (task_navigator.cpp 151-165); mission_manager's cancel code is commented out (`updateNavigator`). `feasible_path_handler.cpp:260`, `run_tasks.xml` IsPathValid, `grid_publisher.cpp:153` and `demo_boats_selftest.py` `line_mission`/`mission_command`/`line_reached` all as cited. Both claims hold.

### Findings

1. **File targeting / overlay layering** — Step 1 says the sim's sources "come from `env.sh`: the chain, then this overlay". This worktree's `env.sh` sources only underlay, core, platforms and this overlay; it omits sensors, simulation and ui. `start_ben_sim.bash` checks for `marine_simulation` (simulation layer) and exits without it. `env.sh` is fine for `build.sh`, but the driver must source the full chain (as #35's harness did: `ROS_CHAIN` through `/home/roland/project11/rolling/ui`, then `OVERLAY`). Step 7 should likewise be: full chain, then fix overlays (core before simulation), then this worktree's `platforms_ws/install/local_setup.bash` last. State this in steps 1 and 7.
2. **Principle alignment / probe read-out** — The probe is fair at the rmw level (rclpy and rclcpp both reach `rmw_service_server_is_available`, i.e. the rmw_zenoh graph cache), but not at the costmap's conditions: it runs in a separate, lightly loaded process, polls every 0.2 s (s57_layer checks readiness only when bounds need an update), and has no client created *before* the server, which is the likely order in the sim (costmap configures while s57_grids is still starting). Add a case (c), client created before s57_grids starts, and reword the "neither probe sticks" outcome as "not reproduced outside the costmap process" rather than "look at s57_layer": it still leaves rmw_zenoh-under-load open. Capturing rmw_zenoh graph-cache debug logging from the costmap's process in a stuck run would close that gap.
3. **Issue alignment / classifying modes** — The error codes do separate 107 from 103, and the per-run s57 counters and the costmap-window bag give each failure a cause signature, so the driver can tell the modes apart. But "5 runs, 5 more if fewer than 2 fail" bounds the failure count, not per mode: if one mode appears once, its cause rests on n=1 again (the Issue Review's concern). Add: run until each observed mode has at least 2 instances or 10 runs total, and report a mode seen once as unconfirmed.
4. **Constraints / nothing left running** — The plan says only a router the run started is stopped, but #35's harness, which the driver is modelled on, falls back to `pkill -INT -x rmw_zenohd` (line 100), which would kill the shared host router or another user's. Drop that fallback in `mission_run.bash`; if no started-router pid is known, report the leak instead of killing.

Constraints otherwise respected: the CAMP to mission_manager path is used as is, NavigatorMutex is record-only; #131 stays separate; `-j 4` (`MAKEFLAGS=-j4`, `--parallel-workers 4`, which `build.sh` passes through to colcon); runs are sequential on private domains.

Open questions are posed correctly for the owner: Q1 (repo for the s57 fix) is now a confirmation, since the code is verified in rolker/s57_tools; Q2 (whether a TaskNavigator-side fix touches the deferred path) and Q3 (9/10 vs 10/10) are genuine owner decisions. Not answered here.

### Summary

The plan is well staged, its code claims hold, and it respects the owner's deferrals. Before Stage 1, fix the sourcing chain (the sim will not start from `env.sh` alone), tighten the probe and its read-out, add a per-mode repeat rule, and drop the global router kill.

### Recommended Actions

- [ ] Steps 1 and 7: source the full Rolling chain (through ui) then the overlays, not `env.sh`; keep `env.sh` for `build.sh` only.
- [ ] Step 4: add a client-created-before-server case; read "no probe sticks" as "not reproduced outside the costmap", and capture rmw_zenoh graph logging in a stuck run.
- [ ] Step 3: per-mode repeat rule (each observed mode at least twice, or 10 runs; once = unconfirmed).
- [ ] `mission_run.bash`: no `pkill -x rmw_zenohd` fallback; stop only the router the run started.

## Checkpoint
**Status**: complete
**When**: 2026-12-05 04:47 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: Plan Review 43bcc6b needs-work; revise with its four fixes: full ROS chain through ui plus overlays in steps 1 and 7; repeat rule per mode (each mode seen >= 2 runs or 10 runs total, single-run modes reported unconfirmed); probe adds a client created before its server, and a no-repro result reads "not reproduced outside the costmap", with rmw_zenoh debug logs from the stuck process; driver must never pkill rmw_zenohd. s57_tools as the s57 repo is settled by the code, not an owner question.)
**After**: plan
**Decision**: revise

## Plan Authored
**Status**: complete
**When**: 2026-12-05 04:47 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Plan**: `.agent/work-plans/issue-36/plan.md` at `cbe78ba`

Revision 2 applies Plan Review 43bcc6b's four fixes, as recorded in Checkpoint cba898a:

1. **Full chain.** Steps 1 and 7 source the full chain through ui (`ROS_CHAIN`), then the overlays. `env.sh` is used only for the build.
2. **Repeat rule.** It is counted per mode: each mode seen needs at least 2 runs, or there are 10 runs in all. A mode seen once is reported as unconfirmed.
3. **The probe.**
   - It adds a client created before its server.
   - If no probe sticks, the result reads "not reproduced outside the costmap".
   - rmw_zenoh debug logs from the stuck controller_server settle the cause.
4. **The router.** The driver never runs `pkill rmw_zenohd`. A leak is reported, not killed.

The open question on s57_tools as the s57 repo is dropped, because the code settles it.

## Plan Review
**Status**: complete
**When**: 2026-12-05 04:48 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready

**Issue**: #36 — Ben sim on Rolling: missions do not complete (s57 client not ready, 0-pose plan, NavigatorMutex error)
**Plan**: `.agent/work-plans/issue-36/plan.md` at `cbe78ba`
**Branch**: `feature/issue-36`
**Serves**: The project11 milestone: the ben standalone sim on Rolling, which gates the default-branch switch (no project goals or design document set).

Delta review of cbe78ba (entry 54b95a2) against Plan Review 43bcc6b's four findings:

| Finding | Status | Notes |
|---|---|---|
| 1. Full chain | Resolved | Steps 1 and 7 source `ROS_CHAIN` (/opt/ros/rolling, then underlay through ui) then the overlays; `env.sh` is for the build only. |
| 2. Probe read-out | Resolved | Case (c), a client created before the server, is added; "no probe sticks" now reads "not reproduced outside the costmap"; rmw_zenoh debug logs from the stuck controller_server are the deciding evidence. |
| 3. Repeat rule | Resolved | Counted per mode: at least 5 runs, until each mode seen has 2 runs or 10 runs total; a mode seen once is unconfirmed. |
| 4. Router kill | Resolved | No `pkill rmw_zenohd`; only `start_ben_sim.bash` stops a router it started; a leak is reported, not killed. |

### Findings

1. **Minor (no re-review needed)** — The plan enables `rmw_zenoh_cpp:=debug` "in the stuck-client runs", but a run is not known to stick until it is under way. Enable it on the controller_server in every Stage 1 run (or note the log volume it costs), so a stuck run is never missed.

Open questions: both remaining ones (whether a TaskNavigator-side NavigatorMutex fix counts as touching the deferred CAMP to mission_manager path; 9/10 vs 10/10 acceptance) are genuine owner decisions and are posed correctly. Dropping the s57_tools question is right: the code settles it.

### Summary

All four findings are resolved. The plan is ready for Stage 1, with the debug logging turned on in every run.

### Recommended Actions

- [ ] Turn on `rmw_zenoh_cpp:=debug` for the controller_server in every Stage 1 run, not only in stuck ones.

## Checkpoint
**Status**: complete
**When**: 2026-12-05 04:50 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner (Q1 "No, fixable here (Recommended)": a NavigatorMutex fix in TaskNavigator does not touch the deferred CAMP->mission_manager path and is a candidate at the Stage 1 checkpoint. Q2 "10 of 10 (Recommended)": Stage 3 acceptance is 10 of 10.) Plus host: Plan Review a47b158 ready; its one fix applies in implementation without re-review: controller_server runs with --log-level rmw_zenoh_cpp:=debug in every Stage 1 run.
**After**: plan
**Decision**: proceed

## Implementation
**Status**: partial
**When**: 2026-12-05 06:24 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-36 at `314f79a`

Stage 1 complete; owner picks fixes. Results: `.agent/work-plans/issue-36/results/stage1/` (`summary.md`, `runs.csv`, `probes.csv`, `excerpts/`, `evidence/`, and the drivers). No code changed in any repository.

- **Runs.** 10 counted mission runs (1, 2, 6-13, domains 61-73, sequential). 0 of 10 drove the line as a line.
  - **Mode A** (runs 2, 6, 7, 12, 13), confirmed: planner 307 "Costmap timed out waiting for update".
  - **Mode B** (runs 8-11, plus run 1, which reached the end only by coasting), confirmed: follow_path 103 "0 poses".
  - Runs 3-5 are invalid: I edited the driver during run 3, which left its sim up. I stopped it by its process group. From then on, every run used a frozen driver copy.
  - Probe runs 14 and 15 (not counted) failed fast with planner_server unresponsive (mode D, unconfirmed).
- **A: a chart grid is lost in delivery**, so the global costmap is never current.
  - The lost grid is US2EC04M, the last one, published by a just-created transient_local publisher. Late joiners were also lost.
  - In run 15, a plain rclpy subscriber, subscribed beforehand, missed the same sample that the local costmap got.
  - This points at rmw_zenoh, not s57_layer.
  - Candidates: an upstream rmw_zenoh issue draft; a workaround in rolker/s57_tools (create the publishers up front or republish; S57Layer re-subscribes after a timeout).
- **B: the approach path's goal is never reached.**
  - On Rolling, SimpleGoalChecker's `path_length_tolerance` (default 1.0 m) is shorter than the last plan segment (about 1.45 m).
  - The line path is never sent, and the 0-pose abort follows when the plan leaves the window.
  - Candidates: rolker/ben_project11 `nav2_params.yaml` `general_goal_checker.path_length_tolerance`, or rolker/unh_marine_navigation (CrabbingPathFollower).
- **C (s57 client stuck "not ready"): not reproduced.**
  - Not seen in the costmaps, and not seen in the rclpy probes beside the sim or standalone (3x Zenoh and 3x Fast DDS, 10 min each).
  - `rmw_zenoh_cpp:=debug` yields no graph-cache lines in 0.14.2.
  - Single lost `get_datasets` replies (pruned after 5 s) were seen, alongside A.
- **NavigatorMutex: a false alarm on a same-navigator preempt.**
  - Rolling runs onGoalReceived at admission, and it calls startNavigating(this) while `this` is already current.
  - The trigger is mission_manager sending 3 goals within 3 ms per command; that is recorded only.
  - Candidate fix in TaskNavigator (unh_marine_navigation): stopNavigating(this) in goalReceived when it is current.
- **Cleanup.** Nothing left running, no domain held, 7447 free; no shared router was touched.

## Checkpoint
**Status**: complete
**When**: 2026-12-05 06:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner, at the Stage 1 checkpoint (Stage 1 entry e2931bd, partial by design). Mode A: "Workaround only" (fix in rolker/s57_tools, no upstream rmw_zenoh issue) -> opened rolker/s57_tools#70. Mode B: "Both" (set general_goal_checker.path_length_tolerance in ben's config/nav2_params.yaml here, under #36; CrabbingPathFollower follow-up) -> opened rolker/unh_marine_navigation#132. NavigatorMutex: "Leave it (Recommended)" (false alarm from mission_manager's triple goal; recorded only, for the owner's command-path review).
**After**: phase-failed
**Decision**: retry

## Checkpoint
**Status**: complete
**When**: 2026-12-05 06:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner (restates Checkpoint 3955c3d with the **Phase** field it lacked; decisions unchanged)
**After**: phase-failed
**Phase**: implement
**Decision**: retry

## Implementation
**Status**: partial
**When**: 2026-12-05 07:06 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-36 at `2ebf440`

Mode B fixed here; Stage 3 waits for s57_tools#70. This applies the owner's Stage 1 decisions (Checkpoints 3955c3d and b764e27).

- **`7777499`, mode B.**
  - `config/nav2_params.yaml` sets `general_goal_checker.path_length_tolerance: 4.5`.
    - The value is above the 1.45 m last segment seen in Stage 1, and equal to `xy_goal_tolerance`, so the XY tolerance alone decides, as on Jazzy.
    - It is the only Nav2 params file the sim uses, and the only goal checker.
  - `test/test_launch_and_config.py::test_goal_checker_path_length_tolerance` checks that every goal checker sets it, between 1.45 m and its `xy_goal_tolerance`.
  - test_launch_and_config: 80 tests, 0 failures.
- **`1c9005b`, the Stage 3 driver** in `results/stage3/`.
  - `send_line.py` counts `line_reached` only if the line was followed: the controller received the line's own path, or the line task finished without failing.
  - Reaching the end without following it is recorded as `at_end_without_following_s`.
  - `analyze.py` adds the follow columns and a mode column.
- **`2ebf440`, verification** in `results/stage2/`: 5 runs, one after another, on domains 81-85, using a frozen copy of the driver.
  - **Mode B: 0 of 5.** No "past the end" log and no 0-pose abort.
  - **Passes: runs 24 and 25** (51 s and 55 s). The approach goal was reached and the line's path was sent.
  - **Mode A: 3 of 5** (runs 21-23), counted separately. They wait for s57_tools#70.
    - Run 21 is an A variant: every grid was received but the costmap was still not current, 3 `get_datasets` replies were lost, and the navigator ended without failing the line, so the boat drifted.
- **NavigatorMutex** is recorded only.
- **Cleanup.** Nothing is left running, and no domain is held. Each run's own router was started and stopped on 7447. Nothing was pushed.

## Checkpoint
**Status**: complete
**When**: 2026-12-05 09:55 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: retry, carrying the owner's direction from s57_tools#70, where he stopped tiling: "There is a plan to change how charts are used and we don't have to use zenoh.")
**After**: phase-failed
**Phase**: implement
**Decision**: retry

s57_tools#70 is stopped, so Stage 3 no longer waits on it. Mode A, the lost grids, comes from rmw_zenoh 0.14.2's defaults (s57_tools#70 step 1, d6b8e91). The owner says the sims need not use rmw_zenoh.

Next stage: run the ben sim on rmw_cyclonedds_cpp, which passed 30 of 30 bringups in #35.
- First, 5 runs with the Stage 3 driver (1c9005b), using the param fix 7777499. Check whether every grid arrives, whether S57Layer becomes current, and whether the line is followed.
- If all 5 pass, make Cyclone the sim's RMW in `start_ben_sim.bash` and `ben_sim_env.bash`. The router steps go, and the READMEs are updated. Then run the 10-of-10 Stage 3 acceptance.
- If Cyclone fails differently, stop and report.

## Implementation
**Status**: complete
**When**: 2026-12-05 17:03 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-36 at `19049b3`

The sim now runs on Cyclone, and the 10-of-10 Stage 3 acceptance holds. This follows Checkpoint 00116c9. Results are in `.agent/work-plans/issue-36/results/stage4/` (`series/` and `acceptance/`, each with a `summary.md`).

- **`ca29dfc`, the 5 Cyclone runs** (runs 31-35, domains 91-95).
  - The driver is `results/stage4/mission_run_cyclone.bash`, a Cyclone copy of the Stage 3 driver. `send_line.py` and `analyze.py` are unchanged. It ran from a frozen copy.
  - The sim was started with `ros2 launch` directly, with `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` and #35's `CYCLONEDDS_URI` (`ParticipantIndex none`). The merged scripts were not used.
  - **5 of 5 followed the line.** Every local (6) and global (9) grid arrived in every run, and S57Layer became current.
  - There were 0 lost or pruned `get_datasets` replies, no "not ready" client, and no bringup stall (up in 11-12 s). Each run had 4 NavigatorMutex lines, as in Stage 2's passes.
  - Runs 33-35 each had one planner 307 at startup. The last global grid was still arriving 5 s after the mission was sent; the retry planned and the line was followed. That is a delay, not a loss. `analyze.py` labels those rows `A`.
- **`2fe0048`, Cyclone as the sim's RMW.**
  - `start_ben_sim.bash` exports Cyclone and the URI, naming an inherited URI it replaces. The router steps and the `ss` requirement are gone, and signal forwarding is unchanged.
  - `ben_sim_env.bash` does the same for joining shells.
  - `ben_core_launch.py` now warns for any RMW but Cyclone, zenoh included, citing #35 and #36.
  - `package.xml` now has an exec_depend on `rmw_cyclonedds_cpp` instead of `rmw_zenoh_cpp`. The README and the CMake comment are updated.
  - The router tests are replaced by stub tests:
    - the launch gets the RMW and the URI;
    - an inherited URI is named;
    - a missing package exits 2;
    - the launch's status is returned;
    - signals are forwarded and INT and QUIT are kept;
    - both scripts carry the same URI.
  - test_launch_and_config: 84 tests, 0 failures.
- **`19049b3`, the acceptance: 10 of 10** (runs 41-50, domains 71-80). The same frozen driver went through the changed scripts (`ros2 run ben_project11 start_ben_sim.bash`, `ben_sim_env.bash`).
  - Every grid arrived, and every line was followed (2 received plans each). There was no RMW warning, no 0-pose abort, and no lost reply.
  - Runs 44, 45, 47 and 50 had the same single startup 307, and each recovered.
- **For the owner: the sim's traffic is on the LAN.**
  - Cyclone joined 239.255.0.1 on `enp128s31f6`. That interface sent 130-473 MB per run, against 0.17 MB in 80 s idle.
  - The grids leave the host, and LAN hosts on the same `ROS_DOMAIN_ID` see the sim. Under rmw_zenoh's localhost router they did not.
  - Keeping it on loopback means forcing multicast on `lo` in the URI. That is untested here and would need a new acceptance.
- **Not changed:** the startup 307. A longer planner costmap wait, or sending the mission later, would remove it. Neither is needed for a pass.
- **Cleanup.**
  - No sim process is left, no domain is held, no rmw_zenohd ran, and 7447 is free.
  - Scratch run directories are in the session scratchpad and are removed at the end.
  - Nothing was pushed.

## Checkpoint
**Status**: complete
**When**: 2026-12-05 10:45 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner ("This machine only (Recommended)", asked whether the ben sim's Cyclone traffic should stay on this machine. The Stage 4 runs showed multicast to 239.255.0.1 on enp128s31f6, 130 to 473 MB per run.)
**After**: phase-failed
**Phase**: implement
**Decision**: retry

Restrict the sim's Cyclone traffic to this machine.
- **Config:** set the CYCLONEDDS_URI that `start_ben_sim.bash` and `ben_sim_env.bash` export to the loopback interface. This matches how the Zenoh setup behaved. CAMP then runs on this machine too, so say so in the README.
- **Check:** confirm on the LAN interface that the sim sends nothing beyond the idle baseline.
- **Acceptance:** rerun the 10-of-10 Stage 3 acceptance through the scripts, with the line followed in every run.

## Implementation
**Status**: complete
**When**: 2026-12-05 17:30 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-36 at `1a438e6`

The sim's Cyclone traffic now stays on loopback, and the 10-of-10 acceptance holds. This follows Checkpoint 803acbe (owner: "This machine only"). Results are in `.agent/work-plans/issue-36/results/stage4/acceptance_lo/` (`summary.md`).

- **`507ee0b`, loopback only.**
  - The `CYCLONEDDS_URI` that `start_ben_sim.bash` and `ben_sim_env.bash` export adds `<NetworkInterface name="lo" multicast="true"/>` and keeps `ParticipantIndex none`.
  - `lo` has no MULTICAST flag, so Cyclone must be told to use multicast there. Discovery then works by multicast on `lo`.
  - A pre-check with `ros2 topic pub` and `echo` on domain 97 got the message. The group was joined on `lo` only.
  - The README and the script headers now say the sim is local to this machine: CAMP, rviz and the CLI join from here, and no other host can.
  - The URI test is updated. test_launch_and_config: 84 tests, 0 failures.
- **`1a438e6`, the acceptance: 10 of 10** (runs 51-60, domains 81-90).
  - It used the same frozen driver, restored from `results/stage4/` with matching sha256s, through the changed scripts.
  - Every grid arrived and every line was followed. There was no lost reply, no 0-pose abort and no RMW warning.
  - Only 1 run had the startup planner 307, against 4 of 10 on the LAN interface. On loopback the grids land sooner.
- **Nothing of the sim leaves the machine.**
  - `enp128s31f6` sent 0.6-9.7 MB per run, against 130-473 MB before. Idle with no sim it sent 0.68 and 0.81 MB per 80 s.
  - At 30 s into every run, 239.255.0.1 was joined on `lo`, not on enp.
  - The sim's Cyclone transmit sockets are bound to 127.0.0.1.
  - In run 55, a per-process count of TCP sent to non-loopback peers came to 4.0 of enp's 5.0 MB, all from other processes on this machine (`agy` 3.95 MB). No sim process had a non-loopback connection.
  - A packet capture was not possible without root.
- **Recorded only:**
  - In run 56, CAMP logged one "Error in destruction of rcl subscription handle ... node_type_cache.c:226". It was left for the CAMP topic-discovery review.
  - NavigatorMutex logged 4 lines per run, as before.
- **Cleanup.** No sim process is left, no domain is held, no rmw_zenohd ran, and 7447 is free. Nothing was pushed.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-05 17:37 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-36 at `4fbca03`
**Base**: origin/rolling
**Depth**: Standard (reason: 8 code files, ~500 changed lines outside the evidence; RMW and env changes in the sim's start scripts)
**Must-fix**: 1 | **Suggestions**: 7
**Round**: 1 | **Ship**: continue — round 1: 1 must-fix; first round always re-reviews after fixes

Specialists: static (pytest 81 passed; shellcheck not installed), governance, plan drift (the deviations are covered by the owner checkpoints 00116c9 and 803acbe), Claude adversarial, gemini and codex (both complete). The CYCLONEDDS_URI XML is valid for Cyclone 11.0.1: every element is in libddsc.so.11.0.1, and acceptance_lo shows it applied (239.255.0.1 joined on lo only, transmit sockets bound to 127.0.0.1). No leftovers from the router code. The package.xml swap is correct. The ben_core_launch.py warning matches its tests.

### Findings
- [x] (must-fix) Inherited `ROS_AUTOMATIC_DISCOVERY_RANGE` and `ROS_STATIC_PEERS` are not handled. `rmw_cyclonedds_cpp` builds XML from them and puts it before `CYCLONEDDS_URI`. With `OFF`, the per-process discovery Tag isolates every node. With `LOCALHOST`, `AllowMulticast false` plus the URI's `ParticipantIndex none` probably breaks discovery. Export `ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET`, the setting acceptance ran with, and unset `ROS_STATIC_PEERS`, naming each replaced value. Do this in both scripts, and add stub tests for OFF and LOCALHOST (found by all 3 adversarial reviewers) — `scripts/start_ben_sim.bash:81-92`, `scripts/ben_sim_env.bash:26-32`
- [x] (suggestion) A held signal forwarded at line 126 can reach the `&` subshell before its `trap - INT QUIT` runs. INT is still ignored there, so it is lost, and the comment says the window is closed. Forward a held INT as TERM, or correct the comment — `scripts/start_ben_sim.bash:124-126`
- [x] (suggestion) The 32-participant cap is called "Cyclone's default", but it comes from the config `rmw_cyclonedds_cpp` generates (`ParticipantIndex auto`, `MaxAutoParticipantIndex 32`). Reword it in the README and both script headers — `README.md:20`, `scripts/start_ben_sim.bash:32-35`, `scripts/ben_sim_env.bash:12-13`
- [x] (suggestion) README lists are broken: "The script then runs ..." continues the ParticipantIndex bullet, and the known-limits bullets join the URI list. Add blank lines — `README.md:20-23`
- [x] (suggestion) The comment says "the XY tolerance alone decides". The path-length check measures the remaining plan along its curve, so it can still reject a pose inside 4.5 m. Describe the two checks separately — `config/nav2_params.yaml:67-73`
- [x] (suggestion) The RMW warning checks only `RMW_IMPLEMENTATION`. A direct launch on Cyclone without the sim's URI goes to the LAN with no warning. Check the URI too, or document it — `launch/ben_core_launch.py:23-36`
- [x] (suggestion) Tests: parse `SIM_URI` with ElementTree and assert the lo/multicast and ParticipantIndex paths. Cover the daemon stop, the pre-launch exits (130/143/129) and the held-signal path, none of which a test checks now — `test/test_launch_and_config.py:450-470`
- [x] (suggestion) Quote `"$__ben_sim_uri"` and `"$BEN_SIM_CYCLONEDDS_URI"` in the exports (the value has spaces; bash is safe, other shells sourcing the file may not be) — `scripts/ben_sim_env.bash:31`, `scripts/start_ben_sim.bash:92`

## Implementation
**Status**: complete
**When**: 2026-12-05 17:45 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-36 at `3736d61`
**Addressed**: Local Review (Pre-Push) at `4fbca03` (2026-12-05 17:37 -05:00)
**Commits**: d8c8d9f, 5fe5e98, 901c2f3, 69affd8, 79dadd2, f517a0a, 6a6b7ee, 3736d61

### Actions
- [x] (must-fix) Both scripts export `ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET` and unset `ROS_STATIC_PEERS`, naming an inherited non-SUBNET range or a peer list on stderr; header, README and stub tests (OFF, LOCALHOST, SUBNET, unset, empty, peers alone) for both scripts — `scripts/start_ben_sim.bash`, `scripts/ben_sim_env.bash` (d8c8d9f)
- [x] (suggestion) A held signal is forwarded as TERM, since INT may still be ignored in the job; comment corrected — `scripts/start_ben_sim.bash` (5fe5e98)
- [x] (suggestion) The 32-participant cap is attributed to the configuration rmw_cyclonedds_cpp generates — `README.md`, both script headers (901c2f3)
- [x] (suggestion) README lists separated from paragraphs by blank lines — `README.md` (69affd8)
- [x] (suggestion) XY and path-length goal checks described separately — `config/nav2_params.yaml` (79dadd2)
- [x] (suggestion) `rmw_warning` also warns on Cyclone when `CYCLONEDDS_URI` is unset, a file, or does not name lo; tests, README and header updated — `launch/ben_core_launch.py` (f517a0a)
- [x] (suggestion) Tests: SIM_URI parsed with ElementTree; daemon stop; pre-launch exits 130/143/129; held signal kept as TERM. For the pre-launch exits the traps now go in before the first command — `test/test_launch_and_config.py`, `scripts/start_ben_sim.bash` (6a6b7ee)
- [x] (suggestion) CYCLONEDDS_URI exports quoted — both scripts (3736d61)

### Verification
- test_launch_and_config: 106 passed (3 consecutive runs); test_bt_navigator_params: 1 passed (`colcon test --packages-select ben_project11 --parallel-workers 4`).
- End to end on private domains: `ros2 topic pub`/`echo` with `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` and `ROS_STATIC_PEERS=192.0.2.1;192.0.2.2` inherited.
  - Domain 93, the old settings (sim URI, inherited range and peers kept): no message in 25 s.
  - Domains 94 and 95, through `ben_sim_env.bash` (before and after the later commits): both inherited values named, message received; 239.255.0.1 joined on `lo` only; the transmit socket bound to 127.0.0.1.
  - `enp128s31f6` sent 80 KB and 100 KB in the 22 s runs, against a 129 KB idle baseline over 22 s (other processes on this machine). No packet capture (no root).
- No new acceptance: SUBNET is the default the 10 of 10 ran with (the driver unset the range; no static peers were set), the sim URI is unchanged, and the warning stays silent with the sim's URI. The signal changes touch only the start and the pre-launch window.
- Cleanup: no pub, echo or daemon left; the reviewer's four untracked `review-*` files deleted, not committed; nothing pushed.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-05 17:51 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-36 at `53de499`
**Base**: origin/rolling
**Depth**: Standard (reason: whole-branch diff as in round 1: 8 code files, signal handling and RMW/env changes in the sim's start scripts)
**Must-fix**: 1 | **Suggestions**: 4
**Round**: 2 | **Ship**: continue — round 2: 1 must-fix, a correctness concern with a choice of fix (resend vs marker), not marked mechanical

Specialists: static (bash -n clean; colcon test 109 passed, 0 failures; shellcheck not installed; flake8 hits in ben_core_launch.py are the file's existing 2-space style), governance (no concerns; the Cyclone and loopback decisions are owner checkpoints), plan drift (none beyond the checkpointed deviations), Claude adversarial, gemini and codex (both complete). All 8 round-1 items are addressed as the Implementation entry 53de499 says: SUBNET exported and static peers unset in both scripts with tests; the 32-cap wording; README lists; nav2 comment; URI quoted; ElementTree, daemon-stop and pre-launch exit tests. Dropped: codex's `context.environment` point (in Rolling's launch it returns `os.environ`, so the warning sees SetEnvironmentVariable), codex's URI-disclosure and readonly-variable points, gemini's empty-URI, package.xml, tolerance-bound and plan-drift points.

### Findings
- [x] (must-fix) A TERM sent to the launch job before its bash has reset the inherited traps is lost: the child's bash catches it with the parent's trap handler and drops it at the reset, and the launch keeps running. Reproduced here 5 of 200 runs (subagent: 3/300, 4/400) with `exec sleep` in place of the launch. It hits the held signal (line 154) and a signal forwarded right after `launch_pid=$!` (line 100, also gemini for INT). The header and the comment at lines 88-94 say TERM is not lost. Fix: e.g. a marker file the parent writes before forwarding and the child checks after `trap - INT QUIT` (exit 143 if present), or resend while `kill -0` succeeds after a short delay (subagent: 0/400 lost); or correct the comments — `scripts/start_ben_sim.bash:88-109,151-154`
- [x] (suggestion) `rmw_warning`'s substring check stays silent for a URI that lists `lo` plus a LAN interface, puts it in a `<Domain id=...>` for another domain, or in an XML comment; it warns on an equivalent element with other attribute order. Compare with the script's exact URI, or parse it (found by codex, gemini and Claude) — `launch/ben_core_launch.py:22,37`
- [x] (suggestion) `assert_discovery_named` with an unset value checks for the literal `...=None`, so its negative assertion is vacuous in the None cases; assert the prefix is absent — `test/test_launch_and_config.py:532-535`
- [x] (suggestion) The pre-launch signal test depends on the stub's `sleep 1` (a loaded runner can reach the launch first); use a handshake file. The held-signal test only checks `on_signal` extracted by sed, not the forward at line 154 — `test/test_launch_and_config.py:566-568,678-704`
- [x] (suggestion) README says `ben_sim_env.bash` names each inherited value it replaces, but it replaces `RMW_IMPLEMENTATION` silently; name it as `start_ben_sim.bash` does, or reword — `README.md:68`, `scripts/ben_sim_env.bash:30`

## Implementation
**Status**: complete
**When**: 2026-12-05 18:06 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-36 at `55e9ffc`
**Addressed**: Local Review (Pre-Push) at `53de499` (2026-12-05 17:51 -05:00)
**Commits**: 65777e8, 6bc211a, f24cf0d, 9565b1c, 55e9ffc

### Actions
- [x] (must-fix) Lost signal at the launch job's start: the parent writes the signal to a marker file in a private `mktemp -d` directory before it forwards anything; the job resets its traps (`trap - INT QUIT TERM HUP`), reads the marker and exits 130 (INT) or 143 (TERM) instead of exec'ing launch. The direct forward stays. Two more loss paths came up while measuring and are fixed in the same commit: (1) after `trap - INT`, the job's bash still catches INT itself (SigCgt bit set) and drops it at the exec, so `forward()` sends INT as TERM while the job's command line is still the script's (TERM has its default disposition there); (2) an EXIT trap for the cleanup made bash catch TERM in the job too (12/1000 lost with it), so there is no EXIT trap and `end()` removes the directory on every exit path (package missing, pre-launch signal, launch exit). Comments and header corrected — `scripts/start_ben_sim.bash` (65777e8)
- [x] (suggestion) `rmw_warning` parses the URI: warns unless the `NetworkInterface` list of the Domains that apply to the active domain (`ROS_DOMAIN_ID`; no id or `any` apply to all) is exactly `lo`; comments dropped, attribute order and namespace ignored; `NetworkInterfaceAddress`, a file or non-XML warns. 9 no-warning and 13 warning cases — `launch/ben_core_launch.py`, `README.md` (6bc211a)
- [x] (suggestion) `assert_discovery_named` asserts the line's prefix is absent when the value should not be named — `test/test_launch_and_config.py` (f24cf0d)
- [x] (suggestion) Pre-launch signal test: the stub holds the package check until the test writes `pkg_go` after sending its signal. Held-signal test: runs the script's own signal functions and launch block (from `launching=1` to the held-signal line, guarded to end at `forward "$pending"`), wraps `forward` to record what that line passes, and checks the marker and that launch never ran; a new test checks INT goes as TERM before the exec and as INT after it; every start_ben_sim run asserts its marker directory is gone — `test/test_launch_and_config.py` (65777e8)
- [x] (suggestion) `ben_sim_env.bash` now names an inherited RMW other than Cyclone on stderr; the README lists what it names; test asserts it — `scripts/ben_sim_env.bash`, `README.md` (9565b1c)

### Verification
- Race reproduction, the reviewer's method: a stub `ros2` whose `launch` is `exec sleep 30`; the signal sent to the script 0 to 0.3 ms after it prints its join line; lost = the script still running 3 s later. Before (43343a3's script): TERM 1/400, 0/400, 3/1000, 0/1000 (4 of 2800); INT 3/400, 31/400, 17/400, 22/400 (73 of 1600). First attempt (marker plus an EXIT trap): TERM 12/1000 and 7/400 lost, INT 2/400. Final (65777e8): TERM 0/1000, INT 0/1000 and 0/400, HUP 0/400. No marker directory and no `sleep 30` left after the runs.
- `colcon test --packages-select ben_project11 --parallel-workers 4`: 127 tests, 0 errors, 0 failures, 0 skipped, 4 consecutive runs.
- No sim run. No processes left; no untracked `review-*` files; scratch files removed; nothing pushed.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-05 18:08 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-36 at `02688c5`
**Base**: origin/rolling
**Depth**: Standard (reason: round 3 convergence check per handoff)
**Must-fix**: 0 | **Suggestions**: 1
**Round**: 3 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Scope: the round-2 findings (Local Review at `53de499`) and the fix diff `43343a3..02688c5`. Cross-model: skipped (round-3 convergence check, per handoff). Static: `bash -n` clean on both scripts; shellcheck not installed; `test.sh --packages-select ben_project11 --parallel-workers 4`: 127 tests, 0 errors, 0 failures. Governance: no concerns (Cyclone and loopback-only are owner checkpoints). Plan drift: none; the two steps beyond the host's spec (no EXIT trap; INT sent as TERM until the job execs) are fixes for loss paths the implementation measured, inside the round-2 must-fix. Adversarial (lead, inline, not a fresh subagent): read the signal paths. A TERM that reaches the job before its `trap -` runs the inherited `on_signal` there (launch_pid is empty in the job), which writes the marker, so the job exits at the check. INT is sent as TERM only while `/proc/<job>/cmdline` equals the script's. Every exit path goes through `end()` except the mktemp failure, which has no directory to remove. The wait loop is unchanged. Race check with the reviewer's method (stub `ros2 launch` = `exec sleep 30`, signal sent right after the join line): TERM 0/300 lost (143 every time), INT 0/300 (130 x281, 143 x19), HUP 0/200 (143 x199, 129 x1, the HUP that came before `launching=1`). No marker directory and no `sleep 30` was left. Normal start, launch status 5, forwarding to a running launch (status 7) and the pre-launch statuses 130/143/129 are all covered by passing tests. `rmw_warning` parse: probed 14 more URIs. It fails safe: a fragment without a root, a list, a NUL, `id="ANY"`, `id="00"`, an autodetermine entry, a name with a space, and a specific Domain adding eth0 all warn. Leading whitespace, an XML declaration and an internal entity that expands to lo stay silent, which is correct. Nothing it does not understand passes silently.

All 5 round-2 items are addressed as the Implementation entry 02688c5 says.

### Findings
- [ ] (suggestion) The header says a signal during the job's start ends it with 130 for INT, but INT is forwarded as TERM while the job is still bash, which can end it with 143 first (19 of 300 here; the held-signal test already accepts {130, 143}). Say "130 for INT, or 143 when the forwarded TERM ends the job first" — `scripts/start_ben_sim.bash:17-19`

## Checkpoint
**Status**: complete
**When**: 2026-12-05 12:40 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: round-3 pre-push review e034006 approves, with 0 must-fix and ship recommended. Its one suggestion is wording only, in the start_ben_sim.bash header at lines 17-19: an INT during the start can end with 143. It is carried to the post-push review.)
**After**: publish
**Decision**: publish

## Integrated Review
**Status**: complete
**When**: 2026-12-05 18:12 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #38 at `1ff0991`
**Sources**: 2 (Local Review (Pre-Push) @ `02688c5` (covers 1ff0991 via bookkeeping; entry e034006), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

No GitHub reviews or conversation comments on the PR (no Copilot review was requested; that is the ordinary case). CI: the one check, build-and-test (jazzy), concluded success on 1ff0991 (run 47580846594). It builds on Jazzy only; the Rolling build and tests are the local ones (127 tests, 0 failures, at 02688c5). The owner's decisions (Cyclone for the sim, Mode B path_length_tolerance here, s57_tools#70 stopped, Cyclone traffic on loopback only) are checkpoints in this file and are not reopened.

### Findings
- [x] (suggestion, Local Review (Pre-Push) @ 02688c5) The header says a signal during the job's start ends it with 130 for INT, but INT is forwarded as TERM while the job is still bash, so it can end with 143 (19 of 300 in the round-3 race check; the held-signal test already accepts {130, 143}). Confirmed against the code: lines 17-19 still read "(130 for INT, 143 for TERM and HUP)". Reword to "130 for INT, or 143 when the forwarded TERM ends the job first". Wording only, not must-fix. — `scripts/start_ben_sim.bash`

### False positives
None.

## Checkpoint
**Status**: complete
**When**: 2026-12-05 13:05 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: Integrated Review ae2430c has one open finding, the wording of the start_ben_sim.bash header at lines 17-19. It is one comment line, cheaper to fix than to defer. The PR body does have a `## Decision summary`; the triage's "none yet" was wrong.)
**After**: findings
**Decision**: address

## Implementation
**Status**: complete
**When**: 2026-12-05 18:13 -05:00
**By**: Claude Code Agent (opus)

**PR**: #38 at `c488882`
**Addressed**: Integrated Review at `1ff0991` (2026-12-05 18:12 -05:00)
**Commits**: c488882

### Actions
- [x] Header said an INT arriving while the job is being started ends it with 130; reworded to "130 for INT, or 143 when the TERM it is forwarded as ends the job first; 143 for TERM and HUP". Comment only, no code change. The block comment at line 97 (the marker check's own status) and the test docstring ("130, 143") were already accurate and left as is. — `scripts/start_ben_sim.bash:17-20`

### Checks
- `colcon test --packages-select ben_project11 --parallel-workers 4`: Summary: 127 tests, 0 errors, 0 failures, 0 skipped

## Local Review
**Status**: complete
**When**: 2026-12-05 18:15 -05:00
**By**: Claude Code Agent (Claude Opus 5.5)
**Verdict**: approved

**PR**: #38 at `d8f331b`
**Depth**: Light (reason: scoped per handoff: the only code change since the Integrated Review at ae2430c is a 3-line comment fix, c488882; the whole PR had three pre-push rounds, the last approved at e034006)
**Must-fix**: 0 | **Suggestions**: 0

Checked: `git diff ae2430c HEAD` touches only `scripts/start_ben_sim.bash` (header lines 17-20, comment only) and this progress.md. The new wording matches the code: on_signal records INT/TERM in the marker (HUP recorded as TERM), the job exits 130/143 from the marker after `trap - INT QUIT TERM HUP`, and forward() sends INT as TERM while the job is still bash, which ends it with 143 under the default TERM disposition. `bash -n` passes; shellcheck is not installed on this machine. Cross-model not dispatched (scoped re-check of a comment-only change).

### Findings
- [ ] No issues found. LGTM.

## Integrated Review
**Status**: complete
**When**: 2026-12-05 18:21 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #38 at `9be815e`
**Sources**: 2 (Local Review @ `d8f331b` (covers 9be815e via bookkeeping; approved, 0 findings), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

No GitHub reviews or conversation comments on the PR (no Copilot review was requested; that is the ordinary case). The one open finding of the previous Integrated Review (at `1ff0991`, the start_ben_sim.bash header wording) was fixed in c488882; checked against the code: `scripts/start_ben_sim.bash` lines 17-20 now read "130 for INT, or 143 when the TERM it is forwarded as ends the job first; 143 for TERM and HUP". The Local Review (Pre-Push) at `02688c5` that raised it is listed as stale by the sources helper and is closed by that fix. The Local Review at `d8f331b` approved with 0 must-fix and 0 suggestions; its "No issues found" line is not a finding. CI: the one check, build-and-test (jazzy), concluded success on 9be815e (run 47581355844, 3m11s). It builds on Jazzy only; the Rolling build and tests are the local ones (127 tests, 0 failures). The PR body has a `## Decision summary`.

### Findings
None.

### False positives
None.

## Checkpoint
**Status**: complete
**When**: 2026-12-05 13:40 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner ("Merge now (Recommended)")
**After**: merge
**Decision**: merge
