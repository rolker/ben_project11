#!/usr/bin/env python3
"""Summarize results.csv per configuration for issue #35 (Stage 1)."""
import csv, sys, statistics as st
from collections import defaultdict, Counter

import os, re
CSV = sys.argv[1]; OUT = os.path.dirname(os.path.abspath(CSV))
rows = list(csv.DictReader(open(CSV)))
ANSI = re.compile(r'\x1b\[[0-9;]*m')
ABSENT = re.compile(r'Invalid frame ID "[^"]*/map_tide"|to \S*/map_tide to become available')
NAV2 = re.compile(r'^\[ERROR\] \[(bt_navigator|controller_server|planner_server|smoother_server|behavior_server|velocity_smoother|collision_monitor|waypoint_follower|opennav_docking|manda_coverage_action_server|lifecycle_manager|component_container_isolated)-\d+\]: process has died \[pid \d+, exit code (-?\d+)')
for r in rows:  # re-read the log and the estimator query: fields the harness got wrong or did not have
    d = os.path.join(OUT, f"{r['config']}-{r['run']}")
    r['mt_absent'] = r['mt_absent_after'] = 0; r['crash_exit'] = ''; r['shm_hang'] = False
    try:
        lines = [ANSI.sub('', l).rstrip('\r\n') for l in open(os.path.join(d, 'launch.log'), errors='replace')]
    except OSError:
        continue
    end = next((i for i, l in enumerate(lines) if "sending signal 'SIGINT'" in l), len(lines))
    r['shm_hang'] = not any(re.match(r'^\[asv_sim-\d+\] ', l) for l in lines[:end])   # port-7013 signature: the sim never got past participant setup
    cls = next((i for i, l in enumerate(lines[:end]) if 'Managed nodes are active' in l or 'Aborting bringup' in l or NAV2.search(l)), end)
    for i, l in enumerate(lines[:end]):
        if ABSENT.search(l):
            r['mt_absent'] += 1
            if i > cls: r['mt_absent_after'] += 1
        m = NAV2.search(l)
        if m and not r['crash_exit']: r['crash_exit'] = f'{m.group(1)} {m.group(2)}'
    try:
        st_line = next((ANSI.sub('', l).strip() for l in open(os.path.join(d, 'sse.out')) if re.match(r'^[a-z]+ \[\d+\]$', ANSI.sub('', l).strip())), '')
        if st_line: r['sea_surface_estimator_state'] = st_line
    except OSError:
        pass
EXPECT = {  # (range, server, rmw) per configuration table
    'base': ('', '', 'rmw_fastrtps_cpp'), 'compose': ('', '', 'rmw_fastrtps_cpp'),
    'localhost': ('LOCALHOST', '', 'rmw_fastrtps_cpp'), 'compose_localhost': ('LOCALHOST', '', 'rmw_fastrtps_cpp'),
    'dserver': ('', '127.0.0.1:11811', 'rmw_fastrtps_cpp'), 'cyclone': ('', '', 'rmw_cyclonedds_cpp'),
    'zenoh': ('', '', 'rmw_zenoh_cpp'),
}

def void_reason(r):
    if r['result'] == 'domain_held': return 'domain_held'
    if r['domain_check'] != 'clean': return r['domain_check']
    if r['config'] == 'zenoh' and r['router'] != 'up': return 'router down'
    if (r['range'], r['server'], r['rmw']) != EXPECT.get(r['config'], ()): return 'env leak'
    return ''

def steps(r):
    out = {}
    for s in r.get('step_gaps', '').split(';'):
        s = s.strip()
        if s:
            name, g = s.rsplit(' ', 1); out[name] = float(g)
    return out

# per-step reference from passing base runs
ref = defaultdict(list)
for r in rows:
    if r['config'] == 'base' and r['result'] == 'pass' and not void_reason(r):
        for k, g in steps(r).items(): ref[k].append(g)
REF_SRC = 'passing base runs'
if sum(1 for r in rows if r['config'] == 'base' and r['result'] == 'pass') < 3:
    REF_SRC = 'all passing runs (base has fewer than 3 passes)'; ref = defaultdict(list)
    for r in rows:
        if r['result'] == 'pass' and not void_reason(r):
            for k, g in steps(r).items(): ref[k].append(g)
REF = {k: (st.median(v), max(v)) for k, v in ref.items()}

def slow_steps(r):
    """steps slower than every passing base run of the same step (and over 1 s)"""
    out = []
    for k, g in steps(r).items():
        if k in REF and g > REF[k][1] and g > 1.0: out.append(f'{k} {g:.1f}')
    return out

def sse_sig(r):
    sig = []
    if 'sea_surface_estimator' in r['reply_lost']: sig.append('reply_lost')
    if 'sea_surface_estimator/change_state' in r['change_state_abandoned']: sig.append('change_state_abandoned')
    if r['sea_surface_estimator_state'] and not r['sea_surface_estimator_state'].startswith('active'):
        sig.append('state=' + r['sea_surface_estimator_state'])
    if r['sse_died'] not in ('', '0'): sig.append('sse_died=' + r['sse_died'])
    return sig

