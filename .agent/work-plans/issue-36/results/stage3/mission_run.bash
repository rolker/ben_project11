#!/usr/bin/env bash
# One mission run (Stage 3 driver: send_line.py requires the line to be followed) of the ben sim on rmw_zenoh (ben_project11#36).
#
#   mission_run.bash <n> <out_dir>
#
# Modelled on #35's run_nav2_stall_zenoh_script.sh: a per-run cwd and log
# directory, a private ROS_DOMAIN_ID (61-99) checked free before the launch,
# and a check after teardown that nothing holds it.
#
# One run: start `ros2 run ben_project11 start_ben_sim.bash` under setsid,
# wait for "Managed nodes are active", send a 160 m two-waypoint line through
# send_line.py (the CAMP path: replace_task mission_plan on
# /ben/marine/mission_manager/command, then piloting_mode autonomous), watch
# the boat for at most 420 s, then stop the launch with INT.
#
# controller_server (the stuck local costmap's process) runs in every run with
# `--log-level rmw_zenoh_cpp:=debug` and RUST_LOG=$CS_RUST_LOG, through a
# wrapper prefix ($out/cs_prefix) whose lib/nav2_controller/controller_server
# execs the real binary with those added (Plan Review a47b158). The rest of the
# prefix is symlinks to the real nav2_controller install.
#
# The router: start_ben_sim.bash reuses the router on 7447 or starts one and
# stops it on exit. This driver never runs pkill on rmw_zenohd. A router the
# script started that still runs afterwards, or one on 7447 with no known pid,
# is reported as a leak in the row, not killed.
#
# Env: ROS_CHAIN (space separated prefixes), OVERLAY (an install dir),
#      WATCH_S (420), PROBE=1 to run client_probe.py beside the sim (mode sim), started
#      once the script has its router and before s57_grids is up.
n=$1; out=$2
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
d="$out/run-$n"; mkdir -p "$d/ros"; cd "$d" || exit 2
CHAIN=${ROS_CHAIN:-"/opt/ros/rolling /home/roland/project11/rolling/underlay /home/roland/project11/rolling/core /home/roland/project11/rolling/platforms /home/roland/project11/rolling/sensors /home/roland/project11/rolling/simulation /home/roland/project11/rolling/ui"}
for p in $CHAIN; do if [ -f "$p/setup.bash" ]; then source "$p/setup.bash"; else source "$p/install/setup.bash"; fi; done
[ -n "${OVERLAY:-}" ] && source "$OVERLAY/local_setup.bash"
set -u   # after sourcing: the setup files read unset variables
unset ROS_AUTOMATIC_DISCOVERY_RANGE ROS_DISCOVERY_SERVER ROS_SUPER_CLIENT RMW_IMPLEMENTATION ROS_LOCALHOST_ONLY ROS_DOMAIN_ID \
      CYCLONEDDS_URI ZENOH_CONFIG_OVERRIDE ZENOH_ROUTER_CONFIG_URI ZENOH_SESSION_CONFIG_URI FASTDDS_BUILTIN_TRANSPORTS ROS2_EASY_MODE
WATCH_S=${WATCH_S:-420}
CS_RUST_LOG=${CS_RUST_LOG:-warn,zenoh=info}

