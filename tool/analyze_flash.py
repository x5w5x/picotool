# -*- coding: utf-8 -*-
"""流式分析烧录波形：通道活动、burst 结构、占空比。"""
import sys

def analyze(path):
    meta = {}
    n = 0
    nch = 0
    last = None
    edges_per_ch = None
    # burst 检测用 ch0(通常是 SWCLK)
    active_ch = None

    # 第一遍：找活跃通道 + 边沿统计
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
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
            st = tuple(int(x) for x in p[2:])
            if edges_per_ch is None:
                nch = len(st)
                edges_per_ch = [0] * nch
                last = st
            else:
                for i in range(nch):
                    if st[i] != last[i]:
                        edges_per_ch[i] += 1
                last = st
            n += 1

    sr = float(meta.get('sample_rate_hz', 0))
    print('=' * 72)
    print(path.split('\\')[-1])
    print('=' * 72)
    print('  采样率: %.3f MHz   点数: %d   时长: %.3f ms' % (
        sr / 1e6, n, n / sr * 1e3))
    print('  每通道边沿数:')
    for i, e in enumerate(edges_per_ch):
        if e:
            print('    ch%d : %8d 个边沿   (平均 %.1f kHz 翻转率)' % (
                i, e, e / (n / sr) / 1e3))
    active_ch = max(range(nch), key=lambda i: edges_per_ch[i])
    print('  → 活跃通道: ch%d' % active_ch)
    print()

    # 第二遍：ch_active 的 burst 结构
    col = []
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith('#') or line.startswith('index') or not line.strip():
                continue
            p = line.strip().split(',')
            col.append(int(p[2 + active_ch]))

    CH = active_ch
    edges = [i for i in range(1, len(col)) if col[i] != col[i - 1]]
    print('  ch%d 边沿总数: %d' % (CH, len(edges)))

    if not edges:
        return

    GAP = 4       # 间隔 > 4 个采样视为活动结束
    bursts = []
    start = edges[0]
    prev = edges[0]
    for e in edges[1:]:
        if (e - prev) > GAP:
            bursts.append((start, prev))
            start = e
        prev = e
    bursts.append((start, prev))

    durs = [(b - a) / sr * 1e6 for a, b in bursts]
    gaps = [(bursts[i][0] - bursts[i - 1][1]) / sr * 1e6 for i in range(1, len(bursts))]
    active = sum(durs)
    span = (edges[-1] - edges[0]) / sr * 1e6

    print('  burst 数: %d' % len(bursts))
    ds = sorted(durs)
    print('  burst 时长: 最小 %.1f us / 中位 %.1f / 最大 %.1f us' % (
        ds[0], ds[len(ds) // 2], ds[-1]))
    if gaps:
        gs = sorted(gaps)
        print('  burst 间隔: 最小 %.1f us / 中位 %.1f / 最大 %.1f us' % (
            gs[0], gs[len(gs) // 2], gs[-1]))
    print('  活动总时长: %.1f us / 跨度 %.1f us  → 占空 %.1f%%' % (
        active, span, active / span * 100 if span else 0))
    print()
    print('  最长的 8 个 burst:')
    idx = sorted(range(len(durs)), key=lambda i: -durs[i])[:8]
    for i in idx:
        a, b = bursts[i]
        ne = sum(1 for e in edges if a <= e <= b)
        print('    #%5d  t=%10.1f us  持续 %8.1f us  边沿 %4d' % (
            i, a / sr * 1e6, durs[i], ne))
    print()
    print('  最长的 8 个间隔:')
    for i in sorted(range(len(gaps)), key=lambda i: -gaps[i])[:8]:
        print('    burst #%d 之后: %10.1f us' % (i, gaps[i]))
    print()
    print('  前 15 个 burst:')
    for i, (a, b) in enumerate(bursts[:15]):
        print('    #%2d  t=%10.1f us  持续 %8.1f us' % (i, a / sr * 1e6, durs[i]))


for p in sys.argv[1:]:
    analyze(p)
