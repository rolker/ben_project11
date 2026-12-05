#!/usr/bin/env bash
cfg=$1; n=$2; out=$3; lbl=${4:-idle}; d="$out/$cfg-$n"; mkdir -p "$d/ros"; cd "$d" || exit 2   # never inherit the caller's cwd (a deleted cwd crashed bt_navigator)
CHAIN=${ROS_CHAIN:-"/opt/ros/rolling /home/roland/project11/rolling/underlay /home/roland/project11/rolling/core /home/roland/project11/rolling/platforms /home/roland/project11/rolling/sensors /home/roland/project11/rolling/simulation /home/roland/project11/rolling/ui"}
for p in $CHAIN; do if [ -f "$p/setup.bash" ]; then source "$p/setup.bash"; else source "$p/install/setup.bash"; fi; done
[ -n "${OVERLAY:-}" ] && source "$OVERLAY/local_setup.bash"   # the build under test (a package worktree overlay)
unset ROS_AUTOMATIC_DISCOVERY_RANGE ROS_DISCOVERY_SERVER ROS_SUPER_CLIENT RMW_IMPLEMENTATION ROS_LOCALHOST_ONLY ROS_DOMAIN_ID \
      CYCLONEDDS_URI ZENOH_CONFIG_OVERRIDE ZENOH_ROUTER_CONFIG_URI ZENOH_SESSION_CONFIG_URI FASTDDS_BUILTIN_TRANSPORTS ROS2_EASY_MODE
LAUNCH=${LAUNCH_CMD:-"ros2 launch marine_simulation simulator_launch.py"}   # LAUNCH_CMD is for the dry check only
SIM_NS=${SIM_NS:-ben}
envs=(QT_QPA_PLATFORM=offscreen "ROS_S57_ENC_ROOT=${ROS_S57_ENC_ROOT:-$HOME/data/noaa_enc/ENC_ROOT}" 'RCUTILS_CONSOLE_OUTPUT_FORMAT=[{severity}] [{time}] [{name}]: {message}')
dom=$((60 + n % 40)); envs+=("ROS_DOMAIN_ID=$dom" "ROS_LOG_DIR=$d/ros")
probe_env=(); cp_=$out/compose_prefix; zp=$((61000 + dom))   # 61060-61099: above the ephemeral range, outside every DDS domain block we use
need_compose() { [ -f "$cp_/share/ament_index/resource_index/packages/ben_project11" ] || { echo "no compose prefix at $cp_ (run make_compose_prefix.sh)" >&2; exit 2; }; envs+=("AMENT_PREFIX_PATH=$cp_:$AMENT_PREFIX_PATH"); }
case $cfg in
  base) ;;
  compose) need_compose ;;
  localhost) envs+=(ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST) ;;
  compose_localhost) need_compose; envs+=(ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST) ;;
  dserver) envs+=(ROS_DISCOVERY_SERVER=127.0.0.1:11811) ;;
  cyclone) envs+=(RMW_IMPLEMENTATION=rmw_cyclonedds_cpp 'CYCLONEDDS_URI=<CycloneDDS><Domain><Discovery><ParticipantIndex>none</ParticipantIndex></Discovery></Domain></CycloneDDS>') ;;
  zenoh) [ -f /opt/ros/rolling/lib/librmw_zenoh_cpp.so ] || { echo "rmw_zenoh_cpp not installed" >&2; exit 2; }
         envs+=(RMW_IMPLEMENTATION=rmw_zenoh_cpp "ZENOH_CONFIG_OVERRIDE=connect/endpoints=[\"tcp/127.0.0.1:$zp\"];transport/shared_memory/enabled=false") ;;
  shmoff) envs+=(FASTDDS_BUILTIN_TRANSPORTS=UDPv4) ;;
  zenoh_script) LAUNCH="ros2 run ben_project11 start_ben_sim.bash"; probe_env=(RMW_IMPLEMENTATION=rmw_zenoh_cpp) ;;   # the script sets RMW and Zenoh itself
  *) echo "unknown config $cfg" >&2; exit 2 ;;
