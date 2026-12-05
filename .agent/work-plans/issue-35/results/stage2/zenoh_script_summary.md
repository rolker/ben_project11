## Per configuration

| config | runs | pass | fail | timeout+exited / crash | pindex | void | median s to active | stalled servers | failed node | open step (hang) | procs / rmw_procs | max gap median / max | steps slower than any base pass | map_tide-absent lines median (runs still absent after classification) | #96 sse signatures | load1 max | cpu PSI10 max | io PSI10 max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zenoh_script | 20 | 20 | 0 | 0/0 | 0 | 0 | 12.2 | - | - | - | 32 / 33 | 6.0 / 6.3 | - | 11.0 (0) | - | 1.8-19.1 | 4.0-15.8 | 0.9-5.3 |

## Step reference from all passing runs (base has fewer than 3 passes) (median / max s)

- Activating controller_server: 6.01 / 6.31
- Activating planner_server: 0.91 / 0.96
- Configuring controller_server: 0.29 / 0.43
- Activating bt_task_navigator: 0.35 / 0.36
- Configuring planner_server: 0.17 / 0.26
- Activating smoother_server: 0.25 / 0.26
- Activating behavior_server: 0.25 / 0.26
- Activating manda_coverage: 0.26 / 0.26
- Activating velocity_smoother: 0.25 / 0.26
- Activating collision_monitor: 0.25 / 0.26
- Activating waypoint_follower: 0.25 / 0.26
- Activating docking_server: 0.26 / 0.26
- Configuring bt_task_navigator: 0.08 / 0.09
- Configuring smoother_server: 0.03 / 0.08
- Configuring behavior_server: 0.05 / 0.08
- Configuring manda_coverage: 0.01 / 0.03
- Configuring collision_monitor: 0.01 / 0.02
- Configuring waypoint_follower: 0.01 / 0.02
- Configuring docking_server: 0.02 / 0.02
- Configuring velocity_smoother: 0.00 / 0.01

## Void rows


## Non-pass rows


## map_tide rule


## Per configuration, rows with the SHM-hang signature set aside

| config | runs | shm-hang rows | remaining | pass | fail | timeout+exited / crash |
|---|---|---|---|---|---|---|
| zenoh_script | 20 | 0 | 20 | 20 | 0 | 0/0 |

SHM-hang rows: 

## Build skew and aborts (every row)

| config | run | result | keyexpr_errors | sigabrt before SIGINT | sigabrt in teardown | rviz2 -6 |
|---|---|---|---|---|---|---|
| zenoh_script | 311 | pass | 0 | 0 | 2 | 1 |
| zenoh_script | 312 | pass | 0 | 0 | 1 | 1 |
| zenoh_script | 313 | pass | 0 | 0 | 0 | 1 |
| zenoh_script | 314 | pass | 0 | 0 | 1 | 1 |
| zenoh_script | 315 | pass | 0 | 0 | 3 | 1 |
| zenoh_script | 316 | pass | 0 | 0 | 3 | 1 |
| zenoh_script | 317 | pass | 0 | 0 | 1 | 1 |
| zenoh_script | 318 | pass | 0 | 0 | 1 | 1 |
| zenoh_script | 319 | pass | 0 | 0 | 1 | 1 |
| zenoh_script | 320 | pass | 0 | 0 | 2 | 1 |
| zenoh_script | 321 | pass | 0 | 0 | 1 | 1 |
| zenoh_script | 322 | pass | 0 | 0 | 0 | 1 |
| zenoh_script | 323 | pass | 0 | 0 | 2 | 1 |
| zenoh_script | 324 | pass | 0 | 0 | 1 | 1 |
| zenoh_script | 325 | pass | 0 | 0 | 2 | 1 |
| zenoh_script | 326 | pass | 0 | 0 | 1 | 1 |
| zenoh_script | 327 | pass | 0 | 0 | 3 | 1 |
| zenoh_script | 328 | pass | 0 | 0 | 0 | 1 |
| zenoh_script | 329 | pass | 0 | 0 | 1 | 1 |
| zenoh_script | 330 | pass | 0 | 0 | 1 | 1 |
