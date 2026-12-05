# Stage 2 verification: mode B fix (ben_project11#36)

2026-12-05, 06:54 to 07:06 -05:00. ben_project11 at `7777499` sets
`general_goal_checker.path_length_tolerance: 4.5` in `config/nav2_params.yaml`. The driver is the
Stage 3 driver from `results/stage3/`, run from a frozen copy. Its `line_reached` now also requires
that the line was followed: the controller got the line's own path, or the line task finished
without failing.

The 5 runs were 21 to 25, one after another on domains 81 to 85. After every run no domain was
held and no router was left; each run's script started and stopped its own router on 7447. The
data is in `runs.csv`, with log lines in `excerpts/`.

| Run | Outcome | Mode | Evidence |
|---|---|---|---|
| 21 | timeout (420 s) | A variant | planner 307 "Costmap timed out" twice, though both costmaps got all their grids, with 3 local `get_datasets` requests pruned. Then run_tasks ended with code 0, and the line was not marked failed. No controller goal was ever sent, and the boat drifted 410 m. |
| 22 | failed at 30 s | A | US2EC04M never reached either costmap; planner 307 four times |
| 23 | failed at 30 s | A | US2EC04M lost (and the late joiner US5PSMCD); planner 307 four times |
| 24 | **line_reached** at 51 s, followed | pass | "Reached the goal!" on the approach, then the line's own path was sent (2 received plans) |
| 25 | **line_reached** at 55 s, followed | pass | same as 24 |

- **Mode B did not appear.**
  - No run logged "past the end of the path" or a 0-pose abort.
  - Every run that got a plan reached the approach goal and was sent the line's path.
  - The two passes took 51 and 55 s, against 146 to 197 s for the coasting failures in Stage 1.
- **Mode A appeared in 3 of 5 runs.** It is counted separately and waits for rolker/s57_tools#70.
  - Run 21 is a variant: the global costmap was not current even with all 9 grids received, and the
    local costmap lost 3 `get_datasets` replies.
  - The navigator then ended the goal without marking the line failed, and the boat was left
    drifting. This is worth handing to #70's drive as one more A sample.
- **NavigatorMutex:** 4 lines per run, 2 in run 21. Recorded only, per the owner.