esac
[ -f "$out/versions.txt" ] || { dpkg -l 'ros-rolling-*fastdds*' 'ros-rolling-*fastrtps*' 'ros-rolling-rmw-cyclonedds-cpp' 'ros-rolling-*zenoh*' 2>/dev/null | awk '/^ii/{print $2,$3}'; uptime; } > "$out/versions.txt"
tmo=$(grep -m1 wait_for_service_timeout "$(ros2 pkg prefix ben_project11)/share/ben_project11/config/nav2_params.yaml" | tr -dc 0-9)
q() { printf '"%s"' "${1//\"/\"\"}"; }
psi() { awk -F'[ =]' '/^some/{print $3}' "/proc/pressure/$1"; }
sample() { while :; do echo "$(date +%s) $(cut -d' ' -f1 /proc/loadavg) $(psi cpu) $(psi io)"; sleep 1; done; }
holders() { grep -azl "^ROS_DOMAIN_ID=$dom\$" /proc/[0-9]*/environ 2>/dev/null | sed 's#/proc/\([0-9]*\)/environ#\1#'; }
listening() { ss -Hltn "sport = :$zp" | grep -q .; }
p7447() { ss -Hltn 'sport = :7447' | grep -q .; }
csv="$out/results.csv"
HDR='config,load,run,result,secs,exit,stall,map_tide_errors,wait_for_service_timeout,range,server,rmw,max_load1,max_cpu_psi10,max_io_psi10,reply_lost,change_state_abandoned,service_never_found,sea_surface_estimator_state,domain_check,procs,domain_procs,pindex_errors,router,zenoh_no_router,sse_died,max_gap_s,max_gap_step,gaps_over_2s,open_step,step_gaps,map_tide_late,failed_node,rmw_procs,keyexpr_errors,sigabrt_run,sigabrt_teardown,sigabrt_rviz2'
[ -f "$csv" ] || echo "$HDR" > "$csv"
held() { row="$(q "$cfg"),$(q "$lbl"),$n,domain_held,0,,\"\",0,$tmo,,,,,,,\"\",\"\",\"\",\"\",$(q "$1")"; pad=$(( $(tr -cd , <<< "$HDR" | wc -c) - 19 )); echo "$row$(printf '%*s' $pad '' | tr ' ' ,)" >> "$csv"; echo "$1" >&2; exit 4; }
# the domain (and, for zenoh, the router port) must be free before the launch
pre=$(holders | tr '\n' ' '); [ -n "$pre" ] && held "held before launch by: $pre"
[ "$cfg" = zenoh ] && listening && held "router port $zp held before launch"
[ "$cfg" = zenoh_script ] && p7447 && held "port 7447 held before launch"
sample > "$d/load.txt" & spid=$!
dsp=""; router=""   # dsp: discovery server or zenoh router process group
if [ "$cfg" = dserver ]; then setsid fastdds discovery -p 11811 > "$d/server.log" 2>&1 & dsp=$!; sleep 1; fi
if [ "$cfg" = zenoh ]; then
  setsid env "ZENOH_CONFIG_OVERRIDE=listen/endpoints=[\"tcp/127.0.0.1:$zp\"];transport/shared_memory/enabled=false" \
    ros2 run rmw_zenoh_cpp rmw_zenohd > "$d/router.log" 2>&1 & dsp=$!
  router=down; for _ in $(seq 10); do listening && { router=up; break; }; sleep 1; done
fi
log="$d/launch.log"; t0=$(date +%s.%N); st=""
setsid timeout 200 env "${envs[@]}" $LAUNCH > "$log" 2>&1 & pid=$!   # outer bound outlasts the loop's 180 s
res=timeout
while :; do
  if grep -q "Managed nodes are active" "$log"; then res=pass; break; fi
  if grep -q "Aborting bringup" "$log"; then res=fail; break; fi
  # a Nav2 server or container dying during bringup leaves lifecycle_manager waiting on change_state with no bound: classify now
  if grep -qE '^\[ERROR\] \[(bt_navigator|controller_server|planner_server|smoother_server|behavior_server|velocity_smoother|collision_monitor|waypoint_follower|opennav_docking|manda_coverage_action_server|lifecycle_manager|component_container_isolated)-[0-9]+\]: process has died' "$log"; then sleep 1; res=crash; break; fi
  if ! kill -0 "$pid" 2>/dev/null; then wait "$pid"; st=$?; res=exited; [ "$st" = 124 ] && res=timeout; break; fi
  [ "$(echo "$(date +%s.%N) - $t0 > 180" | bc)" = 1 ] && break
  sleep 1
done
secs=$(echo "$(date +%s.%N) - $t0" | bc)
nl=$(wc -l < "$log"); tcls=$(date +%s.%N)   # log lines up to here are the run; lines after are the query window and teardown
# who holds the domain now, other than the launch's own process group (the server or router holds no domain)
hl=$(holders); dprocs=$(printf '%s' "$hl" | grep -c .)
rprocs=0; for h in $hl; do grep -qE "librmw_(fastrtps_cpp|fastrtps_shared_cpp|cyclonedds_cpp|zenoh_cpp)\.so" /proc/$h/maps 2>/dev/null && rprocs=$((rprocs + 1)); done
mine=" $(pgrep -g "$pid" | tr '\n' ' ') "
rpid=""
if [ "$cfg" = zenoh_script ]; then   # the script's router: its own session, carries the run's domain
  rpid=$(sed -n 's/.*router: started rmw_zenohd pid \([0-9]*\).*/\1/p' "$log" | head -1)
  router=down; p7447 && [ -n "$rpid" ] && router=up   # reuse is impossible here: 7447 was free
  mine+="$rpid "
