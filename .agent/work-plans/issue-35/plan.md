# Plan: Ben sim on Rolling: Nav2 bringup stalls in 2 of 3 runs

## Issue

https://github.com/rolker/ben_project11/issues/35

## Context

**Status.** Stage 1 is done (Implementation entry 867e647). At Checkpoint f0eb80b the owner chose "Zenoh for the sims"; Stage 2 below is rewritten for that. Stage 1 text and Appendices A-C are kept as the record and as the acceptance harness.

`ros2 launch marine_simulation simulator_launch.py` (ben, Rolling) fails to bring Nav2 up in about 2 of 3 runs: bt_task_navigator's action clients do not find servers that exist, and lifecycle_manager_navigation aborts. Discovery timing under load is a guess, not a finding. This is a measure-then-fix issue, planned in two stages with a stop between them (host Checkpoint 6cfedd6, Issue Review 643aee1). The `map_tide` transform failure is counted in every run and matched to the #96 lifecycle signatures; the data decides whether it shares the fix (see the map_tide rule). `done_hover` timing is out of scope (deferred mission_manager command review).

This revision follows the owner's DDS/RMW research (`/home/roland/project11/.notes/dds-rmw-discovery-research.md`, Checkpoint 2026-12-04 14:42: "Revise; install rmw_zenoh"). It adds a participant count, a composed-Nav2 configuration, a Zenoh configuration, a fixed Cyclone configuration and an optional SHM-off configuration, and conditions LOCALHOST on the count. Key research facts used: LOCALHOST discovery is capped at 32 participants per host in rmw_fastrtps 9.6.2 (not raisable from XML) and rmw_cyclonedds uses `MaxAutoParticipantIndex 32` in every range; Rolling's rmw_fastrtps 9.6.2 already waits up to 10 s for the client's reply reader (rmw_fastrtps#956), so on Rolling a lost reply shows as a slow transition rather than a dropped one; Nav2 strongly recommends `use_composition: True`, which ben turns off.

Facts checked: `simulator_launch.py` sets `ROS_DOMAIN_ID` only when `enable_bridge` is true (default path leaves it alone), so a private domain set outside holds. Installed in /opt/ros/rolling: `fastdds`, ros-rolling-rmw-cyclonedds-cpp 4.2.3, and ros-rolling-rmw-zenoh-cpp 0.14.2 with zenoh-cpp-vendor 0.14.2 (`/opt/ros/rolling/lib/librmw_zenoh_cpp.so` and `lib/rmw_zenoh_cpp/rmw_zenohd` present, 2026-12-04 14:45; the sanity step checks again). Both default Zenoh configs (`share/rmw_zenoh_cpp/config/DEFAULT_RMW_ZENOH_{ROUTER,SESSION}_CONFIG.json5`) have `shared_memory.enabled: false`; the router listens on `tcp/[::]:7447`, sessions connect to `tcp/localhost:7447`. The machine has 20 cores, load 0.2 idle. ben's `config/nav2_params.yaml` has `bt_task_navigator.wait_for_service_timeout: 1000`. The installed ben_project11 (`rolling/platforms/install/ben_project11`, share only) has launch files identical to this branch.

## Stage 1: measurements (done; results in 867e647 and `results/`)

**Timeout measured.** All runs use ben's committed `wait_for_service_timeout: 1000` (the issue's 2-of-3 figure was at 5000 ms; 3 of 3 failed at 1000 ms). The harness records the value read from the installed params file in every row.

**Harness.** Appendix A (one run), Appendix B (the rotating driver) and Appendix C (the compose scratch prefix) are kept as text in this plan, the repo's carried place for work artifacts, and run from scratch copies saved as `run_nav2_stall.sh`, `drive.sh` and `make_compose_prefix.sh` in one folder (B finds A and C next to itself, so any working directory works). They are not added to `scripts/`: this is a one-off tool, the project chose to carry only operator scripts there, and deadpool's agents can copy them unchanged. Promote only if the owner asks. Logs, CSVs and PSI files stay in scratch, uncommitted; the results table goes into progress.md.

