# Join the ben sim from another shell: source this file, do not run it.
#
#   source "$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash"
#
# The ben sim started by start_ben_sim.bash runs on rmw_zenoh_cpp with a
# router on tcp/localhost:7447. A shell that starts CAMP, the ros2 CLI or
# rviz separately must use the same RMW and the same ROS_DOMAIN_ID as the
# sim; a shell left on Fast DDS sees nothing. This file:
#   - exports RMW_IMPLEMENTATION=rmw_zenoh_cpp;
#   - unsets inherited ZENOH_CONFIG_OVERRIDE, ZENOH_SESSION_CONFIG_URI and
#     ZENOH_ROUTER_CONFIG_URI, naming each, as start_ben_sim.bash does: the
#     default session config is what connects to the sim's router;
#   - stops the ros2 daemon, so a daemon started under another RMW does not
#     answer `ros2 node list` and friends.
# Nothing is added to ~/.bashrc: each shell opts in.

if ! (return 0 2>/dev/null); then
  echo "ben_sim_env.bash: source this file, do not run it:" >&2
  echo "  source \"$0\"" >&2
  exit 1
fi

export RMW_IMPLEMENTATION=rmw_zenoh_cpp
for __ben_sim_variable in ZENOH_CONFIG_OVERRIDE ZENOH_SESSION_CONFIG_URI ZENOH_ROUTER_CONFIG_URI; do
  if [ -n "${!__ben_sim_variable+x}" ]; then
    echo "ben_sim_env: unsetting inherited $__ben_sim_variable=${!__ben_sim_variable}" >&2
    unset "$__ben_sim_variable"
  fi
done
unset __ben_sim_variable
ros2 daemon stop >/dev/null 2>&1 || true
echo "ben_sim_env: RMW_IMPLEMENTATION=rmw_zenoh_cpp, ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0 (unset)}"
