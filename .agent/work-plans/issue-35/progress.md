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

## Plan Review
**Status**: complete
**When**: 2026-12-04 13:53 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #35 — Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs
**Plan**: `.agent/work-plans/issue-35/plan.md` at `7e5375e`
**Branch**: `feature/issue-35`
**Repository**: rolker/ben_project11

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Measure, stop, then fix; Stage 2 repository named after results, as the checkpoint decided. |
| Issue alignment | Good | Every Issue Review action is addressed (hypothesis framing, 10/20 counts, load recorded, owner-named repo, Jazzy step off the critical path, map_tide counted). Serves: "None recorded: ben_project11 has no goals or design document. Context: the ben sim on Rolling is the owner's goal 1." Accepted (no project goals to cite). |
| File targeting | Good | Stage 1 commits nothing but plan and progress; Stage 2 candidates listed. |
| Consequences | Good | Shared-level fix -> 4-boat demo, launch_manager_proto tests, simulation#96 pointer; timeout -> other param files. |
| Principle alignment | Needs work | "Verify before claiming": the harness would record some results wrongly (findings 1-4) and the series has no gate that the baseline reproduces the stall (finding 6). |
| ADR compliance | Good | 0013/0014 as stated; 0001/0017 only if a shared discovery setup moves. |
| ROS conventions | Needs work | Discovery-server setup is right in substance for Fast DDS 3.6.3 but drop the deprecated `-i 0`; the Fast DDS version command names a package that does not exist on Rolling (finding 1). |

### Findings

1. **[Harness: versions]** `dpkg -l ros-rolling-fastrtps` finds nothing: on this machine the package is `ros-rolling-fastdds` 3.6.3 (rmw is `ros-rolling-rmw-fastrtps-cpp` 9.6.2). Jazzy is still `ros-jazzy-fastrtps` (2.14). Also replace `ros2 doctor --report` with `echo ${RMW_IMPLEMENTATION:-rmw_fastrtps_cpp}` plus the rmw dpkg line: the doctor creates a node and may start a ros2 daemon on a measurement domain.
2. **[Harness: teardown]** `kill -INT` then a fixed `sleep 5` then `kill -KILL` cuts across ros2 launch's own SIGINT -> 5 s -> SIGTERM -> 5 s escalation, so most runs end in SIGKILL, which leaves Fast DDS shared-memory segments (/dev/shm already holds 335 `fast*` entries). Domains 61-70 are reused by every configuration, so a survivor from one series sits on the next series' domain. "Remove stray ... processes" is prose only. Make it code: poll for the process group to exit (up to about 15 s), then KILL; then check that no process carries this run's `ROS_DOMAIN_ID` (scan `/proc/*/environ`) and abort the series if one does; run `fastdds shm clean` between runs. (The `setsid` + `$!` process-group handling itself is correct: in a non-interactive script the background child is not a group leader, so setsid does not fork and `$!` is the group id.)
3. **[Harness: result classes]** A launch that exits or crashes before either log line is recorded as `timeout,180`. Record it as `exited` with the real elapsed time and the exit status, and do one final grep after the loop (the pass line can land in the last second). Pass/fail strings are confirmed against Nav2 9113449e: `Managed nodes are active` (lifecycle_manager.cpp:391, wrapped in ANSI codes by `message()`, grep still matches; lifecycle_manager_navigation is the only lifecycle manager in this launch path), `Failed to bring up all requested nodes. Aborting bringup.` (:387) and `Failed to configure all requested nodes. Aborting bringup.` (:402, also caught by the `Aborting bringup` alternative), and `"%s" action server not available after waiting for %.2fs` (bt_action_node.hpp:130). The "check against a real failing log first" step can be kept as a sanity check, not a blocker.
4. **[Harness: record]** Write the configuration's environment into each row (`ROS_AUTOMATIC_DISCOVERY_RANGE`, `ROS_DISCOVERY_SERVER`, `RMW_IMPLEMENTATION`, the Nav2 `wait_for_service_timeout` used) so a leaked variable from the previous series shows. Add a CSV header; quote the `stall` field (it contains `"`); drop the unused `tf`. bash -n passes; shellcheck is not installed.
5. **[Load method]** Six `yes` loops are a weak and ambiguous stand-in. (a) 6 busy cores of 20 is CPU-only and leaves 14 cores free, unlike a parallel build (CPU plus memory plus I/O). (b) The issue's "about 7" probably included the sim itself, which adds its own load, so 6 loops plus the sim is not "matched". (c) The 1-minute load average read before launch and after teardown misses the 30-60 s bringup window entirely. Suggest: sample `/proc/loadavg` and `/proc/pressure/cpu` and `/proc/pressure/io` once a second during each run (PSI shows contention, load does not); run the L0 baseline first; add synthetic load only if L0 does not reproduce, and then prefer `stress-ng --cpu N --vm 2 --io 2` (or a real colcon build) at nice 0, with a trap that kills it. Six `yes` loops for 2 hours on 20 cores with 56 GB free is harmless to the machine, but the owner working on it during the series perturbs the data; say so in the results.
6. **[Statistics]** "Rule out at the first failure in 10, accept at 20/20" is coherent (any failure in 20 would also fail acceptance; 20/20 bounds the failure rate under about 14%). Missing: a gate that the baseline reproduces the stall. 10 baseline runs give a wide interval (7/10 -> about 35-93%), adequate only if the rate is high. Require at least 3 failures in 10 at the matched load before any configuration is judged; if the baseline reproduces less, stop and report rather than run 20/20 against a rate that is not shown. State the timeout used: the issue's 2-of-3 was at 5000 ms, ben's committed value is 1000 ms (3/3 failed); measure at the committed 1000 ms and say so. Run the configurations interleaved (round-robin, run k of each config in turn) rather than in blocks, so time and load drift do not line up with configuration. Config 2 (L0) clearing 10/10 is a cause finding, not a fix to take to 20/20; the "stop early" rule should exclude it. "A timeout raise alone is rejected (5000 ms already failed)" rests on 3 runs; keep it as a rule from the Issue Review (hides the cause), not as a measured result.
7. **[Discovery server]** Correct for Fast DDS 3.6.3: `fastdds discovery -p 11811` (the CLI marks `-i` deprecated; drop it), `ROS_DISCOVERY_SERVER=127.0.0.1:11811` exported to the launch, `ROS_SUPER_CLIENT=true` plus `ros2 daemon stop` only for by-hand CLI. Lifecycle and action service calls inside the launch are between ordinary clients, which the server matches to each other, so they work. Start the server per run rather than per series: participants SIGKILLed in one run stay in the server's database until their lease expires and are relayed to the next run's clients. Unset `ROS_AUTOMATIC_DISCOVERY_RANGE` for config 4. Domain ID does not partition discovery-server discovery; harmless here with one run at a time.
8. **[Stage 2 parameters]** All confirmed in Nav2 9113449e: lifecycle_manager.cpp:51-59 `node_names`, `autostart` (default false), `bond_timeout` 4.0, `service_timeout` 5.0, `bond_respawn_max_duration` 10.0, `attempt_respawn_reconnection` true (plus `bond_heartbeat_period` 0.25, not listed); bt_action_server_impl.hpp:161-168 `default_server_timeout` 20, `wait_for_service_timeout` 1000. Note that the stall is in `BtActionNode::createActionClient` (bt_action_node.hpp:128), which only `wait_for_service_timeout` governs; the lifecycle_manager timeouts act on the change_state calls, not on this wait.

### Summary

The plan is the right shape and answers the Issue Review. The harness needs small fixes before it is run (version package name, coded teardown and domain check, an `exited` class, env per row), and the series needs a baseline-reproduces gate, interleaved order and better load evidence; the synthetic load should be secondary to an L0 baseline with PSI sampling.

### Recommended Actions

- [ ] Fix the Fast DDS version command (`ros-rolling-fastdds`) and replace `ros2 doctor --report`.
- [ ] Code the teardown: wait for the group, then KILL, then check no process holds the run's domain, `fastdds shm clean` between runs.
- [ ] Record `exited` separately from `timeout`; final grep after the loop; env and timeout per row; CSV header and quoting.
- [ ] Sample load and PSI (cpu, io) once a second during each run; run L0 baseline first; use synthetic load only if needed, `stress-ng` CPU+VM+IO in preference to `yes`, killed by a trap.
- [ ] Add a baseline gate (at least 3 failures in 10 at the measured load, at the committed 1000 ms) before judging configurations; interleave configurations; exclude config 2 from the 20/20 step.
- [ ] Discovery server: drop `-i 0`, start it per run, unset `ROS_AUTOMATIC_DISCOVERY_RANGE` for config 4.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 13:54 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: revise per Plan Review c0cfd2d, all of it: harness teardown/cleanup as code, shm clean, exited result, per-run env in CSV, fastdds version and RMW recording without ros2 daemon; load: idle-first with 1 s /proc/loadavg + PSI sampling, synthetic load (stress-ng, CPU+mem+IO, trap-stopped) only if idle does not reproduce, no yes loops; per-run discovery server, no -i 0, unset discovery range; baseline must reproduce (>=3/10) before judging; measure at ben's committed 1000 ms; rotate configurations; config 2 is cause-only)
**After**: plan
**Decision**: revise

## Plan Authored
**Status**: complete
**When**: 2026-12-04 13:55 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-35/plan.md` at `e8b1744`

Revision answering Plan Review c0cfd2d (checkpoint 2ec6d7e). Harness: teardown as code (SIGINT, 15 s bounded wait, SIGKILL, /proc environ domain check, `fastdds shm clean`), separate `exited` result with a final grep, quoted CSV with header and per-row environment and timeout, versions from `ros-rolling-fastdds` and the RMW without `ros2 doctor`. Load: idle first with 1 s /proc/loadavg and PSI cpu/io sampling per run; `stress-ng` CPU+VM+IO load, trap-stopped, only if idle does not reproduce; `yes` loops dropped. Config 4: per-run discovery server without `-i 0`, range unset. Statistics: baseline must show at least 3 failures in 10 at the committed 1000 ms before any judgment; configurations rotate round-robin; config 2 is cause-only and skips 20/20. Config 5 is now a normal rotation member; owner, 2026-12-04: "cyclone is installed" (ros-rolling-rmw-cyclonedds-cpp 4.2.3). Wall time recomputed: about 1.7 h idle path (40 runs plus 20 confirming), up to about 2.8 h if synthetic load is needed. Owner questions: install `stress-ng` (only if idle does not reproduce), split off `map_tide`, run the Jazzy baseline on deadpool. The owner should avoid heavy machine use during the series, or the PSI record will show it.

## Plan Authored
**Status**: complete
**When**: 2026-12-04 13:57 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-35/plan.md` at `de2f269`

