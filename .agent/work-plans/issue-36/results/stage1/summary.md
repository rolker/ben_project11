# Stage 1: reproduce and classify (ben_project11#36)

2026-12-05, 04:53 to 06:28 -05:00, one host (20 cores). The overlay is this worktree's
`platforms_ws/install`, over the full hosted Rolling chain through ui, on rmw_zenoh_cpp 0.14.2. No
code was changed in any repository.

## What was run

- **10 counted mission runs**: 1, 2 and 6 to 13, one after another, each on its own domain (61 to
  73).
  - Each run sends a 160 m line through the CAMP path about 12 s after "Managed nodes are active".
    The line starts 40 m ahead of the boat, along its start heading.
  - Each run watches for at most 420 s.
  - One row per run is in `runs.csv`, and the classifying log lines are in `excerpts/run-<n>.txt`.
- **Probe runs**: the same mission, with `client_probe.py` started beside the sim once the router was
  up (before s57_grids).
  - Runs 14 and 15: their failure (mode D) appeared in no other run, so they are not counted.
  - Run 10 also had the probe. It counts: its failure matches runs 8, 9 and 11.
- **Invalid runs 3, 4 and 5**: not in `runs.csv`. I edited `mission_run.bash` while run 3 was
  executing it.
  - Run 3 died of a bash syntax error before teardown and left its sim and router up. Runs 4 and 5
    started beside it, and bringup aborted.
  - I stopped run 3's `start_ben_sim.bash` process group with INT. Its EXIT trap stopped the router it
    had started.
  - From then on, every run executed a frozen copy of the drivers.
- **6 standalone probes**: 3 on rmw_zenoh and 3 on Fast DDS, 10 min each (`probes.csv`).
- **controller_server**: in every mission run it ran with `--ros-args --log-level rmw_zenoh_cpp:=debug`
  and `RUST_LOG=warn,zenoh=info`. `mission_run.bash` provides them through a wrapper prefix on
  `AMENT_PREFIX_PATH` (`lib/nav2_controller/controller_server`; the rest are symlinks to the real
  install).
- **Cleanup.** No shared router ran on 7447 during the session, so each run's `start_ben_sim.bash`
  and each zenoh probe started its own router and stopped only that one.
  - After every run and probe, no process held the domain and 7447 was free.
  - At the end, no sim, launch or router process of this session remains.

## Outcomes of the 10 counted runs

| Run | Outcome | Errors | Mode |
|---|---|---|---|
| 1 | `line_reached` (30.0 m from the end; empty line status) | none | B: not a real pass (see B) |
| 2, 6, 7, 12, 13 | failed at about 29 s, 27 to 30 m travelled | 4 × compute_path_through_poses 307 "Costmap timed out waiting for update", then run_tasks 307 | **A** |
| 8, 9, 10, 11 | failed at 146 to 197 s, about 220 m travelled | follow_path 103 "Resulting plan has 0 poses in it.", then run_tasks 103 | **B** |
| 14, 15 (probe runs, not counted) | failed at 6 to 10 s | `is_path_valid` timed out; compute_path_through_poses goal not acknowledged; run_tasks 307 | D (unconfirmed) |

**None of the 10 drove the line as a line.**

## Failure modes

### A: a chart grid never reaches a costmap, so the global costmap is never current (confirmed, 5 of 10)

- **The publisher side.** s57_grids precomputes 11 grids at startup.
  - It creates each grid's transient_local depth-1 publisher only when that grid is ready, and
    publishes it once (`s57_grids/src/grid_publisher.cpp:325-331`).
  - US2EC04M is the slowest grid, ready about 6.1 s after the precompute starts. That is 0.3 to 1.1 s
    after both costmaps started and had already received their first grids.
