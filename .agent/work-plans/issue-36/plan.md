# Plan: Ben sim on Rolling: missions do not complete (s57 client not ready, 0-pose plan, NavigatorMutex error)

## Issue

https://github.com/rolker/ben_project11/issues/36

## Context

On Rolling, `scripts/start_ben_sim.bash` brings Nav2 up on rmw_zenoh 20 of 20 times (#35). But in #35's Stage 2 the two hand-run line missions both failed. Run 1 failed with error 107, after the local costmap's s57 `get_datasets` client got stuck at "not ready". Run 2 failed with error 103, "Resulting plan has 0 poses". Both runs logged `NavigatorMutex: Major error`. The evidence is in `.agent/work-plans/issue-35/results/stage2/mission_and_boat_checks.txt` and in #35's progress.md, under Acceptance 2.

This plan follows the host's decisions (Checkpoint be2c3f4) and Issue Review 79caeb0. The work has three stages, with an owner checkpoint after Stage 1. Agents command the mission through the ROS interface CAMP uses. The owner's own CAMP run is the final acceptance and the gate for switching the default branch.

What reading the code shows (in `~/project11/rolling`; the sim was not run):

- **s57 client.** The client lives in `core/src/s57_tools/s57_layer/src/s57_layer.cpp`, in **rolker/s57_tools**, not unh_marine_navigation.
  - `updateBounds` prunes requests older than 5 s, then sends a request only if `service_is_ready()`.
  - The client is created with `rclcpp::create_client` on the costmap node's default callback group (lines 135-140).
  - Under rmw_zenoh, `service_is_ready` reads the process's graph cache, which liveliness tokens fill. In run 1 a new process saw the server, so the stuck client's own graph view, or the client itself, is the suspect.
  - The server is `s57_grids/src/grid_publisher.cpp:153`.
- **0-pose plan.** The message is thrown by `nav2_controller/plugins/feasible_path_handler.cpp:260` (underlay Nav2).
  - The plan is cut at the first pose outside the local costmap. A plan that starts off the local window, or a window that has stopped following the boat, therefore gives 0 poses.
  - `IsPathValid` and the replanning loop are in `marine_nav_bt_task_navigator/behavior_trees/run_tasks.xml:160-180` (unh_marine_navigation).
- **NavigatorMutex.** The message comes from Nav2's `NavigatorMuxer::startNavigating` (`nav2_core/behavior_tree_navigator.hpp:124`), logged in bt_task_navigator's process, not mission_manager's.
  - `onGoalReceived` calls `startNavigating(this)` after `goalReceived` returns true. On Rolling, `TaskNavigator::goalReceived` also runs when a goal is admitted that preempts the running one (`task_navigator.cpp:150-170`).
  - mission_manager sends a new `RunTasks` goal on each task-list update, without cancelling the previous one (`mission_manager.py:130-185`; the cancel code is commented out).
  - Hypothesis: the error is a false alarm on a same-navigator preempt. To be checked against the logs, not acted on.

## Approach

### Stage 1: reproduce and classify (ben worktree, this branch; no code change)

1. **Build the overlay.** The hosted `rolling/platforms` install has no `start_ben_sim.bash`, because it predates #35's merge. Build this worktree with `MAKEFLAGS=-j4 ./build.sh --parallel-workers 4` from the package worktree root. `env.sh` is for the build only: it leaves out sensors, simulation and ui, and `start_ben_sim.bash` exits without `marine_simulation`.

   **Runtime sourcing**, as #35's harness did:
   - the full chain first (`ROS_CHAIN`): `/opt/ros/rolling`, then `rolling/{underlay,core,platforms,sensors,simulation,ui}`;
   - then this worktree's `platforms_ws/install/local_setup.bash` (`OVERLAY`).

2. **Write the driver, `results/stage1/mission_run.bash`.** It is modelled on #35's `run_nav2_stall_zenoh_script.sh`: the cwd and log directory are per run, and the domain holder check is kept. One run does the following:
   - Pick a private `ROS_DOMAIN_ID` (61-99) and check that no process holds it.
   - Start `ros2 run ben_project11 start_ben_sim.bash` under `setsid`. It reuses the host router on 7447 or starts one; no per-run router port is used (host correction).
   - Wait for "Managed nodes are active".
   - Send a 160 m two-waypoint line from a shell that sourced `ben_sim_env.bash`, through `results/stage1/send_line.py`. That script sends `replace_task mission_plan <json>` on `/ben/marine/mission_manager/command`, then sets `piloting_mode` to autonomous. It uses `line_mission` and `mission_command` from `marine_simulation/scripts/demo_boats_selftest.py`, which is the CAMP path.
   - Watch the boat for at most 420 s, then stop with INT and check that the domain and the started router are gone.
   - The runs are sequential.
   - **The router.** The driver never runs `pkill rmw_zenohd`, nor anything else that could stop the shared router on 7447 or another user's. #35's `pkill -x` fallback is left out.
     - The driver relies on `start_ben_sim.bash`, which stops only a router it started itself.
     - Afterwards, a router the script started that still runs, or one with no known pid, is reported as a leak. It is not killed.

3. **Record one CSV row per run** in `results/stage1/runs.csv`:
   - the outcome (reached the end, or failed), the line task's status, and the `follow_path` and `compute_path` error codes with their texts;
   - the s57 client state: counts of `pruned`, `not ready` and `already pending`, and the time each first appeared. While the client is stuck, a fresh `ros2 service call /ben/s57/get_datasets` with its latency, plus the server's state;
   - plan pose counts: a narrow `ros2 bag record` of the global `plan` and the controller's local plan, `local_costmap/costmap` metadata (origin and size), and the odometry. Per 103 abort, it gives the pose count, the plan's first and last pose and stamp, the boat's position, and whether the plan lies in the local window;
   - the NavigatorMutex lines: their count, the timestamps, which process logged them, and the nearest `TaskNavigator: Preempting goal`, `Received goal` and mission_manager `send_goal` lines.

   **Repeat rule, counted per mode.**
   - Make at least 5 runs.
   - Keep going until each failure mode seen has at least 2 runs, or there are 10 runs in all.
   - A mode seen only once is reported as unconfirmed.

4. **Separate s57_layer from rmw_zenoh.** This uses `results/stage1/client_probe.py`, a small rclpy node outside Nav2. In one process it creates a `GetDatasets` client:
   - **(c)** before s57_grids starts. This is the likely order in the sim, where the costmap configures while s57_grids is still starting.
   - **(a)** at the same moment s57_grids starts (both started together, without the full sim);
   - **(b)** 60 s later.

   Each client polls `service_is_ready()` and sends a request every 0.2 s for 10 minutes, logging readiness changes and the latencies.
   - Run it on rmw_zenoh (3 repetitions) and on Fast DDS (3 repetitions).
   - Repeat it once against the full sim during a mission, beside the stuck costmap client.

   **How to read it:**
   - If a probe sticks on Zenoh but not on Fast DDS, the cause is rmw_zenoh. Collect a minimal reproduction for upstream.
   - If no probe sticks while the costmap's client does, the result reads "not reproduced outside the costmap". That leaves both s57_layer and rmw_zenoh under the costmap's load open.

   **To settle it, capture rmw_zenoh's debug logs from the stuck process itself.**
   - In the stuck-client runs, start the controller_server, whose local costmap is the stuck one, with `--log-level rmw_zenoh_cpp:=debug`, passed through the launch's `ros_arguments` or an equivalent env override recorded in the run notes.
   - The log should show the graph cache's liveliness-token events for `/ben/s57/get_datasets`: whether the server's token was dropped or never arrived in that process, against the request ids that were pruned.

5. **Classify and stop.** Write `results/stage1/summary.md`, which sorts each failure into a mode (s57 client stuck, 0-pose plan, other) with its evidence and a candidate owning repo. Record the NavigatorMutex finding (real double request or false alarm) only. Append the Stage 1 entry, then hand off to the **owner checkpoint**, where the owner chooses each fix and any new issues.

### Stage 2: one fix per cause, in the repo that owns it

6. Each fix chosen at the checkpoint gets a package worktree on that repo's `rolling`, under that repo's issue, which the owner opens or approves. For example:
   `worktree_create.sh --issue rolker/s57_tools#M --type project --layer core --package-repos s57_tools`
   Other candidates are unh_marine_navigation (core) and unh_marine_simulation (simulation).
   - Each fix has a failing-then-passing test in that repo: a gtest in `s57_layer/test/` or `marine_nav_bt_task_navigator/test/`, or a launch test.
   - Each fix is built with `--parallel-workers 4` and `MAKEFLAGS=-j4`, and goes in as its own PR, linked from #36.
   - An rmw_zenoh cause gets an upstream issue draft for the owner, plus a workaround note in `start_ben_sim.bash` if a workaround exists.

7. **Overlay to test together.** Use the full chain through ui (`ROS_CHAIN` as in step 1, not `env.sh`), then each fix worktree's `<layer>_ws/install/local_setup.bash` in layer order (core before simulation), then this worktree's `platforms_ws/install/local_setup.bash`. Pass it to the driver as `ROS_CHAIN` and `OVERLAY`, as #35 did. Packages above an overridden one (in platforms, for example) are not rebuilt unless the fix changes a header or interface they use. If it does, rebuild them in this worktree.

### Stage 3: acceptance (ben worktree, with the Stage 2 overlays)

8. Run the Stage 1 driver 10 times, sequentially, on the merged fixes or on the overlay.
   - **Pass:** the line reaches the end (`line_reached`) in at least 9 of 10 runs, with no 103 or 107 error. The logs and CSV go in `results/stage3/`.
   - Then add the manifest pins for the fixed repos (owner merges) and hand over to the owner for his CAMP run.

## Files to Change

| File | Change |
|------|--------|
| `.agent/work-plans/issue-36/results/stage1/{mission_run.bash,send_line.py,client_probe.py}` | Stage 1 drivers (the evidence, kept with the results) |
| `.agent/work-plans/issue-36/results/stage1/*`, `results/stage3/*` | CSVs, summaries, trimmed logs |
| `scripts/start_ben_sim.bash` (header only) | A workaround note, only if the cause is rmw_zenoh |
| Other repos (Stage 2) | Each fix and its test in the owning repo, as its own PR |

## Prior Art

- Taken from #35: the harness (`results/stage2/run_nav2_stall_zenoh_script.sh`), with its per-run cwd, domain holder check and router-leak cleanup.
- Taken from `demo_boats_selftest.py`: the mission command format and the `line_reached` test.
- The Nav2 `NavigatorMuxer` and `feasible_path_handler` code was read to aim the logging.
- No new tool is built beyond the drivers.

## Serves

The project11 milestone: the ben standalone sim on Rolling, which gates the default-branch switch. Neither goals nor a design document are set for project11 (`project_setting.sh`), so none is cited.

## Design Picture

No change to the design picture. The NavigatorMutex finding is recorded only. The CAMP to mission_manager command path is not redesigned.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Evidence before claims | n ≥ 5 runs, plus the client probes on two RMWs, before any cause is named |
| Each thing at its level | Fixes go to s57_tools, unh_marine_navigation or rmw_zenoh, not to ben_project11 |
| Only what's needed | No fixes before the checkpoint. #131's crash guard and the CAMP path are left out |
| Owner deferrals | NavigatorMutex is recorded, not fixed or filed. New issues and merges are the owner's |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| ADR-0013 | Yes | Stage entries in progress.md; the results are committed |
| ADR-0012 | Yes | Fix worktrees are package worktrees named by layer and repo |
| Others | No | No workspace infrastructure changes |

## Consequences

| If we change... | Also update... | Included in plan? |
|---|---|---|
| A fix in s57_tools or unh_marine_navigation | Pins in project11.manifest.yaml | Yes, after the merge (Stage 3) |
| A cause in rmw_zenoh | An upstream issue, and a note in the `start_ben_sim.bash` header | Draft yes; filing is the owner's |
| A fix on Rolling | A Jazzy backport (deadpool) | No, follow-up |

## Open Questions

- If NavigatorMutex turns out to be a Nav2 or TaskNavigator false alarm, does a fix in unh_marine_navigation count as touching the deferred command path?
- Acceptance bar: 9 of 10, or 10 of 10?

## Constraints (every stage)

- One private `ROS_DOMAIN_ID` per run; runs are sequential.
- The shared router stays on 7447: rmw_zenoh keeps domains apart by prefixing every key expression with the domain id.
- Nothing is left running. After each run, the domain holders and `pgrep rmw_zenohd` are checked. Only `start_ben_sim.bash` stops a router, and only one it started. The driver never uses `pkill rmw_zenohd`.
- Builds use `-j 4`.
- unh_marine_navigation#131 is not folded in.

## Estimated Scope

- Stage 1 is about 1.5 h of sim time, and its results are committed on this branch.
- Stage 2 is one PR per confirmed cause, in its own repo.
- Stage 3 is about 1 h.
