# Stage 3 acceptance on Cyclone, loopback only: 10 of 10 (ben_project11#36)

2026-12-05, 17:12 to 17:29 -05:00. ben_project11 at `507ee0b`. Checkpoint 803acbe recorded the owner's
choice, "This machine only": the sim's traffic must not leave this machine. So `start_ben_sim.bash`
and `ben_sim_env.bash` now export this URI:

    <CycloneDDS><Domain><General><Interfaces><NetworkInterface name="lo" multicast="true"/></Interfaces></General>
    <Discovery><ParticipantIndex>none</ParticipantIndex></Discovery></Domain></CycloneDDS>

`lo` has no MULTICAST flag, so Cyclone uses multicast there only when told to (`multicast="true"`).
Linux delivers it, and discovery works between this machine's processes.
- A pre-check with `ros2 topic pub` and `ros2 topic echo` on domain 97 got the message.
- In that pre-check, 239.255.0.1 was joined on `lo` only.

The driver is the same frozen copy as the Stage 4 series and the first acceptance. It was restored from
`results/stage4/` and checked against the series' sha256s. It ran with `LAUNCH=script`, so through
`ros2 run ben_project11 start_ben_sim.bash` and `ben_sim_env.bash`. The runs were 51 to 60, one after
another, on domains 81 to 90.

## Result: 10 of 10

| Run | Outcome | Followed | Grids L / G | Startup 307 | enp tx (MB) / packets |
|---|---|---|---|---|---|
| 51 | line_reached at 52 s | yes | 6/6, 9/9 | 0 | 1.6 / 5167 |
| 52 | line_reached at 52 s | yes | 6/6, 9/9 | 0 | 4.0 / 7744 |
| 53 | line_reached at 52 s | yes | 6/6, 9/9 | 0 | 4.3 / 6496 |
| 54 | line_reached at 60 s | yes | 6/6, 9/9 | 0 | 4.9 / 6479 |
| 55 | line_reached at 91 s | yes | 6/6, 9/9 | 0 | 9.7 / 10341 (115 s) |
| 56 | line_reached at 55 s | yes | 6/6, 9/9 | 0 | 4.6 / 6046 |
| 57 | line_reached at 51 s | yes (12 plans) | 6/6, 9/9 | 0 | 0.6 / 3273 |
| 58 | line_reached at 55 s | yes | 6/6, 9/9 | 0 | 1.2 / 4854 |
| 59 | line_reached at 56 s | yes | 6/6, 9/9 | 0 | 0.9 / 4257 |
| 60 | line_reached at 62 s | yes | 6/6, 9/9 | 1 (recovered) | 0.8 / 4480 |

- **Every run passed.** Every grid arrived, and every line was followed.
  - There were no pruned or lost `get_datasets` replies, no "not ready" client, no 0-pose abort and no
    "past the end" log.
  - Every run was up in 12 to 13 s, and no run logged the RMW warning.
- **Startup 307: 1 of 10**, against 4 of 10 on the LAN interface. On loopback the global grids land
  sooner (`grid_times.txt`: the last one at -1.6 to +4.0 s from the mission).
- **NavigatorMutex:** 4 lines per run. Recorded only.
- **Other errors before teardown** are the same as in the first acceptance:
  - IsPathValid with an empty path, 1 per run;
  - the missing waypoint-statuses port, 1 per run;
  - VDatum, 1 per run;
  - "Failed to get result for follow_path in node halt", after "navigator done", in 4 runs.
- **One new line:** in run 56 CAMP logged "Error in destruction of rcl subscription handle: Failed to
  unregister type, hash not present in map" (rcl `node_type_cache.c:226`). It came in mid-run and
  changed nothing. It is CAMP's own subscription teardown, recorded only, for the owner's CAMP
  topic-discovery review.

## Nothing of the sim leaves the machine

The counters are the same as before: `/sys/class/net/enp128s31f6/statistics`.

- **Before (`acceptance/`, the default interface):** 130 to 473 MB per run.
- **Now:** 0.6 to 9.7 MB per run. Idle, with no sim, it was 0.68 MB in the 80 s before the series and
  0.81 MB in the 80 s after.
- **Multicast:** at 30 s into every run, 239.255.0.1 was joined on `lo` and not on `enp128s31f6`
  (`maddr@30s` in `acceptance.log`).
- **Sockets** (`sockets_run52.txt`): each sim process's Cyclone transmit sockets are bound to
  127.0.0.1. A packet with a 127.0.0.1 source never goes out a non-loopback interface. The 0.0.0.0
  sockets are Cyclone's receive sockets.
- **What the remaining enp traffic is** (`tcp_by_process_run55.txt`, from `../tcp_attr.py`):
  - During run 55, `ss -tinp` was sampled every second, and the growth of `bytes_sent` was summed for
    each process over its connections to non-loopback peers.
  - Nearly all of it was other processes on this machine: `agy` sent 3.95 MB, `claude` 0.02 MB and
    unnamed sockets 0.04 MB. That is 4.0 MB of the 5.0 MB enp sent in the same 75 s.
  - No sim process had a non-loopback TCP connection, and the sim's UDP is bound to loopback.
  - The run-to-run spread (0.6 to 9.7 MB) follows that other activity. The last four runs were at the
    idle level.
- **Limit of this check:** a packet capture was not possible without root (no tcpdump capability,
  sudo needs a password). The evidence is the per-interface counters, the multicast membership, the
  socket bindings and the TCP attribution.

## Cleanup

- After each run no domain was held, no rmw_zenohd ran, and 7447 was free.
- The pre-check's `ros2 topic pub` was stopped, and domain 97 is free.
