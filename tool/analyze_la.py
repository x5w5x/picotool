# -*- coding: utf-8 -*-
"""分析逻辑分析仪导出的 SWD 波形。"""
import csv
import sys


def load(path):
    meta = {}
    rows = []
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith('#'):
                for part in line[1:].split(','):
                    if '=' in part:
                        k, v = part.split('=', 1)
                        meta[k.strip()] = v.strip()
                continue
            if line.startswith('index'):
                continue
            if not line.strip():
                continue
            p = line.strip().split(',')
            rows.append((int(p[0]), float(p[1])) + tuple(int(x) for x in p[2:]))
    return meta, rows


def analyze(path, label):
    meta, rows = load(path)
    sr = float(meta.get('sample_rate_hz', 0))
    n = len(rows)
    nch = len(rows[0]) - 2
    dt = 1.0 / sr if sr else 0

    print('=' * 70)
    print('%s' % path.split('\\')[-1])
    print('=' * 70)
    print('  采样率: %.3f MHz   点数: %d   时长: %.3f us' % (sr / 1e6, n, n * dt * 1e6))
    print('  Nyquist 上限: %.3f MHz' % (sr / 2e6))
    print()

    for ch in range(nch):
        col = [r[2 + ch] for r in rows]
        edges = []
        for i in range(1, n):
            if col[i] != col[i - 1]:
                edges.append((i, rows[i][1]))
        if not edges:
            continue
        # 相邻边沿间隔
        gaps = [edges[i][1] - edges[i - 1][1] for i in range(1, len(edges))]
        gaps_us = sorted(g * 1e6 for g in gaps)
        hi = sum(col)
        print('  ch%d: 电平%s 边沿 %d 个' % (
            ch, 'HIGH为主' if hi > n - hi else 'LOW为主', len(edges)))
        if gaps_us:
            mn = gaps_us[0]
            md = gaps_us[len(gaps_us) // 2]
            mx = gaps_us[-1]
            print('        边沿间隔: 最小 %.3f us / 中位 %.3f us / 最大 %.3f us' % (mn, md, mx))
            # 若间隔稳定,推算频率(半周期)
            if md > 0:
                print('        若为时钟(半周期=中位间隔): %.3f MHz' % (1.0 / (2 * md * 1e-6) / 1e6))
                print('        若相邻沿=一个完整周期:      %.3f MHz' % (1.0 / (md * 1e-6) / 1e6))
        print()

    # 打印前若干行的多通道状态变化(找时钟通道)
    print('  前 40 个跳变(多通道合并):')
    prev = None
    cnt = 0
    for r in rows:
        state = r[2:]
        if state != prev:
            t = r[1]
            txt = ''.join(str(x) for x in state)
            print('    t=%10.6f us  ch=%s' % (t * 1e6, txt))
            prev = state
            cnt += 1
            if cnt >= 40:
                print('    ...')
                break
    print()


for p in sys.argv[1:]:
    analyze(p, '')
