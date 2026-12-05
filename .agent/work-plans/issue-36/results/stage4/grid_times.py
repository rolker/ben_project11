import json, re, sys, glob, os
ANSI = re.compile(r'\x1b\[[0-9;]*m')
for d in sorted(glob.glob(sys.argv[1] + '/run-*'), key=lambda p: int(p.rsplit('-', 1)[1])):
    if not os.path.exists(d + '/record.jsonl'):
        continue
    recs = [json.loads(x) for x in open(d + '/record.jsonl') if x.strip()]
    t0 = [r['t'] for r in recs if r['kind'] == 'sent'][0]
    last = {'local': None, 'global': None}; start = {}; n = {'local': 0, 'global': 0}; to = []
    for ln in open(d + '/launch.log', errors='replace'):
        ln = ANSI.sub('', ln)
        m = re.search(r'\[(\d{10}\.\d+)\]', ln)
        if not m:
            continue
        t = float(m.group(1))
        m2 = re.search(r'(local|global)_costmap\]: (Received grid map|start$)', ln.strip())
        if m2:
            if m2.group(2) == 'start':
                start.setdefault(m2.group(1), t)
            else:
                last[m2.group(1)] = t; n[m2.group(1)] += 1
        if 'planner_server' in ln and 'Costmap timed out' in ln and 'Aborting' not in ln and t <= t0 + 400:
            to.append(t)
    f = lambda t: '%+.1f' % (t - t0) if t else '-'
    print('%s sent=+0 costmap_start(L,G)=%s,%s last_grid L=%s (%d) G=%s (%d) planner_307=%s' % (
        os.path.basename(d), f(start.get('local')), f(start.get('global')),
        f(last['local']), n['local'], f(last['global']), n['global'], ','.join(f(t) for t in to) or '-'))