Addition per the host: the harness now greps each run's log (up to the end of the run, before teardown) for the #96 signatures `failed to send response` and `Abandoning wait for the '...change_state' service response`, recording the process or service each names, and records sea_surface_estimator's lifecycle state with `ros2 lifecycle get --no-daemon` because the node and launch_ros log no activation text (checked in sea_surface_estimator.hpp and launch_ros). New CSV columns reply_lost, change_state_abandoned, sea_surface_estimator_state. Rule added: if map_tide failures line up with these signatures, map_tide shares the fix; otherwise the host raises a separate issue with the owner. The split-off question is dropped from the owner questions. `bash -n` passes on both scripts.

## Plan Review
**Status**: complete
**When**: 2026-12-04 13:58 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work
**Dispatch**: resumed (agent a13464b482360599c, resume 1 of 3)

**Issue**: #35 — Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs
**Plan**: `.agent/work-plans/issue-35/plan.md` at `de2f269`
**Branch**: `feature/issue-35`
**Repository**: rolker/ben_project11

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Unchanged: measure, stop, fix. Cyclone as a rotation member and the #96 signatures add no repo changes. |
| Issue alignment | Good | All c0cfd2d findings are addressed in text (see below). Serves line unchanged and accepted. |
| File targeting | Good | Stage 1 commits plan and progress only. |
| Consequences | Good | Unchanged. |
| Principle alignment | Needs work | "Verify before claiming": two harness defects would stop the series or record a column that is always empty (findings 1, 2). |
| ADR compliance | Good | Unchanged. |
| ROS conventions | Needs work | The lifecycle query is the wrong shape for a record (finding 3). |

### c0cfd2d findings

