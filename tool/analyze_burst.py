# -*- coding: utf-8 -*-
"""分析 Nano9K 捕获的 burst 结构，推断事务节拍。"""
import sys

PATH = r'C:\Users\xwx\Downloads\nano9k-la-2026-11-06T07-25-31-725Z.csv'

rows = []
sr = None
with open(PATH, 'r', encoding='utf-8', errors='ignore') as f:
    for line in f:
        if line.startswith('#'):
            for part in line[1:].split(','):
                if 'sample_rate_hz' in part:
                    sr = float(part.split('=')[1])
            continue
        if line.startswith('index') or not line.strip():
            continue
        p = line.strip().split(',')
        rows.append((float(p[1]),) + tuple(int(x) for x in p[2:]))

print('采样率 %.0f Hz, 点数 %d, 时长 %.1f ms' % (sr, len(rows), len(rows) / sr * 1e3))

# ch1 是活动通道
idx = 1  # ch0..ch7 -> 元组下标 1+ch，所以 ch1 是下标 2
CH = 2
col = [r[CH] for r in rows]
edges = [i for i in range(1, len(rows)) if col[i] != col[i - 1]]
print('ch1 边沿数: %d' % len(edges))
print()

# 按间隔切 burst：间隔 > 4us 视为一次事务结束
bursts = []
start = edges[0] if edges else 0
prev = edges[0] if edges else 0
for e in edges[1:]:
    if (e - prev) > 4:
        bursts.append((start, prev))
        start = e
    prev = e
if edges:
    bursts.append((start, prev))

durs = [(b - a) / sr * 1e6 for a, b in bursts]
gaps = []
for i in range(1, len(bursts)):
    gaps.append((bursts[i][0] - bursts[i - 1][1]) / sr * 1e6)

print('识别出 %d 个 burst (连续翻转段)' % len(bursts))
if durs:
    durs_s = sorted(durs)
    print('  burst 时长: 最小 %.1f us / 中位 %.1f us / 最大 %.1f us' % (
        durs_s[0], durs_s[len(durs_s) // 2], durs_s[-1]))
if gaps:
    g_s = sorted(gaps)
    print('  burst 间隔: 最小 %.1f us / 中位 %.1f us / 最大 %.1f us' % (
        g_s[0], g_s[len(g_s) // 2], g_s[-1]))

# 平均占空:活动时间占比
active = sum(durs)
total = (edges[-1] - edges[0]) / sr * 1e6 if edges else 0
print()
print('  活动总时长: %.1f us / 观测跨度 %.1f us  → 占空 %.1f%%' % (
    active, total, (active / total * 100) if total else 0))

# 若按 SWD 事务 57 个时钟推算
for name, half in [('真实 10MHz', 0.05), ('真实 4MHz', 0.125), ('真实 1MHz', 0.5)]:
    clocks = active / (half * 2)
    print('  若 SWCLK 为 %s: 这段活动共约 %.0f 个时钟' % (name, clocks))

print()
print('前 12 个 burst:')
for i, (a, b) in enumerate(bursts[:12]):
    dur = (b - a) / sr * 1e6
    nedges = sum(1 for e in edges if a <= e <= b)
    print('  #%2d  t=%9.1f us  持续 %6.1f us  边沿 %3d' % (
        i, rows[a][0] * 1e6, dur, nedges))