- **Grids received in runs 2, 6, 7, 12 and 13.**
  - The local costmap got 5 of 6 grids each time; US2EC04M was missing every time.
  - The global costmap got 7, 7, 8, 7 and **0** of 9. Besides US2EC04M, it lost late joiners: grids
    published 3 to 6 s before it started.
  - `S57Layer` sets `current_ = complete` (`s57_layer.cpp:791`). The global costmap therefore never
    becomes current. Every ComputePathThroughPoses returns 307 after 5 s, and the BT records the line
    failed after 4 tries.
- **One reply lost per A run.** Every A run also had exactly one local-costmap `get_datasets` request
  pruned (no reply in 5 s), at +17.6 to +19.1 s. No B run had one.
- **Timing does not separate pass from fail.** US2EC04M was ready 0.14 to 0.29 s after each costmap's
  first grid in both the A runs and runs 1, 10 and 11, where it arrived. Delivery is a race.
- **s57_layer versus rmw_zenoh: the sim probe.**
  - In run 15, a plain rclpy transient_local subscriber had been subscribed to the 11 grid topics for
    6 s before s57_grids published. It **never received US2EC04M**.
  - The local costmap received that same sample 0.6 s after publish, and the global costmap missed it
    (`evidence/sim-probe-run-15.jsonl`, `excerpts/run-15.txt`).
  - So one publish from a new transient_local publisher reached one subscriber and missed two, and
    one of the two runs no s57_layer code.
  - The loss is therefore in delivery (rmw_zenoh). The sample is either a transient_local publish
    after the subscription, or a late joiner's history. It is not in S57Layer's subscription logic.
  - In run 10, the same probe got all 11 grids, both early and late.
  - The probe's own `get_datasets` client lost 2 replies in run 15, while it was ready. It lost none in
    runs 10 and 14, and none in any standalone probe.
