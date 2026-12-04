## Per configuration

| config | runs | pass | fail | timeout+exited / crash | pindex | void | median s to active | stalled servers | failed node | open step (hang) | procs / rmw_procs | max gap median / max | steps slower than any base pass | map_tide-absent lines median (runs still absent after classification) | #96 sse signatures | load1 max | cpu PSI10 max | io PSI10 max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| compose | 20 | 6 | 14 | 0/0 | 0 | 0 | 11.2 | - | controller_server x14 | - | 23 / 23/24 | 60.0 / 60.0 | Activating controller_server x14 | 121.0 (0) | state x1 | 0.4-18.4 | 3.4-13.6 | 0.0-6.8 |
| compose_localhost | 20 | 5 | 15 | 0/0 | 0 | 0 | 11.2 | - | controller_server x15 | - | 23 / 23/24 | 60.0 / 60.0 | Activating controller_server x15 | 121.0 (0) | - | 1.0-11.0 | 3.0-19.3 | 0.0-6.5 |
| cyclone | 20 | 20 | 0 | 0/0 | 0 | 0 | 11.2 | - | - | - | 32 / 33 | 6.0 / 6.3 | - | 11.0 (0) | - | 1.8-14.1 | 3.7-26.8 | 0.3-3.3 |
| zenoh | 20 | 20 | 0 | 0/0 | 0 | 0 | 11.2 | - | - | - | 32 / 33 | 5.8 / 6.5 | - | 11.0 (0) | - | 0.7-13.6 | 3.5-11.7 | 0.6-6.2 |
| base | 20 | 0 | 1 | 15/4 | 0 | 0 | - | "hover" action server not available x2; "follow_path" action server not available x2 | controller_server x1 | Activating bt_task_navigator 19.9; Activating bt_task_navigator 3.2; Activating bt_task_navigator 3.5; Activating bt_task_navigator 3.6 | 32 / 31/32/33 | 0.0 / 60.0 | Activating controller_server x1 | 0.0 (0) | state x16 | 1.4-21.2 | 3.3-26.2 | 0.1-10.0 |

## Step reference from all passing runs (base has fewer than 3 passes) (median / max s)

- Activating controller_server: 6.01 / 6.51
- Activating planner_server: 0.91 / 1.96
- Activating bt_task_navigator: 0.43 / 0.60
- Configuring controller_server: 0.29 / 0.51
- Activating waypoint_follower: 0.25 / 0.37
- Configuring planner_server: 0.16 / 0.31
- Activating docking_server: 0.26 / 0.28
- Activating manda_coverage: 0.26 / 0.27
- Activating collision_monitor: 0.25 / 0.27
- Activating smoother_server: 0.25 / 0.26
- Activating behavior_server: 0.25 / 0.26
- Activating velocity_smoother: 0.25 / 0.26
- Configuring bt_task_navigator: 0.08 / 0.10
- Configuring smoother_server: 0.02 / 0.08
- Configuring behavior_server: 0.05 / 0.08
- Configuring waypoint_follower: 0.02 / 0.05
- Configuring docking_server: 0.02 / 0.05
- Configuring manda_coverage: 0.01 / 0.02
- Configuring collision_monitor: 0.01 / 0.02
- Configuring velocity_smoother: 0.00 / 0.01

## Void rows


## Non-pass rows

