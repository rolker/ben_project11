#!/usr/bin/env python3
"""
Send the ben sim a 160 m two-waypoint line the way CAMP does, and watch it (ben_project11#36, Stage 3 driver).

Run from a shell that sourced ben_sim_env.bash, on the sim's ROS_DOMAIN_ID. It:

- builds the mission with ``line_mission`` and ``mission_command`` from marine_simulation's
  ``demo_boats_selftest.py`` (the CAMP path: ``replace_task mission_plan <json>`` on
  ``/ben/marine/mission_manager/command``), from a point 40 m ahead of the boat along its
  heading to 200 m ahead, at 4 kn;
- sets ``/ben/piloting_mode`` to ``autonomous`` and sends the command, repeated every 60 s
  until the line's tasks show on ``mission_tasks`` (as the selftest does);
- watches for at most ``--watch`` seconds, until the line is reached or its status says it
  failed. Reached (Stage 3) means ``line_reached`` (position) **and** followed: the controller
  got the line's own path (a received plan ending more than half the line from the approach
  plan's end), or the line task is done and not failed. Position alone was a false pass in
  Stage 1 (run 1 coasted to the end on the approach path);
- records, as JSON lines in ``--out``: the global ``plan`` and the controller's
  ``transformed_global_plan`` and ``received_global_plan`` (pose count, first and last pose,
  stamp), the local costmap's metadata (origin, size, resolution; no cells), the odometry at
  1 Hz, and every change of the mission's task status;
- when the launch log (``--log``) first shows the local costmap's "get datasets service is
  not ready", runs a fresh ``ros2 service call /ben/s57/get_datasets`` (timed) and
  ``ros2 lifecycle get /ben/s57/s57_grids`` from a new process, once;
- at the end hands the boat back (``manual``, ``clear_tasks``) and writes ``result.json``.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

def selftest_module():
    from ament_index_python.packages import get_package_prefix
    d = os.path.join(get_package_prefix('marine_simulation'), 'lib', 'marine_simulation')
    sys.path.insert(0, d)
    import demo_boats_selftest
    return demo_boats_selftest


def yaw_of(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--watch', type=float, default=420.0)
    p.add_argument('--out', required=True)
    p.add_argument('--log', required=True)
    p.add_argument('--lead', type=float, default=40.0)
    p.add_argument('--length', type=float, default=160.0)
    p.add_argument('--speed', type=float, default=4.0)
    a = p.parse_args()

    st = selftest_module()
    import rclpy
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
    from std_msgs.msg import String
    from sensor_msgs.msg import NavSatFix
    from nav_msgs.msg import Path, Odometry, OccupancyGrid
    from marine_nav_interfaces.msg import TaskFeedback

    rclpy.init()
    node = rclpy.create_node('issue36_send_line')
    rec = open(os.path.join(a.out, 'record.jsonl'), 'w')
    t_start = time.time()

    def w(kind, **kw):
        kw['kind'] = kind
        kw['t'] = round(time.time(), 3)
        rec.write(json.dumps(kw) + '\n')

    state = {'fix': None, 'odom': None, 'odom_t': 0.0, 'ids': [], 'status': '', 'cm': None,
             'line_status_hist': [], 'rplan_ends': [], 'done': []}
    label = 'issue36'
    line_id = label + '_set/' + label + '_line'

    def on_fix(m):
        state['fix'] = (m.latitude, m.longitude)

    def on_odom(m):
        state['odom'] = m
        if time.time() - state['odom_t'] >= 1.0:
            state['odom_t'] = time.time()
            pp = m.pose.pose.position
            w('odom', frame=m.header.frame_id, x=round(pp.x, 2), y=round(pp.y, 2),
              yaw=round(yaw_of(m.pose.pose.orientation), 3),
              stamp=m.header.stamp.sec + m.header.stamp.nanosec * 1e-9,
              fix=state['fix'])

    def on_path(topic):
        def cb(m):
            n = len(m.poses)
            f = m.poses[0].pose.position if n else None
            l_ = m.poses[-1].pose.position if n else None
            if topic == '/ben/received_global_plan' and l_ is not None:
                state['rplan_ends'].append((l_.x, l_.y))
            w('path', topic=topic, frame=m.header.frame_id, n=n,
              stamp=m.header.stamp.sec + m.header.stamp.nanosec * 1e-9,
              first=[round(f.x, 2), round(f.y, 2)] if f else None,
              last=[round(l_.x, 2), round(l_.y, 2)] if l_ else None)
        return cb

    def on_costmap(m):
        i = m.info
        md = (i.width, i.height, round(i.resolution, 3), round(i.origin.position.x, 1),
              round(i.origin.position.y, 1))
        state['cm'] = (time.time(), md)
        w('costmap', frame=m.header.frame_id,
          stamp=m.header.stamp.sec + m.header.stamp.nanosec * 1e-9,
          width=md[0], height=md[1], res=md[2], ox=md[3], oy=md[4])

    def on_tasks(m):
        state['ids'] = [t.id for t in m.tasks]
        s = ' '.join(t.status for t in m.tasks if t.id == line_id)
        done = sorted(t.id for t in m.tasks if t.done)
        key = (tuple(state['ids']), s, tuple(done), m.current_navigation_task)
        if key != state.get('tkey'):
            state['tkey'] = key
            w('tasks', ids=state['ids'], line_status=s, done=done,
              current=m.current_navigation_task)
        state['status'] = s
        state['done'] = done

    node.create_subscription(NavSatFix, '/ben/sensors/nav/position', on_fix, 10)
    node.create_subscription(Odometry, '/ben/odom', on_odom, 10)
    for t in ('/ben/plan', '/ben/transformed_global_plan', '/ben/received_global_plan'):
        node.create_subscription(Path, t, on_path(t), 10)
    cm_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                        durability=DurabilityPolicy.TRANSIENT_LOCAL)
    node.create_subscription(OccupancyGrid, '/ben/local_costmap/costmap', on_costmap, cm_qos)
    node.create_subscription(TaskFeedback, '/ben/marine/status/mission_tasks', on_tasks, 10)
    mode = node.create_publisher(String, '/ben/piloting_mode', 10)
    mission = node.create_publisher(String, '/ben/marine/mission_manager/command', 10)

    def spin(s):
        end = time.monotonic() + s
        while time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.05)

    # start position and heading
    deadline = time.monotonic() + 30
    while (state['fix'] is None or state['odom'] is None) and time.monotonic() < deadline:
        spin(0.2)
    deadline = time.monotonic() + 30
    while (mode.get_subscription_count() == 0 or mission.get_subscription_count() == 0) \
            and time.monotonic() < deadline:
        spin(0.2)
    result = {'start_fix': state['fix']}
    if state['fix'] is None or state['odom'] is None:
        result['outcome'] = 'no_fix'
        json.dump(result, open(os.path.join(a.out, 'result.json'), 'w'), indent=1)
        return 1
    start = state['fix']
    yaw = yaw_of(state['odom'].pose.pose.orientation)
    heading = (90.0 - math.degrees(yaw)) % 360.0   # odom yaw is ENU
    first = st.offset_position(start, heading, a.lead)
    last = st.offset_position(start, heading, a.lead + a.length)
    command = st.mission_command(st.line_mission(label, first, last, a.speed))
    result.update(heading=round(heading, 1), first=first, last=last, command=command)
    w('mission', heading=heading, first=first, last=last, start=start)

    probe_done = False
    probe = {}
    accepted = False
    sent = 0
    next_send = 0.0
    t_send0 = time.time()
    deadline = time.monotonic() + 240.0
    while not accepted and time.monotonic() < deadline:
        if time.monotonic() >= next_send:
            mode.publish(String(data='autonomous'))
            mission.publish(String(data=command))
            sent += 1
            w('sent', n=sent)
            next_send = time.monotonic() + 60.0
        spin(0.5)
        accepted = st.tasks_acknowledge(state['ids'], label)
    result.update(accepted=accepted, sent=sent, accept_s=round(time.time() - t_send0, 1))

    t0 = time.monotonic()
    reached, distance, travelled = False, None, 0.0
    failed_at = None
    log_pos = 0
    coasted_at = None
    followed = False
    while accepted and time.monotonic() - t0 < a.watch:
        spin(1.0)
        fix = state['fix']
        distance = st.metres(fix, last) if fix else None
        travelled = st.metres(start, fix) if fix else 0.0
        # Stage 3: position alone is not a pass. The boat can coast down the line on the
        # approach path without ever following it (#36 Stage 1, run 1). The line counts only
        # if the controller was sent the line's own path, or the line task finished unfailed.
        at_end = st.line_reached(travelled, a.length, distance, state['status'])
        followed = line_followed(state, line_id, a.length)
        if at_end and coasted_at is None and not followed:
            coasted_at = round(time.monotonic() - t0, 1)
        reached = at_end and followed
        if reached:
            break
        if 'fail' in state['status'].lower():
            if failed_at is None:
                failed_at = time.monotonic()
            elif time.monotonic() - failed_at > 5.0:
                break
        if not probe_done:
            try:
                with open(a.log, 'rb') as f:
                    f.seek(log_pos)
                    chunk = f.read()
                    log_pos += len(chunk)
                if any(b'get datasets service is not ready' in ln and b'local_costmap' in ln
                       for ln in chunk.splitlines()):
                    probe_done = True
                    probe = fresh_probe(fix or start, a.out)
            except OSError:
                pass

    result.update(reached=reached, travelled=round(travelled, 1),
                  distance_to_end=None if distance is None else round(distance, 1),
                  line_status=state['status'], watched_s=round(time.monotonic() - t0, 1),
                  tasks=state['ids'], probe=probe, line_path_sent=line_path_sent(state, a.length),
                  line_task_done=line_id in state['done'], followed=followed,
                  at_end_without_following_s=coasted_at,
                  received_plans=len(state['rplan_ends']))
    result['outcome'] = 'line_reached' if reached else ('failed' if 'fail' in state['status'].lower()
                                                        else ('not_accepted' if not accepted
                                                              else 'timeout'))
    mode.publish(String(data='manual'))
    mission.publish(String(data='clear_tasks'))
    spin(1.0)
    json.dump(result, open(os.path.join(a.out, 'result.json'), 'w'), indent=1)
    rec.close()
    node.destroy_node()
    rclpy.try_shutdown()
    print(json.dumps({k: result[k] for k in ('outcome', 'travelled', 'distance_to_end',
                                              'line_status', 'watched_s')}))
    return 0


def line_path_sent(state, length):
    """Whether the controller got a path that ends well away from the first (approach) one.

    The approach plan ends at the line's start; re-plans of it end there too. The line's own
    path ends at the line's far end, ``length`` metres on: any received plan ending more than
    half the line from the approach's end is taken as the line's.
    """
    ends = state['rplan_ends']
    if len(ends) < 2:
        return False
    x0, y0 = ends[0]
    return any(math.hypot(x - x0, y - y0) > 0.5 * length for x, y in ends[1:])


def line_followed(state, line_id, length):
    """The line's path was sent to the controller, or the line task is done and not failed."""
    done_ok = line_id in state['done'] and 'fail' not in (state['status'] or '').lower()
    return done_ok or line_path_sent(state, length)


