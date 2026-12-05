#!/usr/bin/env python3
"""
Turn the Stage 1 run directories into runs.csv and per-run log excerpts (ben_project11#36, Stage 2 verification and Stage 3).

    analyze.py <runs_dir> <results_dir>

Reads each <runs_dir>/run-<n>/{run.env,launch.log,result.json,record.jsonl,fresh_probe.txt}
and writes <results_dir>/runs.csv (one row per run) and <results_dir>/excerpts/run-<n>.txt
(the classifying log lines, ANSI stripped).
"""
import csv
import glob
import json
import os
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;]*m')
STAMP = re.compile(r'\[(\d{10}\.\d+)\]')
ABORT = re.compile(r'\[([^\]]+)\]: \[([a-z_]+)\] \[ActionServer\] Aborting handle\. '
                   r"error_code:(\d+), error_msg:'(.*)'\.")
KEYS = ('NavigatorMutex', 'not ready', "hasn't replied", 'already pending', '0 poses',
        'Aborting handle', 'TaskNavigator: Received goal', 'TaskNavigator: Preempting',
        'mission_manager: sending goal', 'Goal accepted', 'Goal rejected', 'IsPathValid',
        'Costmap timed out', 'process has died', 'Failed to get datasets',
        'failed to send response', 'unknown expr_id', 'zenoh::', 'rmw_zenoh_cpp]')


def stamp(line):
    m = STAMP.search(line)
    return float(m.group(1)) if m else None


def first_t(lines, pred):
    for ln in lines:
        if pred(ln):
            return stamp(ln)
    return None


def rel(t, t0):
    return '' if t is None or t0 is None else '%.1f' % (t - t0)


