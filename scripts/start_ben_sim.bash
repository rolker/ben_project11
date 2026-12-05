#!/usr/bin/env bash
# Start the ben standalone sim on rmw_cyclonedds_cpp.
#
#   ros2 run ben_project11 start_ben_sim.bash [launch arguments]
#
# Run it from a shell with the Rolling chain sourced. It:
#   1. checks that rmw_cyclonedds_cpp and marine_simulation are installed
#      (exit 2);
#   2. exports RMW_IMPLEMENTATION=rmw_cyclonedds_cpp,
#      CYCLONEDDS_URI=$BEN_SIM_CYCLONEDDS_URI (below) and
#      ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET, and unsets ROS_STATIC_PEERS,
#      naming each inherited value it replaces or drops;
#   3. prints the domain and the line other shells source to join;
#   4. runs `ros2 launch marine_simulation simulator_launch.py "$@"` in the
#      background, forwards INT and TERM to it, and HUP as TERM (launch has
#      no SIGHUP handler), and exits with its status. A signal that arrives
#      before the launch starts ends the script (130, 143, 129); one that
#      arrives while it is being started is forwarded as TERM.
#
# Why Cyclone: on Fast DDS Nav2 bringup stalls (ben_project11#35); on
# rmw_zenoh 0.14.2's default config the chart grids (87 to 251 MB) are lost
# when the machine is loaded, and the costmaps never become current
# (ben_project11#36, rolker/s57_tools#70). On Cyclone every grid arrived in
# every run of #36.
#
# The configuration (BEN_SIM_CYCLONEDDS_URI):
# - <NetworkInterface name="lo" multicast="true"/>: the sim is local to
#   this machine. Cyclone uses only the loopback interface, so nothing,
#   the chart grids included, goes out on the LAN, and no other host sees
#   the sim (owner's decision, ben_project11#36). Linux delivers multicast
#   on lo, but lo has no MULTICAST flag, so Cyclone must be told to use it;
#   discovery then works by multicast between this machine's processes.
#   CAMP, rviz and the ros2 CLI must run on this machine too.
# - <ParticipantIndex>none</ParticipantIndex>: the configuration
#   rmw_cyclonedds_cpp generates (ParticipantIndex auto,
#   MaxAutoParticipantIndex 32) caps a host at 32 participants per domain;
#   the sim starts 32 processes, and a joining CAMP or ros2 CLI passes the
#   cap ("Failed to find a free participant index"). none lifts it
#   (rmw_cyclonedds#458).
# Two sims on one ROS_DOMAIN_ID on this machine see each other.
#
# Discovery range: rmw_cyclonedds_cpp turns ROS_AUTOMATIC_DISCOVERY_RANGE and
# ROS_STATIC_PEERS into configuration it applies before CYCLONEDDS_URI. An
# inherited OFF gives every process its own discovery tag, so no node finds
# another; LOCALHOST turns multicast off, and with ParticipantIndex none
# unicast discovery finds nothing; static peers add unicast peers. So the
# script sets SUBNET, which the acceptance ran with (the default when unset),
# and drops static peers. SUBNET does not reach the LAN here: the URI
# limits Cyclone to lo.
#
# Running `ros2 launch marine_simulation simulator_launch.py` directly is the
# opt-out: whatever RMW the shell has (Fast DDS by default, where Nav2
# bringup stalls). ben_core_launch.py warns when the sim is not on Cyclone,
# or is on Cyclone without a CYCLONEDDS_URI naming lo (it then goes out on
# the LAN).
#
# Other shells (a separately started CAMP, ros2 CLI, rviz) join the sim with
#   source "$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash"
# and the same ROS_DOMAIN_ID. A shell left on Fast DDS sees nothing.
#
# Known limits:
# - tmux kill-session (or closing the terminal) hangs up the pty: the kernel
#   sends SIGHUP to the whole foreground process group, so launch and its
#   nodes die at once, without launch's orderly shutdown, before the TERM this
#   script forwards arrives.
# - The launch runs as a background job, so its stdin is /dev/null. Nothing
#   in the sim reads stdin.
# - Ctrl-C reaches launch twice: the terminal sends INT to the whole
#   foreground process group, launch included, and this script forwards its
#   own. Launch logs "user interrupted with ctrl-c (SIGINT) again, ignoring..."
#   and shuts down once. Harmless; bash cannot tell a terminal INT from a
#   kill -INT, and moving launch out of the terminal's process group would
#   change how a hangup reaches it.
# - Cyclone logs "system rmem_max (...) is lower than the recommended
#   minimum" once per process when net.core.rmem_max is under 8 MiB. The
#   grids arrived with 4 MiB; raising it is the host owner's choice.

