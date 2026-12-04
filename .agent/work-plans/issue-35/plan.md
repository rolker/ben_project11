# Plan: Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs

## Issue

https://github.com/rolker/ben_project11/issues/35

## Context

`ros2 launch marine_simulation simulator_launch.py` (ben, Rolling) fails to bring Nav2 up in about 2 of 3 runs: bt_task_navigator's action clients do not find servers that exist, and lifecycle_manager_navigation aborts. Discovery timing under load is a guess, not a finding. This is a measure-then-fix issue, planned in two stages with a stop between them (host Checkpoint 6cfedd6, Issue Review 643aee1). The `map_tide` transform failure is counted in every run and matched to the #96 lifecycle signatures; the data decides whether it shares the fix (see the map_tide rule). `done_hover` timing is out of scope (deferred mission_manager command review).

Facts checked: `simulator_launch.py` sets `ROS_DOMAIN_ID` only when `enable_bridge` is true (default path leaves it alone), so a private domain set outside holds. `fastdds` (/opt/ros/rolling/bin) is installed; `rmw_cyclonedds_cpp` is not (no share dir, no dpkg entry). The machine has 20 cores, load 0.2 idle. ben's `config/nav2_params.yaml` has `bt_task_navigator.wait_for_service_timeout: 1000`.

## Stage 1: measurements (read-only toward other repos; no code change here)

**Timeout measured.** All runs use ben's committed `wait_for_service_timeout: 1000` (the issue's 2-of-3 figure was at 5000 ms; 3 of 3 failed at 1000 ms). The harness records the value read from the installed params file in every row.

**Harness.** Appendix A (one run) and Appendix B (the rotating driver) are kept as text in this plan, the repo's carried place for work artifacts, and run from scratch copies saved as `run_nav2_stall.sh` and `drive.sh` in one folder (Appendix B finds A next to itself, so any working directory works). They are not added to `scripts/`: this is a one-off tool, the project chose to carry only operator scripts there, and deadpool's agents can copy them unchanged. Promote only if the owner asks. Logs, CSVs and PSI files stay in scratch, uncommitted; the results table goes into progress.md.

