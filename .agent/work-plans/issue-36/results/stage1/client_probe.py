#!/usr/bin/env python3
"""
Probe /ben/s57/get_datasets from plain rclpy clients, outside Nav2 (ben_project11#36, step 4).

Each client acts as s57_layer's does: every 0.2 s, if a request is pending and older than 5 s
it is pruned; with none pending, it sends one if ``service_is_ready()``, else counts a
"not ready". Readiness changes, sends, replies (with latency) and prunes go to ``--out`` as
JSON lines; a summary per client goes to stdout at the end.

Modes:

- ``standalone``: one process, no sim. Client **c** is created first; 5 s later this script
  starts ``s57_grids_node`` (namespace /ben/s57, configured and activated through its
  lifecycle services) and at the same moment creates client **a**; 60 s after that it creates
  client **b**. It runs ``--seconds`` (600) from the server start, then stops the server.
  The RMW is the caller's (rmw_zenoh_cpp with a router on 7447, or Fast DDS).
- ``sim``: beside the full sim. Client **c** is created at start (mission_run.bash starts this
  as soon as start_ben_sim.bash has its router, before s57_grids is up); client **b** is
  created ``--late`` (60) s later. It runs until INT or ``--seconds``.

Beside the service clients, it subscribes (transient_local, depth 1, as s57_layer does) to the
11 chart grid topics: set ``early`` at start, set ``late`` with client b, and logs the first
message of each topic per set.
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import time

SERVICE = '/ben/s57/get_datasets'
# The request's south-west corner. In sim mode, around the ben sim's start. Standalone, a box
# at 0 N 0 E with no chart: a matching chart would start a grid job, and s57_grids aborts
# (tf2::LookupException, no "map" frame) without the sim's TF tree.
BOUNDS_ORIGIN = (43.068, -70.718)
# the charts s57_grids precomputes around the ben sim's start (seen in every run)
GRID_LABELS = ('US2ATLPD', 'US2EC03M', 'US2EC04M', 'US3MA1CC', 'US4NH1BD', 'US5PSMBC',
               'US5PSMBD', 'US5PSMBE', 'US5PSMCC', 'US5PSMCD', 'US5PSMCE')


class Probe:
    def __init__(self, node, name, srv_type, rec):
        self.name, self.rec = name, rec
        self.client = node.create_client(srv_type, SERVICE)
        self.srv_type = srv_type
        self.created = time.time()
        self.ready = None
        self.pending = None   # (seq, t_sent, future)
        self.seq = 0
        self.n = {'sent': 0, 'replies': 0, 'pruned': 0, 'notready': 0, 'readiness_changes': 0}
        self.lat = []
        self.first_ready = None
        self.log('created')

    def log(self, ev, **kw):
        kw.update(ev=ev, client=self.name, t=round(time.time(), 3))
        self.rec.write(json.dumps(kw) + '\n')
        self.rec.flush()

    def tick(self):
        now = time.time()
        r = self.client.service_is_ready()
        if r != self.ready:
            self.n['readiness_changes'] += self.ready is not None
            self.ready = r
            self.log('ready' if r else 'not_ready')
            if r and self.first_ready is None:
                self.first_ready = now - self.created
        if self.pending:
            seq, ts, fut = self.pending
            if fut.done():
                self.lat.append(now - ts)
                self.n['replies'] += 1
                if len(self.lat) <= 3 or now - ts > 1.0:
                    self.log('reply', seq=seq, latency=round(now - ts, 3))
                self.pending = None
            elif now - ts > 5.0:
                self.client.remove_pending_request(fut)
                self.n['pruned'] += 1
                self.log('pruned', seq=seq)
                self.pending = None
        if not self.pending:
            if r:
                req = self.srv_type.Request()
                lat, lon = BOUNDS_ORIGIN
                req.bounds.min_pt.latitude, req.bounds.min_pt.longitude = lat, lon
                req.bounds.max_pt.latitude, req.bounds.max_pt.longitude = lat + 0.01, lon + 0.015
                req.minimum_scale = 2.0
                self.seq += 1
                self.pending = (self.seq, now, self.client.call_async(req))
                self.n['sent'] += 1
            else:
                self.n['notready'] += 1

    def summary(self):
        lat = sorted(self.lat)
        q = (lambda p: round(lat[min(len(lat) - 1, int(p * len(lat)))], 3)) if lat else (lambda p: None)
        return dict(client=self.name, first_ready_s=None if self.first_ready is None
                    else round(self.first_ready, 2), ready_at_end=self.ready, **self.n,
                    lat_p50=q(0.5), lat_p99=q(0.99), lat_max=q(1.0))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--mode', choices=('standalone', 'sim'), required=True)
    p.add_argument('--seconds', type=float, default=600.0)
    p.add_argument('--late', type=float, default=60.0)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    global BOUNDS_ORIGIN
    if a.mode == 'standalone':
        BOUNDS_ORIGIN = (0.0, 0.0)

    import rclpy
    from rclpy.executors import SingleThreadedExecutor
    from s57_msgs.srv import GetDatasets
    from lifecycle_msgs.srv import ChangeState
    from lifecycle_msgs.msg import Transition

    stop = {'now': False}
    signal.signal(signal.SIGINT, lambda *_: stop.__setitem__('now', True))
    signal.signal(signal.SIGTERM, lambda *_: stop.__setitem__('now', True))
    rclpy.init(signal_handler_options=rclpy.signals.SignalHandlerOptions.NO)
    node = rclpy.create_node('issue36_client_probe')
    ex = SingleThreadedExecutor()
    ex.add_node(node)
    rec = open(a.out, 'w')
    rec.write(json.dumps({'ev': 'start', 'mode': a.mode, 't': round(time.time(), 3),
                          'rmw': os.environ.get('RMW_IMPLEMENTATION', 'default'),
                          'domain': os.environ.get('ROS_DOMAIN_ID')}) + '\n')
    probes = [Probe(node, 'c', GetDatasets, rec)]
    # the chart grids, transient_local as s57_layer subscribes: set 'early' now (before the
    # publishers exist in sim mode: a publish after subscribe), set 'late' with client b (a late
    # joiner). Each logs its first message per topic.
    from grid_map_msgs.msg import GridMap
    from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
    gqos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                      reliability=ReliabilityPolicy.RELIABLE)
    got = {}
    gsubs = []

    def grid_set(name):
        for label in GRID_LABELS:
            topic = '/ben/s57/datasets/%s_000' % label

            def cb(m, name=name, label=label):
                if (name, label) not in got:
                    got[(name, label)] = time.time()
                    rec.write(json.dumps({'ev': 'grid', 'set': name, 'label': label,
                                          't': round(time.time(), 3)}) + '\n')
            gsubs.append(node.create_subscription(GridMap, topic, cb, gqos))
        rec.write(json.dumps({'ev': 'grid_set', 'set': name, 't': round(time.time(), 3)}) + '\n')
    grid_set('early')
    server = None
    t_server = None
    t0 = time.time()
    lc = {'client': None, 'future': None, 'step': 0}

    def spin(s):
        end = time.time() + s
        while time.time() < end and not stop['now']:
            ex.spin_once(timeout_sec=0.02)

    next_tick = time.time()
    limit = a.seconds + (5.0 if a.mode == 'standalone' else 0.0)
    while not stop['now'] and time.time() - t0 < limit:
        if a.mode == 'standalone' and server is None and time.time() - t0 >= 5.0:
            server = subprocess.Popen(
                ['ros2', 'run', 's57_grids', 's57_grids_node', '--ros-args',
                 '-r', '__ns:=/ben/s57', '-r', '__node:=s57_grids'],
                stdout=open(a.out + '.server.log', 'w'), stderr=subprocess.STDOUT,
                start_new_session=True)
            t_server = time.time()
            probes.append(Probe(node, 'a', GetDatasets, rec))
            rec.write(json.dumps({'ev': 'server_started', 't': round(t_server, 3)}) + '\n')
        if server is not None and lc['step'] < 2:
            # configure, then activate, as s57_grids_launch.py's LifecycleTransition does;
            # asynchronous, so the probes keep ticking
            if lc['client'] is None:
                lc['client'] = node.create_client(ChangeState, '/ben/s57/s57_grids/change_state')
            if lc['future'] is None and lc['client'].service_is_ready():
                lc['future'] = lc['client'].call_async(
                    ChangeState.Request(transition=Transition(id=(1, 3)[lc['step']])))
            elif lc['future'] is not None and lc['future'].done():
                r = lc['future'].result()
                rec.write(json.dumps({'ev': 'server_lifecycle', 'transition': (1, 3)[lc['step']],
                                      'success': bool(r and r.success),
                                      't': round(time.time(), 3)}) + '\n')
                lc['step'] += 1
                lc['future'] = None
        late_base = t_server if a.mode == 'standalone' else t0
        if late_base and time.time() - late_base >= a.late and \
                not any(pr.name == 'b' for pr in probes):
            probes.append(Probe(node, 'b', GetDatasets, rec))
            grid_set('late')
        if time.time() >= next_tick:
            for pr in probes:
                pr.tick()
            next_tick += 0.2
        spin(0.02)
    out = [pr.summary() for pr in probes]
    out.append({'grids_early': sorted(lb for (nm, lb) in got if nm == 'early'),
                'grids_late': sorted(lb for (nm, lb) in got if nm == 'late')})
    rec.write(json.dumps({'ev': 'end', 't': round(time.time(), 3), 'summary': out}) + '\n')
    rec.close()
    if server is not None:
        os.killpg(server.pid, signal.SIGINT)
        try:
            server.wait(15)
        except subprocess.TimeoutExpired:
            os.killpg(server.pid, signal.SIGKILL)
            server.wait()
    print(json.dumps(out))
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    sys.exit(main())
