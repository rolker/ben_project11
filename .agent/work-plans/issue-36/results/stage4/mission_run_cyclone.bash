#!/usr/bin/env bash
# One mission run of the ben sim on rmw_cyclonedds_cpp (ben_project11#36, Stage 4).
#
#   mission_run_cyclone.bash <n> <out_dir> <domain>
#
# A copy of results/stage3/mission_run.bash (1c9005b) for Cyclone. send_line.py
# and analyze.py beside it are unchanged copies of stage3's. Differences:
#   - LAUNCH=direct (the 5-run series): the merged start_ben_sim.bash forces
#     rmw_zenoh and a router, so the sim starts with
#     `ros2 launch marine_simulation simulator_launch.py` and the env sets
#     RMW_IMPLEMENTATION=rmw_cyclonedds_cpp and CYCLONEDDS_URI
#     (ParticipantIndex none, as #35's `cyclone` configuration); the mission
#     shell sets the same two variables.
#   - LAUNCH=script (the acceptance): `ros2 run ben_project11 start_ben_sim.bash`
#     and the mission shell sources ben_sim_env.bash, both as changed for Cyclone.
#   - no controller_server wrapper (the rmw_zenoh debug logging is moot here);
#   - the domain is an argument (61-99), checked free before the launch;
#   - the router check: no rmw_zenohd is started, and 7447 is reported as it
#     was before and after; nothing is ever killed but this run's own group.
n=$1; out=$2; dom=$3
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
d="$out/run-$n"; mkdir -p "$d/ros"; cd "$d" || exit 2
CHAIN=${ROS_CHAIN:-"/opt/ros/rolling /home/roland/project11/rolling/underlay /home/roland/project11/rolling/core /home/roland/project11/rolling/platforms /home/roland/project11/rolling/sensors /home/roland/project11/rolling/simulation /home/roland/project11/rolling/ui"}
for p in $CHAIN; do if [ -f "$p/setup.bash" ]; then source "$p/setup.bash"; else source "$p/install/setup.bash"; fi; done
[ -n "${OVERLAY:-}" ] && source "$OVERLAY/local_setup.bash"
set -u
unset ROS_AUTOMATIC_DISCOVERY_RANGE ROS_DISCOVERY_SERVER ROS_SUPER_CLIENT RMW_IMPLEMENTATION ROS_LOCALHOST_ONLY ROS_DOMAIN_ID \
      CYCLONEDDS_URI ZENOH_CONFIG_OVERRIDE ZENOH_ROUTER_CONFIG_URI ZENOH_SESSION_CONFIG_URI FASTDDS_BUILTIN_TRANSPORTS ROS2_EASY_MODE
WATCH_S=${WATCH_S:-420}
LAUNCH=${LAUNCH:-direct}
URI='<CycloneDDS><Domain><Discovery><ParticipantIndex>none</ParticipantIndex></Discovery></Domain></CycloneDDS>'

[ "$dom" -ge 61 ] && [ "$dom" -le 99 ] || { echo "domain $dom out of 61-99" >&2; exit 2; }
envs=(QT_QPA_PLATFORM=offscreen "ROS_S57_ENC_ROOT=${ROS_S57_ENC_ROOT:-$HOME/data/noaa_enc/ENC_ROOT}"
      'RCUTILS_CONSOLE_OUTPUT_FORMAT=[{severity}] [{time}] [{name}]: {message}'
      "ROS_DOMAIN_ID=$dom" "ROS_LOG_DIR=$d/ros")
rmw_envs=(RMW_IMPLEMENTATION=rmw_cyclonedds_cpp "CYCLONEDDS_URI=$URI")
holders() { grep -azl "^ROS_DOMAIN_ID=$dom\$" /proc/[0-9]*/environ 2>/dev/null | sed 's#/proc/\([0-9]*\)/environ#\1#'; }
p7447() { ss -Hltnp 'sport = :7447' | grep -o 'pid=[0-9]*' | head -1; }
pre=$(holders | tr '\n' ' ')
[ -n "$pre" ] && { echo "domain $dom held before launch by: $pre" >&2; echo "domain_held" > "$d/outcome"; exit 4; }
echo "dom=$dom launch=$LAUNCH p7447_before=$(p7447) zenohd_before=$(pgrep -x rmw_zenohd | tr '\n' ' ') start=$(date -Iseconds)" > "$d/run.env"

log="$d/launch.log"
if [ "$LAUNCH" = script ]; then
  setsid env "${envs[@]}" ros2 run ben_project11 start_ben_sim.bash > "$log" 2>&1 < /dev/null & pid=$!
else
  setsid env "${envs[@]}" "${rmw_envs[@]}" ros2 launch marine_simulation simulator_launch.py > "$log" 2>&1 < /dev/null & pid=$!
fi
t0=$(date +%s); up=no
while [ $(( $(date +%s) - t0 )) -lt 240 ]; do
  grep -q "Managed nodes are active" "$log" && { up=yes; break; }
  grep -q "Aborting bringup" "$log" && break
  kill -0 "$pid" 2>/dev/null || break
  sleep 1
done
echo "up=$up after $(( $(date +%s) - t0 )) s" >> "$d/run.env"

if [ "$up" = yes ]; then
  if [ "$LAUNCH" = script ]; then
    ( export "${envs[@]}"; source "$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash"
      exec python3 "$here/send_line.py" --watch "$WATCH_S" --out "$d" --log "$log" ) > "$d/send_line.log" 2>&1
  else
    ( export "${envs[@]}" "${rmw_envs[@]}"
      exec python3 "$here/send_line.py" --watch "$WATCH_S" --out "$d" --log "$log" ) > "$d/send_line.log" 2>&1
  fi
  ( export "${envs[@]}" "${rmw_envs[@]}"; ros2 daemon stop ) >/dev/null 2>&1   # a CLI call may have started one
fi

# teardown: INT to the group, bounded wait, then KILL the group
kill -INT -- "-$pid" 2>/dev/null
for _ in $(seq 60); do kill -0 -- "-$pid" 2>/dev/null || break; sleep 1; done
kill -0 -- "-$pid" 2>/dev/null && { echo "teardown: KILL after 60 s" >> "$d/run.env"; kill -KILL -- "-$pid" 2>/dev/null; }
sleep 2
left=$(holders | tr '\n' ' ')
router=clean
[ -n "$(pgrep -x rmw_zenohd)" ] && router="zenohd present: $(pgrep -x rmw_zenohd | tr '\n' ' ')"
echo "after: holders='${left}' router='$router' p7447_after=$(p7447) end=$(date -Iseconds)" >> "$d/run.env"
[ -n "$left" ] && echo "domain $dom still held: $left" >&2
exit 0
