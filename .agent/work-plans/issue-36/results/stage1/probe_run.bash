#!/usr/bin/env bash
# One standalone client_probe.py repetition, without the sim (ben_project11#36, step 4).
#
#   probe_run.bash <zenoh|fastdds> <rep> <out_dir> [seconds]
#
# A private ROS_DOMAIN_ID (80 + rep for zenoh, 90 + rep for Fast DDS), checked free first.
# zenoh: reuses the rmw_zenohd on 7447, or starts one under setsid as start_ben_sim.bash does
# and stops only that one (INT to its process group, KILL after 5 s). Never pkill.
rmw=$1; rep=$2; out=$3; secs=${4:-600}
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
d="$out/probe-$rmw-$rep"; mkdir -p "$d/ros"; cd "$d" || exit 2
CHAIN=${ROS_CHAIN:-"/opt/ros/rolling /home/roland/project11/rolling/underlay /home/roland/project11/rolling/core"}
for p in $CHAIN; do if [ -f "$p/setup.bash" ]; then source "$p/setup.bash"; else source "$p/install/setup.bash"; fi; done
unset ROS_AUTOMATIC_DISCOVERY_RANGE ROS_DISCOVERY_SERVER ROS_SUPER_CLIENT RMW_IMPLEMENTATION ROS_LOCALHOST_ONLY \
      CYCLONEDDS_URI ZENOH_CONFIG_OVERRIDE ZENOH_ROUTER_CONFIG_URI ZENOH_SESSION_CONFIG_URI FASTDDS_BUILTIN_TRANSPORTS ROS2_EASY_MODE
set -u
case $rmw in
  zenoh) export RMW_IMPLEMENTATION=rmw_zenoh_cpp; dom=$((80 + rep)) ;;
  fastdds) export RMW_IMPLEMENTATION=rmw_fastrtps_cpp; dom=$((90 + rep)) ;;
  *) echo "rmw: zenoh or fastdds" >&2; exit 2 ;;
esac
holders() { grep -azl "^ROS_DOMAIN_ID=$dom\$" /proc/[0-9]*/environ 2>/dev/null | sed 's#/proc/\([0-9]*\)/environ#\1#'; }
pre=$(holders | tr '\n' ' '); [ -n "$pre" ] && { echo "domain $dom held by $pre" >&2; exit 4; }   # before this shell exports it
export ROS_DOMAIN_ID=$dom ROS_LOG_DIR=$d/ros ROS_S57_ENC_ROOT=${ROS_S57_ENC_ROOT:-$HOME/data/noaa_enc/ENC_ROOT}
rpg=""
if [ "$rmw" = zenoh ] && ! ss -Hltn 'sport = :7447' | grep -q .; then
  ( trap - INT QUIT; exec setsid "$(ros2 pkg prefix rmw_zenoh_cpp)/lib/rmw_zenoh_cpp/rmw_zenohd" ) > "$d/router.log" 2>&1 < /dev/null &
  rpg=$!
  for _ in $(seq 20); do ss -Hltn 'sport = :7447' | grep -q . && break; sleep 0.5; done
  echo "router: started pid $rpg" > "$d/router.txt"
elif [ "$rmw" = zenoh ]; then
  echo "router: reused $(ss -Hltnp 'sport = :7447' | grep -o 'pid=[0-9]*')" > "$d/router.txt"
fi
python3 "$here/client_probe.py" --mode standalone --seconds "$secs" --out "$d/probe.jsonl" > "$d/probe.out" 2> "$d/probe.err"
if [ -n "$rpg" ]; then
  kill -INT -- "-$rpg" 2>/dev/null
  for _ in $(seq 10); do kill -0 -- "-$rpg" 2>/dev/null || break; sleep 0.5; done
  kill -KILL -- "-$rpg" 2>/dev/null
fi
[ "$rmw" = fastdds ] && fastdds shm clean > /dev/null 2>&1
sleep 1
echo "after: holders='$(export -n ROS_DOMAIN_ID; holders | tr '\n' ' ')' 7447=$(ss -Hltn 'sport = :7447' | grep -q . && echo held || echo free)" >> "$d/router.txt"
cat "$d/probe.out"