set -u

ME=start_ben_sim
RMW=rmw_cyclonedds_cpp
# Keep in step with ben_sim_env.bash.
BEN_SIM_CYCLONEDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="lo" multicast="true"/></Interfaces></General><Discovery><ParticipantIndex>none</ParticipantIndex></Discovery></Domain></CycloneDDS>'

say() { echo "$ME: $*"; }
err() { echo "$ME: $*" >&2; }

# Signals: before the launch starts, end the script; while it is being
# started, hold the signal and forward it as TERM once its pid is known;
# after, forward it. A held signal goes as TERM because the job may not yet
# have run its `trap - INT QUIT` (below): INT would still be ignored there
# and lost, TERM is not. Installed before the first command, so a signal
# during the checks below ends the script with these statuses too, and no
# signal finds the default disposition.
launch_pid=""
launching=""
pending=""
on_signal() {   # $1: the signal to forward; $2: the exit status before the launch
  if [ -n "$launch_pid" ]; then
    kill "-$1" "$launch_pid" 2>/dev/null
  elif [ -n "$launching" ]; then
    pending=TERM
  else
    exit "$2"
  fi
}
trap 'on_signal INT 130' INT
trap 'on_signal TERM 143' TERM
trap 'on_signal TERM 129' HUP

# 1. Required packages
for package in "$RMW" marine_simulation; do
  if ! ros2 pkg prefix "$package" >/dev/null 2>&1; then
    err "package $package not found: source the Rolling chain (and install ros-\$ROS_DISTRO-rmw-cyclonedds-cpp)"
    exit 2
  fi
done

# 2. RMW and Cyclone configuration
previous_rmw=${RMW_IMPLEMENTATION:-}
export RMW_IMPLEMENTATION=$RMW
if [ -n "$previous_rmw" ] && [ "$previous_rmw" != "$RMW" ]; then
  say "RMW_IMPLEMENTATION=$RMW (was $previous_rmw)"
else
  say "RMW_IMPLEMENTATION=$RMW"
fi
if [ -n "${CYCLONEDDS_URI+x}" ] && [ "$CYCLONEDDS_URI" != "$BEN_SIM_CYCLONEDDS_URI" ]; then
  err "replacing inherited CYCLONEDDS_URI=$CYCLONEDDS_URI"
fi
export CYCLONEDDS_URI="$BEN_SIM_CYCLONEDDS_URI"
# Discovery range and static peers (see the header). Keep in step with
# ben_sim_env.bash.
if [ -n "${ROS_AUTOMATIC_DISCOVERY_RANGE:-}" ] && [ "$ROS_AUTOMATIC_DISCOVERY_RANGE" != SUBNET ]; then
  err "replacing inherited ROS_AUTOMATIC_DISCOVERY_RANGE=$ROS_AUTOMATIC_DISCOVERY_RANGE"
fi
export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET
if [ -n "${ROS_STATIC_PEERS:-}" ]; then
  err "unsetting inherited ROS_STATIC_PEERS=$ROS_STATIC_PEERS"
fi
unset ROS_STATIC_PEERS

# 3. Domain, and how other shells join
say "ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0 (unset)}"
say "other shells join with: source \"$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash\""

# 4. The sim, in the background, with signals forwarded (see on_signal).
# A non-interactive bash starts `&` jobs with INT and QUIT ignored, and an
# ignored signal stays ignored across exec: `trap -` restores them, so the
# launch's nodes inherit them and rclpy nodes get their KeyboardInterrupt on
# shutdown.
launching=1
( trap - INT QUIT; exec ros2 launch marine_simulation simulator_launch.py "$@" ) &
launch_pid=$!
[ -n "$pending" ] && kill "-$pending" "$launch_pid" 2>/dev/null

status=0
while :; do
  wait "$launch_pid"
  status=$?
  # A trapped signal makes wait return early (status above 128).
  if [ "$status" -gt 128 ] && kill -0 "$launch_pid" 2>/dev/null; then
    continue
  fi
  if [ "$status" -gt 128 ]; then
    # It exited around the signal: collect its own status if not yet collected.
    wait "$launch_pid" 2>/dev/null
    second=$?
    [ "$second" -ne 127 ] && status=$second
  fi
  break
done
exit "$status"
