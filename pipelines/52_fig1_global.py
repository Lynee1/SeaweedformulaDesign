# -*- coding: utf-8 -*-
"""v4.4 Fig. 1 (EN/ZH): global supply of seaweed and what limits it as a food ingredient.
a  seaweed production 1950-2024 by region (FAO FishStat GlobalProduction 2026.1; seaweeds only: spirulina and 'aquatic plants NEI' excluded)
b  2024 production by species group (same source)
c  value per kg along the chain: farm gate (World Bank 2023), export unit values 2023 (UN Comtrade, by reporter for HS 1212.21),
   hydrocolloids (Comtrade HS 1302.31 agar, 3913.10 alginates; carrageenan: Porse & Rudolph 2017 average price, HS 1302.39 is mixed)
d  dried seaweed allowed in a 100 g serving: iodine (one third of the Chinese/EU UL = 200 ug per serving) vs shared sensory limit.
   Iodine contents (mg/kg dried): database records (EFSA 2023 occurrence data; Korean monitoring 2020-2024; Japanese composition table).
Inputs written to results/fig1_global_inputs.csv for traceability."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, json, pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
RES = RESULTS; FIG = FIGURES
MM = 1 / 25.4; INK, GY = '#222222', '#8a8a8a'
C1, C2, C3, C4 = '#1d5fb0', '#5b98dd', '#9cc1ec', '#d9d9d9'   # one blue ramp, dark -> light
OR = '#eb6834'
def setup(l):
    plt.rcParams.update({'font.family': 'Microsoft YaHei' if l == 'zh' else 'Arial', 'font.size': 6.5, 'axes.linewidth': .5, 'axes.edgecolor': GY,
                         'xtick.color': INK, 'ytick.color': INK, 'xtick.major.width': .5, 'ytick.major.width': .5, 'axes.unicode_minus': False,
                         'svg.fonttype': 'none', 'pdf.fonttype': 42})
st = lambda a: [a.spines[s].set_visible(False) for s in ('top', 'right')]
def ti(a, t): a.set_title(t, loc='left', fontsize=7.5, fontweight='bold', color=INK, pad=6)

L = pd.read_csv(os.path.join(RES, 'macro_seaweed_production_long.csv'), low_memory=False); L = L[L.seaweed == True]
T = pd.read_csv(os.path.join(RES, 'macro_comtrade_long.csv'), dtype={'hs': str}); X = T[(T.flow == 'X') & (T.year == 2023)]
def uv(hs, rep=None):
    g = X[(X.hs == hs) & (X.kg > 0)] if rep is None else X[(X.hs == hs) & (X.reporter == rep) & (X.kg > 0)]
    return g.usd.sum() / g.kg.sum()
SC = json.load(open(os.path.join(RES, 'sensory_cap.json')))
y24 = L[L.year == 2024]
def sp(pat): return y24[y24.Scientific_Name.str.contains(pat, na=False)].t.sum() / 1e6
groups = [('kelp', 'Kelp (Saccharina)', '海带', sp('Saccharina japonica')),
          ('red', 'Gum-producing red seaweeds', '制胶红藻', sp('Gracilaria|Kappaphycus|Eucheuma')),
          ('wakame', 'Wakame (Undaria)', '裙带菜', sp('Undaria')),
          ('nori', 'Nori (Porphyra, Pyropia)', '紫菜', sp('Porphyra|Pyropia'))]
other = y24.t.sum() / 1e6 - sum(g[3] for g in groups); groups.append(('other', 'Other seaweeds', '其他海藻', other))
VAL = [  # label_en, label_zh, US$/kg, kind, source
    ('Kelp, farm gate (fresh)', '海带出塘价（鲜重）', 0.45, 'raw', 'World Bank 2023: US$400-500 per t fresh, 2022'),
    ('Raw red seaweed (Indonesia)', '原料红藻（印尼）', uv('121221', 'Indonesia'), 'raw', 'Comtrade 2023 HS 1212.21, Indonesia'),
    ('Dried seaweed (China)', '干海藻（中国）', uv('121221', 'China'), 'food', 'Comtrade 2023 HS 1212.21, China'),
    ('Dried laver (Korea)', '干紫菜（韩国）', uv('121221', 'Rep. of Korea'), 'food', 'Comtrade 2023 HS 1212.21, Rep. of Korea'),
    ('Carrageenan', '卡拉胶', 9.0, 'gum', 'Porse & Rudolph 2017, average 2015 price'),
    ('Alginates', '海藻酸盐', uv('391310'), 'gum', 'Comtrade 2023 HS 3913.10, world'),
    ('Agar', '琼脂', uv('130231'), 'gum', 'Comtrade 2023 HS 1302.31, world')]
IOD = [  # key, label_en, label_zh, mid, lo, hi (mg/kg dried), source
    ('kelp', 'Kelp', '海带', 2432, 1195, 3529, 'Korean monitoring 2020-24 mean 2,432 (regional 1,195-3,102); EFSA 2023 dried kombu 3,529'),
    ('kelp_b', 'Kelp, blanched (70% lost)', '海带（焯水，损失 70%）', 2432 * .3, 1195 * .3, 3529 * .3, 'iodine loss 70% after 2 min boiling (sugar kelp; database record)'),
    ('wakame', 'Wakame', '裙带菜', 177, 177, 198, 'Korean monitoring mean 177 (n=61); EFSA 2023 dried wakame 198'),
    ('nori', 'Nori', '紫菜', 85, 14, 100, 'EFSA 2023 dried laver 85 (n=148); Korean mean 100; Japanese table 14')]
BUD = 200.0   # ug per serving = one third of 600 ug/d
rows = [dict(panel='b', item=g[1], value=g[3], unit='Mt wet, 2024', source='FAO FishStat 2026.1') for g in groups]
rows += [dict(panel='c', item=v[0], value=v[2], unit='US$/kg', source=v[4]) for v in VAL]
rows += [dict(panel='d', item=i[1], value=BUD / i[3], lo=BUD / i[5], hi=BUD / i[4], unit='g dried per 100 g serving (iodine 200 ug)', source=i[6]) for i in IOD]
rows += [dict(panel='d', item='shared sensory limit', value=SC['cap'], lo=SC['cap_lo'], hi=SC['cap_hi'], unit='g dried per 100 g', source='sensory_constraint.py')]
pd.DataFrame(rows).to_csv(os.path.join(RES, 'fig1_global_inputs.csv'), index=False, encoding='utf-8-sig')

def fig(l):
    z = l == 'zh'; T_ = lambda e, c: c if z else e
    f = plt.figure(figsize=(183 * MM, 118 * MM)); gs = f.add_gridspec(2, 2, width_ratios=[1, 1.08], hspace=.62, wspace=1.0)
    # a production by region
    a = f.add_subplot(gs[0, 0])
    L['grp'] = np.where(L.country == 'China', 'China', np.where(L.country == 'Indonesia', 'Indonesia', np.where(L.Continent_Group_En == 'Asia', 'Other Asia', 'Rest of world')))
    yy = L.groupby(['year', 'grp']).t.sum().unstack().fillna(0)[['China', 'Indonesia', 'Other Asia', 'Rest of world']] / 1e6
    co = [C1, C2, C3, C4]; lab = {'China': '中国', 'Indonesia': '印度尼西亚', 'Other Asia': '亚洲其他', 'Rest of world': '世界其他'}
    a.stackplot(yy.index, yy.T.values, colors=co, lw=0)
    a.legend([Patch(fc=x, lw=0) for x in co][::-1], [(lab[k] if z else k) for k in yy.columns][::-1], frameon=False, loc='upper left', bbox_to_anchor=(0, .72), fontsize=6, handlelength=1, handleheight=.8)
    a.set_xlim(1950, 2024); a.set_ylim(0, 44); a.set_ylabel(T_('Production (Mt, wet weight)', '产量（百万吨，湿重）')); st(a)
    tot = yy.sum(1)
    a.text(1953, 42, T_(f'2024: {tot[2024]:.1f} Mt; 98% farmed, 97% in Asia', f'2024 年：{tot[2024]:.1f} 百万吨；98% 养殖，97% 在亚洲'), fontsize=6, va='top')
    ti(a, T_('a  Seaweed supply grew tenfold after 1980', 'a  1980 年后海藻供给增长约 10 倍'))
    # b species groups
    b = f.add_subplot(gs[0, 1]); s = sum(g[3] for g in groups)
    cb = [OR, C1, C2, C2, C4]
    for i, g in enumerate(groups):
        b.barh(i, g[3], color=cb[i], height=.62, lw=0); b.text(g[3] + .3, i, f'{g[3]:.1f} ({g[3] / s:.0%})', va='center', fontsize=6, color=INK)
    b.set_yticks(range(len(groups))); b.set_yticklabels([g[2] if z else g[1] for g in groups]); b.set_ylim(len(groups) - .4, -.6)
    b.set_xlim(0, 24); b.set_xlabel(T_('Production in 2024 (Mt, wet weight)', '2024 年产量（百万吨，湿重）')); st(b)
    ti(b, T_('b  Kelp and gum seaweeds dominate supply', 'b  供给以高碘海带和制胶藻为主'))
    # c value per kg
    c = f.add_subplot(gs[1, 0]); kc = {'raw': C4, 'food': C2, 'gum': C1}
    for i, v in enumerate(VAL):
        c.barh(i, v[2], color=kc[v[3]], height=.62, lw=0); c.text(v[2] + .4, i, f'{v[2]:.2f}' if v[2] < 1 else f'{v[2]:.1f}', va='center', fontsize=6)
    c.set_yticks(range(len(VAL))); c.set_yticklabels([v[1] if z else v[0] for v in VAL]); c.set_ylim(len(VAL) - .4, -.6)
    c.set_xlim(0, 25); c.set_xlabel(T_('US$ per kg (2023 unless stated)', '美元/千克（未注明者为 2023 年）')); st(c)
    c.legend([Patch(fc=kc[k], lw=0) for k in ('raw', 'food', 'gum')], [T_('Raw material', '原料'), T_('Whole seaweed food', '整藻食品'), T_('Hydrocolloid', '海藻胶')],
             frameon=False, loc='upper right', fontsize=6, handlelength=1, handleheight=.8)
    ti(c, T_('c  Value per kg rises with processing', 'c  加工程度越高，单价越高'))
    # d per-serving limits, log scale
    d = f.add_subplot(gs[1, 1])
    d.axvspan(SC['cap_lo'], SC['cap_hi'], color=C3, alpha=.55, lw=0); d.axvline(SC['cap'], color=C1, lw=1)
    d.text(SC['cap'] * 1.3, -.8, T_(f'Sensory limit {SC["cap"]:.1f} g', f'感官限量 {SC["cap"]:.1f} 克'), ha='left', va='center', fontsize=6, color=INK)
    for i, r in enumerate(IOD):
        v, lo, hi = BUD / r[3], BUD / r[5], BUD / r[4]
        bind_i = hi < SC['cap']
        d.plot([lo, hi], [i, i], color=INK, lw=.8); d.plot(v, i, 'o', ms=5, mfc=OR if v < SC['cap'] else 'white', mec=OR, mew=1.1)
        d.text(max(hi, SC['cap_hi']) * 1.2, i, T_('iodine binds' if v < SC['cap'] * .9 else ('both close' if v < SC['cap'] * 1.5 else 'sensory binds'),
                              '碘先受限' if v < SC['cap'] * .9 else ('两者接近' if v < SC['cap'] * 1.5 else '感官先受限')), va='center', fontsize=6, color=INK)
    d.set_xscale('log'); d.set_xlim(.03, 120); d.set_xticks([.1, 1, 10, 100]); d.set_xticklabels(['0.1', '1', '10', '100'])
    d.set_yticks(range(len(IOD))); d.set_yticklabels([r[2] if z else r[1] for r in IOD]); d.set_ylim(len(IOD) - .4, -1.1); st(d)
    d.set_xlabel(T_('Dried seaweed allowed per 100 g serving (g)', '每 100 克食品允许的干海藻（克）'))
    ti(d, T_('d  Iodine limits kelp, sensory limits nori', 'd  海带受碘限制，紫菜受感官限制'))
    f.subplots_adjust(left=.185, right=.975, bottom=.085, top=.93)
    for e in ('png', 'pdf', 'svg'): f.savefig(os.path.join(FIG, f'fig1_global_{l}.{e}'), dpi=300)
    plt.close(f)
for l in ('en', 'zh'): setup(l); fig(l)
print(pd.read_csv(os.path.join(RES, 'fig1_global_inputs.csv')).round(3).to_string())