Per run (all as code in Appendix A): Rolling chain sourced by hand (/opt/ros/rolling, then `/home/roland/project11/rolling/{underlay,core,platforms,sensors,simulation,ui}`), `QT_QPA_PLATFORM=offscreen`, `ROS_S57_ENC_ROOT` from ~/.bashrc's value, `RCUTILS_CONSOLE_OUTPUT_FORMAT='[{severity}] [{time}] [{name}]: {message}'` (the rcutils default, set so every node line carries its time), a private `ROS_DOMAIN_ID` unique per run (given only to the launch through `env`, so it is not in the harness's own environment), fresh `ROS_LOG_DIR`. Launch runs in its own process group; the loop bounds the run at 180 s and the outer `timeout` is 200 s so the loop decides (an exit status 124 is recorded as `timeout` anyway). The script ends with an explicit `exit 0` (exit 2 unknown or unavailable config, 3 domain left held after teardown, 4 domain or router port held before launch), so a clean run does not stop the series.
- **Result classes:** `pass` (log has `Managed nodes are active`, Nav2 9113449e lifecycle_manager.cpp:391); `fail` (`Aborting bringup`, :387 and :402); `exited` (launch ended before either line; real elapsed time and exit status recorded); `timeout` (180 s); `pindex` (Cyclone's `Failed to find a free participant index` in the run part: a participant cap, not a discovery failure, recorded as its own result whatever the pass/fail lines say). One final grep after the loop re-classifies a `timeout` or `exited` run whose pass line landed late.
- **Teardown as code:** SIGINT to the group, poll up to 15 s for it to exit, then SIGKILL; stop the discovery server or Zenoh router if any; scan `/proc/*/environ` for any process still carrying this run's `ROS_DOMAIN_ID` and abort the series if one does. The same scan runs before the launch: a domain already held is recorded as `domain_held` and aborts the series (exit 4), so a post-run hit is attributable to this run; a scan before teardown flags any holder outside the launch's own process group as a foreign participant (column `domain_check`); `fastdds shm clean` after every run.
- **Row:** quoted CSV with a header: config, load condition, run, result, seconds to active, exit status, stalled server (from `"<name>" action server not available after waiting`, bt_action_node.hpp:130), `map_tide` transform error count, `wait_for_service_timeout`, the values of `ROS_AUTOMATIC_DISCOVERY_RANGE`, `ROS_DISCOVERY_SERVER`, `RMW_IMPLEMENTATION`, max of 1-minute load, CPU PSI `some avg10` and I/O PSI `some avg10`, the #96 columns below, `domain_check`, and the new columns: `procs`, `domain_procs`, `pindex_errors`, `router` (zenoh only: `up`/`down`), `zenoh_no_router`, `sse_died`, `max_gap_s`, `max_gap_step`, `gaps_over_2s`.
- **Participant count (`procs`, `domain_procs`).** `procs` is the number of distinct launch prefixes (`[<exe>-<n>]`) that logged `process started with pid` in the run part (distinct, so a respawn does not count twice); `domain_procs` is the number of processes holding the run's `ROS_DOMAIN_ID` at classification (the launch process plus its children, before the lifecycle query starts). One participant per process (a component container is one); the launch process adds its own launch_ros node. So the participant count is `procs + 1`, less any child that is not a ROS process (named from the log at the sanity step), and `domain_procs` is the cross-check. Every row carries both, so `compose` shows its own count.
- **#96 signatures (map_tide cause check).** ben's `map_tide` frame comes from `sea_surface_estimator` (mru_transform), a LifecycleNode launched with `respawn=True` by `sea_surface_estimator_launch.py` (included at ben_core_launch.py:136), which sends configure and then activate once through launch_ros `LifecycleTransition`, with no verification and no retry: the pattern of unh_marine_simulation#96, where a lost `change_state` reply left a node inactive and `clownfish/map_tide` was one missing frame. The log is split at the line count taken when the run is classified (`nl`). Run part: `failed to send response` (column `reply_lost`: each launch-log process prefix that logged it, with a count), the stalled servers, the `map_tide` transform errors, and `sse_died` (count of `[sea_surface_estimator-<n>]: process has died`: a respawned estimator comes back `unconfigured` with no lost reply logged), all counted before teardown so shutdown-time TF failures do not inflate them. Teardown part (lines after `nl`): launch_ros `lifecycle_event_manager.py` logs `Abandoning wait for the '<srv>' service response, due to shutdown.` only at shutdown, so a `change_state` response still outstanding then is the #96 signature (column `change_state_abandoned`), and `Abandoning wait for the '<srv>' service, due to shutdown.` means the service was never discovered (column `service_never_found`). The node writes no activation log of its own, so the activation record is a query: `ros2 lifecycle get /<ns>/sea_surface_estimator --no-daemon --spin-time 3 --timeout 10` (namespace `SIM_NS`, default `ben`), under an outer `timeout 25`, stdout and stderr to files, in the run's own environment (for zenoh, the router is still up then; for dserver `ROS_SUPER_CLIENT=true` is set, though Fast DDS 3.5 and later make every discovery-server client a super client, so it is redundant on Rolling's 3.6.3 and harmless). Column `sea_surface_estimator_state` is the state line, `not_found`, `no_reply`, or `absent` (launch exited).
- **Activation gaps (`max_gap_s`, `max_gap_step`, `gaps_over_2s`).** On Rolling, rmw_fastrtps 9.6.2 blocks a server up to 10 s in `send_response` while the client's reply reader is unmatched (#956), so a reply race shows as a slow transition, not a dropped reply. lifecycle_manager_navigation logs `Configuring <node>` or `Activating <node>` when it sends each request (`changeStateForNode`, lifecycle_manager.cpp:313) and handles the nodes one at a time; its next line (`Configuring`/`Activating` the next node, `Server <node> connected with bond.` after an activate, or a failure line) marks that request's completion. Appendix A strips the ANSI colour codes, takes the `{time}` field of each `lifecycle_manager_navigation` line in the run part, and records the longest request-to-next-line gap, the step it followed, and every step over 2 s. An activate gap includes the bond connection (`bond_timeout` 4 s), which is read from the column alongside. Works the same composed (the lines then come from the container's prefix with the same node name). The estimator's transitions from launch_ros log nothing on success, so they get no gap; the state query covers them. The sanity step confirms the lines carry the time field.
- **Load record:** `/proc/loadavg` and `/proc/pressure/{cpu,io}` sampled once a second into a per-run file; the row carries the maxima.
- **Versions, once per session, no ros2 daemon:** `dpkg -l` for the Rolling fastdds, fastrtps, cyclonedds and zenoh packages (3.6.3, rmw_fastrtps 9.6.2 with #956, rmw_cyclonedds 4.2.3, rmw_zenoh 0.14.2 here; 9.6.3 is out and not installed), `uptime`. On deadpool: `ros-jazzy-fastrtps`.
- **Pre-series sanity check (not a blocker), one `base` run and one `compose` run:** compare the pass and fail strings against one real log; confirm `lifecycle_manager_navigation` lines carry `[<seconds>.<nanos>]` and that `max_gap_s` is filled; read `procs` and `domain_procs` and name any non-ROS child; confirm the estimator query path (`/ben/sea_surface_estimator`); check `/opt/ros/rolling/lib/librmw_zenoh_cpp.so` (absent: drop `zenoh` from the rotation and say so). These runs decide LOCALHOST (below) and are not counted in the series.

**Load control.** Idle first: nothing else of ours runs, and the owner should avoid heavy use of the machine during the series; if he does not, the PSI record will show it in the affected runs. Synthetic load is added only if idle does not reproduce the stall (gate below): `stress-ng --cpu 4 --vm 2 --vm-bytes 2G --io 2`, stopped by a trap in the driver, worker counts tuned so the recorded load with the sim runs near the issue's 7. `stress-ng` is not installed; installing it is the owner's yes (question below).

**Configurations** (all at 1000 ms; ranked by expected information per run, from the research):

| # | Name | Setting |
|---|---|---|
| 1 | `base` | none (discovery range, discovery server, super client, RMW, Cyclone, Zenoh and Fast DDS transport variables unset): Fast DDS, SUBNET |
| 2 | Light load | the baseline environment at idle; exists only if synthetic load is later needed, when idle runs become the comparison. Identifies a cause, never goes to 20/20 |
| 3 | `compose` | Nav2 composed (`use_composition: True`), `manda_coverage` kept as its own process, Fast DDS default. Launched from the scratch prefix of Appendix C, put first on `AMENT_PREFIX_PATH` for this configuration only; nothing committed (edit below) |
| 4 | `localhost` or `compose_localhost` or dropped | `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`. Run alone only if the sanity `base` run's participant count is 32 or fewer; otherwise run as `compose_localhost` (compose prefix plus LOCALHOST) if the sanity `compose` run's count is 32 or fewer; otherwise drop it and record both counts as the reason (above 32 it measures rmw_fastrtps's fixed 32-participant cap, which 9.6.2 cannot raise, not discovery) |
| 5 | `dserver` | a server started fresh for each run, `fastdds discovery -p 11811` (no `-i 0`, deprecated), stopped in teardown; `ROS_DISCOVERY_SERVER=127.0.0.1:11811`; range unset. `ROS_SUPER_CLIENT` is redundant on Fast DDS 3.5 and later (clients always get the server's full view) |
| 6 | `cyclone` | `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`, `CYCLONEDDS_URI='<CycloneDDS><Domain><Discovery><ParticipantIndex>none</ParticipantIndex></Discovery></Domain></CycloneDDS>'` (rmw_cyclonedds#458's fix; rmw_cyclonedds applies `CYCLONEDDS_URI` last). A `pindex` row is its own result, not a discovery failure, and counts neither for nor against Cyclone; more than one `pindex` row in 10 voids the configuration (the override did not take) |
| 7 | `zenoh` | `RMW_IMPLEMENTATION=rmw_zenoh_cpp`; a fresh router per run, `ros2 run rmw_zenoh_cpp rmw_zenohd` (the README's command and the field boat's), in its own process group, with `ZENOH_CONFIG_OVERRIDE='listen/endpoints=["tcp/127.0.0.1:<port>"];transport/shared_memory/enabled=false'`; the launch gets `ZENOH_CONFIG_OVERRIDE='connect/endpoints=["tcp/127.0.0.1:<port>"];transport/shared_memory/enabled=false'`, `<port>` = 17400 + domain (private per run; the boat uses the default 7447, one router per host, which this matches apart from the port). The override syntax and both key paths are the rmw_zenoh README's; SHM is already off in both default configs, set again to be explicit. The harness waits up to 10 s for the port to listen (`ss -Hltn`), records `router` up/down, and stops the router after the launch in teardown. A row with `router` down is void. Skipped if the library is absent |
| 8 | `shmoff` (optional, last) | `FASTDDS_BUILTIN_TRANSPORTS=UDPv4` (SUBNET; ignored under LOCALHOST). Lowest prior; in the rotation only if the implementer or owner adds it, and it rules out a SHM side effect rather than offering a fix |

**The `compose` launch edit (exact).** Two files of ben_project11, applied by Appendix C to a scratch copy of the installed prefix, never to the repo before the series:
1. `launch/ben_core_launch.py:187`: `'use_composition': 'False'` becomes `'True'` in the `nav2_bringup_launch.py` include. `nav2_bringup_launch.py` itself needs no change: with composition on it starts `component_container_isolated` as `nav2_container` in the namespace and passes `container_name` to `navigation_launch.py`.
2. `launch/navigation_launch.py`: (a) the `manda_coverage` `LifecycleNode` (lines 302-314) moves out of `load_nodes` (the `not use_composition` group) into a new unconditional `load_manda_coverage` group (with `SetParameter('use_sim_time', ...)`), added to the description, so it runs as its own process in both modes. It is not a component, is missing from the composed branch, and is in `node_names`, so without this the composed lifecycle manager aborts on it. (b) The composed list's `bt_navigator` `ComposableNode` is removed: it is not in `node_names` and the non-composed branch does not start it, so it would add an unmanaged node and its endpoints. (c) The composed `collision_monitor` loses its `('cmd_vel', 'piloting_mode/autonomous/cmd_vel')` remapping to match the non-composed branch, so both modes run the same graph (which remapping is right is a Stage 2 question; it does not touch bringup).
`use_respawn` no longer applies to the Nav2 servers when composed (a crash takes the container down). The edit was checked to apply cleanly and compile (`py_compile`) on a copy of this branch's launch files; it was not launched.

**Order and counts.** Configurations are rotated round-robin (Appendix B: round k runs every configuration once, starting configuration shifted each round), not run in blocks, so time and load drift do not line up with a configuration. 10 rounds first.
- **Void rows:** a row whose `domain_check` is not `clean`, a `zenoh` row with `router` down, and a row whose `range`/`server`/`rmw` values differ from the table are void: dropped from every count and listed. A configuration with more than 2 void rows in 10 gets replacement rounds for it alone before it is judged.
- **Baseline gate:** before any configuration is judged, the baseline must show at least 3 failures in its 10 runs. If not, stop and report. If idle fails the gate, and the owner approves `stress-ng`, repeat the 10 rounds with synthetic load, the idle set becoming config 2 (cause finding only).
- **Rule out:** a configuration with any `fail`, `exited` or `timeout` in its 10 runs is ruled out. **Accept:** one that is clean in 10 gets 20 fresh runs (alone, same load condition), all must pass. Config 2 clean in 10 is a cause finding and is not taken to 20/20.
- **map_tide rule:** the `map_tide` transform failures are matched to the signatures per run, using only entries naming `sea_surface_estimator/change_state` in `reply_lost` and `change_state_abandoned` (another node's change_state legitimately in flight at teardown does not count). Rows with `sse_died` above 0 are counted separately (a respawned estimator is `unconfigured` by design, not by a lost reply; check the log for the respawn). If the rest line up (runs with `map_tide` errors are the runs with those estimator signatures, or with its state not `active`), `map_tide` is the same cause and shares the fix; if not, the host raises a separate issue with the owner.
- **Gaps:** report per configuration the median and max of `max_gap_s` and how many runs had a gap of 9 s or more (the #956 signature). A pass with such gaps is still a pass but is named in the results.
- A raised timeout is rejected as a fix by the Issue Review's rule (it hides the cause), not by a measurement.

**Jazzy baseline (owner-requested only, off the critical path).** For deadpool's agents, run only when the owner asks: source /opt/ros/jazzy and the Jazzy install chain (`ROS_CHAIN` in Appendix A, and `jazzy` for `rolling` in its `dpkg -l` patterns), same environment and a private domain, run Appendix B with config `base` only, 10 rounds, same pass line, same CSV; report the CSV, `dpkg -l ros-jazzy-fastrtps`, and the PSI maxima. Jazzy's rmw_fastrtps waits only 100 ms for the reply reader (no #956), so `reply_lost` is the Jazzy signature. **Optional extra, only at the owner's request (for simulation#96):** a second Jazzy config with a Fast DDS XML publisher profile named `service` whose reliability `max_blocking_time` is 5 s (rmw_fastrtps#704; Jazzy reads it via `FASTRTPS_DEFAULT_PROFILES_FILE`; the exact XML is checked against Jazzy's `rmw_service.cpp` before use), to see whether the #96 class disappears as #956 makes it on Rolling. The fix PR says whether either was run.

**Budget.** About 1.7 min per run including teardown, shm clean and server or router start (a timeout run costs up to 3 min).
- Sanity runs (`base`, `compose`): about 4 min.
- 10-round ruling-out series, 7 configurations (`base`, `compose`, LOCALHOST variant, `dserver`, `cyclone`, `zenoh`, `shmoff`): 70 runs, about 2.0 h. Without `shmoff` or with LOCALHOST dropped (6): 60 runs, about 1.7 h; both out (5): 50 runs, about 1.4 h.
- 20/20 confirmation of a winner: about 34 min each.
- Idle path total with 7 configurations and one winner: about 2.6 h (2.3 h with 6). If idle fails the gate: the same series again with synthetic load, up to about 4.6 h. Machine otherwise untouched.

**Then stop.** A progress.md entry with the results table (config, load condition, valid runs, void runs, passes, `pindex` count, median seconds to active, stall servers, participant count, gap median/max and runs with 9 s or more, map_tide count and match, load and PSI ranges, versions, timeout), then the owner decides the fix and the owning repository at a checkpoint.

## Stage 2: the ben standalone sim on rmw_zenoh_cpp by default

**Decision (Checkpoint f0eb80b, on Stage 1 results 867e647): "Zenoh for the sims".** The sim runs on rmw_zenoh with a router, as the field boat does on Jazzy. Compose and Cyclone were not chosen. The BT-load crash guard went to rolker/unh_marine_navigation#131 and is not in this issue. Stage 1's evidence: `zenoh` passed 10/10 in the series and 20/20 in the confirmation (median 11.2 s to active, no `map_tide`-absent run, router up in every row), and was immune to the Fast DDS SHM fault.

### 1. How the RMW is selected

**What the field does (checked 2026-12-04 on gitcloud `field/unh_echoboats_project11` jazzy f0853f7, newer than GitHub; gitcloud `field/ben_project11` jazzy has no RMW setting at all, so ben's field configuration says nothing here):**
- Boat: `bizzyboat_project11/scripts/start_tmux_project11.bash` exports `RMW_IMPLEMENTATION=rmw_zenoh_cpp` in the script and in every tmux window, starts `ros2 run rmw_zenoh_cpp rmw_zenohd` in the first window ("must be up before any ROS node connects"), sleeps 2 s, then launches. No launch file sets the RMW. `bizzyboat_project11/package.xml` has `<exec_depend>rmw_zenoh_cpp</exec_depend>`.
- Operator bench: `start_tmux_operator_bridge.bash` does the same (Zenoh plus router).
- Operator station: `start_tmux_operator_project11.bash` went back to `rmw_fastrtps_cpp` with LOCALHOST on 2026-06-18, after "rmw_zenoh_cpp build skew caused 'invalid qos keyexpr' liveliness aborts (SIGABRT) that crashed CAMP". The boat and the operator are separate graphs joined by udp_bridge, so the mix is safe there.
- unh_marine_autonomy `docs/launch_manager.md` (design, not built) models the router as its own group (`zenoh`, `ready: {tcp_port: 7447}`) that every other group requires, with `RMW_IMPLEMENTATION: rmw_zenoh_cpp` in the host environment.

**So the RMW is set in the environment by the operator script, not by a launch file.** A launch file cannot set it reliably: launch_ros's own node (the one `sea_surface_estimator_launch.py`'s `LifecycleTransition` uses to configure and activate the estimator) is created by `get_ros_adapter()` on first use, from whatever `os.environ` holds then, so a `SetEnvironmentVariable` works only if it happens to run first. If the launch process and its nodes differ, the estimator never gets its transitions and `map_tide` is missing: mixing RMWs in one graph does not work. This repo gets the boat's pattern:
- **New `scripts/start_ben_sim.bash`** (installed to `lib/ben_project11`, run as `ros2 run ben_project11 start_ben_sim.bash [launch args]` from a shell with the Rolling chain sourced). It: (a) checks `rmw_zenoh_cpp` and `marine_simulation` resolve (`ros2 pkg prefix`), else exits 2 naming the missing one; (b) `export RMW_IMPLEMENTATION=rmw_zenoh_cpp`, saying so if it replaces another value; (c) ensures the router (part 2); (d) runs `ros2 launch marine_simulation simulator_launch.py "$@"` in the foreground, not `exec`, so its EXIT trap runs. The header says how to talk to the sim from another shell (below). Running `ros2 launch marine_simulation simulator_launch.py` directly is still possible and is the opt-out (Fast DDS, with this issue's stall).
- **Guard in `launch/ben_core_launch.py`:** an `OpaqueFunction`, only when `is_simulator` is true, that logs a warning when `RMW_IMPLEMENTATION` is not `rmw_zenoh_cpp` ("the ben sim is meant to run on rmw_zenoh_cpp: start it with `ros2 run ben_project11 start_ben_sim.bash`; on Fast DDS Nav2 bringup stalls, ben_project11#35"). A warning, not a refusal, so the Stage 1 harness's other configurations still launch. The real boat (`is_simulator` false) is untouched. The check is a module-level function so a test can call it.

**CAMP.** The sim's own CAMP is started by `sim_operator_launch.py` inside the same launch, so it inherits Zenoh. To command the simulated boat from a CAMP (or `ros2` CLI, rviz) started separately on the same host: `export RMW_IMPLEMENTATION=rmw_zenoh_cpp`, the same `ROS_DOMAIN_ID` as the sim (unset by default), no other setting: the default session config connects to the router at `tcp/localhost:7447`. A shell left on Fast DDS sees nothing. Use `--no-daemon` or `ros2 daemon stop` after switching, since a daemon started under another RMW may answer. With `enable_bridge:=true` the operator group runs on domain 1 and talks to the boat through udp_bridge; both domains share the one router (Zenoh maps the domain to a key prefix). CAMP on another host is not covered (that needs router-to-router `connect`; follow-up). The field's "invalid qos keyexpr" aborts came from build skew between rmw_zenoh builds; on Rolling every process loads the one apt build (ros-rolling-rmw-zenoh-cpp 0.14.2, no source build in the manifest), and every Stage 1 `zenoh` run started CAMP and passed bringup. Whether CAMP logged Zenoh errors there was not checked (those logs are gone), so the hand run checks CAMP's output for `keyexpr` or liveliness errors.

### 2. The router
- **Who starts it:** the script, when none is listening on 7447; one router per host, as on the boat. It checks with `ss -Hltn 'sport = :7447'`. If the port is free it starts `ros2 run rmw_zenoh_cpp rmw_zenohd` under `setsid` (so Ctrl-C to the launch does not reach it), logs to `${ROS_LOG_DIR:-$HOME/.ros/log}/rmw_zenohd_<timestamp>.log`, waits up to 10 s for the port to listen (as the Stage 1 harness did), else exits 3 with the log's last lines.
- **Already running:** the script reuses it and says so. Checked here (2026-12-04, rmw_zenohd 0.14.2, private port): a second `rmw_zenohd` on a held port logs `Address already in use`, prints `Error opening Session!` and exits 1, and the first keeps serving. So two routers cannot fight over a port; the script only avoids the noisy failed start. A port held by something that is not a router shows up as `Unable to connect to a Zenoh router` in the launch log.
- **Lifetime:** a router the script started is stopped by its EXIT trap after the launch has exited (SIGINT, 5 s, then SIGKILL); a reused router is left alone. Sims on other domains sharing a router this script started lose it when this sim exits (open question).
- **Config:** the installed 0.14.2 defaults, no override: router listens on `tcp/[::]:7447`, sessions connect to `tcp/localhost:7447`, multicast scouting off, shared memory off (both `DEFAULT_RMW_ZENOH_{ROUTER,SESSION}_CONFIG.json5`), `ZENOH_ROUTER_CHECK_ATTEMPTS` unset (one check; the script has already waited for the port). Same as the boat. The router's listen on all interfaces is the boat's setting too; no remote session connects unless configured to.

### 3. Rolling and Jazzy
- rmw_zenoh is released for Rolling (0.14.2 installed here), Jazzy (rosdistro `rmw_zenoh` release 0.2.13-1, Zenoh 1.10.1 since 0.2.12) and Lyrical. rosdep resolves the ROS package key `rmw_zenoh_cpp` on all three, so **`<exec_depend>rmw_zenoh_cpp</exec_depend>` in `package.xml`** is enough; CI's Jazzy job will install `ros-jazzy-rmw-zenoh-cpp` through its rosdep step. The manifest lists repositories, not system packages, so it needs no change.
- Jazzy backport: the same commits to the `jazzy` branch, done by deadpool's agents (standing workflow). Rolling first.

### 4. Acceptance
1. **Measured proof:** the Stage 1 harness (Appendices A and B, unchanged) with configuration `zenoh` only, 20 rounds, on the Stage 2 build installed in `rolling/platforms`, at the committed `wait_for_service_timeout: 1000`: **20 of 20 bringups**. Machine not idle (as in Stage 1); load and PSI recorded per row. Void rows as in Stage 1 (router down, foreign participant) are replaced.
2. **map_tide's separate rule:** every `map_tide`-absent row is classified with Stage 1's signatures. A run that fails only because the estimator stayed `inactive [2]` with no lost reply (cause (a), the lost `configuring`→`inactive` event) is listed apart: it is mru_transform's convergence problem, not a stall, and does not count against Zenoh. It is reported, and the host raises it with the owner as the separate mru_transform issue. Any other failure (a stall, a crash, a missing nav topic) counts.
3. **The guard:** a unit test (below); and in the 20 `zenoh` rows the warning is absent (grep the launch logs).
4. **By hand, one short mission, through the script:** from a shell with only the Rolling chain sourced and nothing on 7447, `ros2 run ben_project11 start_ben_sim.bash`; confirm the router was started, Nav2 active, then from the sim's CAMP (or, headless, `replace_task mission_plan` on `/ben/marine/mission_manager/command` with `piloting_mode` autonomous, as `marine_simulation/scripts/demo_boats_selftest.py` does) run a two-waypoint line and see the boat reach the end. From a second shell with `RMW_IMPLEMENTATION=rmw_zenoh_cpp`, `ros2 node list --no-daemon` shows `/ben/...` nodes (the separate-CAMP path). Ctrl-C: the router stops with the launch. Then start a router by hand first and rerun the script: it reuses it and leaves it running. Record each in the PR. CAMP defects seen on the way are noted, not fixed (deferred CAMP review).
5. `colcon test --packages-select ben_project11` on Rolling, and CI's Jazzy job, pass.

### 5. What this leaves out (follow-ups)
- **map_tide estimator convergence** (cause (a)): mru_transform `sea_surface_estimator_launch.py`, the simulation#96 family. Separate issue, the owner's to file.
- **Crash guard after a failed BT load:** rolker/unh_marine_navigation#131.
- **Multi-boat sim** (goal 2, the 4-boat demo, `run_demo.sh` and `demo_boats_launch.py`): its own RMW setup and router.
- **Other sim entry points that include `ben_core_launch.py`:** `gazebo_simulator_launch.py`, asv_sim `reduced_sim_launch.py`; and the bizzy platform (`sim_robot_launch.py platform:=bizzy`). They get the guard's warning but no script.
- **CAMP on another host** talking to the sim (router-to-router `connect`).
- **Composed Nav2** (Nav2's recommendation; not chosen) and the Fast DDS `/dev/shm` port-file fault seen in Stage 1.
- **Jazzy backport** on deadpool.

## Files to Change

| File | Change |
|------|--------|
| `scripts/start_ben_sim.bash` | New (`chmod +x`): export Zenoh, ensure the router, launch `marine_simulation simulator_launch.py "$@"`, stop a router it started |
| `CMakeLists.txt` | `install(PROGRAMS scripts/start_ben_sim.bash DESTINATION lib/${PROJECT_NAME})` |
| `package.xml` | `<exec_depend>rmw_zenoh_cpp</exec_depend>`. No dependency on marine_simulation: marine_simulation already exec-depends on ben_project11, and the script checks for it at run time |
| `launch/ben_core_launch.py` | Simulator-only RMW warning (`OpaqueFunction` calling a module-level check) |
| `test/test_launch_and_config.py` | Tests for the check: warns for unset, `rmw_fastrtps_cpp`; silent for `rmw_zenoh_cpp`; silent when `is_simulator` is false. `bash -n` of the script |

Stage 1 changed nothing in the repo; its harness stays in this plan's appendices.

## Prior Art

The field boat's start scripts (gitcloud echoboats jazzy: env export plus router first, `exec_depend rmw_zenoh_cpp`), unh_marine_autonomy `docs/launch_manager.md` (router as a group with a TCP-port readiness check), the rmw_zenoh README (`ZENOH_ROUTER_CHECK_ATTEMPTS`, default configs), the Stage 1 harness's router start and port wait, and the DDS/RMW research note. Taken: the boat's pattern, defaults unchanged. Rejected: setting the RMW in a launch file (ordering with launch_ros's own node), starting the router from the launch (nodes would race it), a private port (the boat uses 7447).

## Serves

None recorded: ben_project11 has no goals or design document. Context: the ben standalone sim on Rolling is the owner's goal 1.

## Design Picture

ben_project11 has no design document. The sim's middleware becomes rmw_zenoh with a per-host router, matching the boat. unh_marine_autonomy `docs/launch_manager.md` already describes the router as a group; no change there.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Verify before claiming | Field practice read from gitcloud, not assumed; the router-already-running case checked by a run; acceptance is 20/20 measured plus a hand run |
| Put each thing at the level it applies to | RMW in the sim's start script, not in ben's launch (the boat's launch stays RMW-neutral); multi-boat and other entry points left to their own work |
| Only what's needed | Installed defaults, no port or config knob, warning rather than new launch logic |
| Small steps | One PR here; the crash guard and map_tide are elsewhere |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| 0013 | Yes | Plan Authored and results as progress.md entries via persist |
| 0014 | Yes | Phase handoff; checkpoint f0eb80b recorded the decision |
| 0001 / 0017 | No | No shared workspace setup changes; the script lives in this repo |

## Consequences

| If we change... | Also update... | Included? |
|---|---|---|
| Sim RMW to Zenoh | A separately started CAMP or `ros2` CLI must export `RMW_IMPLEMENTATION=rmw_zenoh_cpp` (script header) | Yes |
| `exec_depend rmw_zenoh_cpp` | Jazzy CI installs it via rosdep; field ben installs gain the package | Yes (CI run) |
| `ben_core_launch.py` | Other sim entry points that include it get the warning | Yes (warning only); scripts for them are follow-ups |
| Jazzy branch | Same change backported by deadpool | No: follow-up |

## Open Questions

- **Where the entry point lives.** Asked for here; but `simulator_launch.py` and the other platforms' and the multi-boat sims are in unh_marine_simulation, and the script launches marine_simulation (a reverse runtime dependency, not declared). Keep it in ben_project11, or put a platform-neutral script in marine_simulation later?
- **Router lifetime.** Default: stopped on exit when the script started it, reused and left alone otherwise. Or a persistent per-host router (a systemd user unit), closer to the launch_manager design?
- **Warning or refusal** when the ben sim starts on another RMW? Default: warning.
- **Host-wide `RMW_IMPLEMENTATION=rmw_zenoh_cpp`** in `~/.bashrc` on the development machine, so every shell (CLI, CAMP, tests) matches? Default: no; the script and its header only.

## Estimated Scope

Stage 2: one PR in ben_project11 (about 5 files), then the 20-run `zenoh` acceptance (about 35 min) and the hand run. Jazzy backport separately.

## Appendix A: one run (`run_nav2_stall.sh <config> <run-id> <out-dir> [load-label]`)

`config` is one of `base`, `compose`, `localhost`, `compose_localhost`, `dserver`, `cyclone`, `zenoh`, `shmoff`; `run-id` is a unique integer (it picks the domain). Exit 3 and 4 abort the series (domain held after teardown, or domain or router port held before the launch).

```bash
#!/usr/bin/env bash
cfg=$1; n=$2; out=$3; lbl=${4:-idle}; d="$out/$cfg-$n"; mkdir -p "$d/ros"
CHAIN=${ROS_CHAIN:-"/opt/ros/rolling /home/roland/project11/rolling/underlay /home/roland/project11/rolling/core /home/roland/project11/rolling/platforms /home/roland/project11/rolling/sensors /home/roland/project11/rolling/simulation /home/roland/project11/rolling/ui"}
for p in $CHAIN; do if [ -f "$p/setup.bash" ]; then source "$p/setup.bash"; else source "$p/install/setup.bash"; fi; done
unset ROS_AUTOMATIC_DISCOVERY_RANGE ROS_DISCOVERY_SERVER ROS_SUPER_CLIENT RMW_IMPLEMENTATION ROS_LOCALHOST_ONLY ROS_DOMAIN_ID \
      CYCLONEDDS_URI ZENOH_CONFIG_OVERRIDE ZENOH_ROUTER_CONFIG_URI ZENOH_SESSION_CONFIG_URI FASTDDS_BUILTIN_TRANSPORTS ROS2_EASY_MODE
LAUNCH=${LAUNCH_CMD:-"ros2 launch marine_simulation simulator_launch.py"}   # LAUNCH_CMD is for the dry check only
SIM_NS=${SIM_NS:-ben}
envs=(QT_QPA_PLATFORM=offscreen "ROS_S57_ENC_ROOT=${ROS_S57_ENC_ROOT:-$HOME/data/noaa_enc/ENC_ROOT}" 'RCUTILS_CONSOLE_OUTPUT_FORMAT=[{severity}] [{time}] [{name}]: {message}')
dom=$((60 + n % 40)); envs+=("ROS_DOMAIN_ID=$dom" "ROS_LOG_DIR=$d/ros")
cp_=$out/compose_prefix; zp=$((17400 + dom))
need_compose() { [ -f "$cp_/share/ament_index/resource_index/packages/ben_project11" ] || { echo "no compose prefix at $cp_ (run make_compose_prefix.sh)" >&2; exit 2; }; envs+=("AMENT_PREFIX_PATH=$cp_:$AMENT_PREFIX_PATH"); }
case $cfg in
  base) ;;
  compose) need_compose ;;
  localhost) envs+=(ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST) ;;
  compose_localhost) need_compose; envs+=(ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST) ;;
  dserver) envs+=(ROS_DISCOVERY_SERVER=127.0.0.1:11811) ;;
  cyclone) envs+=(RMW_IMPLEMENTATION=rmw_cyclonedds_cpp 'CYCLONEDDS_URI=<CycloneDDS><Domain><Discovery><ParticipantIndex>none</ParticipantIndex></Discovery></Domain></CycloneDDS>') ;;
  zenoh) [ -f /opt/ros/rolling/lib/librmw_zenoh_cpp.so ] || { echo "rmw_zenoh_cpp not installed" >&2; exit 2; }
         envs+=(RMW_IMPLEMENTATION=rmw_zenoh_cpp "ZENOH_CONFIG_OVERRIDE=connect/endpoints=[\"tcp/127.0.0.1:$zp\"];transport/shared_memory/enabled=false") ;;
  shmoff) envs+=(FASTDDS_BUILTIN_TRANSPORTS=UDPv4) ;;
  *) echo "unknown config $cfg" >&2; exit 2 ;;
esac
[ -f "$out/versions.txt" ] || { dpkg -l 'ros-rolling-*fastdds*' 'ros-rolling-*fastrtps*' 'ros-rolling-rmw-cyclonedds-cpp' 'ros-rolling-*zenoh*' 2>/dev/null | awk '/^ii/{print $2,$3}'; uptime; } > "$out/versions.txt"
tmo=$(grep -m1 wait_for_service_timeout "$(ros2 pkg prefix ben_project11)/share/ben_project11/config/nav2_params.yaml" | tr -dc 0-9)
q() { printf '"%s"' "${1//\"/\"\"}"; }
psi() { awk -F'[ =]' '/^some/{print $3}' "/proc/pressure/$1"; }
sample() { while :; do echo "$(date +%s) $(cut -d' ' -f1 /proc/loadavg) $(psi cpu) $(psi io)"; sleep 1; done; }
holders() { grep -azl "^ROS_DOMAIN_ID=$dom\$" /proc/[0-9]*/environ 2>/dev/null | sed 's#/proc/\([0-9]*\)/environ#\1#'; }
listening() { ss -Hltn "sport = :$zp" | grep -q .; }
csv="$out/results.csv"
HDR='config,load,run,result,secs,exit,stall,map_tide_errors,wait_for_service_timeout,range,server,rmw,max_load1,max_cpu_psi10,max_io_psi10,reply_lost,change_state_abandoned,service_never_found,sea_surface_estimator_state,domain_check,procs,domain_procs,pindex_errors,router,zenoh_no_router,sse_died,max_gap_s,max_gap_step,gaps_over_2s'
[ -f "$csv" ] || echo "$HDR" > "$csv"
held() { echo "$(q "$cfg"),$(q "$lbl"),$n,domain_held,0,,\"\",0,$tmo,,,,,,,\"\",\"\",\"\",\"\",$(q "$1"),,,,,,,,\"\",\"\"" >> "$csv"; echo "$1" >&2; exit 4; }
# the domain (and, for zenoh, the router port) must be free before the launch
pre=$(holders | tr '\n' ' '); [ -n "$pre" ] && held "held before launch by: $pre"
[ "$cfg" = zenoh ] && listening && held "router port $zp held before launch"
sample > "$d/load.txt" & spid=$!
dsp=""; router=""   # dsp: discovery server or zenoh router process group
if [ "$cfg" = dserver ]; then setsid fastdds discovery -p 11811 > "$d/server.log" 2>&1 & dsp=$!; sleep 1; fi
if [ "$cfg" = zenoh ]; then
  setsid env "ZENOH_CONFIG_OVERRIDE=listen/endpoints=[\"tcp/127.0.0.1:$zp\"];transport/shared_memory/enabled=false" \
    ros2 run rmw_zenoh_cpp rmw_zenohd > "$d/router.log" 2>&1 & dsp=$!
  router=down; for _ in $(seq 10); do listening && { router=up; break; }; sleep 1; done
fi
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
# who holds the domain now, other than the launch's own process group (the server or router holds no domain)
hl=$(holders); dprocs=$(printf '%s' "$hl" | grep -c .)
mine=" $(pgrep -g "$pid" | tr '\n' ' ') "
foreign=""; for h in $hl; do [[ $mine == *" $h "* ]] || foreign+="$h "; done
# the estimator only: bounded, stderr kept, not_found and no_reply apart from the state
sse=absent
if [ "$res" != exited ]; then
  timeout 25 env "${envs[@]}" ROS_SUPER_CLIENT=true ros2 lifecycle get "/$SIM_NS/sea_surface_estimator" --no-daemon --spin-time 3 --timeout 10 > "$d/sse.out" 2> "$d/sse.err"; rc=$?
  if [ $rc = 0 ]; then sse=$(head -1 "$d/sse.out")
  elif grep -q "Node not found" "$d/sse.err"; then sse=not_found
  else sse=no_reply; fi
fi
# teardown: SIGINT, bounded wait for the group, then SIGKILL; then the server or router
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
run() { head -n "$nl" "$log"; }
pidx=$(run | grep -c "Failed to find a free participant index")
[ "$pidx" -gt 0 ] && res=pindex   # a participant cap, not a discovery failure
# run part (head): stall, map_tide, lost reply, estimator deaths, process count, gaps. teardown part (tail): abandoned waits
stall=$(run | grep -o '"[^"]*" action server not available' | sort -u | tr '\n' ';')
tfe=$(run | grep "map_tide" | grep -ci "transform\|extrapolat\|lookup\|frame")
lost=$(run | grep "failed to send response" | sed 's/^\(\[[^]]*\]\).*/\1/' | sort | uniq -c | tr -s ' \n' ' ')
died=$(run | grep -c '\[sea_surface_estimator-[0-9]*\]: process has died')
procs=$(run | grep -o '\[[^] ]*-[0-9]*\]: process started with pid' | sort -u | grep -c .)
nzr=$(run | grep -c "Unable to connect to a Zenoh router")
gap=$(run | sed 's/\x1b\[[0-9;]*m//g' \
  | sed -nE 's/.*\[([0-9]+\.[0-9]+)\] \[[^]]*lifecycle_manager_navigation\]: (.*)$/\1 \2/p' \
  | awk '{t=$1; $1=""; m=substr($0,2)}
         pt!="" && pm ~ /^(Configuring|Activating) [A-Za-z0-9_]+$/ {g=t-pt; if (g>mx) {mx=g; ms=pm}; if (g>2) o=o sprintf("%s %.1f;", pm, g)}
         {pt=t; pm=m} END {printf "%.2f|%s|%s", mx, ms, o}')
IFS='|' read -r gmax gstep gover <<< "$gap"
aband=$(tail -n +$((nl + 1)) "$log" | grep -o "Abandoning wait for the '[^']*' service response, due to shutdown" | grep -o "'[^']*'" | sort | uniq -c | tr -s ' \n' ' ')
never=$(tail -n +$((nl + 1)) "$log" | grep -o "Abandoning wait for the '[^']*' service, due to shutdown" | grep -o "'[^']*'" | sort | uniq -c | tr -s ' \n' ' ')
mx() { sort -g | tail -1; }
l1=$(awk '{print $2}' "$d/load.txt" | mx); c1=$(awk '{print $3}' "$d/load.txt" | mx); i1=$(awk '{print $4}' "$d/load.txt" | mx)
ev() { for e in "${envs[@]}"; do [[ $e == $1=* ]] && { echo "${e#*=}"; return; }; done; }
e_range=$(ev ROS_AUTOMATIC_DISCOVERY_RANGE); e_server=$(ev ROS_DISCOVERY_SERVER); e_rmw=$(ev RMW_IMPLEMENTATION); e_rmw=${e_rmw:-rmw_fastrtps_cpp}
fastdds shm clean >/dev/null 2>&1
left=$(holders | tr '\n' ' ')   # after teardown nothing may hold the domain
chk=clean; [ -n "$foreign" ] && chk="foreign during run: $foreign"; [ -n "$left" ] && chk="leftover after teardown: $left"
echo "$(q "$cfg"),$(q "$lbl"),$n,$res,$secs,$st,$(q "$stall"),$tfe,$tmo,$(q "$e_range"),$(q "$e_server"),$(q "$e_rmw"),$l1,$c1,$i1,$(q "$lost"),$(q "$aband"),$(q "$never"),$(q "$sse"),$(q "$chk"),$procs,$dprocs,$pidx,$router,$nzr,$died,$gmax,$(q "$gstep"),$(q "$gover")" >> "$csv"
[ -n "$left" ] && { echo "domain $dom still held: $left" >&2; exit 3; }
exit 0
```

The `range`, `server` and `rmw` columns come from the variables given to the launch (`envs`), not the caller's shell; a row whose values differ from the configuration table is a leak and is void.

## Appendix B: rotating driver (`drive.sh <out-dir> <rounds> <load-label> <config>...`)

```bash
#!/usr/bin/env bash
here=$(dirname "$(readlink -f "$0")")   # run_nav2_stall.sh and make_compose_prefix.sh sit next to this file; any cwd works
out=$1; rounds=$2; lbl=$3; shift 3; cfgs=(); id=${START_ID:-0}
for c in "$@"; do   # zenoh only if installed (sanity step); said, not silent
  if [ "$c" = zenoh ] && [ ! -f /opt/ros/rolling/lib/librmw_zenoh_cpp.so ]; then echo "skipping zenoh: rmw_zenoh_cpp not installed" >&2; continue; fi
  cfgs+=("$c")
done
mkdir -p "$out"
if printf '%s\n' "${cfgs[@]}" | grep -q '^compose'; then "$here/make_compose_prefix.sh" "$out/compose_prefix" || exit 6; fi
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

`START_ID` lets a later series (the 20/20 confirmation, replacement rounds) continue the run ids in the same out-dir. Typical calls: sanity, `drive.sh $OUT 1 idle base compose`; series, `drive.sh $OUT 10 idle base compose <localhost|compose_localhost> dserver cyclone zenoh [shmoff]`.

## Appendix C: compose scratch prefix (`make_compose_prefix.sh <prefix-dir>`)

Copies the installed ben_project11 prefix (share only) and applies the launch edit described above; Appendix A puts the copy first on `AMENT_PREFIX_PATH` for `compose` and `compose_localhost`, so `FindPackageShare('ben_project11')` resolves to it and nothing else changes. Each replacement must match exactly once or the script stops.

```bash
#!/usr/bin/env bash
set -e
src=${BEN_PREFIX:-/home/roland/project11/rolling/platforms/install/ben_project11}; dst=$1   # the installed prefix; works without a sourced chain
rm -rf "$dst"; mkdir -p "$dst"; cp -a "$src/." "$dst/"
python3 - "$dst/share/ben_project11/launch" <<'PY'
import sys, pathlib
d = pathlib.Path(sys.argv[1])
def edit(name, old, new):
    p = d / name; t = p.read_text()
    assert t.count(old) == 1, (name, old[:60]); p.write_text(t.replace(old, new))
# 1. ben_core_launch.py: compose Nav2
edit('ben_core_launch.py', "'use_composition': 'False',", "'use_composition': 'True',")
nav = 'navigation_launch.py'
mc = """            LifecycleNode(
                package='manda_coverage',
                executable='manda_coverage_action_server',
                name='manda_coverage',
                output='screen',
                respawn=use_respawn,
                respawn_delay=2.0,
                parameters=[configured_params],
                arguments=['--ros-args', '--log-level', log_level],
                remappings=remappings + [('soundings', 'sensors/mbes/soundings')],
                namespace="",
                emulate_tty=True
            ),
"""
# 2. manda_coverage: out of the non-composed group, into a group of its own that runs in both modes
edit(nav, mc, "")
edit(nav, "    load_composable_nodes = GroupAction(",
     "    load_manda_coverage = GroupAction(\n        actions=[\n            SetParameter('use_sim_time', use_sim_time),\n"
     + mc + "        ],\n    )\n\n    load_composable_nodes = GroupAction(")
edit(nav, "    ld.add_action(load_composable_nodes)\n",
     "    ld.add_action(load_composable_nodes)\n    ld.add_action(load_manda_coverage)\n")
# 3. composed node set = non-composed node set: no unmanaged bt_navigator; collision_monitor remapped as in the non-composed branch
edit(nav, """                    ComposableNode(
                        package='nav2_bt_navigator',
                        plugin='nav2_bt_navigator::BtNavigator',
                        name='bt_navigator',
                        parameters=[configured_params],
                        remappings=remappings,
                    ),
""", "")
edit(nav, """                        name='collision_monitor',
                        parameters=[configured_params],
                        remappings=remappings
                        + [('cmd_vel', 'piloting_mode/autonomous/cmd_vel')],""",
"""                        name='collision_monitor',
                        parameters=[configured_params],
                        remappings=remappings,""")
PY
```

If `compose` wins, the same three changes are made by hand in `launch/ben_core_launch.py` and `launch/navigation_launch.py` as the Stage 2 commit.
