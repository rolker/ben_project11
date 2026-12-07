# ben_project11

Launch files and configuration for BEN, the Bathymetric Explorer and Navigator.

## Running the ben sim (Rolling)

The standalone sim is started by marine_simulation's script, which runs it on
`rmw_cyclonedds_cpp` with a loopback-only `CYCLONEDDS_URI`, local to this
machine. From a shell with the Rolling chain sourced:

```bash
ros2 run marine_simulation simulator.bash [launch arguments]
```

A CAMP, `ros2` command or rviz started in another shell on this machine joins
the sim with the same `ROS_DOMAIN_ID` (`simulator.bash` prints the domain;
`simulator_env.bash` does not set it) and sources:

```bash
source "$(ros2 pkg prefix marine_simulation)/lib/marine_simulation/simulator_env.bash"
```

marine_simulation's README describes both scripts; the header of its
`scripts/simulator.bash` gives their known limits
(rolker/unh_marine_simulation#133).

Why not other RMWs:

- On Fast DDS, Nav2 bringup stalls (ben_project11#35).
- On `rmw_zenoh_cpp` 0.14.2 with its default config, the chart grids (87 to
  251 MB) can be lost on a loaded machine, and the costmaps never become
  current (ben_project11#36, rolker/s57_tools#70).

Running `ros2 launch marine_simulation simulator_launch.py` directly still
works, on whatever RMW the shell has. `ben_core_launch.py` then logs a warning
unless that RMW is `rmw_cyclonedds_cpp` and `CYCLONEDDS_URI` gives the active
domain (`ROS_DOMAIN_ID`) the loopback interface `lo` and no other, as
`simulator.bash`'s does; otherwise Cyclone's traffic goes out on the LAN. A URI
given as a file is not read and is warned about too.

## The real boat

The boat's launch (`is_simulator:=false`) sets no RMW and is not checked; the
boat's own start script chooses its RMW.