Per run (all as code in Appendix A): Rolling chain sourced by hand (/opt/ros/rolling, then `/home/roland/project11/rolling/{underlay,core,platforms,sensors,simulation,ui}`), `QT_QPA_PLATFORM=offscreen`, `ROS_S57_ENC_ROOT` from ~/.bashrc's value, a private `ROS_DOMAIN_ID` unique per run (given only to the launch through `env`, so it is not in the harness's own environment), fresh `ROS_LOG_DIR`. Launch runs in its own process group; the loop bounds the run at 180 s and the outer `timeout` is 200 s so the loop decides (an exit status 124 is recorded as `timeout` anyway). The script ends with an explicit `exit 0` (exit 2 unknown config, 3 domain left held after teardown, 4 domain held before launch), so a clean run does not stop the series.
- **Result classes:** `pass` (log has `Managed nodes are active`, Nav2 9113449e lifecycle_manager.cpp:391); `fail` (`Aborting bringup`, :387 and :402); `exited` (launch ended before either line; real elapsed time and exit status recorded); `timeout` (180 s). One final grep after the loop re-classifies a `timeout` or `exited` run whose pass line landed late.
- **Teardown as code:** SIGINT to the group, poll up to 15 s for it to exit, then SIGKILL; stop the discovery server if any; scan `/proc/*/environ` for any process still carrying this run's `ROS_DOMAIN_ID` and abort the series if one does. The same scan runs before the launch: a domain already held is recorded as `domain_held` and aborts the series (exit 4), so a post-run hit is attributable to this run; a scan before teardown flags any holder outside the launch's own process group as a foreign participant (column `domain_check`); `fastdds shm clean` after every run.
- **Row:** quoted CSV with a header: config, load condition, run, result, seconds to active, exit status, stalled server (from `"<name>" action server not available after waiting`, bt_action_node.hpp:130), `map_tide` transform error count, `wait_for_service_timeout`, and the values of `ROS_AUTOMATIC_DISCOVERY_RANGE`, `ROS_DISCOVERY_SERVER`, `RMW_IMPLEMENTATION`, plus max of 1-minute load, CPU PSI `some avg10` and I/O PSI `some avg10` during the run, and start load.
- **#96 signatures (map_tide cause check).** ben's `map_tide` frame comes from `sea_surface_estimator` (mru_transform), a LifecycleNode launched by `sea_surface_estimator_launch.py` (included at ben_core_launch.py:136), which sends configure and then activate once through launch_ros `LifecycleTransition`, with no verification and no retry: the pattern of unh_marine_simulation#96, where a lost `change_state` reply left a node inactive and `clownfish/map_tide` was one missing frame. The log is split at the line count taken when the run is classified (`nl`). Run part: `failed to send response` (column `reply_lost`: each launch-log process prefix that logged it, with a count), the stalled servers, and the `map_tide` transform errors, all counted before teardown so shutdown-time TF failures do not inflate them. Teardown part (lines after `nl`): launch_ros `lifecycle_event_manager.py` logs `Abandoning wait for the '<srv>' service response, due to shutdown.` only at shutdown, so a `change_state` response still outstanding then is the #96 signature (column `change_state_abandoned`), and `Abandoning wait for the '<srv>' service, due to shutdown.` means the service was never discovered (column `service_never_found`). The node writes no activation log of its own (`on_activate` only calls the base class; launch_ros logs nothing on success), so the activation record is a query, not a log string: `ros2 lifecycle get /<ns>/sea_surface_estimator --no-daemon --spin-time 3 --timeout 10` (`--timeout` exists in ros2lifecycle get.py; namespace `SIM_NS`, default `ben`, to be confirmed at the sanity check), under an outer `timeout 25`, stdout and stderr to files, with `ROS_SUPER_CLIENT=true` for config 4. Column `sea_surface_estimator_state` is the node's state line, `not_found` (stderr `Node not found`), `no_reply` (any other failure or the timeout), or `absent` (launch exited). Only that one node is queried, so a missed `get_state` elsewhere cannot hide it.
- **Load record:** `/proc/loadavg` and `/proc/pressure/{cpu,io}` are sampled once a second during each run into a per-run file; the row carries the maxima. PSI shows contention that the load average does not.
- **Versions, once per session, no ros2 daemon:** `dpkg -l 'ros-rolling-*'` for the fastdds, fastrtps and cyclonedds packages (3.6.3 and 9.6.2 here), `echo ${RMW_IMPLEMENTATION:-rmw_fastrtps_cpp}`, `uptime`. (`ros2 doctor` is not used; it starts a node and may start the daemon.) On deadpool: `ros-jazzy-fastrtps`.
- **Pre-series sanity check (not a blocker):** compare the pass and fail strings against one real log.

**Load control.** Idle first: nothing else of ours runs, and the owner should avoid heavy use of the machine during the series; if he does not, the PSI record will show it in the affected runs. Synthetic load is added only if idle does not reproduce the stall (gate below): `stress-ng --cpu 4 --vm 2 --vm-bytes 2G --io 2` (CPU, memory and I/O workers, closer to a parallel build than busy loops), stopped by a trap in the driver, worker counts tuned so the recorded load with the sim runs near the issue's 7. `stress-ng` is not installed; installing it is the owner's yes (question below). `yes` loops are dropped.

**Configurations** (all at 1000 ms):