- base run 105: crash at 30s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 19.9; slow=-; map_tide_absent=8 after=0; sse=active; load1=12.40 cpu=7.35
- base run 109: crash at 13s; stall="follow_path" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.2; slow=-; map_tide_absent=9 after=0; sse=active; load1=3.67 cpu=6.25
- base run 113: crash at 13s; stall="follow_path" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.5; slow=-; map_tide_absent=8 after=0; sse=active; load1=2.37 cpu=6.88
- base run 117: crash at 13s; stall="hover" action server not available;; failed_node=-; died=bt_navigator -6; open=Activating bt_task_navigator 3.6; slow=-; map_tide_absent=8 after=0; sse=active; load1=9.79 cpu=7.02
- base run 121: fail at 63s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=state=inactive [2]; load1=7.98 cpu=8.27
- compose_localhost run 127: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=2.78 cpu=3.68
- base run 130: timeout at 180s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=7.74 cpu=3.83
- compose_localhost run 131: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=1.12 cpu=3.26
- base run 134: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=1.44 cpu=3.47
- compose run 135: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=0.91 cpu=3.79
- base run 138: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=2.87 cpu=3.82
- compose run 139: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=2.89 cpu=4.38
- compose_localhost run 140: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=2.13 cpu=4.13
- base run 142: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=11.97 cpu=4.00
- compose run 143: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=2.62 cpu=3.49
- compose_localhost run 144: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=3.95 cpu=3.26
- base run 146: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=3.38 cpu=4.19
- compose run 147: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=0.62 cpu=3.81
- compose_localhost run 148: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=0.99 cpu=3.82
- compose run 151: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=2.47 cpu=4.53
- compose_localhost run 152: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=6.73 cpu=3.82
- base run 155: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=4.31 cpu=4.64
- compose_localhost run 156: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=2.61 cpu=3.78
- base run 159: timeout at 180s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=4.42 cpu=4.49
- compose run 160: fail at 63s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=6.05 cpu=4.41
- base run 163: timeout at 180s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=4.76 cpu=3.66
- compose run 164: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=0.44 cpu=3.39
- compose_localhost run 165: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=1.82 cpu=3.41
- base run 167: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=2.63 cpu=3.26
- compose run 168: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=3.58 cpu=4.18
- compose_localhost run 169: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=5.02 cpu=3.91
- base run 171: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=5.05 cpu=4.83
- compose run 172: fail at 63s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=6.67 cpu=4.47
- compose_localhost run 173: fail at 63s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=5.41 cpu=4.23
- compose run 176: fail at 63s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=18.39 cpu=7.69
- compose_localhost run 177: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=6.50 cpu=3.35
- base run 180: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=6.83 cpu=3.57
- compose_localhost run 181: fail at 63s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=11.04 cpu=4.95
- base run 184: timeout at 180s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=10.54 cpu=4.58
- compose run 185: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=6.76 cpu=4.68
- base run 188: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=21.22 cpu=5.46
- compose run 189: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=8.68 cpu=9.08
- compose_localhost run 190: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=5.08 cpu=11.41
- base run 192: timeout at 180s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=3.44 cpu=26.24
- compose run 193: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=3.33 cpu=3.81
- compose_localhost run 194: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=2.39 cpu=3.00
- base run 196: timeout at 181s; stall=-; failed_node=-; died=-; open=-; slow=-; map_tide_absent=0 after=0; sse=state=no_reply; load1=9.54 cpu=19.63
- compose run 197: fail at 63s; stall=-; failed_node=controller_server;; died=manda_coverage_action_server -2; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=state=no_reply; load1=12.14 cpu=13.55
- compose_localhost run 198: fail at 62s; stall=-; failed_node=controller_server;; died=-; open=-; slow=Activating controller_server 60.0; map_tide_absent=121 after=0; sse=active; load1=7.64 cpu=19.31

## map_tide rule

- base run 121 fail: map_tide_absent=121 after=0 sse=state=inactive [2]
- base run 130 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 134 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 138 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 142 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 146 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 155 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 159 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 163 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 167 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 171 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 180 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 184 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 188 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 192 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- base run 196 timeout: map_tide_absent=0 after=0 sse=state=no_reply
- compose run 197 fail: map_tide_absent=121 after=0 sse=state=no_reply

## Per configuration, rows with the SHM-hang signature set aside

| config | runs | shm-hang rows | remaining | pass | fail | timeout+exited / crash |
|---|---|---|---|---|---|---|
| compose | 20 | 14 | 6 | 6 | 0 | 0/0 |
| compose_localhost | 20 | 15 | 5 | 5 | 0 | 0/0 |
| cyclone | 20 | 0 | 20 | 20 | 0 | 0/0 |
| zenoh | 20 | 0 | 20 | 20 | 0 | 0/0 |
| base | 20 | 15 | 5 | 0 | 1 | 0/4 |

SHM-hang rows: compose_localhost 127 (fail), base 130 (timeout), compose_localhost 131 (fail), base 134 (timeout), compose 135 (fail), base 138 (timeout), compose 139 (fail), compose_localhost 140 (fail), base 142 (timeout), compose 143 (fail), compose_localhost 144 (fail), base 146 (timeout), compose 147 (fail), compose_localhost 148 (fail), compose 151 (fail), compose_localhost 152 (fail), base 155 (timeout), compose_localhost 156 (fail), base 159 (timeout), compose 160 (fail), base 163 (timeout), compose 164 (fail), compose_localhost 165 (fail), base 167 (timeout), compose 168 (fail), compose_localhost 169 (fail), base 171 (timeout), compose 172 (fail), compose_localhost 173 (fail), compose 176 (fail), compose_localhost 177 (fail), base 180 (timeout), compose_localhost 181 (fail), base 184 (timeout), compose 185 (fail), base 188 (timeout), compose 189 (fail), compose_localhost 190 (fail), base 192 (timeout), compose 193 (fail), compose_localhost 194 (fail), base 196 (timeout), compose 197 (fail), compose_localhost 198 (fail)