def fresh_probe(fix, out):
    """From new processes: a timed get_datasets call, and s57_grids' lifecycle state."""
    lat, lon = fix
    req = ('{bounds: {min_pt: {latitude: %f, longitude: %f}, max_pt: {latitude: %f, '
           'longitude: %f}}, minimum_scale: 2.0}' % (lat - 0.005, lon - 0.007, lat + 0.005,
                                                       lon + 0.007))
    r = {'t': round(time.time(), 3)}
    t = time.monotonic()
    cp = subprocess.run(['timeout', '30', 'ros2', 'service', 'call', '/ben/s57/get_datasets',
                         's57_msgs/srv/GetDatasets', req], capture_output=True, text=True)
    r['call_s'] = round(time.monotonic() - t, 2)
    r['call_rc'] = cp.returncode
    r['call_reply'] = 'response:' in cp.stdout
    r['call_datasets'] = cp.stdout.count("label='")
    t = time.monotonic()
    lc = subprocess.run(['timeout', '30', 'ros2', 'lifecycle', 'get', '/ben/s57/s57_grids',
                         '--no-daemon'], capture_output=True, text=True)
    r['lifecycle_s'] = round(time.monotonic() - t, 2)
    r['lifecycle'] = (lc.stdout.strip().splitlines() or [lc.stderr.strip()[-120:]])[-1]
    sl = subprocess.run(['timeout', '30', 'ros2', 'service', 'list', '--no-daemon'],
                        capture_output=True, text=True)
    r['service_listed'] = '/ben/s57/get_datasets' in sl.stdout
    with open(os.path.join(out, 'fresh_probe.txt'), 'w') as f:
        f.write(json.dumps(r) + '\n--- call stdout (head)\n' + cp.stdout[:1500]
                + '\n--- call stderr\n' + cp.stderr[-1500:])
    return r


if __name__ == '__main__':
    sys.exit(main())