| # | Name | Setting |
|---|---|---|
| 1 | Baseline | none (ROS_AUTOMATIC_DISCOVERY_RANGE, ROS_DISCOVERY_SERVER, ROS_SUPER_CLIENT, RMW_IMPLEMENTATION unset) |
| 2 | Light load | the baseline environment at idle; exists as its own configuration only if synthetic load is later needed, when idle runs become the comparison. Identifies a cause, never goes to 20/20 |
| 3 | Localhost | `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` |
| 4 | Discovery server | a server started fresh for each run, `fastdds discovery -p 11811` (no `-i 0`, deprecated), stopped in teardown (stale participants from a SIGKILLed run would otherwise reach the next run); `ROS_DISCOVERY_SERVER=127.0.0.1:11811`; `ROS_AUTOMATIC_DISCOVERY_RANGE` unset. The pass check reads the log, so the ros2 CLI is not needed; by-hand CLI checks use `ROS_SUPER_CLIENT=true` and `ros2 daemon stop` |
| 5 | Cyclone | `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`. Installed (ros-rolling-rmw-cyclonedds-cpp 4.2.3, confirmed in /opt/ros/rolling); the owner, 2026-12-04: "cyclone is installed". A normal rotation member, a cause check and not a fix unless the owner later picks it |

**Order and counts.** Configurations are rotated round-robin (Appendix B: round k runs every configuration once, starting configuration shifted each round), not run in blocks, so time and load drift do not line up with a configuration. 10 rounds first.
- **Baseline gate:** before any configuration is judged, the baseline must show at least 3 failures in its 10 runs. If not, stop and report; do not judge or take anything to 20/20 against a rate that was not shown. If idle fails the gate, and the owner approves `stress-ng`, repeat the 10 rounds with synthetic load, the idle set becoming config 2 (cause finding only).
- **Rule out:** a configuration with any failure in its 10 runs is ruled out (the gate shows the baseline rate is high enough for 10 clean runs to mean something). **Accept:** one that is clean in 10 gets 20 fresh runs, all must pass (`pass` only, `exited` counts as a failure). Config 2 clean in 10 is a cause finding and is not taken to 20/20.
- **map_tide rule:** the `map_tide` transform failures are matched to the signatures per run. If they line up (runs with `map_tide` errors are the runs with `reply_lost` or `change_state_abandoned` naming `sea_surface_estimator`, or with its state not `active`), `map_tide` is the same cause and shares the fix; if they do not, the host raises a separate issue with the owner. The decision waits on this data.
- A raised timeout is rejected as a fix by the Issue Review's rule (it hides the cause), not by a measurement.

**Jazzy baseline (owner-requested only, off the critical path).** For deadpool's agents, run only when the owner asks: source /opt/ros/jazzy and the Jazzy install chain (`ROS_CHAIN` in Appendix A, and `jazzy` for `rolling` in its `dpkg -l` patterns), same environment and a private domain, run Appendix B with config `base` only, 10 rounds, same pass line, same CSV; report the CSV, `dpkg -l ros-jazzy-fastrtps`, and the PSI maxima. The fix PR says whether it was run. simulation#96 (Jazzy, load about 3, 4 of 6) is cited as partial evidence only.

**Budget.** About 1.7 min per run including teardown, shm clean and discovery server start (a timeout run costs up to 3 min).
- Idle series, configs 1, 3, 4, 5: 40 runs, about 68 min.
- Confirming 20 of 20 for one winner: about 34 min.
- Idle path total: about 1.7 h.
- If idle fails the gate: add a synthetic-load series of the same four configurations (40 runs, about 68 min; the idle series stays as config 2), so up to about 2.8 h. Machine otherwise untouched.

**Then stop.** A progress.md entry with the results table (config, load condition, runs, passes, median seconds to active, stall servers, map_tide count, load and PSI ranges, versions, timeout), then the owner decides the fix and the owning repository at a checkpoint.

## Stage 2: the fix (conditional; chosen at the checkpoint)