fi
foreign=""; for h in $hl; do [[ $mine == *" $h "* ]] || foreign+="$h "; done
# the estimator only: bounded, stderr kept, not_found and no_reply apart from the state
sse=absent
if [ "$res" != exited ]; then
  timeout -k 5 25 env "${envs[@]}" "${probe_env[@]}" ROS_SUPER_CLIENT=true ros2 lifecycle get "/$SIM_NS/sea_surface_estimator" --no-daemon --spin-time 3 --timeout 10 > "$d/sse.out" 2> "$d/sse.err"; rc=$?
  st_line=$(sed 's/\x1b\[[0-9;]*m//g' "$d/sse.out" | grep -m1 -E '^[a-z]+ \[[0-9]+\]$')   # zenoh logs can precede the state line
  if [ -n "$st_line" ]; then sse=$st_line
  elif grep -q "Node not found" "$d/sse.err"; then sse=not_found
  else sse=no_reply; fi
fi
nq=$(wc -l < "$log")
# teardown: SIGINT, bounded wait for the group, then SIGKILL; then the server or router
tb=15; [ "$cfg" = zenoh_script ] && tb=30   # launch shutdown + the script's 5 s router stop + margin
kill -INT -- "-$pid" 2>/dev/null
for _ in $(seq $tb); do kill -0 -- "-$pid" 2>/dev/null || break; sleep 1; done
kill -0 -- "-$pid" 2>/dev/null && kill -KILL -- "-$pid" 2>/dev/null
[ -n "$dsp" ] && { kill -INT -- "-$dsp" 2>/dev/null; sleep 1; kill -KILL -- "-$dsp" 2>/dev/null; }
kill "$spid" 2>/dev/null; wait "$spid" 2>/dev/null
leaked=""
if [ "$cfg" = zenoh_script ] && p7447; then   # the script's EXIT trap did not stop its router
  leaked=yes
  if [ -n "$rpid" ] && kill -0 "$rpid" 2>/dev/null; then
    rpg=$(ps -o pgid= -p "$rpid" | tr -d ' ')
    kill -INT -- "-$rpg" 2>/dev/null; sleep 2; kill -KILL -- "-$rpg" 2>/dev/null
  else   # fallback only: no pid from the script's line
    pkill -INT -x rmw_zenohd; sleep 2; pkill -KILL -x rmw_zenohd
  fi
fi
# final grep after the loop: the line can land in the last second
if [ "$res" = timeout ] || [ "$res" = exited ]; then
  grep -q "Managed nodes are active" "$log" && res=pass
  grep -q "Aborting bringup" "$log" && [ "$res" != pass ] && res=fail
