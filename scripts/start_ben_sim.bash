#!/usr/bin/env bash
# Start the ben standalone sim on rmw_zenoh_cpp, as the field boat runs.
#
#   ros2 run ben_project11 start_ben_sim.bash [launch arguments]
#
# Run it from a shell with the Rolling chain sourced. It:
#   1. checks that rmw_zenoh_cpp and marine_simulation are installed, and
#      that ss (iproute2) is on PATH (exit 2);
#   2. exports RMW_IMPLEMENTATION=rmw_zenoh_cpp and unsets inherited
#      ZENOH_CONFIG_OVERRIDE, ZENOH_SESSION_CONFIG_URI and
#      ZENOH_ROUTER_CONFIG_URI, so the installed default configs hold
#      (router on tcp/[::]:7447, sessions connect to tcp/localhost:7447);
#   3. prints the domain and the line other shells source to join;
#   4. starts the Zenoh router (rmw_zenohd) on 7447 under setsid, or reuses
#      the one already there; exits 3 if 7447 is held by anything else;
#   5. runs `ros2 launch marine_simulation simulator_launch.py "$@"` in the
#      background, forwards INT and TERM to it, and HUP as TERM (launch has
#      no SIGHUP handler), and exits with its status. A signal that arrives
#      before the launch starts ends the script (130, 143, 129);
#   6. on exit, stops a router it started (INT to its process group, then
#      KILL after 5 s). A router it reused is left running: it belongs to
#      whoever started it.
#
# Running `ros2 launch marine_simulation simulator_launch.py` directly is the
# opt-out: Fast DDS, where Nav2 bringup stalls (ben_project11#35).
#
# Other shells (a separately started CAMP, ros2 CLI, rviz) join the sim with
#   source "$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash"
# and the same ROS_DOMAIN_ID. A shell left on Fast DDS sees nothing.
#
# Known limits:
# - One router per host serves every domain; rmw_zenoh keeps domains apart by
#   prefixing every key expression with the domain id. Two sims, or two
#   users, on the same ROS_DOMAIN_ID through one router see each other's
#   topics, as on a shared Fast DDS domain.
# - Sims on other domains that reused a router this script started lose it
#   when this sim exits.
# - SIGKILL of this script (kill -9, OOM) runs no trap: the router, in its own
#   session, keeps running. The next run reuses it and says so. Stop it with
#     pkill -INT -x rmw_zenohd
# - tmux kill-session (or closing the terminal) hangs up the pty: the kernel
#   sends SIGHUP to the whole foreground process group, so launch and its
#   nodes die at once, without launch's orderly shutdown, before the TERM this
#   script forwards arrives. The router is in its own session, so it does not
#   get the HUP; this script's EXIT trap still stops a router it started.
# - When 7447 is held by another user's socket, ss cannot name the process;
#   the script then accepts any rmw_zenohd on the host as the router, even
#   one on another port. That is rare.
# - The launch runs as a background job, so its stdin is /dev/null. Nothing
#   in the sim reads stdin.
# - Ctrl-C reaches launch twice: the terminal sends INT to the whole
#   foreground process group, launch included, and this script forwards its
#   own. Launch logs "user interrupted with ctrl-c (SIGINT) again, ignoring..."
#   and shuts down once. Harmless; bash cannot tell a terminal INT from a
#   kill -INT, and moving launch out of the terminal's process group would
#   change how a hangup reaches it.

set -u

ME=start_ben_sim
PORT=7447

say() { echo "$ME: $*"; }
err() { echo "$ME: $*" >&2; }

# 1. Required packages and tools
if ! command -v ss >/dev/null 2>&1; then
  err "ss not found: install iproute2"
  exit 2
fi
for package in rmw_zenoh_cpp marine_simulation; do
  if ! ros2 pkg prefix "$package" >/dev/null 2>&1; then
    err "package $package not found: source the Rolling chain (and install ros-\$ROS_DISTRO-rmw-zenoh-cpp)"
    exit 2
  fi
done
ZENOHD="$(ros2 pkg prefix rmw_zenoh_cpp)/lib/rmw_zenoh_cpp/rmw_zenohd"
if [ ! -x "$ZENOHD" ]; then
  err "router binary not found: $ZENOHD"
  exit 2
fi

# 2. RMW and Zenoh configuration
previous_rmw=${RMW_IMPLEMENTATION:-}
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
if [ -n "$previous_rmw" ] && [ "$previous_rmw" != rmw_zenoh_cpp ]; then
  say "RMW_IMPLEMENTATION=rmw_zenoh_cpp (was $previous_rmw)"
else
  say "RMW_IMPLEMENTATION=rmw_zenoh_cpp"