| If | Fix | Owner |
|---|---|---|
| LOCALHOST or discovery server clears 20 of 20 | Set it at the widest level that works: the environment (workspace-level) or `simulator_launch.py` (marine_simulation), so the 4-boat demo gets it too; not ben params | unh_marine_simulation or workspace; file a linked issue there |
| Idle (config 2) passes and loaded runs fail with all settings | Load-sensitivity: activation ordering (navigator last, in `launch/navigation_launch.py` here) or lifecycle_manager parameters | ben_project11 |
| Only partial improvement | Lifecycle_manager parameters from Nav2 9113449e (checked in `underlay/src/navigation2/nav2_lifecycle_manager/src/lifecycle_manager.cpp`): `autostart`, `node_names`, `bond_timeout` (default 4.0 s), `service_timeout` (5.0 s), `bond_respawn_max_duration` (10.0 s), `attempt_respawn_reconnection` (true). BT side: `wait_for_service_timeout` (default 1000 ms) and `default_server_timeout` (20 ms) in `bt_action_server_impl.hpp`. No other parameter is assumed; any other is looked up in source first. A timeout raise alone is rejected as a rule (it hides the cause) |
| Jazzy also fails | Not Rolling-specific; the fix is a discovery or ordering fix, not an upgrade fix | as above |
| Nothing helps | Step back and report; do not stack workarounds | owner |

Acceptance: 20 of 20 runs at the same load condition as the baseline, at the committed 1000 ms. After a shared-level fix, run the 4-boat demo and `launch_manager_proto` tests and add a pointer on simulation#96. If the timeout changes, check other Nav2 param files with `wait_for_service_timeout`.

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

