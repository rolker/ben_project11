## Per configuration

| config | runs | pass | fail | timeout+exited / crash | pindex | void | median s to active | stalled servers | failed node | open step (hang) | procs / rmw_procs | max gap median / max | steps slower than any base pass | map_tide-absent lines median (runs still absent after classification) | #96 sse signatures | load1 max | cpu PSI10 max | io PSI10 max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 10 | 0 | 1 | 0/9 | 0 | 0 | - | "hover" action server not available x8; "follow_path" action server not available x1 | controller_server x1 | Activating bt_task_navigator 15.1; Activating bt_task_navigator 3.7; Activating bt_task_navigator 3.7; Activating bt_task_navigator 17.9; Activating bt_task_navigator 3.4; Activating bt_task_navigator 3.9; Activating bt_task_navigator 32.3; Activating bt_task_navigator 3.5; Activating bt_task_navigator 3.5 | 32 / 31/32 | 4.6 / 60.0 | Activating controller_server x1; Activating planner_server x1 | 8.0 (0) | state x1 | 2.6-18.7 | 6.0-9.6 | 0.8-5.0 |
| compose | 10 | 10 | 0 | 0/0 | 0 | 0 | 11.2 | - | - | - | 23 / 24 | 6.1 / 7.1 | - | 11.0 (0) | - | 2.1-14.7 | 4.0-6.7 | 0.4-5.2 |
| compose_localhost | 10 | 10 | 0 | 0/0 | 0 | 0 | 11.2 | - | - | - | 23 / 24 | 6.0 / 8.4 | - | 11.0 (0) | - | 1.4-11.0 | 4.0-6.9 | 0.8-4.3 |
| dserver | 10 | 4 | 0 | 0/6 | 0 | 0 | 50.4 | "hover" action server not available x5; "compute_sonar_coverage_path" action server not available x1 | - | Activating bt_task_navigator 3.3; Activating bt_task_navigator 4.1; Activating bt_task_navigator 3.6; Activating bt_task_navigator 13.3; Activating bt_task_navigator 3.2; Activating bt_task_navigator 22.1 | 32 / 31/32 | 6.6 / 44.1 | Activating planner_server x1 | 12.0 (0) | - | 1.9-11.5 | 4.5-5.9 | 1.1-4.7 |
| cyclone | 10 | 10 | 0 | 0/0 | 0 | 0 | 11.2 | - | - | - | 32 / 33 | 5.8 / 6.0 | - | 11.0 (0) | - | 2.4-13.3 | 4.1-6.9 | 0.8-3.0 |
| zenoh | 10 | 10 | 0 | 0/0 | 0 | 0 | 11.2 | - | - | - | 32 / 33 | 6.2 / 6.5 | - | 11.5 (0) | - | 2.9-13.6 | 4.1-6.0 | 0.6-5.9 |

## Step reference from all passing runs (base has fewer than 3 passes) (median / max s)

- Activating controller_server: 6.01 / 44.08
- Activating planner_server: 0.91 / 0.97
- Activating bt_task_navigator: 0.45 / 0.57
- Configuring controller_server: 0.20 / 0.37
- Activating waypoint_follower: 0.26 / 0.36
- Configuring smoother_server: 0.02 / 0.31
- Activating docking_server: 0.27 / 0.31
- Configuring planner_server: 0.15 / 0.30
- Activating velocity_smoother: 0.26 / 0.29
- Activating behavior_server: 0.26 / 0.27
- Activating manda_coverage: 0.26 / 0.27
- Activating collision_monitor: 0.26 / 0.27
- Activating smoother_server: 0.26 / 0.26
- Configuring bt_task_navigator: 0.08 / 0.17
- Configuring docking_server: 0.02 / 0.11
- Configuring behavior_server: 0.05 / 0.08
- Configuring waypoint_follower: 0.02 / 0.07
- Configuring manda_coverage: 0.01 / 0.02
- Configuring collision_monitor: 0.02 / 0.02
- Configuring velocity_smoother: 0.00 / 0.01

## Void rows


## Non-pass rows

- base run 1: fail at 64s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=state=inactive [2]; load1=11.28 cpu=9.62
- dserver run 4: crash at 14s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.3; slow=-; map_tide_absent=8 after=0; sse=active; load1=7.36 cpu=5.72
- dserver run 9: crash at 15s; stall="compute_sonar_coverage_path" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 4.1; slow=-; map_tide_absent=9 after=0; sse=active; load1=7.08 cpu=5.64
- base run 12: crash at 24s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 15.1; slow=-; map_tide_absent=8 after=0; sse=active; load1=8.31 cpu=6.90
- dserver run 14: crash at 15s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.6; slow=-; map_tide_absent=10 after=0; sse=active; load1=4.89 cpu=5.11
- base run 17: crash at 13s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.7; slow=-; map_tide_absent=8 after=0; sse=active; load1=4.07 cpu=8.39
- base run 22: crash at 14s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.7; slow=-; map_tide_absent=10 after=0; sse=active; load1=7.93 cpu=5.95
- base run 27: crash at 28s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 17.9; slow=-; map_tide_absent=9 after=0; sse=active; load1=9.66 cpu=7.92
- dserver run 30: crash at 25s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 13.3; slow=-; map_tide_absent=9 after=0; sse=active; load1=7.55 cpu=5.61
- base run 32: crash at 13s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.4; slow=-; map_tide_absent=8 after=0; sse=active; load1=4.99 cpu=8.71
- base run 37: crash at 16s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.9; slow=-; map_tide_absent=14 after=0; sse=active; load1=4.94 cpu=6.05
- dserver run 40: crash at 14s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.2; slow=Activating planner_server 1.0; map_tide_absent=9 after=0; sse=active; load1=2.98 cpu=5.91
- dserver run 45: crash at 35s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 22.1; slow=-; map_tide_absent=14 after=0; sse=active; load1=1.95 cpu=4.47
- base run 48: crash at 45s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 32.3; slow=Activating planner_server 4.0; map_tide_absent=8 after=0; sse=active; load1=2.63 cpu=6.59
- base run 53: crash at 13s; stall="follow_path" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.5; slow=-; map_tide_absent=8 after=0; sse=active; load1=8.65 cpu=7.08
- base run 58: crash at 13s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.5; slow=-; map_tide_absent=8 after=0; sse=active; load1=18.71 cpu=7.90

## map_tide rule

- base run 1 fail: map_tide_absent=121 after=0 sse=state=inactive [2]

## Per configuration, rows with the SHM-hang signature set aside

| config | runs | shm-hang rows | remaining | pass | fail | timeout+exited / crash |
|---|---|---|---|---|---|---|
| base | 10 | 0 | 10 | 0 | 1 | 0/9 |
| compose | 10 | 0 | 10 | 10 | 0 | 0/0 |
| compose_localhost | 10 | 0 | 10 | 10 | 0 | 0/0 |
| dserver | 10 | 0 | 10 | 4 | 0 | 0/6 |
| cyclone | 10 | 0 | 10 | 10 | 0 | 0/0 |
| zenoh | 10 | 0 | 10 | 10 | 0 | 0/0 |

SHM-hang rows: 
