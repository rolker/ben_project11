# Stage 4 series: the ben sim on rmw_cyclonedds_cpp, 5 runs (ben_project11#36)

2026-12-05, 16:35 to 16:43 -05:00. ben_project11 at `00116c9` (the Mode B fix `7777499` included).
rmw_cyclonedds_cpp 4.2.3 from /opt/ros/rolling. The merged `start_ben_sim.bash` forces rmw_zenoh, so
the series started the sim with `ros2 launch marine_simulation simulator_launch.py` directly, with
`RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` and #35's Cyclone configuration
(`CYCLONEDDS_URI=<CycloneDDS><Domain><Discovery><ParticipantIndex>none</ParticipantIndex></Discovery></Domain></CycloneDDS>`).
The mission shell set the same two variables.

The driver is `../mission_run_cyclone.bash` (`LAUNCH=direct`), a Cyclone copy of the Stage 3 driver
(1c9005b), with `send_line.py` and `analyze.py` copied unchanged. It ran from a frozen copy. The
runs were 31 to 35, one after another, on domains 91 to 95. The data is in `runs.csv`, `runs/`,
`excerpts/` and `grid_times.txt`.

| Run | Outcome | Line followed | Grids L / G | Lost `get_datasets` replies | Planner 307 | Up |
|---|---|---|---|---|---|---|
| 31 | line_reached at 61 s | yes (2 plans) | 6/6, 9/9 | 0 | 0 | 11 s |
| 32 | line_reached at 67 s | yes (2 plans) | 6/6, 9/9 | 0 | 0 | 12 s |
| 33 | line_reached at 80 s | yes (2 plans) | 6/6, 9/9 | 0 | 1 at +6.0 s | 11 s |
| 34 | line_reached at 55 s | yes (11 plans) | 6/6, 9/9 | 0 | 1 at +5.5 s | 11 s |
| 35 | line_reached at 61 s | yes (2 plans) | 6/6, 9/9 | 0 | 1 at +5.5 s | 11 s |

- **Every grid arrived in every run.** Each costmap received all its grids: 6 local and 9 global.
  - S57Layer became current in every run, and every run planned and followed the line.
  - There were no lost or pruned `get_datasets` replies, and no "not ready" client.
  - There was no bringup stall: every run was up in 11 to 12 s.
- **5 of 5 pass** by the Stage 3 driver's stricter rule: the line's own path was sent to the controller.
- **One planner 307 at startup in runs 33 to 35.** This is a delay, not a loss, and the runs recovered.
  - The driver sends the mission about 5 s after "Managed nodes are active".
  - The global costmap's 9 grids take 7 to 9 s after its start to arrive (`grid_times.txt`).
  - When the last grid lands after about +5 s, the first plan attempt times out once ("Costmap timed
    out waiting for update").
  - The task navigator retries, the next plan succeeds, and the line is followed.
  - `analyze.py` labels these rows `A` because it counts any planner 307. Under zenoh, mode A was a grid
    that never arrived; here none was missing.
- **NavigatorMutex:** 4 lines per run, as in Stage 2's passes. Recorded only, per the owner.
- **Other errors before teardown** are the same as in Stage 2's passes:
  - one "IsPathValid service failed" with "Received empty path";
  - one "Missing [input_waypoint_statuses] port input";
  - chart_datum's missing VDatum directory.
- **Cyclone's warning:** every process logs "system rmem_max (4194304) is lower than the recommended
  minimum of 8388608". The grids arrived anyway.
- **Cleanup.** After every run no domain was held, no rmw_zenohd ran, and 7447 was free.
