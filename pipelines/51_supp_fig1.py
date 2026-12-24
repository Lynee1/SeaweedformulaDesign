# -*- coding: utf-8 -*-
"""Supplementary Fig. 1 (v4.2): optimisation workflow - sensory constraint, replay of published experiments, cost. EN and ZH."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, json, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
O = FIGURES; DT = RESULTS
rd = lambda f: pd.read_csv(os.path.join(DT, f), encoding='utf-8-sig'); MM = 1 / 25.4
B, OR, GY, INK, LG = '#2a78d6', '#eb6834', '#9a9a9a', '#333333', '#e9e9e9'
def setup(l): plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial'] if l == 'en' else ['Microsoft YaHei'], 'font.size': 6.5, 'axes.linewidth': .5,
    'axes.edgecolor': '#777777', 'axes.labelcolor': INK, 'text.color': INK, 'xtick.color': INK, 'ytick.color': INK, 'svg.fonttype': 'none', 'pdf.fonttype': 42, 'axes.unicode_minus': False})
def st(a):
    for s in ('top', 'right'): a.spines[s].set_visible(False)
    a.tick_params(length=2, width=.5)
ti = lambda a, s: a.set_title(s, loc='left', fontsize=7, fontweight='bold')
def fig(l):
    z = l == 'zh'; T = lambda e, c: c if z else e
    f = plt.figure(figsize=(183 * MM, 120 * MM)); g = f.add_gridspec(2, 6, hspace=.62, wspace=1.1, left=.075, right=.985, top=.93, bottom=.09)
    # a sensory cap per dimension
    a = f.add_subplot(g[0, :2]); S = rd('sensory_constraint_slopes.csv').set_index(S0 := rd('sensory_constraint_slopes.csv').columns[0]).drop('overall'); SC = json.load(open(os.path.join(DT, 'sensory_cap.json')))
    nm = dict(colour=T('Colour', '色'), aroma=T('Aroma', '香'), taste=T('Taste', '味'), texture=T('Texture', '形'))
    order = ['taste', 'aroma', 'colour', 'texture']; tol = SC['tol']
    for i, k in enumerate(order):
        s = S.loc[k]; cap = tol / -s.slope_per_pct; lo = tol / -s.lo; hi = tol / -s.hi if s.hi < 0 else 6.4
        col = OR if k == SC['binding'] else B
        a.barh(i, min(cap, 6.4), height=.55, color=col); a.plot([lo, min(hi, 6.4)], [i, i], color=INK, lw=.8)
        a.text(min(max(cap, hi), 6.4) + .15, i, f'{cap:.1f}%' + (' >' if hi >= 6.4 else ''), va='center', fontsize=5.8)
    a.set_yticks(range(4)); a.set_yticklabels([nm[k] for k in order]); a.invert_yaxis(); a.set_xlim(0, 7.6); a.set_xlabel(T('Highest dose within tolerance (%)', '容差内的最高添加量（%）')); st(a)
    ti(a, T('a  Taste sets the seaweed limit', 'a  味决定整藻上限'))
    # b beads replay
    b = f.add_subplot(g[0, 2:4]); d = rd('replay_beads_draws.csv'); L = [('random', T('Random order', '随机顺序'), GY), ('platform', T('Threshold rule', '阈值规则'), GY), ('cei', T('Constrained EI', '有约束期望改进'), B)]
    for i, (k, lab, c) in enumerate(L):
        q = np.percentile(d[k], [10, 50, 90]); b.plot([q[0], q[2]], [i, i], color=c, lw=2.2, solid_capstyle='round'); b.plot(q[1], i, 'o', ms=5, color=c, mec='white', mew=.8); b.text(q[2] + .8, i, f'{q[1]:.0f}', va='center', fontsize=5.8)
    b.axvline(27, color=INK, lw=.6, ls=(0, (2, 2))); b.text(26.6, 2.55, T('full design\n(27 runs)', '原论文全部\n试验（27 次）'), ha='right', va='center', fontsize=5.5)
    b.set_yticks(range(3)); b.set_yticklabels([x[1] for x in L]); b.invert_yaxis(); b.set_xlim(0, 30); b.set_ylim(2.9, -.5); b.set_xlabel(T('Runs to find cheapest caviar-like bead', '找到最便宜合格胶珠所需试验次数')); st(b)
    ti(b, T('b  Replay: alginate beads', 'b  回放：海藻酸盐胶珠'))
    # c dose replay
    c = f.add_subplot(g[0, 4:]); R = rd('replay_doses.csv'); v = [R.all_tests.sum(), R.ascending_tests.sum(), R.platform_tests.sum()]
    lab = [T('All doses\n(as published)', '全部剂量\n（原论文）'), T('Ascending', '逐级加量'), T('Workflow', '本流程')]
    c.bar(range(3), v, width=.6, color=[GY, GY, B])
    for i, x in enumerate(v): c.text(i, x + .8, f'{x}', ha='center', fontsize=5.8)
    c.set_xticks(range(3)); c.set_xticklabels(lab, fontsize=5.8); c.set_ylim(0, 42); c.set_ylabel(T('Sensory tests, 12 series', '感官测试次数（12 个系列）')); st(c)
    ti(c, T('c  Replay: seaweed dose', 'c  回放：海藻剂量'))
    # d cost
    e = f.add_subplot(g[1, :3]); C = rd('cost_curve.csv')
    for k, lab, col, dy in (('carrageenan', T('κ-carrageenan', 'κ-卡拉胶'), B, 0), ('nori', T('nori (price proxy)', '紫菜（代用价格）'), OR, 0)):
        q = C[(C.option == k) & C.cost_usd_per_t.notna()]; e.plot(q.target_red_pct, q.cost_usd_per_t.clip(lower=0), 'o-', ms=3, lw=1.4, color=col); e.text(q.target_red_pct.iloc[-1] + .4, q.cost_usd_per_t.iloc[-1], lab, va='center', fontsize=5.8)
    q = C[(C.option == 'salt only') & C.cost_usd_per_t.notna()]; e.plot(q.target_red_pct, q.cost_usd_per_t.clip(lower=0), 'o-', ms=3, lw=1.4, color=GY); e.text(4, 9, T('salt only', '仅减盐'), ha='center', fontsize=5.8, color=INK)
    e.set_xlim(0, 30); e.set_ylim(0, 135); e.set_xlabel(T('Sodium reduction target (%)', '降钠目标（%）')); e.set_ylabel(T('Added ingredient cost (US$ per t product)', '新增原料成本（美元/吨产品）')); st(e)
    ti(e, T('d  Cheapest route at point estimates', 'd  点估计下的最低成本路线'))
    # e attainability
    h = f.add_subplot(g[1, 3:])
    for k, lab, col, ls in (('salt only', T('salt only', '仅减盐'), GY, '-'), ('carrageenan', T('κ-carrageenan', 'κ-卡拉胶'), B, '-'), ('nori', T('nori', '紫菜'), OR, '-'), ('both', T('both', '两者合用'), INK, (0, (2, 1.5)))):
        q = C[C.option == k]; h.plot(q.target_red_pct, q.p_attainable * 100, lw=1.4, color=col, ls=ls)
        y = q.p_attainable.iloc[-1] * 100; h.text(30.5, y + {'carrageenan': -2.5, 'both': 2.5, 'nori': 3.5, 'salt only': -3}.get(k, 0), lab, va='center', fontsize=5.8)
    h.set_xlim(0, 36); h.set_ylim(0, 102); h.set_xlabel(T('Sodium reduction target (%)', '降钠目标（%）')); h.set_ylabel(T('Resamples in which target is attainable (%)', '目标可达的重抽样比例（%）')); st(h)
    ti(h, T('e  Combining ingredients adds robustness', 'e  组合配料提高稳健性'))
    for ext in ('png', 'pdf', 'svg'): f.savefig(os.path.join(O, f'suppfig1_optimisation_{l}.{ext}'), dpi=300)
    plt.close(f)
for l in ('en', 'zh'): setup(l); fig(l)
