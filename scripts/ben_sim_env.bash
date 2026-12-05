# Join the ben sim from another shell: source this file, do not run it.
#
#   source "$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash"
#
# The ben sim started by start_ben_sim.bash runs on rmw_cyclonedds_cpp, on
# this machine's loopback interface only: join it from this machine. A
# shell that starts CAMP, the ros2 CLI or rviz separately must use the same
# RMW and the same ROS_DOMAIN_ID as the sim; a shell left on Fast DDS sees
# nothing. This file:
#   - exports RMW_IMPLEMENTATION=rmw_cyclonedds_cpp;
#   - exports the sim's CYCLONEDDS_URI (loopback only, as the sim is local
#     to this machine; ParticipantIndex none, so this shell's processes are
#     not refused past Cyclone's 32-participant cap), replacing an inherited
#     one and naming it, as start_ben_sim.bash does;
#   - stops the ros2 daemon, so a daemon started under another RMW does not
#     answer `ros2 node list` and friends.
# Nothing is added to ~/.bashrc: each shell opts in.

if ! (return 0 2>/dev/null); then
  echo "ben_sim_env.bash: source this file, do not run it:" >&2
  echo "  source \"$0\"" >&2
  exit 1
fi

export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
# Keep in step with start_ben_sim.bash.
__ben_sim_uri='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="lo" multicast="true"/></Interfaces></General><Discovery><ParticipantIndex>none</ParticipantIndex></Discovery></Domain></CycloneDDS>'
if [ -n "${CYCLONEDDS_URI+x}" ] && [ "$CYCLONEDDS_URI" != "$__ben_sim_uri" ]; then
  echo "ben_sim_env: replacing inherited CYCLONEDDS_URI=$CYCLONEDDS_URI" >&2
fi
export CYCLONEDDS_URI=$__ben_sim_uri
unset __ben_sim_uri
ros2 daemon stop >/dev/null 2>&1 || true
echo "ben_sim_env: RMW_IMPLEMENTATION=rmw_cyclonedds_cpp, ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0 (unset)}"