fi
for variable in ZENOH_CONFIG_OVERRIDE ZENOH_SESSION_CONFIG_URI ZENOH_ROUTER_CONFIG_URI; do
  if [ -n "${!variable+x}" ]; then
    err "unsetting inherited $variable=${!variable}"
    unset "$variable"
  fi
done

# 3. Domain, and how other shells join
say "ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0 (unset)}"
say "other shells join with: source \"$(ros2 pkg prefix ben_project11)/lib/ben_project11/ben_sim_env.bash\""

# 4. The router
listening() { ss -Hltn "sport = :$PORT" | grep -q .; }
# The pid of the listener, when ss can name it (the user's own socket).
listener_pid() { ss -Hltnp "sport = :$PORT" | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }

router_pgid=""   # set only for a router this script started

stop_router() {
  [ -n "$router_pgid" ] || return 0
  say "router: stopping process group $router_pgid"
  kill -INT -- "-$router_pgid" 2>/dev/null
  for _ in $(seq 10); do
    kill -0 -- "-$router_pgid" 2>/dev/null || return 0
    sleep 0.5
  done
  kill -KILL -- "-$router_pgid" 2>/dev/null
  return 0
}
trap stop_router EXIT

# Signals: before the launch starts, end the script (the EXIT trap stops a
# router it started); while it is being started, hold the signal and forward
# it once its pid is known; after, forward it. Installed before any child
# starts, so no signal finds the default disposition.
launch_pid=""
launching=""
pending=""
on_signal() {   # $1: the signal to forward; $2: the exit status before the launch
  if [ -n "$launch_pid" ]; then
    kill "-$1" "$launch_pid" 2>/dev/null
  elif [ -n "$launching" ]; then
    pending=$1
  else
    exit "$2"
  fi
}
trap 'on_signal INT 130' INT
trap 'on_signal TERM 143' TERM
trap 'on_signal TERM 129' HUP

# Reuse the router on $PORT if it is rmw_zenohd; return 1 if nothing listens.
reuse_router() {
  listening || return 1
  local pid comm
  pid=$(listener_pid)
  if [ -n "$pid" ]; then
    comm=$(ps -o comm= -p "$pid")
    if [ "$comm" = rmw_zenohd ]; then
      say "router: reusing rmw_zenohd pid $pid owned by $(ps -o user= -p "$pid" | tr -d ' ')"
      return 0
    fi
    err "port $PORT is held by $comm (pid $pid), not rmw_zenohd"
    exit 3
  fi
  # Another user's socket: ss names no process. Accept an rmw_zenohd on the host.
  local other
  other=$(ps -C rmw_zenohd -o user=,pid= | head -1)
  if [ -n "$other" ]; then
    # shellcheck disable=SC2086
    set -- $other
    say "router: reusing rmw_zenohd pid $2 owned by $1"
    return 0
  fi
  err "port $PORT is held by an unidentified process and no rmw_zenohd runs on this host"
  exit 3
}

if ! reuse_router; then
  log_dir=${ROS_LOG_DIR:-$HOME/.ros/log}
  mkdir -p "$log_dir"
  router_log="$log_dir/rmw_zenohd_$(date +%Y-%m-%d-%H-%M-%S)_$$.log"
  # setsid: its own session and process group, so a Ctrl-C or a hangup of
  # this terminal does not reach it. The binary directly, not `ros2 run`,
  # so the pid is the router's own. A non-interactive bash starts `&` jobs
  # with INT and QUIT ignored, and an ignored signal stays ignored across
  # exec: `trap -` restores them, so the INT stop_router sends reaches it.
  ( trap - INT QUIT; exec setsid "$ZENOHD" ) > "$router_log" 2>&1 < /dev/null &
  started=$!
  # setsid in a child that is not a group leader calls setsid() and execs:
  # the pid is the new process group's id. Set now, so that any exit from
  # here on (timeout, signal) stops it.
  router_pgid=$started
  for _ in $(seq 20); do
    listening && break
    kill -0 "$started" 2>/dev/null || break   # lost a race for the port, or failed
    sleep 0.5
  done
  if ! listening; then
    err "router did not listen on $PORT within 10 s; last lines of $router_log:"
    tail -n 5 "$router_log" >&2
    exit 3
  fi
  pid=$(listener_pid)
  if [ -n "$pid" ] && [ "$pid" = "$started" ]; then
    say "router: started rmw_zenohd pid $pid pgid $router_pgid (log $router_log)"
  else
    # Another start won the port (ours exits with "Address already in use").
    # That router is not ours to stop.
    router_pgid=""
    kill -0 "$started" 2>/dev/null && kill -INT "$started" 2>/dev/null
    reuse_router || { err "router vanished from $PORT"; exit 3; }
  fi
fi

# 5. The sim, in the background, with signals forwarded (see on_signal)
# INT and QUIT restored as for the router: the launch's nodes inherit them,
# so rclpy nodes get their KeyboardInterrupt on shutdown.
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
