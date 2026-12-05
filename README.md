# ben_project11

Launch files and configuration for BEN, the Bathymetric Explorer and Navigator.

## Running the ben sim (Rolling)

The standalone sim runs on `rmw_cyclonedds_cpp`, local to this machine: Cyclone
uses only the loopback interface, so nothing goes out on the LAN and no other
host sees the sim. From a shell with the Rolling chain sourced:

```bash
ros2 run ben_project11 start_ben_sim.bash [launch arguments]
```

The script sets `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` and a
`CYCLONEDDS_URI`, replacing an inherited one and naming it. The URI sets two
things:

- `<NetworkInterface name="lo" multicast="true"/>` keeps Cyclone on loopback.
  Linux delivers multicast on `lo`, but Cyclone uses it there only when told to.
- `<ParticipantIndex>none</ParticipantIndex>` lifts the cap of 32 participants
  per host that comes from the configuration `rmw_cyclonedds_cpp` generates
  (`ParticipantIndex auto`, `MaxAutoParticipantIndex 32`). The sim alone
  starts 32 processes.

The script also sets `ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET` and unsets
`ROS_STATIC_PEERS`, naming an inherited value it replaces: `rmw_cyclonedds_cpp`
applies them before the URI, and an inherited `OFF` or `LOCALHOST` breaks
discovery with it. `SUBNET` stays on loopback here, as the URI allows only `lo`.

The script then runs `ros2 launch marine_simulation simulator_launch.py` with
the arguments given. Ctrl-C stops the sim. The script's header lists the known
limits:

- `tmux kill-session` skips launch's orderly shutdown;
- two sims on one `ROS_DOMAIN_ID` on this machine see each other;
- with `net.core.rmem_max` under 8 MiB, every process logs Cyclone's
  `rmem_max` warning once. The sim works with 4 MiB.

Why not the others:

- On Fast DDS, Nav2 bringup stalls (ben_project11#35).
- On `rmw_zenoh_cpp` 0.14.2 with its default config, the chart grids (87 to
  251 MB) can be lost on a loaded machine, and the costmaps never become
  current (ben_project11#36, rolker/s57_tools#70).

Running `ros2 launch marine_simulation simulator_launch.py` directly still
works, on whatever RMW the shell has. `ben_core_launch.py` then logs a warning
unless that RMW is `rmw_cyclonedds_cpp` and `CYCLONEDDS_URI` gives the active
domain (`ROS_DOMAIN_ID`) the loopback interface `lo` and no other, as the
script's does; otherwise Cyclone's traffic goes out on the LAN. A URI given as
a file is not read and is warned about too.

## Joining the sim from other shells (CAMP, ros2 CLI, rviz)

The sim's own CAMP is started inside the launch and needs nothing. A CAMP,
`ros2` command or rviz started in another shell must run on this machine and
use the same RMW, URI and `ROS_DOMAIN_ID` as the sim. Another host cannot join
the sim. Opt that shell in with:

```bash
source "$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash"
ros2 node list    # shows the /ben/... nodes
```

The script exports `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` and the sim's
`CYCLONEDDS_URI`, so the shell's processes use loopback too and are not
refused past the participant cap. It sets the discovery range and static peers
as the start script does. It names each inherited value it replaces or drops
(an RMW other than Cyclone, a different URI, a discovery range other than
`SUBNET`, static peers), and it
stops a `ros2` daemon that may have been started under another RMW. A shell
left on Fast DDS sees nothing of the sim. Nothing goes in `~/.bashrc`: each
shell opts in.

## The real boat

The boat's launch (`is_simulator:=false`) sets no RMW and is not checked; the
boat's own start script chooses its RMW.
