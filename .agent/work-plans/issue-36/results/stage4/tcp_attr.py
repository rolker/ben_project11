import re, subprocess, sys, time
# Sample `ss -tinp` for N seconds; per connection to a non-loopback peer keep the max bytes_sent
# seen (and the first), then sum the growth per process name.
dur = float(sys.argv[1]); first = {}; last = {}; who = {}
end = time.time() + dur
while time.time() < end:
    out = subprocess.run(['ss', '-tinpH'], capture_output=True, text=True).stdout.split('\n')
    i = 0
    while i < len(out) - 1:
        head, info = out[i], out[i + 1]; i += 2
        f = head.split()
        if len(f) < 5:
            continue
        key = (f[3], f[4]); peer = f[4]
        if peer.startswith(('127.', '[::1]', '[::ffff:127.')):
            continue
        m = re.search(r'bytes_sent:(\d+)', info)
        if not m:
            continue
        b = int(m.group(1)); first.setdefault(key, b); last[key] = b
        p = re.search(r'users:\(\("([^"]+)"', head); who[key] = p.group(1) if p else '?'
    time.sleep(1)
tot = {}
for k in last:
    tot[who[k]] = tot.get(who[k], 0) + last[k] - first[k]
for w, b in sorted(tot.items(), key=lambda x: -x[1]):
    print('%-20s %10d' % (w, b))
print('TOTAL', sum(tot.values()))
