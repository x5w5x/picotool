# -*- coding: utf-8 -*-
"""用较大间隔阈值合并 burst，区分"活动期"与"等待期"。"""
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\xwx\Downloads\ch32v307-la-2026-11-06T07-43-08-675Z.csv'

meta = {}
col = []
CH = None
with open(PATH, 'r', encoding='utf-8', errors='ignore') as f:
    for line in f:
        if line.startswith('#'):
            for part in line[1:].split(','):
                if '=' in part:
                    k, v = part.split('=', 1)
                    meta[k.strip()] = v.strip()
            continue
        if line.startswith('index') or not line.strip():
            continue
        p = line.strip().split(',')
        col.append(tuple(int(x) for x in p[2:]))

sr = float(meta.get('sample_rate_hz', 0))
n = len(col)
nch = len(col[0])
edges_per = [sum(1 for i in range(1, n) if col[i][c] != col[i - 1][c]) for c in range(nch)]
CH = max(range(nch), key=lambda c: edges_per[c])
ch = [x[CH] for x in col]
edges = [i for i in range(1, n) if ch[i] != ch[i - 1]]

print('文件: %s' % PATH.split('\\')[-1])
print('  采样率 %.3f MHz, 点数 %d, 时长 %.1f ms, 活跃通道 ch%d' % (
    sr / 1e6, n, n / sr * 1e3, CH))
print('  边沿总数 %d' % len(edges))
print()

for thr_us in (100, 500, 1000, 5000):
    thr = int(thr_us * sr / 1e6)
    periods = []
    s = edges[0]
    prev = edges[0]
    for e in edges[1:]:
        if (e - prev) > thr:
            periods.append((s, prev))
            s = e
        prev = e
    periods.append((s, prev))

    durs = [(b - a) / sr * 1e6 for a, b in periods]
    gaps = [(periods[i][0] - periods[i - 1][1]) / sr * 1e6 for i in range(1, len(periods))]
    act = sum(durs)
    span = (edges[-1] - edges[0]) / sr * 1e6
    print('阈值 %5d us → 活动期 %4d 个, 活动总时长 %9.1f us, 占空 %5.1f%%' % (
        thr_us, len(periods), act, act / span * 100 if span else 0))
    if durs:
        ds = sorted(durs)
        print('              活动期时长: 中位 %8.1f us / 最大 %9.1f us' % (
            ds[len(ds) // 2], ds[-1]))
    if gaps:
        gs = sorted(gaps)
        big = [g for g in gaps if g > 5000]
        print('              间隔: 中位 %8.1f us / 最大 %9.1f us / >5ms 有 %d 个' % (
            gs[len(gs) // 2], gs[-1], len(big)))
        if big:
            print('              大间隔(ms): %s' % ', '.join('%.1f' % (g / 1000) for g in sorted(big, reverse=True)[:10]))
    print()

# 时间轴直方图:每 10ms 一格,看活动分布
print('时间轴(每 10ms 一格, # = 有活动):')
BIN = int(10e-3 * sr)
nbins = (n + BIN - 1) // BIN
marks = [0] * nbins
for e in edges:
    b = e // BIN
    if b < nbins:
        marks[b] += 1
for b in range(nbins):
    if b % 5 == 0:
        print('  %6.0f ms |%s' % (b * 10, '#' * min(marks[b], 60)))