fi
run() { head -n "$nl" "$log"; }
pidx=$(run | grep -c "Failed to find a free participant index")
[ "$pidx" -gt 0 ] && res=pindex   # a participant cap, not a discovery failure
# run part (head): stall, map_tide, lost reply, estimator deaths, process count, gaps. teardown part (tail): abandoned waits
stall=$(run | grep -o '"[^"]*" action server not available' | sort -u | tr '\n' ';')
tfe=$(run | grep "map_tide" | grep -v "Tide correction enabled" | grep -ci "transform\|extrapolat\|lookup\|frame")
mtl=$(sed -n "$((nl + 1)),${nq}p" "$log" | grep "map_tide" | grep -v "Tide correction enabled" | grep -ci "transform\|extrapolat\|lookup\|frame")   # still failing after classification
fnode=$(run | sed 's/\x1b\[[0-9;]*m//g' | grep -o "Failed to change state for node: [A-Za-z0-9_]*" | sed 's/.*: //' | sort -u | tr '\n' ';')
lost=$(run | grep "failed to send response" | sed 's/^\(\[[^]]*\]\).*/\1/' | sort | uniq -c | tr -s ' \n' ' ')
died=$(run | grep -c '\[sea_surface_estimator-[0-9]*\]: process has died')
procs=$(run | grep -o '\[[^] ]*-[0-9]*\]: process started with pid' | sort -u | grep -c .)
nzr=$(run | grep -c "Unable to connect to a Zenoh router")
gap=$(run | sed 's/\x1b\[[0-9;]*m//g; s/\r$//' \
  | sed -nE 's/.*\[([0-9]+\.[0-9]+)\] \[[^]]*lifecycle_manager_navigation\]: (.*)$/\1 \2/p' \
  | awk -v tc="$tcls" '{t=$1; $1=""; m=substr($0,2)}
         pt!="" && pm ~ /^(Configuring|Activating) [A-Za-z0-9_]+$/ {g=t-pt; a=a sprintf("%s %.2f;", pm, g); if (g>mx) {mx=g; ms=pm}; if (g>2) o=o sprintf("%s %.1f;", pm, g)}
         {pt=t; pm=m} END {op=""; if (pm ~ /^(Configuring|Activating) [A-Za-z0-9_]+$/) op=sprintf("%s %.1f", pm, tc-pt); printf "%.2f|%s|%s|%s|%s", mx, ms, o, op, a}')
IFS='|' read -r gmax gstep gover gopen gall <<< "$gap"
aband=$(tail -n +$((nl + 1)) "$log" | grep -o "Abandoning wait for the '[^']*' service response, due to shutdown" | grep -o "'[^']*'" | sort | uniq -c | tr -s ' \n' ' ')
never=$(tail -n +$((nl + 1)) "$log" | grep -o "Abandoning wait for the '[^']*' service, due to shutdown" | grep -o "'[^']*'" | sort | uniq -c | tr -s ' \n' ' ')
kx=$( { cat "$log"; find "$d/ros" -type f -exec cat {} + 2>/dev/null; } | grep -ci 'invalid .*keyexpr')
abrt_run=$(head -n "$nq" "$log" | grep 'process has died \[pid [0-9]*, exit code -6' | grep -vc '\[rviz2-[0-9]*\]')    # before the harness SIGINT: fails the row
abrt_td=$(tail -n +$((nq + 1)) "$log" | grep 'process has died \[pid [0-9]*, exit code -6' | grep -vc '\[rviz2-[0-9]*\]')   # during teardown: reported only
abrt_rviz=$(grep -c '\[rviz2-[0-9]*\]: process has died \[pid [0-9]*, exit code -6' "$log")   # offscreen rviz2: no rendering window
if [ "$res" = pass ] && { [ "$kx" -gt 0 ] || [ "$abrt_run" -gt 0 ]; }; then res=fail_skew; fi
mx() { sort -g | tail -1; }
l1=$(awk '{print $2}' "$d/load.txt" | mx); c1=$(awk '{print $3}' "$d/load.txt" | mx); i1=$(awk '{print $4}' "$d/load.txt" | mx)
ev() { for e in "${envs[@]}"; do [[ $e == $1=* ]] && { echo "${e#*=}"; return; }; done; }
e_range=$(ev ROS_AUTOMATIC_DISCOVERY_RANGE); e_server=$(ev ROS_DISCOVERY_SERVER); e_rmw=$(ev RMW_IMPLEMENTATION); e_rmw=${e_rmw:-rmw_fastrtps_cpp}
[ "$cfg" = zenoh_script ] && e_rmw=$(sed 's/\x1b\[[0-9;]*m//g' "$log" | grep -o 'start_ben_sim: RMW_IMPLEMENTATION=[a-z_]*' | head -1 | cut -d= -f2)
fastdds shm clean >/dev/null 2>&1
left=$(holders | tr '\n' ' ')   # after teardown nothing may hold the domain
chk=clean; [ -n "$foreign" ] && chk="foreign during run: $foreign"; [ -n "$left" ] && chk="leftover after teardown: $left"
[ -n "$leaked" ] && chk="router_leaked"
echo "$(q "$cfg"),$(q "$lbl"),$n,$res,$secs,$st,$(q "$stall"),$tfe,$tmo,$(q "$e_range"),$(q "$e_server"),$(q "$e_rmw"),$l1,$c1,$i1,$(q "$lost"),$(q "$aband"),$(q "$never"),$(q "$sse"),$(q "$chk"),$procs,$dprocs,$pidx,$router,$nzr,$died,$gmax,$(q "$gstep"),$(q "$gover"),$(q "$gopen"),$(q "$gall"),$mtl,$(q "$fnode"),$rprocs,$kx,$abrt_run,$abrt_td,$abrt_rviz" >> "$csv"
[ -n "$leaked" ] && { echo "router leaked on 7447 (killed)" >&2; exit 3; }
[ -n "$left" ] && { echo "domain $dom still held: $left" >&2; exit 3; }
exit 0