def analyze(d):
    n = int(d.rsplit('-', 1)[1])
    env = open(os.path.join(d, 'run.env')).read() if os.path.exists(os.path.join(d, 'run.env')) else ''
    lines = [ANSI.sub('', ln.rstrip('\n')) for ln in open(os.path.join(d, 'launch.log'),
                                                         errors='replace')]
    res = {}
    if os.path.exists(os.path.join(d, 'result.json')):
        res = json.load(open(os.path.join(d, 'result.json')))
    recs = []
    if os.path.exists(os.path.join(d, 'record.jsonl')):
        recs = [json.loads(x) for x in open(os.path.join(d, 'record.jsonl')) if x.strip()]
    sent = [r['t'] for r in recs if r['kind'] == 'sent']
    t0 = sent[0] if sent else None
    # before the harness INT: lines stamped before the record ends (launch's own lines have none)
    t_end = max((r['t'] for r in recs), default=None)

    def run_lines(pred):
        return [ln for ln in lines if pred(ln) and (t_end is None or (stamp(ln) or 0) <= t_end + 2)]

    loc = lambda ln: 'local_costmap' in ln   # noqa: E731
    glob_ = lambda ln: 'global_costmap' in ln   # noqa: E731
    s57 = {}
    for side, f in (('local', loc), ('global', glob_)):
        for key, txt in (('pruned', "hasn't replied"), ('notready', 'not ready, not sending'),
                         ('pending', 'already pending')):
            ls = run_lines(lambda ln, f=f, txt=txt: f(ln) and txt in ln)
            s57['%s_%s' % (side, key)] = len(ls)
            s57['%s_%s_first' % (side, key)] = rel(stamp(ls[0]) if ls else None, t0)
    aborts = []
    for ln in run_lines(lambda ln: 'Aborting handle' in ln):
        m = ABORT.search(ln)
        if m and m.group(2) in ('follow_path', 'compute_path_to_pose', 'compute_path_through_poses',
                                'run_tasks', 'smooth_path', 'follow_waypoints'):
            if m.group(2) == 'run_tasks' and m.group(3) == '0':
                continue   # a replaced pending goal, counted with NavigatorMutex below
            aborts.append('%s@%s:%s %s' % (m.group(2), rel(stamp(ln), t0), m.group(3),
                                           m.group(4)[:60]))
    mutex = run_lines(lambda ln: 'NavigatorMutex' in ln)
    mutex_proc = sorted({ln.split(']', 1)[0].lstrip('[') for ln in mutex})
    recv = run_lines(lambda ln: 'TaskNavigator: Received goal' in ln)
    pre = run_lines(lambda ln: 'TaskNavigator: Preempting goal' in ln)
    sendg = run_lines(lambda ln: 'mission_manager: sending goal' in ln)
    # each NavigatorMutex line: the nearest Received goal before it, and the goals in flight
    mutex_detail = []
    for ln in mutex:
        t = stamp(ln)
        rb = [stamp(x) for x in recv if stamp(x) <= t]
        sb = [stamp(x) for x in sendg if stamp(x) <= t and t - stamp(x) < 1.0]
        mutex_detail.append('%s(recv-%.1fms,sends<1s=%d)' % (
            rel(t, t0), (t - rb[-1]) * 1e3 if rb else -1, len(sb)))
    zero = run_lines(lambda ln: '0 poses' in ln)
    zero_eval = []
    for ln in zero[:3]:
        t = stamp(ln)
        zero_eval.append(plan_in_window(recs, t))
    zerr = run_lines(lambda ln: ln.startswith('[controller_server') and
                     re.search(r'(ERROR|WARN).*zenoh', ln) is not None)
    zall = run_lines(lambda ln: re.search(r'\x1b?(ERROR|WARN)\s.*zenoh::', ln) is not None)
    # s57 grids: ready at the server, received by each costmap, and when each costmap started
    grids = {'ready': {}, 'local': {}, 'global': {}}
    starts = {}
    for ln in lines:
        m = re.search(r'Grid ready: ([A-Z0-9_]+)\.000', ln)
        if m:
            grids['ready'].setdefault(m.group(1), stamp(ln))
        m = re.search(r'(local|global)_costmap\]: Received grid map for grid: ([A-Z0-9_]+)', ln)
        if m:
            grids[m.group(1)].setdefault(m.group(2), stamp(ln))
        m = re.search(r'(local|global)_costmap\]: start$', ln)
        if m:
            starts.setdefault(m.group(1), stamp(ln))
    planner_timeouts = len(run_lines(lambda ln: 'planner_server' in ln and 'Costmap timed out' in ln
                                     and 'Aborting' not in ln))
    controller_timeouts = len(run_lines(lambda ln: 'controller_server' in ln and
                                        'Costmap timed out' in ln and 'Aborting' not in ln))
    probe = res.get('probe') or {}
    m_router = re.search(r"router='([^']*)'", env)
    m_hold = re.search(r"holders='([^']*)'", env)
    m_up = re.search(r'up=(\w+) after (\d+) s', env)
    row = {
        'run': n, 'domain': (re.search(r'dom=(\d+)', env) or [None, ''])[1],
        'up': m_up.group(1) if m_up else '', 'up_s': m_up.group(2) if m_up else '',
        'outcome': res.get('outcome', 'no_result'), 'line_status': res.get('line_status', ''),
        'travelled_m': res.get('travelled', ''), 'to_end_m': res.get('distance_to_end', ''),
        'watched_s': res.get('watched_s', ''), 'accept_s': res.get('accept_s', ''),
        'heading': res.get('heading', ''),
        'followed': res.get('followed', ''), 'line_path_sent': res.get('line_path_sent', ''),
        'line_task_done': res.get('line_task_done', ''),
        'received_plans': res.get('received_plans', ''),
        'at_end_without_following_s': res.get('at_end_without_following_s', ''),
        'past_end_logs': len(run_lines(lambda ln: 'CrabbingPathFollower: past the end' in ln)),
        'goal_reached_logs': len(run_lines(lambda ln: 'Reached the goal!' in ln)),
        'aborts': '; '.join(aborts),
        **s57,
        'fresh_call_s': probe.get('call_s', ''), 'fresh_reply': probe.get('call_reply', ''),
        'fresh_s57_lifecycle': probe.get('lifecycle', ''),
        'fresh_service_listed': probe.get('service_listed', ''),
        'zero_pose_n': len(zero), 'zero_pose_eval': ' | '.join(zero_eval),
        'ispathvalid_fail': len(run_lines(lambda ln: 'IsPathValid service failed' in ln)),
        'mutex_n': len(mutex), 'mutex_proc': ';'.join(mutex_proc),
        'mutex_detail': ' '.join(mutex_detail),
        'recv_goal_n': len(recv), 'preempt_n': len(pre), 'mm_send_goal_n': len(sendg),
        'planner_costmap_timeouts': planner_timeouts,
        'controller_costmap_timeouts': controller_timeouts,
        '_grids': grids, '_starts': starts,
        'cs_zenoh_warn_err': len(zerr), 'all_zenoh_warn_err': len(zall),
        'router': m_router.group(1) if m_router else '',
        'holders_after': m_hold.group(1) if m_hold else '',
    }
    # zenoh's own lines only from the stuck-client candidates (controller_server, s57_grids)
    exc = [ln for ln in lines if any(k in ln for k in KEYS) and not ln.startswith('[rviz2')
           and ('zenoh' not in ln.split(']', 1)[-1][:60] or
                ln.startswith(('[controller_server', '[s57_grids')))]
    return row, exc