- Install `stress-ng`? Needed only if idle runs do not reproduce the stall.
- Run the Jazzy baseline on deadpool? (owner's request only)

## Estimated Scope

Stage 1: one measurement session (about 2 hours wall), no PR. Stage 2: one PR, repository per results.

## Appendix A: one run (`run_nav2_stall.sh <config> <run-id> <out-dir> [load-label]`)

`config` is one of `base`, `localhost`, `dserver`, `cyclone`; `run-id` is a unique integer (it picks the domain). Exit 3 and 4 abort the series (domain held after teardown, or before the launch).

```bash
#!/usr/bin/env bash
cfg=$1; n=$2; out=$3; lbl=${4:-idle}; d="$out/$cfg-$n"; mkdir -p "$d/ros"
CHAIN=${ROS_CHAIN:-"/opt/ros/rolling /home/roland/project11/rolling/underlay /home/roland/project11/rolling/core /home/roland/project11/rolling/platforms /home/roland/project11/rolling/sensors /home/roland/project11/rolling/simulation /home/roland/project11/rolling/ui"}
for p in $CHAIN; do if [ -f "$p/setup.bash" ]; then source "$p/setup.bash"; else source "$p/install/setup.bash"; fi; done
unset ROS_AUTOMATIC_DISCOVERY_RANGE ROS_DISCOVERY_SERVER ROS_SUPER_CLIENT RMW_IMPLEMENTATION ROS_LOCALHOST_ONLY ROS_DOMAIN_ID
LAUNCH=${LAUNCH_CMD:-"ros2 launch marine_simulation simulator_launch.py"}   # LAUNCH_CMD is for the dry check only
SIM_NS=${SIM_NS:-ben}
envs=(QT_QPA_PLATFORM=offscreen "ROS_S57_ENC_ROOT=${ROS_S57_ENC_ROOT:-$HOME/data/noaa_enc/ENC_ROOT}")
dom=$((60 + n % 40)); envs+=("ROS_DOMAIN_ID=$dom" "ROS_LOG_DIR=$d/ros")
case $cfg in
  base) ;;
  localhost) envs+=(ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST) ;;
  dserver) envs+=(ROS_DISCOVERY_SERVER=127.0.0.1:11811) ;;
  cyclone) envs+=(RMW_IMPLEMENTATION=rmw_cyclonedds_cpp) ;;
  *) echo "unknown config $cfg" >&2; exit 2 ;;
esac
[ -f "$out/versions.txt" ] || { dpkg -l 'ros-rolling-*fastdds*' 'ros-rolling-*fastrtps*' 'ros-rolling-rmw-cyclonedds-cpp' 2>/dev/null | awk '/^ii/{print $2,$3}'; echo "rmw=${RMW_IMPLEMENTATION:-rmw_fastrtps_cpp}"; uptime; } > "$out/versions.txt"
tmo=$(grep -m1 wait_for_service_timeout "$(ros2 pkg prefix ben_project11)/share/ben_project11/config/nav2_params.yaml" | tr -dc 0-9)
q() { printf '"%s"' "${1//\"/\"\"}"; }
psi() { awk -F'[ =]' '/^some/{print $3}' "/proc/pressure/$1"; }
sample() { while :; do echo "$(date +%s) $(cut -d' ' -f1 /proc/loadavg) $(psi cpu) $(psi io)"; sleep 1; done; }
holders() { grep -azl "^ROS_DOMAIN_ID=$dom\$" /proc/[0-9]*/environ 2>/dev/null | sed 's#/proc/\([0-9]*\)/environ#\1#'; }
csv="$out/results.csv"
HDR='config,load,run,result,secs,exit,stall,map_tide_errors,wait_for_service_timeout,range,server,rmw,max_load1,max_cpu_psi10,max_io_psi10,reply_lost,change_state_abandoned,service_never_found,sea_surface_estimator_state,domain_check'
[ -f "$csv" ] || echo "$HDR" > "$csv"
# the domain must be free before the launch: a holder is recorded and the series aborts
pre=$(holders | tr '\n' ' ')
if [ -n "$pre" ]; then
  echo "$(q "$cfg"),$(q "$lbl"),$n,domain_held,0,,\"\",0,$tmo,,,,,,,\"\",\"\",\"\",\"\",$(q "held before launch by: $pre")" >> "$csv"
  echo "domain $dom already held by: $pre" >&2; exit 4
fi
sample > "$d/load.txt" & spid=$!
if [ "$cfg" = dserver ]; then setsid fastdds discovery -p 11811 > "$d/server.log" 2>&1 & dsp=$!; sleep 1; fi
log="$d/launch.log"; t0=$(date +%s.%N); st=""
setsid timeout 200 env "${envs[@]}" $LAUNCH > "$log" 2>&1 & pid=$!   # outer bound outlasts the loop's 180 s
res=timeout
while :; do
  if grep -q "Managed nodes are active" "$log"; then res=pass; break; fi
  if grep -q "Aborting bringup" "$log"; then res=fail; break; fi
  if ! kill -0 "$pid" 2>/dev/null; then wait "$pid"; st=$?; res=exited; [ "$st" = 124 ] && res=timeout; break; fi
  [ "$(echo "$(date +%s.%N) - $t0 > 180" | bc)" = 1 ] && break
  sleep 1
done
secs=$(echo "$(date +%s.%N) - $t0" | bc)
nl=$(wc -l < "$log")   # log lines up to here are the run; lines after are the query window and teardown
# who holds the domain now, other than the launch's own process group (and the discovery server)
mine=" $(pgrep -g "$pid" | tr '\n' ' ') $( [ -n "$dsp" ] && pgrep -g "$dsp" | tr '\n' ' ') "
foreign=""; for h in $(holders); do [[ $mine == *" $h "* ]] || foreign+="$h "; done
# the estimator only: bounded, stderr kept, not_found and no_reply apart from the state
sse=absent
if [ "$res" != exited ]; then
  timeout 25 env "${envs[@]}" ROS_SUPER_CLIENT=true ros2 lifecycle get "/$SIM_NS/sea_surface_estimator" --no-daemon --spin-time 3 --timeout 10 > "$d/sse.out" 2> "$d/sse.err"; rc=$?
  if [ $rc = 0 ]; then sse=$(head -1 "$d/sse.out")
  elif grep -q "Node not found" "$d/sse.err"; then sse=not_found
  else sse=no_reply; fi
fi
# teardown: SIGINT, bounded wait for the group, then SIGKILL
kill -INT -- "-$pid" 2>/dev/null
for _ in $(seq 15); do kill -0 -- "-$pid" 2>/dev/null || break; sleep 1; done
kill -0 -- "-$pid" 2>/dev/null && kill -KILL -- "-$pid" 2>/dev/null
[ -n "$dsp" ] && { kill -INT -- "-$dsp" 2>/dev/null; sleep 1; kill -KILL -- "-$dsp" 2>/dev/null; }
kill "$spid" 2>/dev/null; wait "$spid" 2>/dev/null
# final grep after the loop: the line can land in the last second
if [ "$res" = timeout ] || [ "$res" = exited ]; then
  grep -q "Managed nodes are active" "$log" && res=pass
  grep -q "Aborting bringup" "$log" && [ "$res" != pass ] && res=fail
fi
# run part (head): stall, map_tide, lost reply. teardown part (tail): a change_state response still outstanding at shutdown is the #96 signature
stall=$(head -n "$nl" "$log" | grep -o '"[^"]*" action server not available' | sort -u | tr '\n' ';')
tfe=$(head -n "$nl" "$log" | grep "map_tide" | grep -ci "transform\|extrapolat\|lookup\|frame")
lost=$(head -n "$nl" "$log" | grep "failed to send response" | sed 's/^\(\[[^]]*\]\).*/\1/' | sort | uniq -c | tr -s ' \n' ' ')
aband=$(tail -n +$((nl + 1)) "$log" | grep -o "Abandoning wait for the '[^']*' service response, due to shutdown" | grep -o "'[^']*'" | sort | uniq -c | tr -s ' \n' ' ')
never=$(tail -n +$((nl + 1)) "$log" | grep -o "Abandoning wait for the '[^']*' service, due to shutdown" | grep -o "'[^']*'" | sort | uniq -c | tr -s ' \n' ' ')
mx() { sort -g | tail -1; }
l1=$(awk '{print $2}' "$d/load.txt" | mx); c1=$(awk '{print $3}' "$d/load.txt" | mx); i1=$(awk '{print $4}' "$d/load.txt" | mx)
ev() { for e in "${envs[@]}"; do [[ $e == $1=* ]] && { echo "${e#*=}"; return; }; done; }
e_range=$(ev ROS_AUTOMATIC_DISCOVERY_RANGE); e_server=$(ev ROS_DISCOVERY_SERVER); e_rmw=$(ev RMW_IMPLEMENTATION); e_rmw=${e_rmw:-rmw_fastrtps_cpp}
fastdds shm clean >/dev/null 2>&1
left=$(holders | tr '\n' ' ')   # after teardown nothing may hold the domain
chk=clean; [ -n "$foreign" ] && chk="foreign during run: $foreign"; [ -n "$left" ] && chk="leftover after teardown: $left"
echo "$(q "$cfg"),$(q "$lbl"),$n,$res,$secs,$st,$(q "$stall"),$tfe,$tmo,$(q "$e_range"),$(q "$e_server"),$(q "$e_rmw"),$l1,$c1,$i1,$(q "$lost"),$(q "$aband"),$(q "$never"),$(q "$sse"),$(q "$chk")" >> "$csv"
[ -n "$left" ] && { echo "domain $dom still held: $left" >&2; exit 3; }
exit 0
```

The `range`, `server` and `rmw` columns come from the variables given to the launch (`envs`), not the caller's shell; a row whose values differ from the configuration table is a leak and voids the series.

## Appendix B: rotating driver (`drive.sh <out-dir> <rounds> <load-label> <config>...`)

```bash
#!/usr/bin/env bash
here=$(dirname "$(readlink -f "$0")")   # run_nav2_stall.sh sits next to this file; any cwd works
out=$1; rounds=$2; lbl=$3; shift 3; cfgs=("$@"); id=0
if [ "$lbl" = stress ]; then
  stress-ng --cpu 4 --vm 2 --vm-bytes 2G --io 2 >/dev/null 2>&1 & sp=$!
  trap 'kill $sp 2>/dev/null' EXIT
fi
for k in $(seq 0 $((rounds - 1))); do
  for i in "${!cfgs[@]}"; do
    c=${cfgs[$(( (i + k) % ${#cfgs[@]} ))]}; id=$((id + 1))
    "$here/run_nav2_stall.sh" "$c" "$id" "$out" "$lbl" || exit $?
  done
done
```
