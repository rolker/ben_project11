# Stage 3 acceptance on rmw_cyclonedds_cpp: 10 of 10 (ben_project11#36)

2026-12-05, 16:46 to 17:01 -05:00. ben_project11 at `2fe0048`, where `start_ben_sim.bash` and
`ben_sim_env.bash` run the sim on Cyclone (`RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`, and
`CYCLONEDDS_URI` with `ParticipantIndex none`). The Mode B param fix `7777499` is included.

The driver is the same frozen copy as the Stage 4 series (its sha256 was checked before the
series), run with `LAUNCH=script`. That starts the sim with
`ros2 run ben_project11 start_ben_sim.bash`, and the mission shell sources `ben_sim_env.bash`. The
runs were 41 to 50, one after another, on domains 71 to 80. The data is in `runs.csv`, `runs/`,
`excerpts/`, `grid_times.txt` and `acceptance.log`.

| Run | Outcome | Line followed | Grids L / G | Planner 307 at startup | LAN tx (MB) |
|---|---|---|---|---|---|
| 41 | line_reached at 69 s | yes | 6/6, 9/9 | 0 | 167 |
| 42 | line_reached at 54 s | yes | 6/6, 9/9 | 0 | 394 |
| 43 | line_reached at 52 s | yes | 6/6, 9/9 | 0 | 390 |
| 44 | line_reached at 55 s | yes | 6/6, 9/9 | 1 | 399 |
| 45 | line_reached at 62 s | yes | 6/6, 9/9 | 1 | 413 |
| 46 | line_reached at 56 s | yes | 6/6, 9/9 | 0 | 400 |
| 47 | line_reached at 91 s | yes | 6/6, 9/9 | 1 | 473 |
| 48 | line_reached at 53 s | yes | 6/6, 9/9 | 0 | 130 |
| 49 | line_reached at 56 s | yes | 6/6, 9/9 | 0 | 137 |
| 50 | line_reached at 58 s | yes | 6/6, 9/9 | 1 | 403 |

- **10 of 10 pass** by the Stage 3 driver's rule: in each run the controller got the line's own path
  (2 received plans each).
- **Grids and S57Layer.** Every costmap got every grid in every run, and S57Layer became current each
  time.
  - There were no pruned or lost `get_datasets` replies and no "not ready" client.
  - There was no 0-pose abort and no "past the end" log.
- **Bringup.** Every run was up in 12 to 13 s, with no stall.
- **The RMW warning.** `ben_core_launch.py` logged no warning in any run: the scripts set Cyclone.
- **Startup planner 307, 4 of 10** (runs 44, 45, 47, 50). The mechanism is the same as in the series.
  - The last global grid lands 4 to 5.5 s after the mission is sent (`grid_times.txt`).
  - The first plan attempt times out once, the retry plans, and the line is followed.
  - `analyze.py` labels these rows `A`. None of them is missing a grid.
- **NavigatorMutex:** 4 lines per run. Recorded only, per the owner.
- **Other errors before teardown,** each the same in every run:
  - one "IsPathValid ... Received empty path";
  - one "Missing [input_waypoint_statuses] port";
  - chart_datum's missing VDatum directory;
  - in runs 44, 47, 48 and 49, "Failed to get result for follow_path in node halt" once. It comes
    after "navigator done", when the finished line's follow_path is halted.
- **LAN traffic.** Cyclone joined 239.255.0.1 on `enp128s31f6`, the host's LAN interface.
  - During each run that interface sent 130 to 473 MB. The same interface sent 0.17 MB in 80 s idle,
    right after the series.
  - So the sim's data goes onto the LAN, which includes the chart grids. It does not stay on loopback,
    as rmw_zenoh's localhost router kept it.
  - Hosts on the LAN using the same `ROS_DOMAIN_ID` see the sim.
- **Cleanup.** After each run no domain was held, no rmw_zenohd ran, and 7447 was free.