# the controller_server wrapper prefix, built once per out dir
cs="$out/cs_prefix"
if [ ! -x "$cs/lib/nav2_controller/controller_server" ]; then
  real=$(ros2 pkg prefix nav2_controller) || exit 2
  mkdir -p "$cs/share/ament_index/resource_index/packages" "$cs/lib/nav2_controller"
  : > "$cs/share/ament_index/resource_index/packages/nav2_controller"
  ln -sfn "$real/share/nav2_controller" "$cs/share/nav2_controller"
  for f in "$real"/lib/*; do [ "$(basename "$f")" = nav2_controller ] || ln -sfn "$f" "$cs/lib/"; done
  cat > "$cs/lib/nav2_controller/controller_server" <<EOF
#!/usr/bin/env bash
export RUST_LOG='$CS_RUST_LOG'
exec '$real/lib/nav2_controller/controller_server' "\$@" --ros-args --log-level rmw_zenoh_cpp:=debug
EOF
  chmod +x "$cs/lib/nav2_controller/controller_server"
fi

dom=$((60 + n))
[ "$dom" -ge 61 ] && [ "$dom" -le 99 ] || { echo "domain $dom out of 61-99" >&2; exit 2; }
envs=(QT_QPA_PLATFORM=offscreen "ROS_S57_ENC_ROOT=${ROS_S57_ENC_ROOT:-$HOME/data/noaa_enc/ENC_ROOT}"
      'RCUTILS_CONSOLE_OUTPUT_FORMAT=[{severity}] [{time}] [{name}]: {message}'
      "ROS_DOMAIN_ID=$dom" "ROS_LOG_DIR=$d/ros" "AMENT_PREFIX_PATH=$cs:$AMENT_PREFIX_PATH")
holders() { grep -azl "^ROS_DOMAIN_ID=$dom\$" /proc/[0-9]*/environ 2>/dev/null | sed 's#/proc/\([0-9]*\)/environ#\1#'; }
p7447() { ss -Hltn 'sport = :7447' | grep -q .; }
pre=$(holders | tr '\n' ' ')
[ -n "$pre" ] && { echo "domain $dom held before launch by: $pre" >&2; echo "domain_held" > "$d/outcome"; exit 4; }
router_before=$(ss -Hltnp 'sport = :7447' | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
echo "dom=$dom router_before=${router_before:-none} start=$(date -Iseconds)" > "$d/run.env"

log="$d/launch.log"
setsid env "${envs[@]}" ros2 run ben_project11 start_ben_sim.bash > "$log" 2>&1 < /dev/null & pid=$!
t0=$(date +%s); up=no; ppid_=""
start_probe() {   # PROBE=1: a client_probe.py beside the sim, its client c created before s57_grids is up
  ( export "${envs[@]}"; source "$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash" >/dev/null 2>&1
    exec python3 "$here/client_probe.py" --mode sim --seconds 900 --out "$d/probe.jsonl" ) > "$d/probe.log" 2>&1 &
  ppid_=$!
  echo "probe started $(date +%s.%N)" >> "$d/run.env"
}
while [ $(( $(date +%s) - t0 )) -lt 240 ]; do
  [ "${PROBE:-0}" = 1 ] && [ -z "$ppid_" ] && grep -qE "router: (started|reusing)" "$log" && start_probe
  grep -q "Managed nodes are active" "$log" && { up=yes; break; }
  grep -q "Aborting bringup" "$log" && break
  kill -0 "$pid" 2>/dev/null || break
  sleep 1
done
echo "up=$up after $(( $(date +%s) - t0 )) s" >> "$d/run.env"
rpid=$(sed -n 's/.*router: started rmw_zenohd pid \([0-9]*\).*/\1/p' "$log" | head -1)

if [ "$up" = yes ]; then
  # the mission, from a shell that sourced ben_sim_env.bash
  ( export "${envs[@]}"; source "$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash"
    exec python3 "$here/send_line.py" --watch "$WATCH_S" --out "$d" --log "$log" ) > "$d/send_line.log" 2>&1
  ( export "${envs[@]}" RMW_IMPLEMENTATION=rmw_zenoh_cpp; ros2 daemon stop ) >/dev/null 2>&1   # a CLI call may have started one
fi

[ -n "$ppid_" ] && { kill -INT "$ppid_" 2>/dev/null; wait "$ppid_" 2>/dev/null; }
# teardown: INT to the script (it forwards to launch), bounded wait, then KILL the group
kill -INT -- "-$pid" 2>/dev/null
for _ in $(seq 60); do kill -0 -- "-$pid" 2>/dev/null || break; sleep 1; done
kill -0 -- "-$pid" 2>/dev/null && { echo "teardown: KILL after 60 s" >> "$d/run.env"; kill -KILL -- "-$pid" 2>/dev/null; }
sleep 2
left=$(holders | tr '\n' ' ')
router=clean
if [ -n "$rpid" ] && kill -0 "$rpid" 2>/dev/null; then router="leaked: started pid $rpid still runs"
elif [ -z "$router_before" ] && p7447; then router="leaked: 7447 held, pid $(ss -Hltnp 'sport = :7447' | grep -o 'pid=[0-9]*' | head -1)"
fi
echo "after: holders='${left}' router='$router' end=$(date -Iseconds)" >> "$d/run.env"
[ -n "$left" ] && echo "domain $dom still held: $left" >&2
exit 0