def plan_in_window(recs, t):
    """At a 0-pose abort: the latest global plan, local costmap window and boat pose before t."""
    def last(kind, topic=None):
        c = [r for r in recs if r['kind'] == kind and r['t'] <= t + 0.2 and
             (topic is None or r.get('topic') == topic)]
        return c[-1] if c else None
    plan = last('path', '/ben/plan')
    rplan = last('path', '/ben/received_global_plan')
    cm = last('costmap')
    od = last('odom')
    if not cm:
        return 'no costmap'
    x0, y0 = cm['ox'], cm['oy']
    x1, y1 = x0 + cm['width'] * cm['res'], y0 + cm['height'] * cm['res']

    def inside(p):
        return p is not None and x0 <= p[0] <= x1 and y0 <= p[1] <= y1
    out = ['cm[%s age %.1fs x %.0f..%.0f y %.0f..%.0f]' % (cm['frame'], t - cm['t'], x0, x1, y0, y1)]
    if od:
        out.append('boat[%s %.0f,%.0f in=%s]' % (od['frame'], od['x'], od['y'],
                                                inside((od['x'], od['y']))))
    for nm, p in (('plan', plan), ('rplan', rplan)):
        if p:
            out.append('%s[%s n=%d age %.1fs first=%s in=%s last=%s in=%s]' % (
                nm, p['frame'], p['n'], t - p['t'], p['first'], inside(p['first']),
                p['last'], inside(p['last'])))
    return ' '.join(out)


def main():
    runs, results = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.join(results, 'excerpts'), exist_ok=True)
    rows = []
    for d in sorted(glob.glob(os.path.join(runs, 'run-*')), key=lambda p: int(p.rsplit('-', 1)[1])):
        if not os.path.exists(os.path.join(d, 'launch.log')):
            continue
        row, exc = analyze(d)
        rows.append(row)
        with open(os.path.join(results, 'excerpts', 'run-%d.txt' % row['run']), 'w') as f:
            f.write('\n'.join(ln[:260] for ln in exc[:400]) + '\n')
    # the grids each costmap subscribes to depend only on the start position, the same in
    # every run: expected = the union received across runs; missing = expected - received
    exp = {side: set().union(*(r['_grids'][side] for r in rows)) for side in ('local', 'global')}
    for r in rows:
        g, st = r.pop('_grids'), r.pop('_starts')
        for side in ('local', 'global'):
            miss = sorted(exp[side] - set(g[side]))
            desc = []
            for lab in miss:
                rt, s0 = g['ready'].get(lab), st.get(side)
                when = ('never ready' if rt is None else
                        'ready %+.2fs vs %s start (%s)' % (rt - s0, side,
                                                          'published after subscribe likely'
                                                          if rt > s0 else 'late joiner')
                        if s0 else 'ready, no start line')
                desc.append('%s %s' % (lab, when))
            r['%s_grids_rx' % side] = '%d/%d' % (len(g[side]), len(exp[side]))
            r['%s_grids_missing' % side] = '; '.join(desc)
        r['grids_ready'] = len(g['ready'])
        modes = []
        if r['planner_costmap_timeouts'] or r['local_grids_missing'] or r['global_grids_missing']:
            modes.append('A')
        # B is the controller stuck past the end of the approach path: its "past the end" log,
        # or the 0-pose abort it ends in. Reaching the end with no controller goal at all (the
        # boat drifting after the navigator gave up) is not B; it shows as drifted.
        if r['zero_pose_n'] or (r['past_end_logs'] and not r['line_path_sent']):
            modes.append('B')
        elif r['at_end_without_following_s'] not in ('', None):
            modes.append('drifted')
        r['mode'] = '+'.join(modes) or ('pass' if r['outcome'] == 'line_reached' else 'other')
    with open(os.path.join(results, 'runs.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r['run'], r['mode'], r['outcome'], 'followed', r['followed'], 'plans', r['received_plans'], (r['aborts'] or '-')[:70], '| local notready',
              r['local_notready'], 'pruned', r['local_pruned'], '| zero', r['zero_pose_n'],
              '| mutex', r['mutex_n'], '| grids L', r['local_grids_rx'], 'G', r['global_grids_rx'],
              r['local_grids_missing'], '/', r['global_grids_missing'])


if __name__ == '__main__':
    main()