1 versions: closed (`ros-*-fastdds`, no `ros2 doctor`; the glob also lists the `ros-lyrical-*` packages, cosmetic). 2 teardown: closed in code, but see finding 4. 3 result classes: closed (`exited`, final grep). 4 env per row, header, quoting: closed. 5 load: closed (PSI sampled per second, idle first, `stress-ng` behind a trap and the owner's yes). 6 statistics: closed (gate of 3 in 10, 1000 ms stated, round-robin, config 2 excluded). 7 discovery server: closed (no `-i`, per run, range unset). 8 Stage 2 parameters: unchanged and still correct.

### Findings

1. **[Harness: exit status, blocks the series]** Appendix A's last line is `[ -n "$left" ] && { ...; exit 3; }`. When no process is left (the normal case) the list returns 1, so the script exits 1, and Appendix B's `|| exit $?` stops the series after its first clean run. Checked: `bash -c '[ -n "" ] && { exit 3; }'` exits 1. Add `exit 0` at the end. (`bash -n` passes for both appendices; shellcheck not installed. Appendix B also calls `./run_nav2_stall.sh`, so it must be run from the script's folder.)
2. **[Signature: change_state_abandoned is always empty]** launch_ros `lifecycle_event_manager.py` (Rolling, lines 75-99) logs `Abandoning wait for the '<srv>' service response, due to shutdown.` only when `context.is_shutdown`, in other words only at teardown. The waiter loops every second until the response arrives or shutdown comes, so a lost `change_state` reply shows up only as this teardown line. Counting it in `head -n "$nl"` (before teardown) excludes the only place it can appear, so the column is structurally empty and the map_tide rule loses half its evidence. Count it in the teardown part instead (`tail -n +$((nl+1))`): a change_state response still outstanding at shutdown is the #96 signature. Also record the sibling `Abandoning wait for the '<srv>' service, due to shutdown.` (the service was never discovered) as its own column. `failed to send response` (rclcpp service.hpp:440) is logged at send time, so the pre-teardown count is right for it.
3. **[Lifecycle query]** It runs after the result is classified and after `nl` is taken, so it does not change pass/fail or the log signatures. Its two extra participants (NodeStrategy's, then a DirectNode) are harmless. `ROS_SUPER_CLIENT` is read only together with `ROS_DISCOVERY_SERVER`, so it is inert for base, localhost and cyclone, and Cyclone runs the query normally. The query's shape is the problem. With no node argument, `ros2 lifecycle get` queries every discovered lifecycle node one by one in sorted order. For each node it waits with no bound for `service_is_ready` and then, without `--timeout`, waits forever for the response. Output is block-buffered on a pipe. So if any Nav2 node's `get_state` is missed (the very race under test, most likely in fail runs), the outer `timeout 30` kills it, buffered lines are lost, and the row says `absent` for a node that may be active. Query the one node with a bound: `ros2 lifecycle get /<ns>/sea_surface_estimator --no-daemon --spin-time 5 --timeout 10` (namespace from the launch). Keep stdout and stderr, and record `active`/`inactive`/`unconfigured`, `not_found` ("Node not found") or `no_reply`, so a query failure is not read as a node failure.
4. **[Teardown: domain scan]** `grep -azl "^ROS_DOMAIN_ID=$dom\$" /proc/[0-9]*/environ` is correct for NUL-separated environ and sees only this user's processes. It matches any process with that domain, including one that was already running before the run (another session or agent on 60-99, or the owner's shell), and it cannot tell which. Run the same scan before the launch and skip or abort if the domain is already held. That also catches the real hazard, a foreign participant on the domain during a run, and makes a post-run hit attributable to this run. The `grep -v /proc/$$/` is unneeded, since the harness unsets `ROS_DOMAIN_ID`, but it does no harm.
5. **[Counts over the whole log]** `tfe` (map_tide errors) and `stall` read the whole log, including the query window and teardown. During shutdown TF lookups that involve `map_tide` fail as broadcasters exit, which inflates the map_tide count that the map_tide rule matches against. Use `head -n "$nl"` for both.
6. **[Timeout race]** `timeout 180` and the loop's own 180 s check race. If `timeout` fires first and the launch exits, the run is recorded `exited` with status 124 instead of `timeout`. Give `timeout` a margin (for example 200) so the loop's bound decides, or map status 124 to `timeout`.

### Summary

The revision closes every c0cfd2d finding. The new code has one blocker: the script exits 1 on a clean run, so the series stops after run 1. One column is structurally empty, because the abandon line appears only at teardown and teardown is excluded. The single-node bounded lifecycle query, a pre-run domain scan, and counting map_tide before teardown are small fixes. Ready once 1-3 and 5 are fixed. 4 and 6 are cheap to do at the same time.

### Recommended Actions

- [ ] Add `exit 0` at the end of Appendix A.
- [ ] Count `Abandoning wait ... service response, due to shutdown` in the teardown part of the log (and the `service, due to shutdown` variant as its own column).
- [ ] Query only `sea_surface_estimator` with `--timeout`; record not_found / no_reply separately from the state.
- [ ] Scan for the domain before the launch as well as after.
- [ ] Count map_tide errors and stalls before teardown (`head -n "$nl"`).
- [ ] Make `timeout` outlast the loop's bound or map 124 to `timeout`.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 13:59 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: revise per Plan Review fb644df, findings 1-6 (exit 0; count "Abandoning wait" in teardown lines plus a never-found column; query only the estimator with --timeout 10, not_found/no_reply separate; pre-launch domain scan; map_tide and stall counts before teardown; status 124 is timeout) and the lyrical pattern. Second host revise in a row: a third plan checkpoint goes to the owner)
**After**: plan
**Decision**: revise

## Plan Authored
**Status**: complete
**When**: 2026-12-04 14:01 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Dispatch**: resumed (agent ae1bc6e0db3afa95b, resume 3 of 3)
**Plan**: `.agent/work-plans/issue-35/plan.md` at `ebdeea3`

Revision answering Plan Review fb644df, findings 1-6. Appendix A ends with `exit 0`. `change_state_abandoned` is counted in the teardown lines (after `nl`), with a separate `service_never_found` column; `failed to send response`, stalls and map_tide errors are counted before teardown. The estimator is queried alone with `ros2 lifecycle get /<ns>/sea_surface_estimator --no-daemon --timeout 10` (flag confirmed in ros2lifecycle), stderr kept, recorded as the state, `not_found`, `no_reply` or `absent`. The domain is scanned before the launch (held: recorded and the series aborts, exit 4), before teardown (foreign participant flagged) and after (leftover, exit 3). Outer timeout is 200 s and status 124 maps to `timeout`. Version patterns are restricted to `ros-rolling-*`; Appendix B finds Appendix A beside itself. Dry check with a stub launch: `bash -n` passes on both; a `sleep 5` stub on a spare domain exited 0 with a clean row, a pre-held domain gave `domain_held` and exit 4, and a surviving child gave `leftover after teardown` and exit 3. The sim was not launched.

## Plan Review
**Status**: complete
**When**: 2026-12-04 14:01 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready
**Dispatch**: resumed (agent a13464b482360599c, resume 2 of 3)

**Issue**: #35 — Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs
**Plan**: `.agent/work-plans/issue-35/plan.md` at `ebdeea3`
**Branch**: `feature/issue-35`
**Repository**: rolker/ben_project11

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Unchanged. |
| Issue alignment | Good | All fb644df findings closed. Serves line unchanged and accepted. |
| File targeting | Good | Stage 1 commits plan and progress only. |
| Consequences | Good | Unchanged. |
| Principle alignment | Good | The harness now records what it claims to; the author's stub dry check covered exited, domain_held and leftover. |
| ADR compliance | Good | Unchanged. |
| ROS conventions | Good | The lifecycle query is now single-node and bounded. |

### fb644df findings

1. exit status: closed (`exit 0` at the end; exits 3 and 4 are the only aborts).
2. abandoned wait: closed (`service response, due to shutdown` counted from the teardown part, `service, due to shutdown` in its own `service_never_found` column).
3. lifecycle query: closed. It queries `/$SIM_NS/sea_surface_estimator` with `--spin-time 3 --timeout 10` inside `timeout 25`, and records the state, `not_found` or `no_reply`. Name checked: the node is `name='sea_surface_estimator'`, `namespace=''` under ben_core_launch.py's `PushROSNamespace` (default `ben`).
4. domain scan: closed. It now runs before the launch (exit 4, `domain_held`), as a snapshot after the run that leaves out the launch and server process groups (`foreign`), and after teardown (exit 3). `grep -azl` prints its file names separated by newlines (checked), so a list of several holders parses.
5. counts before teardown: closed (`stall`, `tfe` and `lost` use `head -n "$nl"`).
6. timeout race: closed (`timeout 200`, and status 124 maps to `timeout`).

`bash -n` passes for both appendices; shellcheck not installed.

### Findings

No must-fix. Suggestions for the sanity-check run:
1. **[Harness]** `foreign` is a single snapshot taken after the loop, not a check across the whole run, and a row with `foreign` set does not stop the series. Read any row whose `domain_check` is not `clean` as void when building the results table.
2. **[Signature]** In a pass run the query window is short, so a `change_state` that some other lifecycle node legitimately still has in flight at teardown would show in `change_state_abandoned`. The column names the service, so apply the map_tide rule to the `sea_surface_estimator/change_state` entries only.
3. **[Data]** `sea_surface_estimator` is launched with `respawn=True`, but its `LifecycleTransition` is sent only once. If it crashes and respawns, it comes back `unconfigured` with no lost reply logged. Count such rows separately when applying the map_tide rule, and check the log for a respawn.

### Summary

All six fb644df findings are closed and nothing in the changed code would record wrong data or stop the series. The plan is ready for Stage 1. The three suggestions are for the implementer to handle during the sanity-check run.

### Recommended Actions

- [ ] Treat rows whose `domain_check` is not `clean` as void.
- [ ] Apply the map_tide rule to `sea_surface_estimator` entries only, and check for respawns.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 14:02 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: Plan Review e7149eb ready, 0 must-fix; its three suggestions (void rows whose domain_check is not clean; map_tide rule on sea_surface_estimator/change_state entries only; count respawned-estimator rows separately) go to the implementer for the sanity-check run. Implementation waits on a rebuild of the hosted Rolling layers: their install predates nav#128/#129, so the series would measure the old Nav2 packages)
**After**: plan
**Decision**: proceed

## Checkpoint
**Status**: complete
**When**: 2026-12-04 14:42 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner ("before continuing with 35, do some research about the various DDS and RMW implementations and how others are dealing with similar issues"; then, on the research in /home/roland/project11/.notes/dds-rmw-discovery-research.md: "Revise; install rmw_zenoh (Recommended)")
**After**: plan
**Decision**: revise

## Plan Authored
**Status**: complete
**When**: 2026-12-04 14:48 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Plan**: `.agent/work-plans/issue-35/plan.md` at `6bd4c67`

Revision per the owner's DDS/RMW research (Checkpoint 14:42). Adds a participant count per row (`procs`, `domain_procs`) read at a sanity run of `base` and `compose`; a `compose` configuration from a scratch prefix (Appendix C: `use_composition` True at ben_core_launch.py:187, `manda_coverage` moved to an unconditional group, the unmanaged composed `bt_navigator` dropped and the composed collision_monitor remap matched; applied and `py_compile`d on a scratch copy, not launched); Cyclone with `CYCLONEDDS_URI` `ParticipantIndex none` and a `pindex` result class; `zenoh` with a per-run `ros2 run rmw_zenoh_cpp rmw_zenohd` on a private port via `ZENOH_CONFIG_OVERRIDE` (README syntax), SHM off, stopped in teardown, skipped if the library is absent (it is installed, 0.14.2); LOCALHOST alone, with compose, or dropped by the 32-participant count; `ROS_SUPER_CLIENT` noted redundant on Fast DDS 3.5+; optional `shmoff` last; the Jazzy `service` profile as an owner-requested extra. Context now says Cyclone and Zenoh are installed. Folds in Plan Review e7149eb's suggestions (non-clean `domain_check` rows void; map_tide rule on `sea_surface_estimator/change_state` only; `sse_died` rows counted apart) and adds activation-gap columns from lifecycle_manager_navigation's timestamped request lines for the #956 10 s block. Budget: 7 configurations, 70 runs about 2.0 h, 20/20 about 34 min, about 2.6 h idle. `bash -n` passes on all appendices; the gap parser was checked on a synthetic log.

## Plan Review
**Status**: complete
**When**: 2026-12-04 14:51 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready
**Dispatch**: resumed (agent a13464b482360599c, resume 3 of 3, the last)

**Issue**: #35 — Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs
**Plan**: `.agent/work-plans/issue-35/plan.md` at `6bd4c67`
**Branch**: `feature/issue-35`
**Repository**: rolker/ben_project11

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Stage 1 grew to up to 7 configurations (about 2.6 h idle), still one measurement session, and it follows the owner's "Revise; install rmw_zenoh". |
| Issue alignment | Good | The research's recommendations 1-8 are carried over, and the e7149eb suggestions are taken in (void rows, estimator-only map_tide rule, `sse_died`). Serves line unchanged and accepted. |
| File targeting | Good | Stage 1 still commits nothing but the plan and progress. The compose edit is applied to a scratch prefix only. |
| Consequences | Good | If `compose` wins, Stage 2 makes the same three edits by hand. The plan notes that respawn stops applying to the Nav2 servers. |
| Principle alignment | Good | Each new configuration has its command, its void rule and its record. |
| ADR compliance | Good | Unchanged. |
| ROS conventions | Good | The Zenoh, Cyclone and discovery-server settings were checked against the installed packages (below). |

### Checks

1. **Compose edit (Appendix C).** I ran it on a copy of the installed launch folder: every edit matched once, and `py_compile` passed. Nothing installed was touched. The installed launch files and params are byte-identical to this branch, and they are real files, not symlinks, so the edit cannot write through into the source tree.
   - The composed node set now equals the uncomposed one: controller, smoother, planner, behavior, bt_task_navigator, waypoint_follower, velocity_smoother, collision_monitor, docking and the lifecycle manager. `manda_coverage` runs as its own process in a new group with no condition. The diff's only other difference is the commented-out `bt_navigator` in the uncomposed branch.
   - Remaps match: cmd_vel→cmd_vel_nav on controller and behavior, the velocity_smoother pair, and collision_monitor now plain in both modes. Parameters match too (`planner_params`, `bt_task_navigator_params`, `configured_params`).
   - What remains different is what composition itself changes: a single participant, respawn no longer applying to the Nav2 servers, and no per-process `--log-level` (default `info` in both). So a `compose` pass measures composition, which is the treatment.
   - **AMENT_PREFIX_PATH:** first on the path is enough. `FindPackageShare` (ben_core_launch.py, simulator_launch.py:118) and `get_package_share_directory` (nav2_bringup_launch.py:37, which finds `navigation_launch.py`) both take the first prefix holding `share/ament_index/resource_index/packages/ben_project11`, and the copy keeps that marker. The variable goes only to the launch, and to the query, through `envs`.
2. **Zenoh router.**
   - **Override syntax:** `ZENOH_CONFIG_OVERRIDE` with `key/path=value;key/path=value` and a JSON5 value is the rmw_zenoh syntax. Both `librmw_zenoh_cpp.so` and `rmw_zenohd` 0.14.2 read the variable (checked in their strings).
   - **Key paths:** `listen/endpoints` and `connect/endpoints` are lists in both default configs: router listen `tcp/[::]:7447`, session connect `tcp/localhost:7447`. `transport/shared_memory/enabled` is under `transport` and is false by default in both.
   - **Non-default port:** the session override points connect at the run's port, so sessions find the router there. The lifecycle query carries the same `envs`, and the router is still up when it runs.
   - **Router-up check and teardown:** the check (`ss -Hltn "sport = :$zp"`, 10 s, `router=down` voids the row), the pre-run port check, and the kill of the setsid group (`ros2 run` keeps `rmw_zenohd` as a child in the group) are correct. The `Unable to connect to a Zenoh router` string is real.
3. **Activation-gap parser.**
   - `[{severity}] [{time}] [{name}]: {message}` is the rcutils default, and `{time}` is `<sec>.<nsec>` system time. The sed regex extracts it from launch lines (`[exe-N] [INFO] [t] [ben.lifecycle_manager_navigation]: ...`, and in compose the container's prefix with the same `{name}`).
   - `\x1b[...m` stripping covers `message()`'s colour codes, and the labels `Configuring ` and `Activating ` come from lifecycle_manager.cpp:78-80.
   - The 29-column header matches both the row and the `held()` row (checked with a CSV parser). `bash -n` passes for all three appendices.
4. **Cyclone.** `<CycloneDDS><Domain><Discovery><ParticipantIndex>none</ParticipantIndex></Discovery></Domain></CycloneDDS>` is valid for cyclonedds 11.0.1 (ros-rolling-cyclonedds 11.0.1-3, rmw 4.2.3). `Failed to find a free participant index for domain %u` is in libddsc, so the `pindex` grep matches.

### Findings

No must-fix: nothing found would make the series record wrong data or fail to run. Suggestions for the sanity runs and for the results write-up:
1. **[Gaps: the 9 s cut]** lifecycle_manager calls `change_state` with `std::chrono::milliseconds(-1)` (lifecycle_manager.cpp:315-317), so it waits for the reply with no bound. `service_timeout` bounds only `wait_for_service` and `get_state`.
   - A #956 block therefore shows as a gap anywhere up to about 10 s, plus the node's own transition work. A dropped reply shows as a hang (`timeout`).
   - Configure steps with costmaps can legitimately take seconds.
   - Compare each step's gap with the same step in passing `base` runs, rather than call "9 s or more" the #956 signature.
2. **[Gaps: a hang is not recorded]** The awk computes a gap only when a next line arrives. In a `timeout` run, the step that hung has no gap and does not show in `max_gap_step`. Add the open step, its name and classification time minus its time, so a hang names its node.
3. **[Zenoh ports]** 17460-17499 lies inside DDS domain 40's port block (7400 + 250×40 = 17400-17649). They clash only if something runs on domain 40, and the pre-run port check would catch a held port. Note it, or use a range above 32768 that is not ephemeral.
4. **[Cyclone]** With `ParticipantIndex none`, discovery relies on multicast SPDP on the interface Cyclone picks. Add one `cyclone` run to the sanity pair, so a machine without multicast shows up as a sanity failure and not as ten `fail` rows.

### Summary

The plan is ready for Stage 1. The compose edit makes the composed graph match the uncomposed one, so a `compose` result is about composition. The Zenoh, Cyclone and discovery-server settings check out against the installed rmw_zenoh_cpp 0.14.2, cyclonedds 11.0.1 and Fast DDS 3.6.3. The gap columns parse. Their reading needs the per-step comparison and an open-step value for hangs, both of which can be added during the sanity runs.

### Recommended Actions

- [ ] Gap column: add the open last step for hangs; compare per step against `base` passes instead of a fixed 9 s cut.
- [ ] Add one `cyclone` run to the sanity runs.
- [ ] Optionally move the Zenoh port base off DDS domain 40's port block.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 14:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner ("don't burden deadpool with more now, go ahead with the tests"): no Jazzy baseline, no shmoff, no stress-ng (if idle does not reproduce, stop and report). Host: Plan Review 0da1e19 ready, 0 must-fix; fold in its suggestions during the sanity runs (record the open step when a run times out; compare each step's gap with the same step in passing base runs instead of a fixed 9 s cut; add one cyclone run to the sanity runs; note the domain-40 port overlap)
**After**: plan
**Decision**: proceed

## Checkpoint
**Status**: complete
**When**: 2026-12-04 14:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner ("I don't want to stop working on other things so either accept a non idle machine or postpone the test"); host chose: accept a non-idle machine. The idle configuration and the idle-load precondition are dropped; rotation spreads the owner's load across configurations and per-run PSI records it; the baseline-reproduces gate (>=3/10) stands; if base does not reproduce, stop and report (no stress-ng)
**After**: plan
**Decision**: proceed

## Implementation
**Status**: complete
**When**: 2026-12-04 18:20 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Scope**: Stage 1 of `.agent/work-plans/issue-35/plan.md` (6bd4c67): the measurements. No fix is implemented. Raw CSVs, summaries, harness diffs and hang snapshots are in `.agent/work-plans/issue-35/results/`.

### What ran
- **Sanity runs:** `base`, `compose`, `cyclone` and `zenoh`, then `base` and `compose` again on the fixed harness.
- **Ruling-out series:** 10 rounds of `base`, `compose`, `compose_localhost`, `dserver`, `cyclone` and `zenoh`, rotated (runs 1-60, 15:00-15:47).
- **Confirmation:** 20 rounds of `compose`, `compose_localhost`, `cyclone`, `zenoh` and `base` (the control), rotated (runs 101-200, 15:48-18:19). All four candidates had 10 of 10 in the series.
- **Conditions:** the machine was not idle (owner's decision). Load, PSI, versions and timeout were recorded per run: `wait_for_service_timeout` 1000 ms, Fast DDS 3.6.3, rmw_fastrtps 9.6.2, rmw_cyclonedds 4.2.3, rmw_zenoh 0.14.2.
- **Not run:** no Jazzy baseline, no `shmoff`, no stress-ng.

**LOCALHOST decision.** `base` launches 32 processes. With the launch process, that is 33 participants: every domain holder maps an RMW library (`rmw_procs` 32-33). That is over the 32-participant LOCALHOST cap, so `localhost` was dropped. `compose` has 23 processes and 24 participants, so `compose_localhost` was run.

### Results: ruling-out series (10 per configuration)

| config | pass | fail | crash | timeout | void | median s to active | stalled server (crash) | procs / participants | max gap median / max (step) | map_tide-absent: runs with a fatal absence | load1 max | CPU PSI10 max | IO PSI10 max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 0 | 1 | 9 | 0 | 0 | - | hover x8, follow_path x1 | 32 / 33 | 4.6 / 60.0 (Activating controller_server) | 1 (run 1: estimator `inactive [2]`) | 2.6-18.7 | 6.0-9.6 | 0.8-5.0 |
| compose | 10 | 0 | 0 | 0 | 0 | 11.2 | - | 23 / 24 | 6.1 / 7.1 | 0 | 2.1-14.7 | 4.0-6.7 | 0.4-5.2 |
| compose_localhost | 10 | 0 | 0 | 0 | 0 | 11.2 | - | 23 / 24 | 6.0 / 8.4 | 0 | 1.4-11.0 | 4.0-6.9 | 0.8-4.3 |
| dserver | 4 | 0 | 6 | 0 | 0 | 50.4 | hover x5, compute_sonar_coverage_path x1 | 32 / 33 | 6.6 / 44.1 | 0 (3 passes slowed 30-44 s) | 1.9-11.5 | 4.5-5.9 | 1.1-4.7 |
| cyclone | 10 | 0 | 0 | 0 | 0 | 11.2 | - | 32 / 33 | 5.8 / 6.0 | 0 | 2.4-13.3 | 4.1-6.9 | 0.8-3.0 |
| zenoh | 10 | 0 | 0 | 0 | 0 | 11.2 | - | 32 / 33 | 6.2 / 6.5 | 0 | 2.9-13.6 | 4.1-6.0 | 0.6-5.9 |

Gate: `base` failed 10 of 10, well past the 3 needed. No `pindex` rows. The `zenoh` router was up in every run.

### Results: confirmation (20 per configuration)

| config | pass | fail | timeout | crash | rows with the SHM-hang signature | outside those rows |
|---|---|---|---|---|---|---|
| cyclone | **20** | 0 | 0 | 0 | 0 | 20/20 pass |
| zenoh | **20** | 0 | 0 | 0 | 0 | 20/20 pass |
| compose | 6 | 14 | 0 | 0 | 14 (all 14 fails) | 6/6 pass |
| compose_localhost | 5 | 15 | 0 | 0 | 15 (all 15 fails) | 5/5 pass |
| base | 0 | 1 | 15 | 4 | 15 (all 15 timeouts) | 0/5 pass (1 fail, 4 crash) |

- **Cyclone and Zenoh** are clean: 30 of 30 each over series and confirmation, median 11.2 s to active.
- **`compose` and `compose_localhost`** are not confirmed by the plan's rule: they have fails. But every one of those fails falls in the confounded window described below, and both are unbeaten outside it (16/16 and 15/15).

### Failure classes found (from the logs)
1. **The issue's stall (`hover` stall, then a crash).** bt_task_navigator's activate builds the BT. A client's 1 s wait (`"hover" action server not available after waiting for 1.00s`, occasionally `follow_path` or `compute_sonar_coverage_path`) fails, although `/ben/hover` has existed since behavior_server's configure about 7 s earlier.
   - `TaskNavigator::activate()` then calls `attachToTree()` and `buildLoggers()` on the tree that failed to load. `BT::Groot2Publisher` throws, and `std::terminate` aborts bt_navigator (exit -6).
   - lifecycle_manager waits on `change_state` with no bound, so bringup hangs instead of logging `Aborting bringup`.
   - The harness classifies this as `crash` (a new class).
   - Seen in `base` (fastrtps, SUBNET) and `dserver` only. Never seen in composed Nav2, Cyclone or Zenoh.
2. **`map_tide` absent, cause (a): estimator configured but never activated.**
   - Runs `base` 1 and `base` 121. The estimator is `inactive [2]`, and `reply_lost`, `change_state_abandoned` and `sse_died` are all empty.
   - launch_ros `LifecycleTransition` sends ACTIVATE only when its `/transition_event` subscription sees `configuring`→`inactive` (launch_ros `lifecycle_transition.py`). If that subscription is not yet matched when configure finishes, the event is lost and activate is never sent.
   - controller_server's activate then times out on `ben/base_link`→`ben/map_tide` after 60 s, and lifecycle_manager aborts. This is the issue's run-1 `map_tide` failure. It is the same family as simulation#96: a one-shot transition that does not converge. The mechanism differs: an event lost, not a reply lost.
3. **`map_tide` absent, cause (b): mru_transform's nav topics are not in the graph.**
   - mru_transform polls `get_topic_names_and_types()` once a second for `/ben/sensors/nav/position`, and logs `Unknown position topic type` throttled to every 30 s.
   - In `dserver` runs 19, 50 and 55 the topic appeared 30-44 s late, giving slow passes.
   - Every confirmation fail of `compose` and `compose_localhost` (29 rows) is this cause, with asv_sim, the publisher, silent for the whole run. See the SHM confounder.
4. **Run-wide hang at participant setup (SHM confounder).** From 15:51:44 every Fast DDS configuration was hit.
   - **Base symptom:** 20 of 32 processes print nothing for 180 s, lifecycle_manager never logs `Creating`, and the estimator query hangs too. Rows are `timeout` with no open step.
   - **Composed symptom:** in compose runs it shows as cause (b), because the silent set includes asv_sim.

### SHM confounder (coordinator's request)
**/dev/shm at 16:00:** 2,096 entries, 1,033 of them `fastdds_port*`.
- Most are per-domain port files of these runs (20-33 per DDS domain 60-99). The plan's teardown runs `fastdds shm clean` (no `--force`) after every run, and the files stay. I did not clean /dev/shm by hand, and the rotation was not changed.

**A shared, truncated port segment:**
- Participants of every domain on this host open the same ports `fastdds_port7000`-`7025`. Their `_el` lock files are touched at each run start.
- `/dev/shm/fastdds_port7013` is **0 bytes**, where healthy port files are 52,400 bytes. It was created at 15:51:44.

**How the hung processes show it:**
- 13 snapshots of hung runs were taken with per-thread `wchan` and fds (`results/hang_snapshots/`). gdb is not installed and ptrace_scope is 1, so no stacks.
- The stuck processes all hold `fastdds_port7013` open: joint_state_publisher, command_bridge, mission_manager, platform_send, s57_grids, asv_sim, mbes_sim, cube_bathymetry, joy_to_helm and CAMP. Exactly the silent set.
- Their main threads are in `hrtimer_nanosleep`, a sleep-and-retry loop, with DDS threads alive and no ROS log file created.

**Timing:**
- In the series (15:00-15:47): 0 such rows.
- In the confirmation: 44 rows. Every Fast DDS run that started after 15:51:44 (runs 127-200) is hit. The gap from 15:54 to 16:38 is run 130's hung query, not clean runs.
- Cyclone and Zenoh have 0. They do not use Fast DDS SHM.

**What this means for #35:**
- The SHM hang is not the issue's stall. Every `base` and `dserver` stall in the series is class 1: all processes started and logged, the graph was complete, and the run failed a 1 s wait at 13-45 s (the backtrace dump inflates some).
- None of them looks like an SHM-setup hang.
- From about 15:52 on, though, the SHM hang is a confounder in every Fast DDS row, so those rows say nothing about discovery.
- A private domain does not isolate SHM. The 7000-range ports are shared by all domains, which fits another agent's launch hanging at the same time.

### Activation gaps
- The longest step in every configuration is `Activating controller_server`: 4.6-6.2 s median in passes. It waits for `map_tide` at startup, so it is the same in every configuration and is not the #956 block. With `map_tide` missing it is 44-60 s.
- The next longest step anywhere is `Activating planner_server` at 3.97 s. No other step exceeds 0.6 s.
- There are no 9-10 s steps, so there is no sign of rmw_fastrtps#956's `send_response` block.
- **Per-step comparison:** passing `base` runs are the comparison set, but `base` never passed in the series (and once in the sanity runs). So the comparison used all passing runs (`results/series_summary.md`). Only `base` run 48 (planner_server 4.0 s) and `dserver` run 40 (1.0 s) exceed every pass on a step other than controller_server's activate.

### What the data shows and does not show
**Shows:**
- The stall is Fast DDS-specific under this launch.
- Composition removes it: all 31 composed runs outside the SHM-hang rows passed (20 series, 11 confirmation), and every composed run after 15:52 hit the SHM fault.
- Cyclone and Zenoh remove it: 30 of 30 each, including through the SHM fault.
- A discovery server makes it no better (6/10 crashes) and delays the nav topics.
- The stalled client is created at activate and waits 1 s. That is consistent with new endpoint matching under Fast DDS taking more than 1 s for a separate participant (`base` load1 2.6-18.7).
- The `map_tide` failure has two causes: a lost transition event (2 runs) and missing nav topics. In this data neither is a lost `change_state` reply.

**Does not show:**
- **The exact Fast DDS mechanism** (SEDP latency, SHM or UDP) behind class 1. No `shmoff` run was made.
- **Composed Nav2 at 20 of 20:** its confirmation was invalidated by the SHM fault, not failed by the stall.
- **Whether idle load would change the rates.**
- **Jazzy.**
- **Proof that port 7013 caused the hangs:** that rests on file times, open handles and `wchan`, not stacks.

### Candidate fixes (options for the owner; none implemented)
1. **Compose Nav2 in ben** (`launch/ben_core_launch.py`, `launch/navigation_launch.py`, Appendix C's edit). Owner: **ben_project11**, this issue.
   - Evidence: 0 stalls in 31 composed runs outside the SHM-hang rows.
   - Needs a clean 20/20 re-run after /dev/shm is fixed.
   - Leaves classes 2 and 3 (`map_tide`) for Fast DDS.
2. **Switch the sim RMW to Cyclone or Zenoh.** Owner: the owner, as a fleet decision.
   - Evidence: 30/30 each, and immune to the SHM fault.
   - Zenoh matches the boat's per-host router.
3. **Stop the crash after a failed BT load.** Owner: **unh_marine_navigation** (`marine_nav_bt_task_navigator/src/task_navigator.cpp:118`, `activate()`).
   - Fix: return false or skip `attachToTree`/`buildLoggers` when the default tree did not load, so bringup aborts cleanly instead of `std::terminate`.
   - A second crash in the same area, seen only in the void runs: on a configure failure, `on_cleanup`→`resetGrootMonitor` segfaults (exit -11).
   - This is robustness, not a fix for the stall.
4. **Make the estimator converge instead of a one-shot `LifecycleTransition`.** Owner: **mru_transform** (`sea_surface_estimator_launch.py`), or a lifecycle manager for it.
   - This fixes `map_tide` cause (a), the #96 family.
   - The map_tide rule says it does not share the stall's fix, so per the plan the host raises it with the owner as a separate issue.
5. **Follow-up runs** before choosing:
   - `shmoff` (`FASTDDS_BUILTIN_TRANSPORTS=UDPv4`) as a candidate configuration;
   - a clean 20/20 for `compose` after /dev/shm is cleaned. That clean is the owner's call: the zero-byte `fastdds_port7013` sits in the 7000-7025 range every domain shares, and it affects other agents too.

A raised `wait_for_service_timeout` stays rejected (Issue Review).

### Harness defects found and fixed (in scratch; the diffs are in `results/`)
1. **Gap parser:** launch lines end in `\r`, so it matched nothing; it now strips `\r`.
2. **map_tide count:** it counted the costmaps' `Tide correction enabled` INFO line. The summary now counts only lines saying `map_tide` is absent (`Invalid frame ID ".../map_tide"`, `to .../map_tide to become available`); the late-window column also caught the `chart_datum` tide-offset warning present in every run.
3. **Estimator state:** a Zenoh log line could come first, and a Zenoh session-close timeout gave a false `no_reply`. The state line is now found anywhere in `sse.out`.
4. **New columns:** `open_step` (the hang names its node), `step_gaps`, `map_tide_late`, `failed_node` and `rmw_procs`.
5. **`crash` class:** a Nav2 server or container death ends the run at once. Without it, every stall cost 180 s.
6. **Zenoh port base:** moved from 17400+domain to 61000+domain. 17460-17499 lies in DDS domain 40's block; 61060-61099 is above the ephemeral range.
7. **`held()` row:** it is now padded to the header's width.
8. **Deleted working directory:** another session deleted the series' working directory mid-series. Runs 11-14 crashed with `cannot get current path` and are void (`series_void_cwd_deleted.csv`). They were re-run with the rotation kept. The run script now `cd`s into its own run folder.
9. **Estimator query timeout:** the query ignored `timeout`'s SIGTERM, so one run (130) stalled the confirmation for 41 minutes. It is now `timeout -k 5 25`.

Teardown left no process on runs' domains. A domain-87 holder at the end was another agent's pytest, started after the series.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 18:43 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner (on Stage 1 results 867e647: chose "Crash guard in TaskNavigator" and "Zenoh for the sims"; not compose, not Cyclone. Also "Run fastdds shm clean --force": it cleaned nothing (the 0-byte port file has no lock info), so the host removed /dev/shm/fastdds_port7013 and its mutex, which no process held). Host: Stage 1 was measurement only, so no code review; the crash guard is unh_marine_navigation code and goes to its own issue; this issue's Stage 2 becomes running the ben sim on rmw_zenoh with a router, as the field boats do; map_tide's estimator convergence stays a separate mru_transform matter per the plan's rule
**After**: plan
**Decision**: revise

## Plan Authored
**Status**: complete
**When**: 2026-12-04 18:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Plan**: `.agent/work-plans/issue-35/plan.md` at `4297a1b`

Stage 2 rewritten for the owner's "Zenoh for the sims" (Checkpoint f0eb80b): a new `scripts/start_ben_sim.bash` exports `RMW_IMPLEMENTATION=rmw_zenoh_cpp`, starts one `rmw_zenohd` per host on the default 7447 if none listens (reuses one that does; stops only one it started), then launches `marine_simulation simulator_launch.py`, following the field boat's gitcloud scripts; `exec_depend rmw_zenoh_cpp` (released for Rolling, Jazzy 0.2.13, Lyrical); a simulator-only RMW warning in `ben_core_launch.py`. Acceptance: Stage 1 harness `zenoh` at 20/20 with map_tide cause (a) listed apart, plus a hand-run mission through the script and a separate-shell CAMP/CLI check. A short check settled that a second router on a held port exits 1 and the first keeps serving. Crash guard is unh_marine_navigation#131; map_tide convergence, multi-boat and other sim entry points are follow-ups. Four open questions for the owner (entry point location, router lifetime, warn vs refuse, host-wide RMW).

## Plan Review
**Status**: complete
**When**: 2026-12-04 18:58 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #35 — Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs
**Plan**: `.agent/work-plans/issue-35/plan.md` at `4297a1b` (Stage 2 revision; Plan Authored entry 6d19c21)
**Branch**: `feature/issue-35`

Scope of this review: Stage 2 only, against Checkpoint f0eb80b ("Zenoh for the sims"; crash guard to unh_marine_navigation#131), the Stage 1 results (867e647) and the DDS/RMW research note.

**Owner answers recorded (via host, 2026-12-04), both matching the plan's defaults:**
1. Router lifetime: "Stop with the sim". The script starts a router only when none is listening on 7447 and stops only one it started itself.
2. Shells: "No, opt in per shell". Nothing goes in ~/.bashrc; extra shells export `RMW_IMPLEMENTATION=rmw_zenoh_cpp` themselves or source a small helper.
Host decisions checked: the script lives in ben_project11 (plan matches); the ben sim warns, does not refuse, on another RMW (plan matches).

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | One PR, five files, follow-ups named (map_tide, #131, multi-boat, other entry points, Jazzy). |
| Issue alignment | Good | Implements the checkpoint's choice; Serves: "None recorded: ben_project11 has no goals or design document. Context: the ben standalone sim on Rolling is the owner's goal 1." |
| File targeting | Good | Script, CMake install, package.xml, ben_core_launch.py guard, tests. |
| Consequences | Needs work | Signal handling and router leak paths not covered (findings 2, 3). |
| Principle alignment | Needs work | "Verify before claiming": acceptance 1 does not exercise the script (finding 1). |
| ADR compliance | Good | 0013, 0014 as stated; 0001/0017 not triggered. |
| ROS conventions | Good | RMW in the environment before `ros2 launch` reaches launch_ros's own node, every node, and the in-launch CAMP; no launch file in the ben or marine_simulation tree sets `RMW_IMPLEMENTATION`, `ROS_AUTOMATIC_DISCOVERY_RANGE` or Zenoh variables (only `ROS_DOMAIN_ID=1` for the operator group/udp_bridge with `enable_bridge`). rmw_zenoh 0.14.2 does not read `ROS_AUTOMATIC_DISCOVERY_RANGE` (not in the library's strings), so a shell's LOCALHOST setting cannot conflict. |

### Findings

1. **[Must-fix: acceptance]** Acceptance 1 uses the harness's `zenoh` configuration, which starts its own router on `tcp/127.0.0.1:$zp` with `ZENOH_CONFIG_OVERRIDE` (connect endpoint and SHM off) and runs `ros2 launch` directly. That re-measures Stage 1's setup, not the script's path (default configs, port 7447, `tcp/localhost`, router start/reuse/stop, signal handling). Add a harness configuration (e.g. `zenoh_script`) that runs `start_ben_sim.bash` instead of `ros2 launch`, with no `ZENOH_*` overrides, the per-run `ROS_DOMAIN_ID`, 7447 required free before each run and free again after teardown (a leaked router is a void-and-stop row, like `domain_held`), and the `ros2 lifecycle get` probe given `RMW_IMPLEMENTATION=rmw_zenoh_cpp` with the default session config. Note the router the script starts inherits the run's `ROS_DOMAIN_ID`, so the harness's `holders()` check will flag a leaked router, which is useful. Run the 20 rounds with that configuration.
2. **[Must-fix: start script, signals]** Running the launch in the foreground of bash is not enough. Bash defers a trapped or fatal SIGTERM/SIGHUP until its foreground child exits, and does not pass it on, so `ros2 run` forwarding SIGTERM (ros2run forwards INT and TERM to its child, the script), or a tmux kill-session SIGHUP, leaves the launch running. Start the launch in the background, `wait` on it in a loop, and trap INT/TERM/HUP to forward the signal to the launch pid; the EXIT trap then stops the router. Plain Ctrl-C works either way (the terminal signals the whole foreground group; under `ros2 run` bash gets SIGINT twice, which is harmless).
3. **[Must-fix: router stop]** Stop the router by process group (`kill -INT -- -$pgid`, then `-KILL`), not by the `ros2 run` wrapper pid: SIGKILL to the wrapper orphans `rmw_zenohd`. Or start `$(ros2 pkg prefix rmw_zenoh_cpp)/lib/rmw_zenoh_cpp/rmw_zenohd` directly under `setsid`. Say in the plan that SIGKILL of the script (the harness's 15 s SIGKILL of the launch group; the router is spared because it is in its own session) leaks the router, and that the next run reuses it and leaves it running. That is acceptable under the owner's answer, but it should be documented. The harness's 15 s bound plus the trap's 5 s should be checked so normal teardown does not hit SIGKILL.
4. **[Suggestion: router detection]** `ss -Hltn 'sport = :7447'` sees all users' listeners and both IPv4 and IPv6 (`[::]:7447` is dual-stack; the filter matches either family), so IPv6 is fine. Two gaps:
   (a) A non-router on 7447 is only a warning in rmw_zenoh 0.14.2: "Proceeding with initialization but other peers will not discover…". The sim would come up silent, not fail. Have the script check that the listener is `rmw_zenohd` (`ss -Hltnp` shows the process for the user's own sockets), and if it is not, warn loudly or exit.
   (b) Reusing another user's router ties this sim to their lifetime ("stop with the sim" applies to their sim), and on the default domain 0 their graph and this one merge. Make the script print the router owner and the domain it runs on.
   A start race between two scripts is harmless: the loser's router exits on "Address already in use", and its trap kill is a no-op.
5. **[Suggestion: domain]** The plan's claim holds. rmw_zenoh prefixes data and liveliness key expressions with the domain id, so one router carries several domains in isolation, and processes on the same domain (unset is the same as 0) see each other. A CAMP shell on 0 sees a sim on 0, and the `enable_bridge` operator group on domain 1 stays apart. The real crossover risk is two sims (or two users) on the same domain through one host router. That is the same as Fast DDS on a shared domain, but worth one line in the script header. The script should also unset, or at least report, inherited `ZENOH_CONFIG_OVERRIDE`, `ZENOH_SESSION_CONFIG_URI` and `ZENOH_ROUTER_CONFIG_URI`, as the harness does.
6. **[Suggestion: keyexpr]** "Received liveliness token with invalid qos keyexpr" is in librmw_zenoh_cpp. It fires when a liveliness token from another rmw_zenoh build has a QoS field it cannot parse, which is the build skew the field note names; topic names are not the cause. With one apt build on Rolling the risk is low. But a per-host router on 7447 and the default domain is shared with any other distro on the host: Lyrical is in /opt/ros, and the exec_depend will install its rmw_zenoh. Grep every process's launch log, not just CAMP's, in the hand run and in all 20 acceptance rows, and also count `process has died` with exit -6. For the Jazzy backport, deadpool should check whether field machines have a source rmw_zenoh that the new apt exec_depend would sit beside, since that is the skew recipe.
7. **[Suggestion: real boat]** Nothing in the boat's launch changes. The guard must evaluate `is_simulator` through the launch context (`IfCondition(...).evaluate(context)` or `perform_substitution`), not the truthiness of the string "false"; the planned "silent when is_simulator is false" test covers this. On a field Jazzy boat, `exec_depend` adds an apt rmw_zenoh_cpp (see finding 6).
8. **[Suggestion: opt-in helper]** Per the owner's "opt in per shell", a sourceable `scripts/ben_sim_env.bash` (exports `RMW_IMPLEMENTATION=rmw_zenoh_cpp`, stops a daemon of another RMW) is cheap. The header's instructions are enough if it is not wanted.

### Summary

The approach matches the checkpoint and both host decisions, and the RMW reaches every process in the launch tree. Before implementation, the acceptance has to run through the start script rather than the harness's private-port router, and the script needs signal forwarding and process-group router shutdown.

### Recommended Actions

- [ ] Add a `zenoh_script` harness configuration that drives `start_ben_sim.bash` (port 7447 free before and after, no `ZENOH_*` overrides, the probe on Zenoh) and use it for the 20/20.
- [ ] In the script, background the launch with `wait`, forward INT/TERM/HUP to it, and stop the router by process group; document the leak on SIGKILL.
- [ ] Verify that the 7447 listener is `rmw_zenohd` (warn or exit if not); report a reused router's owner and the domain; handle inherited `ZENOH_*` variables.
- [ ] Widen the keyexpr/SIGABRT check to all launch logs; note the source-vs-apt skew check for the Jazzy backport.
- [ ] Mark the open questions on router lifetime and per-shell opt-in as answered by the owner.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 18:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: Plan Review 2f88430 needs-work, 3 must-fix (acceptance through the script via a zenoh_script harness config; signal forwarding; router stop by process group, SIGKILL leak documented, teardown timing); fold in all 5 suggestions including the optional ben_sim_env.bash helper, which suits the owner's "opt in per shell". Owner answers recorded: router stops with the sim; shells opt in; host decisions (script in ben_project11, warn not refuse) stand)
**After**: plan
**Decision**: revise

## Plan Authored
**Status**: complete
**When**: 2026-12-04 19:12 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Dispatch**: resumed (agent ae7d74665f399b7a3, resume 1 of 3)
**Plan**: `.agent/work-plans/issue-35/plan.md` at `e9a5a0c`

Stage 2 revised per Plan Review 2f88430 and Checkpoint 556df6f. Must-fix: (1) acceptance is 20/20 of a new `zenoh_script` harness configuration (Appendix D) that runs `start_ben_sim.bash` with no ZENOH_* overrides, requires 7447 free before and after (a leak is a void row and stops the series), and probes on Zenoh defaults; (2) the script backgrounds the launch, forwards INT/TERM and HUP-as-TERM (launch has no SIGHUP handler), and waits in a loop; (3) `rmw_zenohd` is started directly under setsid and stopped by process group, the SIGKILL leak is documented, and the harness teardown bound for this configuration is 30 s. Suggestions folded in: listener identity check (exit 3 on a non-router), owner and domain printed, inherited ZENOH_* unset, keyexpr and exit -6 counted in every row plus a source-build skew check for the Jazzy backport, the guard via `IfCondition(is_simulator)`, and `ben_sim_env.bash` for per-shell opt-in. Open questions all answered (router stops with the sim; shells opt in; script here; warn not refuse).

## Plan Review
**Status**: complete
**When**: 2026-12-04 18:56 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready

**Issue**: #35 — Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs
**Plan**: `.agent/work-plans/issue-35/plan.md` at `e9a5a0c` (round 2; Plan Authored entry 4a184d6)
**Branch**: `feature/issue-35`
**Dispatch**: resumed (agent a8058c68f8fed4f0f, resume 1 of 3)

Scope: the revision only, checked against Plan Review 2f88430. Ready, with two small edits to fold in during implementation (findings 1 and 2); neither needs another review round.

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | 6 files, one PR; follow-ups unchanged. |
| Issue alignment | Good | Owner answers (556df6f) recorded; Serves line unchanged (none recorded; goal 1 context). |
| File targeting | Good | `ben_sim_env.bash` added for per-shell opt-in. |
| Consequences | Good | Teardown bound, Jazzy source-vs-apt skew check, SIGKILL leak all listed. |
| Principle alignment | Good | Acceptance now measures the shipped script (`zenoh_script`, Appendix D). |
| ADR compliance | Good | 0013/0014 as stated. |
| ROS conventions | Good | Guard uses `IfCondition(is_simulator)` evaluated through the context; boat path silent and tested. |

### 2f88430 findings, status

- 1 (acceptance through the script): addressed by Appendix D.
- 2 (signals): addressed. Background launch, `wait` loop, INT and TERM forwarded, HUP forwarded as TERM. Verified: installed `launch/launch_service.py` handles only SIGINT and SIGTERM (lines 228-229), so HUP→TERM is right.
- 3 (router stop): addressed. Direct `rmw_zenohd` under `setsid`, pid from `ss -p`, INT to the group, 5 s, then KILL. SIGKILL leak documented. A 30 s bound covers launch's own escalation (about 10 s) plus the 5 s.
- 4 (router identity), 5 (domain, `ZENOH_*` unset), 6 (keyexpr, -6), 7 (boat guard), 8 (helper): all addressed.

### Findings

1. **[Fold in: Appendix D leak path]** `pkill -INT/-KILL -x rmw_zenohd` kills every rmw_zenohd the user owns, not only this run's. "7447 was free before" does not make that safe: another agent's Stage 1-style router on a private port, started during the series, would be killed too. The pre-series `pgrep` check covers only the start. Kill by the router's own group instead (`rpid` is already parsed: `kill -INT -- -$(ps -o pgid= -p $rpid)`), with `pkill` only as a fallback when `rpid` is empty.
2. **[Fold in: sigabrt column]** `process has died [pid …, exit code -6` counts aborts during teardown too. Nodes aborting on SIGINT shutdown is common and unrelated to skew, so the 20/20 could fail for the wrong reason. Count -6 deaths before the harness's SIGINT apart from those after (split the log at the teardown time, or use the per-line timestamps). Only the former fail the row; report the latter.
3. **[Suggestion]** Narrow the keyexpr grep to `invalid .*keyexpr` (the library's message). `ROS_LOG_DIR` now also holds the router's log, and a benign zenoh line containing "keyexpr" would fail a row. Lines are counted twice (stdout `$log` plus `launch.log`), which is harmless for a non-zero test.
4. **[Suggestion]** A tmux kill-session hangs up the pty. The kernel then sends SIGHUP to the whole foreground group, so launch and the nodes die at once with no orderly teardown, before the script's forwarded TERM arrives. The script's EXIT trap still stops the router. The planned hand check `kill -HUP <script pid>` does not model this; note it in the script header or also test with `tmux kill-session`.
5. **[Minor]** For another user's socket, the reuse check accepts any `rmw_zenohd` on the host (`ps -C`), even one on another port while 7447 holds something else. That is rare; say so in the header.
6. **[Minor]** A background job in a non-interactive bash gets stdin from /dev/null. Nothing in the sim should read stdin, but note it if a node ever prompts.

Appendix D otherwise checks out:
- 7447 free before the run (`held`, exit 4) and free after teardown (`router_leaked`, void, exit 3).
- The teardown loop waits for the whole process group, which includes the script's EXIT trap, so the after-check sees the trap's result.
- The leaked router carries the run's `ROS_DOMAIN_ID`, so the domain-holder check backs the port check up.
- The probe gets Zenoh with the default session config while the router is up. `e_rmw` comes from the script's own line.

### Summary

All 2f88430 findings are addressed and the two planner choices (HUP→TERM, `setsid` with a group stop and a 30 s bound) are sound. Ready to implement, with findings 1 and 2 folded into Appendix D.

### Recommended Actions

- [ ] Appendix D leak path: kill by `rpid`'s process group, not `pkill -x`.
- [ ] Split the `sigabrt` count at the teardown time; only pre-teardown -6 deaths fail a row.
- [ ] Optional: narrow the keyexpr pattern; note the tmux HUP behavior and the `ps -C` reuse limit in the script header.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 18:56 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: Plan Review 1105143 ready; implement Stage 2, folding in its two Appendix D edits (leak cleanup by this run's process group, pkill only as fallback; count exit -6 before SIGINT separately and fail rows only on those) and its three suggestions (narrow grep to 'invalid .*keyexpr'; note or test tmux kill-session; note the other-user reuse case). The uma#457 container build may overlap the 20/20; the owner accepted a non-idle machine; record load per row as before)
**After**: plan
**Decision**: proceed

## Implementation
**Status**: partial
**When**: 2026-12-04 19:39 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Dispatch**: resumed (agent aeead7faa9d9544de, resume 2 of 3)
**Scope**: Stage 2 of `.agent/work-plans/issue-35/plan.md` (e9a5a0c), with Plan Review 1105143's fixes and Checkpoint d3a4b61's edits folded in. Partial only because acceptance 2 (one mission by hand) did not reach the end of the line. Every other acceptance item passed. Results are in `.agent/work-plans/issue-35/results/stage2/`. Nothing is pushed.

### Commits
- `6cabced` **Start the ben sim on rmw_zenoh_cpp with its router.**
  - `scripts/start_ben_sim.bash`, which does, in order:
    1. checks that the packages resolve (exit 2);
    2. exports `RMW_IMPLEMENTATION=rmw_zenoh_cpp` and unsets inherited `ZENOH_*` variables;
    3. prints the domain and the line other shells source to join;
    4. starts `rmw_zenohd` directly under `setsid` on 7447, taking its pid from the listener. It reuses a router already there after checking that the listener is `rmw_zenohd`, or exits 3. A start race is resolved by reuse;
    5. runs the launch in the background, forwards INT/TERM and HUP-as-TERM, and `wait`s in a loop;
    6. stops a router it started by process group (INT, then KILL after 5 s) from an EXIT trap.
  - The header covers the SIGKILL leak, the shared-domain risk, tmux kill-session, the other-user reuse case and stdin.
  - Also in this commit:
    - `scripts/ben_sim_env.bash`, sourced: it sets the RMW, reports `ZENOH_*` variables, stops the daemon, and refuses to be run instead of sourced;
    - `install(PROGRAMS ...)`;
    - `<exec_depend>rmw_zenoh_cpp</exec_depend>`;
    - tests: installed, `bash -n`, refuses when run, sets the RMW when sourced.
- `3e9d5c7` **Warn when the sim runs on another RMW.** `ben_core_launch.py` adds `OpaqueFunction(function=warn_if_not_zenoh, condition=IfCondition(is_simulator))`, with the module-level `rmw_warning()`.
  - Tests cover: an unset RMW, Fast DDS and Cyclone warn, and Zenoh does not. The description is visited through a `LaunchContext` for `is_simulator` `false`/`False` (never warns, whatever the RMW) and `true`/`True`.
- `6eb1aa1` **README:** run the sim through the script; how CAMP, the CLI and rviz in other shells opt in (`ben_sim_env.bash`, same `ROS_DOMAIN_ID`); the opt-out; the boat is untouched.
- `8ee6bd9` **Results.**

**Tests:** `colcon test --packages-select ben_project11` on Rolling passed 72 tests, 0 failures, on the worktree overlay (`build.sh`/`test.sh`). The Jazzy CI job did not run, because nothing is pushed.

### Acceptance 1: `zenoh_script` 20/20

The harness is Appendix A plus Stage 1's fixes, plus Appendix D. It ran on the worktree overlay sourced after the full Rolling chain, not on an install in `rolling/platforms`: the package-worktree pattern, so the hosted layer was left alone. Before the series, `pgrep -a rmw_zenohd` was empty and 7447 was free.

| config | runs | pass | fail | void | median s to active | router up | stalls | map_tide-absent fatal | estimator inactive | `invalid .*keyexpr` | exit -6 before SIGINT | exit -6 in teardown | rviz2 -6 | load1 max | CPU PSI10 max | IO PSI10 max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zenoh_script | 20 | **20** | 0 | 0 | 12.2 | 20/20 | 0 | 0 | 0 | 0 | 0 | 27 | 20 | 1.8-19.1 | 4.0-15.8 | 0.9-5.3 |

- **Every row:** `domain_check` clean, no router leak, `rmw` read from the script's own line (`rmw_zenoh_cpp`). The guard's warning was absent in all 20 logs.
- **Activation gaps:** max gap median 6.0 s, max 6.3 s, always `Activating controller_server` (waiting for `map_tide`, as in Stage 1).
- **map_tide rule:** no `map_tide`-absent failure and no estimator left inactive, so nothing is listed apart.
- **Teardown aborts:** the 27 -6 exits after the harness SIGINT were CAMP x6, joy_to_helm x11 and platform_send x10. They are reported and do not fail rows, per 1105143.
- **rviz2:** it aborts in every run because it cannot create a window offscreen. It is counted in its own column and kept out of `sigabrt_run`, or every row would fail for a reason unrelated to skew.
- **Sanity runs:** `zenoh_script` passed. `base` crashed on the Stage 1 stall (`follow_path`) and logged the guard's warning.

### Acceptance 3 and plan item 5: signals and router lifetime (`results/stage2/signal_checks.txt`)
- **Ctrl-C to the script's group, `kill -TERM <script>`, `kill -HUP <script>`:** each brought the launch down and stopped the router the script started (`router: stopping` printed). 7447 was free after 4.6, 4.6 and 5.6 s.
  - 2 domain holders were still exiting at that moment and were gone seconds later. All 20 acceptance rows were clean at the harness's scan.
- **Router started by hand first:** reused (`reusing rmw_zenohd pid … owned by roland`) and left running after the sim exited.
- **`kill -9` of the script:** the router kept listening. The next run reused it and said so. `pkill -INT -x rmw_zenohd` stopped it.
- **7447 held by `python3 -m http.server`:** exit 3, `port 7447 is held by python3 (pid …), not rmw_zenohd`.
- **`tmux kill-session`:** the script's EXIT trap stopped its router (stop line printed). 7447 was free after 20.7 s, just over the plan's 20 s, and no domain holder remained 10 s later. The header documents the hangup behaviour.
  - My first tmux attempt failed because the tmux server lacked the sourced chain. That was a fault of the check, which was rerun with the chain sourced in the pane.

### Acceptance 2: the mission by hand (`results/stage2/mission_and_boat_checks.txt`). Not met.

**What worked:** the sim started from a shell with only the Rolling chain and the overlay sourced, with 7447 free. I used private domain 57 rather than 0 because other agents share the host. The router started and Nav2 came up. A second shell that sourced `ben_sim_env.bash` listed 34 `/ben/` nodes and sent a 160 m two-waypoint line the way CAMP sends it (`replace_task mission_plan`, `piloting_mode` autonomous). mission_manager accepted it over Zenoh, both times.

**What failed:** the boat did not reach the end of the line in either run.
- **Run 1:** the local costmap's s57 `get_datasets` requests went unanswered for more than 5 s and 3 were pruned. From then on, the costmap's client reported `The get datasets service is not ready` about 5 times a second for the rest of the run. A new client got a reply from `/ben/s57/get_datasets` in 0.4 s at the same time, and s57_grids was alive and idle. `follow_path` aborted with 107 `Costmap timed out waiting for update`, after the boat had moved 13 m.
  - This looks like a stale client-side graph view under rmw_zenoh. I am inferring that from behaviour; it is not proven.
- **Run 2:** no dataset problem. The boat moved 225 m, but `IsPathValid` failed and `follow_path` aborted with 103 `Resulting plan has 0 poses`, leaving the boat 65 m from the end.
- **Comparison, Fast DDS with composed Nav2** (Appendix C prefix, which passed bringup in Stage 1): the mission was never accepted in 240 s, with 4 costmap timeouts.
- **Also seen in all runs** (deferred mission_manager command review, not fixed):
  - `done_hover` goals;
  - `NavigatorMutex: Major error! Navigation requested while another navigation task is in progress`.

So mission completion fails on both RMWs, for different reasons. It is not shown to be caused by the switch to Zenoh, but run 1's stuck dataset client happened on Zenoh only.

`invalid .*keyexpr` was found 0 times in all mission logs.

### Acceptance 4: the real boat's path is unchanged
- **Unit tests:** with `is_simulator` false, the `OpaqueFunction`'s condition skips it, so nothing is logged whatever the RMW.
- **Real launch** of `ben_core_launch.py` for 20 s on Fast DDS (domain 58, `enable_bridge:=false`):
  - `is_simulator:=false`: 21 processes, 0 warning lines;
  - `is_simulator:=true`: 21 processes, 1 warning line.
- The guard is the only change to `ben_core_launch.py`.

### Harness for `zenoh_script` (`results/stage2/harness_vs_appendix_a.diff`)
- **Appendix D as written,** plus:
  - **Leak cleanup:** by the router's own process group, from the script's `started rmw_zenohd pid` line. `pkill -x` only as a fallback when there is no pid.
  - **Exit -6 counts:** split at the harness SIGINT (`sigabrt_run` before, `sigabrt_teardown` after). Only `sigabrt_run` or `keyexpr_errors` above 0 fail a row.
  - **The `keyexpr` grep:** narrowed to `invalid .*keyexpr`, case-insensitive, over `launch.log` and every file under the run's `ROS_LOG_DIR`, which includes the router's log.
  - **The overlay:** sourced after the chain through `OVERLAY`.
- **Rebuilt from the plan:** Stage 1's harness changes were re-applied from `results/harness_changes.diff`. Two hunks needed a manual fix: that diff's base was an already-edited copy.

### For the owner
1. **Mission by hand:** the line did not complete on Zenoh in 2 tries, nor on Fast DDS with composed Nav2. The run-1 symptom, the s57_layer `get_datasets` client stuck at not-ready after pruned requests while the server answered others, is worth its own issue: s57_tools (`s57_layer.cpp`), or rmw_zenoh. Filing is yours.
2. **Teardown aborts on Zenoh:** CAMP, joy_to_helm and platform_send exit -6 on SIGINT. They are harmless to bringup but may matter for logs.
3. **Still open from the plan:**
   - map_tide cause (a), mru_transform, a separate issue;
   - the crash guard, unh_marine_navigation#131;
   - the Jazzy backport and the CI run.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 19:41 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner ("Accept; mission is a new issue"): #35's scope is the bringup stall, fixed (zenoh_script 20/20). Acceptance item 2 (a mission by hand to the end of the line) moves to a new ben_project11 issue with both failures (s57 get_datasets client not ready -> costmap timeout 107; 0-pose plan 103) and the NavigatorMutex error. Review and publish Stage 2. (phase-failed has no reduced-scope answer, friction 33: the implementer appends a complete entry recording this.)
**After**: phase-failed
**Decision**: retry

## Implementation
**Status**: complete
**When**: 2026-12-04 19:42 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Dispatch**: resumed (agent aeead7faa9d9544de, resume 3 of 3, the last)
**Scope**: closes Stage 2 after the owner's decision in Checkpoint 9b56497 ("Accept; mission is a new issue"). This entry changes no code; it records the decision on the partial entry e36fffd.

- **#35's scope is the bringup stall.** It is fixed by running the ben sim on rmw_zenoh_cpp through `start_ben_sim.bash`:
  - `zenoh_script` passed 20/20 on Rolling, with 0 stalls, 0 keyexpr errors and 0 aborts before SIGINT (results in `results/stage2/`);
  - acceptance item 3 passed: signal handling, router lifetime, and tmux kill-session at 20.7 s;
  - acceptance item 4 passed: the boat path (`is_simulator:=false`) logs no warning and is otherwise unchanged.
  - Commits: 6cabced, 3e9d5c7, 6eb1aa1 and 8ee6bd9.
- **Acceptance item 2 (a mission by hand to the end of the line) is moved out of #35** to a new ben_project11 issue, by the owner's decision. The coordinator is opening that issue. It carries:
  - the s57 `get_datasets` client stuck at not-ready, which led to the costmap timeout (error 107);
  - the 0-pose plan (error 103);
  - the failed Fast DDS comparison run;
  - the NavigatorMutex error.
- Next: review and publish Stage 2. Nothing is pushed.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-04 19:46 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-35 at `823fbf6`
**Base**: origin/rolling
**Depth**: Standard (reason: new shell entry point with process/signal handling, launch change, ~390 lines; per handoff)
**Must-fix**: 1 | **Suggestions**: 4
**Round**: 1 | **Ship**: continue — round 1: 1 must-fix; first round always re-reviews after fixes

Verified: `colcon test --packages-select ben_project11` on Rolling (ROS_DOMAIN_ID=150, checked free): 72 tests, 0 failures. Sim not run. shellcheck not installed. Cross-model: codex completed; its findings on loopback-only router, any-rmw_zenohd reuse and printed override values dropped (owner-accepted design / documented limits in the plan and script header). Claude adversarial completed. Launch warning is boat-safe (`is_simulator` defaults false; IfCondition evaluated in context; tested). No Jazzy breakage found (same rmw_zenohd path and default configs in 0.2.13; rosdep key exists).

### Findings
- [x] (must-fix) A router the script started leaks if the script ends before `router_pgid` is set: the 10 s timeout exit 3, Ctrl-C/TERM/HUP during the readiness wait, or `ss` missing (every run then starts a router and exits 3). Set `router_pgid=$started` right after the `setsid` spawn (pid = pgid, checked), clear it only on the lost-race branch; check `command -v ss` in step 1 (exit 2). Codex and Claude both found it — `scripts/start_ben_sim.bash:144-158`
- [x] (suggestion) `ros2 launch` (and the router) start with SIGINT/SIGQUIT ignored, as `&` jobs of a non-interactive bash (verified); launch overrides it, but nodes inherit it, so rclpy nodes get no KeyboardInterrupt on shutdown and non-ROS children wait for launch's TERM escalation. `( trap - INT QUIT; exec ros2 launch ... "$@" ) &` restores it (verified; `$!` stays the launch pid); same for the router spawn — `scripts/start_ben_sim.bash:144,168`
- [x] (suggestion) A signal between the launch `&` and the traps kills the script by default and the EXIT trap stops the router while launch is still starting; install the traps before the `&`, with `forward` no-op on an empty `launch_pid` — `scripts/start_ben_sim.bash:168-173`
- [x] (suggestion) On Ctrl-C launch gets two INTs (tty + forwarded) and logs "user interrupted with ctrl-c (SIGINT) again, ignoring..."; cosmetic, consider forwarding INT only when the signal did not come from the tty, or note it — `scripts/start_ben_sim.bash:171`
- [x] (suggestion) `ben_sim_env.bash` only reports an inherited `ZENOH_SESSION_CONFIG_URI`/`ZENOH_CONFIG_OVERRIDE` while the start script unsets them; a joining shell with one set may not reach the sim's router. Either unset in the env file too or make the README say such a shell may not join — `scripts/ben_sim_env.bash:23`, `README.md`

## Implementation
**Status**: complete
**When**: 2026-12-04 19:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-35 at `1034e23`
**Addressed**: Local Review (Pre-Push) at `823fbf6` (2026-12-04 19:46 -05:00)
**Commits**: bc90b7c, 2c8d77a, b768686, d76c759, 1034e23

### Actions
- [x] (must-fix) router leak on early exit: `router_pgid=$started` right after the setsid spawn, cleared only when another start won the port; `command -v ss` in step 1 exits 2 — `scripts/start_ben_sim.bash` (bc90b7c)
- [x] (suggestion) launch and router spawned as `( trap - INT QUIT; exec ... ) &`, so children inherit INT/QUIT not ignored — `scripts/start_ben_sim.bash` (2c8d77a)
- [x] (suggestion) signal traps installed before any child starts: one handler exits 130/143/129 before the launch (EXIT trap stops a started router), holds a signal while the launch is spawned and forwards it once the pid is known, forwards after — `scripts/start_ben_sim.bash` (b768686)
- [x] (suggestion) double INT on Ctrl-C: not simple to avoid (bash cannot tell a tty INT from kill -INT; a separate process group changes hangup handling); noted in the header's known limits — `scripts/start_ben_sim.bash` (d76c759)
- [x] (suggestion) `ben_sim_env.bash` unsets inherited ZENOH_CONFIG_OVERRIDE, ZENOH_SESSION_CONFIG_URI, ZENOH_ROUTER_CONFIG_URI, naming each; README updated — `scripts/ben_sim_env.bash`, `README.md` (1034e23)

### Verification
- New stub-child tests in `test/test_launch_and_config.py` (stub ros2, ss and router on PATH; nothing binds 7447): ss missing (PATH without ss) exits 2 with no router started; router stopped after the 10 s timeout; INT/TERM/HUP during the wait exit 128+n at once with the router stopped; INT, TERM, HUP-as-TERM forwarded to the launch and its status returned; launch and router SigIgn (read by grep from /proc/self in the stubs, since bash ignores QUIT in itself) have INT and QUIT clear. The SigIgn test fails on the pre-fix script and passes after.
- `./test.sh --packages-select ben_project11` on Rolling, ROS_DOMAIN_ID=150 (checked free): 81 tests, 0 errors, 0 failures, 0 skipped.
- Real check (domain 150, 7447 free first, full rolling chain): start_ben_sim.bash started its router, the sim ran 40 s, INT to the process group (as a tty Ctrl-C) ended it in 8 s with exit 0; router stopped, 7447 free, no process left in the group, no rmw_zenohd left. The 20/20 series was not rerun.
- Fix to my own slip: an intermediate commit dropped the script's exec bit; amended before the next commit, so no commit in the branch carries the mode change.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-04 19:58 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-35 at `2a0347d`
**Base**: origin/rolling
**Depth**: Light (reason: fix-round delta since 0ce2080, per handoff; no cold read)
**Must-fix**: 0 | **Suggestions**: 0
**Round**: 2 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Checked the delta bc90b7c, 2c8d77a, b768686, d76c759, 1034e23 (and entry 2a0347d) against round 1's five findings; all five addressed:
the router pgid is set at spawn and cleared only on the lost race, with `ss` required (exit 2); the launch and the router run with INT/QUIT restored; the traps go in before any child starts, a signal before the launch exits 130/143/129 and a signal while it starts is held and forwarded; the double INT is documented as a known limit; ben_sim_env.bash unsets the overrides, and the README says so.
Trap ordering: no regression found. setsid still execs without forking inside the `( trap - ...; exec setsid ... )` subshell, so `$!` is the pgid; the EXIT trap still runs on the trap's `exit`; forwarding during `wait` is unchanged.
File modes: no commit in the delta changes a mode; both scripts are 100755 at HEAD.
Tests: `colcon test --packages-select ben_project11` on Rolling (ROS_DOMAIN_ID=150, checked free): 81 tests, 0 failures, including the new stub-based tests of the script. Sim not run. shellcheck not installed.

### Findings
- [ ] No issues found. LGTM.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 19:59 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (orchestrator: round 2 approved 0/0; publish)
**After**: publish
**Decision**: publish

## Integrated Review
**Status**: complete
**When**: 2026-12-04 19:59 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Reviews-read**: none

**PR**: #37 at `e99595c`
**Sources**: 3 (Local Review (Pre-Push) @ `0ce2080` round 1 with Codex cold read, Local Review (Pre-Push) @ `27287b8` round 2, CI rollup)
**Cross-source confirmations**: 0
**CI**: pending (build-and-test (jazzy) not yet concluded)

### Findings
No open findings. Round 1 (1 must-fix, 4 suggestions) was fixed; round 2 approved with 0 and 0. No GitHub reviews or comments.

### False positives
None.

## Checkpoint
**Status**: complete
**When**: 2026-12-04 20:00 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner ("Merge now (Recommended)"); CI jazzy pending at merge (ci_wait=never)
**After**: merge
**Decision**: merge