- **Candidate fixes** (the owner's choice):
  - (a) **rmw_zenoh, upstream**: an issue draft with a minimal reproduction. A publisher created after
    the subscriber publishes one transient_local depth-1 sample; check whether 0.14.2 enables
    late-publisher detection or history for it. Filing is the owner's.
  - (b) **rolker/s57_tools**, a workaround that holds on any RMW:
    - s57_grids creates the dataset publishers before computing, or republishes until matched or
      periodically (a `Republishing grids` path exists);
    - and/or S57Layer re-subscribes, or re-requests, a grid not received within N s, instead of
      staying not current. A gtest in `s57_layer/test/` covers it.

### B: the approach path never completes, so the line path is never followed (confirmed, 4 of 10, plus run 1)

- **What happens.** Run 8 is the worked example (`evidence/run-8-plan-window.txt`, `excerpts/run-8.txt`).
  - The BT plans an approach to the line start: `/ben/plan`, 27 poses about 1.45 m apart, ending at
    (46.5, 17.2) in `ben/map_tide`.
  - The controller reaches 0.3 m from the final pose at +14 s.
  - The goal is never declared reached. For 130 to 180 s, CrabbingPathFollower logs "past the end of
    the path ... commanding zero until the goal checker, a re-plan or ... the stall monitor ends the
    goal". Meanwhile the boat keeps moving along its heading at about 2.5 m/s.
  - `transformed_global_plan` stays at 2 poses, (45.19, 16.67) to (46.54, 17.21).
  - The 350 m local window follows the boat. Once its edge passes the approach's end pose, the plan is
    cut to 0 poses and follow_path aborts with 103 (`nav2_controller/plugins/feasible_path_handler.cpp:260`).
  - `/ben/plan` and `received_global_plan` carry one message each in the whole run: the approach. The
    line path is never sent.
- **Why the goal checker never fires.**
  - On Rolling, `SimpleGoalChecker::isGoalXYReached` returns false while the transformed plan is
    longer than `path_length_tolerance` (default 1.0 m; `nav2_controller/plugins/simple_goal_checker.cpp:150-155`).
  - The last remaining segment is 1.45 m and never shrinks, so the stateful XY check never latches.
  - ben's `general_goal_checker` (`xy_goal_tolerance: 4.5`) does not set it, and Jazzy has no such
    check.
- **Run 1.** It shows the same pattern: "past the end" from +13 s, and no second path. It counted as
  `line_reached` only because its 94° start heading let it coast to 30 m from the end before the plan
  left the window. `line_reached` cannot tell coasting from following.
- **Candidate fixes** (the owner's choice):
  - (a) **rolker/ben_project11** config: set `general_goal_checker.path_length_tolerance` (for example
    5.0, at least the XY tolerance) in `config/nav2_params.yaml`. Other boats' Rolling configs need
    the same check.
  - (b) **rolker/unh_marine_navigation**: CrabbingPathFollower, or its path handling, keeps the
    remaining plan within the tolerance at the end.
- **Worth a look either way.** "Commanding zero" still lets the boat move at 2.5 m/s. For Stage 3,
  `line_reached` should also require the line's path to have been sent, or the line task done.

### C: the s57 `get_datasets` client stuck at "not ready" (#35 run 1): not reproduced, unconfirmed

- **The costmaps.** No costmap logged "The get datasets service is not ready" in 10 counted runs plus
  3 probe runs. The fresh `ros2 service call` / `ros2 lifecycle get` check therefore never triggered.
- **The probes.**
  - Beside the sim, both rclpy clients (c, made before s57_grids existed; b, 60 s later) were ready
    from 0.05 s and never went not-ready.
  - Standalone, on rmw_zenoh and on Fast DDS, 3 repetitions each, nothing stuck (table below).
  - The result reads "not reproduced outside the costmap", and it was not reproduced inside the
    costmap in this series either.
- **The debug logging was empty.** `--log-level rmw_zenoh_cpp:=debug` produced **no** rmw_zenoh
  lines in any run.
  - rmw_zenoh_cpp 0.14.2's graph cache logs no liveliness-token events at debug level. I checked the
    library's strings, and a test node under both `rmw_zenoh_cpp:=debug` and global `debug`.
  - Only zenoh's own `RUST_LOG` lines appeared: the ZID and the endpoint.
  - Catching C needs a liveliness subscriber on the domain's `@ros2_lv` keys, or `RUST_LOG` debug
    for zenoh routing. Both are noisy.
- **What was seen is the other half of #35's symptom.** Single `get_datasets` replies were lost
  ("hasn't replied for more than 5s", pruned) while the client was ready: one in each A run, two for
  the run 15 probe. That looks like A's delivery loss, applied to service replies.

### D: planner_server unresponsive right after the goal (probe runs 14 and 15 only, unconfirmed)

- **What happened.** The BT's `is_path_valid` call timed out, and the compute_path_through_poses goal
  was never acknowledged (run 15 retried every 20 ms). The line failed within 1 to 5 s, with run_tasks
  307.
- **Why it is not counted.** It was seen only with the probe adding 5 Hz `get_datasets` traffic. In
  run 15 it coincided with the probe's two lost replies. It may be the same delivery loss, or the
  probe's load.

## NavigatorMutex

- **Where and when.** Every run logs 4 lines, all from **bt_navigator's process**: 2 when the mission
  is sent, and 2 at the driver's closing `clear_tasks`.
  - Each comes 0.0 to 0.1 ms after a `TaskNavigator: Received goal`, for a goal admitted while the
    same navigator is running.
- **The goals come from mission_manager.**
  - It sends **3 RunTasks goals within 3 ms** for one `replace_task`. `clearTasks()` calls
    `appendTasks(done_hover)`, which calls `updateNavigator()`; then it calls `updateNavigator()`
    again; then the mission's own update sends the third.
  - That gives 6 `sending goal` lines per run, including 1 rejected before Nav2 was up.
  - The second goal preempts. The third replaces the pending one, which is aborted with error_code 0.
    One `Preempting goal` follows.
- **The finding.** The several requests are real and come from mission_manager. That is the deferred
  CAMP→mission_manager path, so it is recorded only. The error message itself is a **false alarm**.
  - Rolling's `BtActionServer` passes `onGoalReceived` to `SimpleActionServer` as its handle-goal
    callback, so it also runs at admission for a preempting goal
    (`nav2_behavior_tree/include/nav2_behavior_tree/bt_action_server_impl.hpp:153-155`).
  - `BehaviorTreeNavigator::onGoalReceived` then calls `startNavigating(this)` while `this` is already
    current (`nav2_core/include/nav2_core/behavior_tree_navigator.hpp:333-371`). It logs and re-sets
    the same pointer, so no state is corrupted.
  - Any Nav2 navigator preempted by its own goal would log the same line.
- **Candidate fix in TaskNavigator** (rolker/unh_marine_navigation; in scope per Checkpoint 1cf362b).
  - In `TaskNavigator::goalReceived`, Rolling branch (`MARINE_NAV_NAV2_AFTER_JAZZY`): if
    `plugin_muxer_->isCurrentNavigator(this)`, call `plugin_muxer_->stopNavigating(this)` before
    returning true. `plugin_muxer_` is protected in the base class, and the `startNavigating(this)`
    that follows then finds the muxer free.
  - A gtest in `marine_nav_bt_task_navigator/test/` with a stub muxer checks that no error is logged
    and that the muxer stays owned.
  - The upstream Nav2 fix, skipping `startNavigating` for the current navigator, is a draft for the
    owner. mission_manager's triple send is left alone.

## Standalone client probes (10 min each, no sim; `probes.csv`)

| RMW | Rep | Clients c / a / b first ready (s) | Replies (sent) per client | Pruned | Not-ready after first ready |
|---|---|---|---|---|---|
| zenoh | 1-3 | 5.45 / 0.39 / 0.0-0.19 | 2997 (2998), 2697-2699 for b | 0 | 0 |
| fastdds | 1-3 | 5.65 / 0.59 / 0.0-0.19 | 2996 (2997), 2698-2699 for b | 0 | 0 |

- **How to read the table.**
  - c's first-ready time is the 5 s wait before the server starts, plus configure.
  - a and c each changed readiness once (not ready, then ready) and never went back.
  - The one unanswered request per client is the one in flight at the end.
  - Latency is quantised by the 0.2 s tick (p50 0.19-0.21 s, max 0.214 s) and is the same on both
    RMWs.
- **Result: neither RMW sticks outside the sim.** No probe went not-ready after its first ready state,
  and none pruned a request. The standalone probes request a chart-free box (0 N 0 E): a chart request
  starts a grid job, and without the sim's TF tree s57_grids aborts on `tf2::LookupException`
  ("map").

## Files

- `mission_run.bash` and `send_line.py`: the per-run driver, and the CAMP-path mission sender and
  recorder.
- `client_probe.py` and `probe_run.bash`: the probe, beside the sim (`PROBE=1`) or standalone.
- `analyze.py` builds `runs.csv` and `excerpts/`.
  - The grids each costmap expects are the union of those it received across runs. The start
    position is the same in every run.
- `runs.csv`: one row per counted run and probe run. `probes.csv`: the standalone probes.
- `evidence/run-8-plan-window.txt` and `evidence/sim-probe-run-{10,14,15}.jsonl`.
- Not kept: the full launch logs (about 1 MB per run) and `record.jsonl` (about 160 KB per run).

## Deviations from the plan

- **The recorder.** `send_line.py` records JSON lines, with costmap metadata only, instead of a
  `ros2 bag record`.
- **The debug flag.** `--log-level` reached controller_server alone through a wrapper prefix.
  `navigation_launch.py` gives every server the same `log_level`, so the launch could not do it.
- **The probe beside the sim.** It ran in runs 10, 14 and 15. Mode C never occurred, so it never ran
  beside a stuck client.
- **The standalone probes** request a chart-free box (see above).
