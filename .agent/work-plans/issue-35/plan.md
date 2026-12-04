# Plan: Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs

## Issue

https://github.com/rolker/ben_project11/issues/35

## Context

`ros2 launch marine_simulation simulator_launch.py` (ben, Rolling) fails to bring Nav2 up in about 2 of 3 runs: bt_task_navigator's action clients do not find servers that exist, and lifecycle_manager_navigation aborts. Discovery timing under load is a guess, not a finding. This is a measure-then-fix issue, planned in two stages with a stop between them (host Checkpoint 6cfedd6, Issue Review 643aee1). The `map_tide` transform failure is counted in every run and split to its own issue only if the owner says so. `done_hover` timing is out of scope (deferred mission_manager command review).

Facts checked: `simulator_launch.py` sets `ROS_DOMAIN_ID` only when `enable_bridge` is true (default path leaves it alone), so a private domain set outside holds. `fastdds` (/opt/ros/rolling/bin) is installed; `rmw_cyclonedds_cpp` is not (no share dir, no dpkg entry). The machine has 20 cores, load 0.2 idle. ben's `config/nav2_params.yaml` has `bt_task_navigator.wait_for_service_timeout: 1000`.

## Stage 1: measurements (read-only toward other repos; no code change here)

**Harness.** Appendix A is a bash script that runs one launch per call and appends one CSV row. It is kept as text in this plan (the repo's carried location for work artifacts) and run from a scratch copy; it is not added to `scripts/`. Reason: it is a one-off measurement tool, ben chose to carry only operator start scripts in `scripts/`, and deadpool's agents can copy it from this plan unchanged. Promote it only if the owner asks. Logs and CSVs stay in scratch, uncommitted; the results table goes into progress.md.

Per run: set the Rolling chain by hand (/opt/ros/rolling, then `/home/roland/project11/rolling/{underlay,core,platforms,sensors,simulation,ui}/install/setup.bash`), `QT_QPA_PLATFORM=offscreen`, `ROS_S57_ENC_ROOT=$HOME/data/noaa_enc/ENC_ROOT` (the line from ~/.bashrc, since .bashrc does not run non-interactively), a private `ROS_DOMAIN_ID` (60 + run index, same on no other host session), and a fresh `ROS_LOG_DIR`. Launch in its own process group, timeout 180 s. Pass = log line `Managed nodes are active` from lifecycle_manager_navigation. Recorded: config, run number, pass/fail, seconds to active (or timeout), stalled server (name from `"<name>" action server not available after waiting`), count of `map_tide` transform errors, load average at start and end (1 minute, `/proc/loadavg`), RMW (`ros2 doctor --report` line, once per session) and Fast DDS version (`dpkg -l ros-rolling-fastrtps`).

**Load control.** Two levels, both recorded per run. L0 idle: nothing else running, 1-minute load under 1 at start (the harness waits). L7 matched: 6 `yes >/dev/null` busy loops started before the series and killed after, which puts load near the issue's 7 on this 20-core machine; the harness records the actual value, and a series whose load varies by more than 2 is discarded and rerun. Comparisons are made only at the same level.

**Configurations** (10 runs each to rule one out; 20 of 20 to accept one):

| # | Name | Load | Setting |
|---|---|---|---|
| 1 | Baseline | L7 | none |
| 2 | Light load | L0 | none |
| 3 | Localhost | L7 | `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` |
| 4 | Discovery server | L7 | `fastdds discovery -i 0 -p 11811` started per series; `ROS_DISCOVERY_SERVER=127.0.0.1:11811` on the launch. The pass check reads the log, so the ros2 CLI is not needed; for any by-hand CLI check use `ROS_SUPER_CLIENT=true` with `ros2 daemon stop` first |
| 5 | Cyclone (optional) | L7 | `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`. Not installed, so this runs only if the owner approves installing `ros-rolling-rmw-cyclonedds-cpp`. It is a cause check, not a fix |

Baseline repeats at L7 and L0 also show whether load alone moves the rate. Stop early at the first configuration that clears 10 of 10 and then take it to 20 of 20 at L7; otherwise run the rest.

**Jazzy baseline (owner-requested only, off the critical path).** Step for deadpool's agents, run only when the owner asks: on deadpool, source /opt/ros/jazzy and the Jazzy install chain, set `QT_QPA_PLATFORM=offscreen`, `ROS_S57_ENC_ROOT`, a private `ROS_DOMAIN_ID`, run Appendix A with config 1 (and 2 if load allows) for 10 runs each of `ros2 launch marine_simulation simulator_launch.py`, same pass line, same CSV, and report the CSV plus `dpkg -l ros-jazzy-fastrtps` and the load. The fix PR says whether it was run. simulation#96 (Jazzy, load about 3, 4 of 6) is cited as partial evidence, not as this baseline.

**Budget.** About 1.5 to 2 min per run including teardown (about 1.7 on average). Configs 1 to 4 at 10 runs: 40 runs, about 70 min. With config 5, 50 runs, about 85 min. The confirming 20 of 20 for the winner adds about 35 min (reusing its first 10 runs is not allowed; 20 fresh). Total 1.8 to 2.5 hours of wall time, machine otherwise idle, run in the background.

**Then stop.** Append a progress.md entry with the results table (config, load level, runs, passes, median seconds to active, stall servers, map_tide count, load range, versions), then the owner decides the fix and owning repository at a checkpoint.

## Stage 2: the fix (conditional; chosen at the checkpoint)

| If | Fix | Owner |
|---|---|---|
| LOCALHOST or discovery server clears 20 of 20 | Set it at the widest level that works: the environment (workspace-level) or `simulator_launch.py` (marine_simulation), so the 4-boat demo gets it too; not ben params | unh_marine_simulation or workspace; file a linked issue there |
| Idle (config 2) passes and L7 fails with all settings | Load-sensitivity: activation ordering (navigator last, in `launch/navigation_launch.py` here) or lifecycle_manager parameters | ben_project11 |
| Only partial improvement | Lifecycle_manager parameters from Nav2 9113449e (checked in `underlay/src/navigation2/nav2_lifecycle_manager/src/lifecycle_manager.cpp`): `autostart`, `node_names`, `bond_timeout` (default 4.0 s), `service_timeout` (5.0 s), `bond_respawn_max_duration` (10.0 s), `attempt_respawn_reconnection` (true). BT side: `wait_for_service_timeout` (default 1000 ms) and `default_server_timeout` (20 ms) in `bt_action_server_impl.hpp`. No other parameter is assumed; any other is looked up in source first. A timeout raise alone is rejected (5000 ms already failed) |
| Jazzy also fails | Not Rolling-specific; the fix is a discovery or ordering fix, not an upgrade fix | as above |
| Nothing helps | Step back and report; do not stack workarounds | owner |

Acceptance: 20 of 20 runs at the matched load, the same load as the baseline. After a shared-level fix, run the 4-boat demo and `launch_manager_proto` tests and add a pointer on simulation#96. If the timeout changes, check other Nav2 param files with `wait_for_service_timeout`.

## Files to Change

Stage 1: none in the repo besides this plan and progress.md. Stage 2: decided after the results (candidates: `launch/navigation_launch.py`, `config/nav2_params.yaml` here; `simulator_launch.py` in unh_marine_simulation; environment setup in the workspace).

## Prior Art

simulation#96 and its launch-manager fix (converge, do not command); the launch manager design's escalation ladder (restarts, would hide this). Fast DDS discovery server and `ROS_AUTOMATIC_DISCOVERY_RANGE` are standard ROS 2 settings, used as documented. Rule of three for run counts, from the Issue Review. Nothing new is built.

## Serves

None recorded: ben_project11 has no goals or design document. Context: the ben sim on Rolling is the owner's goal 1.

## Design Picture

No change to the design picture in Stage 1. A shared discovery setup in Stage 2 may touch unh_marine_autonomy `docs/launch_manager.md`; that is a question for the owner.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Verify before claiming | Discovery is a hypothesis; every configuration has a command, a run count and recorded load and versions |
| Know whether it works | 10 runs to rule out, 20 of 20 to accept, matched load |
| Put each thing at the level it applies to | Fix goes at the widest working level, named after the results |
| Small steps | Stop at the first explaining configuration; map_tide counted, not chased |
| Leave in a project only what it chose to carry | Harness, logs and CSVs stay in scratch |
| Only what's needed | No retry or ordering code unless settings leave a stall |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| 0013 | Yes | Plan Authored and results as progress.md entries via persist |
| 0014 | Yes | Phase handoff; the stop is a checkpoint |
| 0001 / 0017 | Maybe | Only if the fix moves a shared discovery setup |

## Consequences

| If we change... | Also update... | Included? |
|---|---|---|
| Discovery setting at shared level | 4-boat demo, launch_manager_proto tests, simulation#96 pointer | Yes, Stage 2 |
| wait_for_service_timeout | Other Nav2 param files | Yes, Stage 2 |

## Open Questions

- Install `ros-rolling-rmw-cyclonedds-cpp` for config 5? (optional)
- Is the map_tide failure split to its own issue? (counted meanwhile)
- Run the Jazzy baseline on deadpool? (owner's request only)

## Estimated Scope

Stage 1: one measurement session (about 2 hours wall), no PR. Stage 2: one PR, repository per results.

## Appendix A: harness (`run_nav2_stall.sh`)

Usage: `run_nav2_stall.sh <config-name> <run-index> <out-dir>`; environment for the config is exported by the caller (for example `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`). Chain and distro paths are set by `ROS_CHAIN` (default Rolling).

```bash
#!/usr/bin/env bash
cfg=$1; n=$2; out=$3; mkdir -p "$out"
CHAIN=${ROS_CHAIN:-"/opt/ros/rolling /home/roland/project11/rolling/underlay /home/roland/project11/rolling/core /home/roland/project11/rolling/platforms /home/roland/project11/rolling/sensors /home/roland/project11/rolling/simulation /home/roland/project11/rolling/ui"}
for p in $CHAIN; do f=$p/install/setup.bash; [ -f "$p/setup.bash" ] && f=$p/setup.bash; source "$f"; done
export QT_QPA_PLATFORM=offscreen ROS_S57_ENC_ROOT=${ROS_S57_ENC_ROOT:-$HOME/data/noaa_enc/ENC_ROOT}
export ROS_DOMAIN_ID=$((60 + n % 40)) ROS_LOG_DIR="$out/$cfg-$n/ros"
mkdir -p "$ROS_LOG_DIR"; log="$out/$cfg-$n/launch.log"
read -r l0 _ < /proc/loadavg
t0=$(date +%s.%N)
setsid timeout 180 ros2 launch marine_simulation simulator_launch.py > "$log" 2>&1 &
pid=$!; res=timeout; secs=180
while kill -0 $pid 2>/dev/null; do
  if grep -q "Managed nodes are active" "$log"; then res=pass; secs=$(echo "$(date +%s.%N) - $t0" | bc); break; fi
  if grep -q "Failed to bring up all requested nodes\|Aborting bringup" "$log"; then res=fail; secs=$(echo "$(date +%s.%N) - $t0" | bc); break; fi
  sleep 1
done
kill -INT -- -$pid 2>/dev/null; sleep 5; kill -KILL -- -$pid 2>/dev/null
read -r l1 _ < /proc/loadavg
stall=$(grep -o '"[^"]*" action server not available' "$log" | sort -u | tr '\n' ';')
tf=$(grep -c "map_tide" "$log" | head -1); tfe=$(grep "map_tide" "$log" | grep -ci "transform\|extrapolat\|lookup\|frame")
echo "$cfg,$n,$res,$secs,$stall,$tfe,$l0,$l1" >> "$out/results.csv"
```

The failure strings above must be checked against one real failing log before the series starts (first step of the session), and the per-series wait for load under 1 (L0) or near 7 (L7) is done by the caller before each run. Remove stray gz_sim, gzserver and ros2 processes between runs if any survive.