def rng(v):
    v = [float(x) for x in v if x not in ('', None)]
    return f'{min(v):.1f}-{max(v):.1f}' if v else '-'

by = defaultdict(list)
for r in rows: by[r['config']].append(r)
print('## Per configuration\n')
print('| config | runs | pass | fail | timeout+exited / crash | pindex | void | median s to active | stalled servers | failed node | open step (hang) | procs / rmw_procs | max gap median / max | steps slower than any base pass | map_tide-absent lines median (runs still absent after classification) | #96 sse signatures | load1 max | cpu PSI10 max | io PSI10 max |')
print('|' + '---|' * 19)
for c, rs in by.items():
    voids = [r for r in rs if void_reason(r)]; ok = [r for r in rs if not void_reason(r)]
    res = Counter(r['result'] for r in ok)
    secs = [float(r['secs']) for r in ok if r['result'] == 'pass']
    stalls = Counter(s for r in ok for s in r['stall'].split(';') if s)
    fnodes = Counter(s for r in ok for s in r.get('failed_node', '').split(';') if s)
    opens = [r['open_step'] for r in ok if r.get('open_step')]
    procs = sorted({r['procs'] for r in ok}); rp = sorted({r.get('rmw_procs', '') for r in ok} - {''})
    gaps = [float(r['max_gap_s']) for r in ok if r['max_gap_s']]
    slow = Counter(s.rsplit(' ', 1)[0] for r in ok for s in slow_steps(r))
    mt = [r['mt_absent'] for r in ok]
    late = sum(1 for r in ok if r['mt_absent_after'] > 0)
    sig = Counter(s.split('=')[0] for r in ok for s in sse_sig(r))
    print(f"| {c} | {len(rs)} | {res['pass']} | {res['fail']} | {res['timeout'] + res['exited']}/{res['crash']} | {res['pindex']} | {len(voids)} | "
          f"{st.median(secs):.1f} | " if secs else f"| {c} | {len(rs)} | {res['pass']} | {res['fail']} | {res['timeout'] + res['exited']}/{res['crash']} | {res['pindex']} | {len(voids)} | - | ", end='')
    print(f"{'; '.join(f'{k} x{v}' for k, v in stalls.items()) or '-'} | {'; '.join(f'{k} x{v}' for k, v in fnodes.items()) or '-'} | "
          f"{'; '.join(opens) or '-'} | {'/'.join(procs)} / {'/'.join(rp) or '-'} | "
          f"{(f'{st.median(gaps):.1f} / {max(gaps):.1f}') if gaps else '-'} | {'; '.join(f'{k} x{v}' for k, v in slow.items()) or '-'} | "
          f"{(st.median(mt) if mt else '-')} ({late}) | {'; '.join(f'{k} x{v}' for k, v in sig.items()) or '-'} | "
          f"{rng(r['max_load1'] for r in ok)} | {rng(r['max_cpu_psi10'] for r in ok)} | {rng(r['max_io_psi10'] for r in ok)} |")

print(f'\n## Step reference from {REF_SRC} (median / max s)\n')
for k, (m, x) in sorted(REF.items(), key=lambda kv: -kv[1][1]):
    print(f'- {k}: {m:.2f} / {x:.2f}')

print('\n## Void rows\n')
for r in rows:
    if void_reason(r): print(f"- {r['config']} run {r['run']}: {void_reason(r)}")

print('\n## Non-pass rows\n')
for r in rows:
    if r['result'] != 'pass' and not void_reason(r):
        print(f"- {r['config']} run {r['run']}: {r['result']} at {float(r['secs']):.0f}s; stall={r['stall'] or '-'}; failed_node={r.get('failed_node') or '-'}; died={r['crash_exit'] or '-'}; "
              f"open={r.get('open_step') or '-'}; slow={'; '.join(slow_steps(r)) or '-'}; map_tide_absent={r['mt_absent']} after={r['mt_absent_after']}; "
              f"sse={'; '.join(sse_sig(r)) or 'active'}; load1={r['max_load1']} cpu={r['max_cpu_psi10']}")

print('\n## map_tide rule\n')
for r in rows:
    if void_reason(r): continue
    if r['mt_absent_after'] > 0 or sse_sig(r):
        print(f"- {r['config']} run {r['run']} {r['result']}: map_tide_absent={r['mt_absent']} after={r['mt_absent_after']} sse={'; '.join(sse_sig(r)) or 'active'}")

print('\n## Per configuration, rows with the SHM-hang signature set aside\n')
print('| config | runs | shm-hang rows | remaining | pass | fail | timeout+exited / crash |')
print('|---|---|---|---|---|---|---|')
for c, rs in by.items():
    ok = [r for r in rs if not void_reason(r)]
    h = [r for r in ok if r['shm_hang']]; k = [r for r in ok if not r['shm_hang']]
    res = Counter(r['result'] for r in k)
    print(f"| {c} | {len(rs)} | {len(h)} | {len(k)} | {res['pass']} | {res['fail']} | {res['timeout'] + res['exited']}/{res['crash']} |")
print('\nSHM-hang rows: ' + ', '.join(f"{r['config']} {r['run']} ({r['result']})" for r in rows if r['shm_hang']))
