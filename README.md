# ben_project11

Launch files and configuration for BEN, the Bathymetric Explorer and Navigator.

## Running the ben sim (Rolling)

The standalone sim runs on `rmw_zenoh_cpp` with a Zenoh router, as the field
boat does. From a shell with the Rolling chain sourced:

```bash
ros2 run ben_project11 start_ben_sim.bash [launch arguments]
```

The script sets `RMW_IMPLEMENTATION=rmw_zenoh_cpp` and starts the router
(`rmw_zenohd` on TCP port 7447), or reuses the one already listening there. It
then runs `ros2 launch marine_simulation simulator_launch.py` with the
arguments given. Ctrl-C stops the sim and a router the script started. A
router it reused is left running. The script's header lists the known limits:
- a `kill -9` of the script leaves its router running (`pkill -INT -x rmw_zenohd` stops it);
- `tmux kill-session` skips launch's orderly shutdown;
- one router serves every domain on the host.

Running `ros2 launch marine_simulation simulator_launch.py` directly still
works, on Fast DDS. There Nav2 bringup stalls (ben_project11#35), and
`ben_core_launch.py` logs a warning saying so.

## Joining the sim from other shells (CAMP, ros2 CLI, rviz)

The sim's own CAMP is started inside the launch and needs nothing. A CAMP,
`ros2` command or rviz started in another shell must use the same RMW and the
same `ROS_DOMAIN_ID` as the sim. Opt that shell in with:

```bash
source "$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash"
ros2 node list    # shows the /ben/... nodes
```

The script exports `RMW_IMPLEMENTATION=rmw_zenoh_cpp`, unsets any inherited
`ZENOH_CONFIG_OVERRIDE`, `ZENOH_SESSION_CONFIG_URI` and
`ZENOH_ROUTER_CONFIG_URI` (naming each), and stops a `ros2` daemon that may
have been started under another RMW. The default Zenoh session config, which
the sim uses too, connects to the router at `tcp/localhost:7447`. A shell left on
Fast DDS sees nothing of the sim. Nothing goes in `~/.bashrc`: each shell opts
in. CAMP on another host is not covered.

## The real boat

The boat's launch (`is_simulator:=false`) sets no RMW and is not checked; the
boat's own start script chooses its RMW.
