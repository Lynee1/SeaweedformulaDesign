# -*- coding: utf-8 -*-
"""v4 Figures 2-6, EN and ZH. Reads ../数据."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, json, csv, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle
O = FIGURES; DT = RESULTS
rd = lambda f: pd.read_csv(os.path.join(DT, f), encoding='utf-8-sig'); MM = 1/25.4
B, OR, GY, INK, LG = '#2a78d6', '#eb6834', '#9a9a9a', '#333333', '#e9e9e9'
def setup(l): plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial'] if l == 'en' else ['Microsoft YaHei'], 'font.size': 6.5, 'axes.linewidth': .5,
    'axes.edgecolor': '#777777', 'axes.labelcolor': INK, 'text.color': INK, 'xtick.color': INK, 'ytick.color': INK, 'svg.fonttype': 'none', 'pdf.fonttype': 42, 'axes.unicode_minus': False, 'mathtext.default': 'regular'})
def st(a):
    for s in ('top', 'right'): a.spines[s].set_visible(False)
    a.tick_params(length=2, width=.5)
def ti(a, s): a.set_title(s, loc='left', fontsize=7, fontweight='bold')
def save(f, n, l):
    for e in ('svg', 'pdf', 'png'): f.savefig(os.path.join(O, f'{n}_{l}.{e}'), dpi=300)
    plt.close(f)
def fig2(l):
    z = l == 'zh'; x = rd('sensory_contrasts.csv'); S = rd('sensory_by_dose.csv'); bins = ['≤1', '1–3', '3–5', '5–10', '>10']
    x['bin'] = pd.cut(x.dose, [0, 1, 3, 5, 10, 100], labels=bins).astype(str); p = x.groupby(['dim', 'bin', 'study_id']).rel.mean().reset_index()
    nm = dict(colour='色 Colour', aroma='香 Aroma', taste='味 Taste', texture='形 Texture', overall='总体') if z else dict(colour='Colour', aroma='Aroma', taste='Taste', texture='Texture', overall='Overall')
    if z: nm = dict(colour='色（颜色/外观）', aroma='香（气味）', taste='味（滋味）', texture='形（质构）', overall='总体接受度')
    f, ax = plt.subplots(1, 5, figsize=(183*MM, 62*MM), sharey=True)
    for i, (a, k) in enumerate(zip(ax, nm)):
        s = S[S.dim == k].set_index('dose_bin').reindex(bins); q = p[p.dim == k]; a.axhline(0, color=GY, lw=.6); a.axhspan(-.0625, 0, color=LG, lw=0)
        for j, b in enumerate(bins):
            v = q[q.bin == b].rel.values; a.plot(j + np.linspace(-.16, .16, len(v)) if len(v) > 1 else [j], v*1, 'o', ms=3, mfc='white', mec=GY, mew=.6, zorder=2)
            a.text(j, .265, f'{len(v)}', ha='center', fontsize=5.5, color='#666666')
        a.errorbar(range(5), s['mean'], yerr=[s['mean']-s.lo, s.hi-s['mean']], fmt='o-', ms=4.5, lw=1.2, color=B, elinewidth=1, zorder=3)
        a.set_xticks(range(5)); a.set_xticklabels(bins, fontsize=5.5); a.set_xlim(-.5, 4.5); a.set_ylim(-.75, .3); st(a); ti(a, f'{"abcde"[i]}  {nm[k]}')
    f.align_labels(); ax[0].set_ylabel('相对无藻对照的评分变化（占量程比例）' if z else 'Score change vs seaweed-free control\n(fraction of scale)')
    f.supxlabel('海藻粉添加量（%，按各研究所报基准）；上方数字为研究数' if z else 'Dried seaweed added (%, basis as reported); numbers above, studies', fontsize=6.5)
    f.subplots_adjust(left=.085, right=.99, bottom=.19, top=.9, wspace=.12); save(f, 'fig2_sensory', l)
FZ = {'cake': '蛋糕', 'gluten-free bread': '无麸质面包', 'Asian noodles, fresh': '生湿面条', 'Asian noodles, dried': '挂面', 'instant noodles': '方便面', 'fresh wheat pasta': '鲜意面', 'rice noodles / rice cake': '米粉/米糕', 'poultry sausage': '禽肉香肠', 'hamburger patty, raw': '生汉堡肉饼', 'fish balls / surimi': '鱼丸/鱼糜', 'flavoured yoghurt': '风味酸奶', 'ice cream (dairy)': '乳冰淇淋', 'fruit-flavoured drink': '果味饮料', 'dessert jelly, large': '大杯果冻', 'gummy / soft candy': '软糖', 'fruit jam': '果酱', 'puffed cereal snack': '膨化谷物', 'semi-solid sauce': '半固体酱', 'plant-based burger': '植物基汉堡', 'ready-to-eat soup': '即食汤', 'adult medical / dysphagia gel': '成人吞咽/特医凝胶'}
GZ = dict(zip(['alginic acid', 'Na alginate', 'K alginate', 'NH4 alginate', 'Ca alginate', 'PGA', 'agar', 'carrageenan', 'processed Eucheuma'], ['海藻酸', '海藻酸钠', '海藻酸钾', '海藻酸铵', '海藻酸钙', 'PGA', '琼脂', '卡拉胶', '麒麟菜加工品']))
def fig3(l):
    z = l == 'zh'; D = rd('e1_census_cells.csv'); J = ['China', 'EU', 'USA', 'ANZ', 'Korea', 'Japan']; G, F = list(GZ), list(FZ)
    D['ok'] = (D.max_pct.fillna(0) > 0); n = D.pivot_table(index='food', columns='gum', values='ok', aggfunc='sum').loc[F, G]; u = D.assign(u=D.max_pct.isna()).pivot_table(index='food', columns='gum', values='u', aggfunc='sum').loc[F, G]
    f, (a, b) = plt.subplots(1, 2, figsize=(183*MM, 112*MM), gridspec_kw=dict(width_ratios=[1.25, 1], wspace=.36)); cm = {3: '#cfe0f6', 4: '#9cc1ec', 5: '#5b98dd', 6: '#1d5fb0'}
    for i in range(len(F)):
        for j in range(len(G)):
            v, w = int(n.iloc[i, j]), u.iloc[i, j] > 0; a.add_patch(Rectangle((j+.03, i+.04), .94, .92, fc='#f1f1f1' if w else cm[v], ec=GY if w else 'none', lw=.4, hatch='////' if w else None))
            a.text(j+.5, i+.5, f'{v}+?' if w else v, ha='center', va='center', fontsize=5.5, color='white' if v >= 5 and not w else INK, bbox=dict(fc='#f1f1f1', ec='none', pad=.8) if w else None)
    a.set_xlim(0, 9); a.set_ylim(len(F), 0); a.set_xticks(np.arange(9)+.5); a.set_xticklabels([GZ[g] if z else g for g in G], rotation=40, ha='right'); a.set_yticks(np.arange(len(F))+.5); a.set_yticklabels([FZ[x] if z else x for x in F])
    a.tick_params(length=0); [s.set_visible(False) for s in a.spines.values()]; ti(a, 'a  允许该组合的法域数（共 6 个）' if z else 'a  Jurisdictions permitting each pair (of 6)')
    K = ['permitted, no number', 'permitted, capped', 'no permission', 'unresolved']; KZ = ['允许，无数值', '允许，有限量', '未见许可', '未定']; KE = ['Permitted, no number', 'Permitted, with cap', 'No permission found', 'Unresolved']; CO = ['#1d5fb0', '#9cc1ec', OR, '#cccccc']
    T = D.groupby(['jurisdiction', 'status']).size().unstack(fill_value=0).reindex(columns=K, fill_value=0).loc[J]; K, KZ, KE, CO = zip(*[x for x in zip(K, KZ, KE, CO) if T[x[0]].sum() > 0]); left = np.zeros(6)
    for k, zz, ee, co in zip(K, KZ, KE, CO):
        v = T[k].values; b.barh(range(6), v, left=left, color=co, height=.55, ec='white', lw=1, label=zz if z else ee)
        for i, q in enumerate(v):
            if q >= 12: b.text(left[i]+q/2, i, q, ha='center', va='center', fontsize=5.5, color=INK if co in ('#9cc1ec', '#cccccc', OR) else 'white')
        left += v
    b.set_yticks(range(6)); b.set_yticklabels(['中国', '欧盟', '美国', '澳新', '韩国', '日本'] if z else ['China', 'EU', 'USA', 'Australia–NZ', 'Korea', 'Japan']); b.set_ylim(5.6, -2.0); b.set_xlim(0, len(D)//6); b.set_xlabel(f'原料–食品组合数（共 {len(D)//6}）' if z else f'Gum–food pairs (of {len(D)//6})'); st(b); b.legend(frameon=False, loc='upper left', ncol=2, fontsize=6, handlelength=1)
    ti(b, 'b  各法域的许可方式' if z else 'b  Type of permission by jurisdiction'); f.subplots_adjust(left=.185, right=.985, bottom=.15, top=.95); save(f, 'fig3_rules', l)
def fig4(l):
    z = l == 'zh'; f, (a, b) = plt.subplots(1, 2, figsize=(183*MM, 70*MM), gridspec_kw=dict(wspace=.42))
    P = [('P. haitanensis, 收获 1→5 茬' if z else 'P. haitanensis, harvests 1→5', [25.52, 8.52, 7.51, 3.32, 2.82]), ('N. yezoensis 干片' if z else 'N. yezoensis, dried sheets', [8.33, 5.21]), ('食物成分值' if z else 'Composition-table value', [13.78]), ('海带高汤（中/欧碘限）' if z else 'Kombu dashi, China/EU\niodine limit', [.45])]
    a.axvspan(20, 30, color=LG, lw=0); a.text(25, -.62, '海带高汤鲜味水平' if z else 'kombu-dashi\nlevel', ha='center', va='center', fontsize=5.5, color='#666666')
    for i, (n, v) in enumerate(P): a.plot([min(v), max(v)], [i, i], color=GY, lw=.8); a.plot(v, [i]*len(v), 'o', ms=5, color=OR if i == 3 else B, mec='white', mew=.6)
    a.axvline(236, color=INK, lw=.8, ls=(0, (4, 2))); a.text(225, 1.5, '试验中提升低盐\n适口性的剂量（236）' if z else 'dose that improved\nlow-salt palatability\nin the trial (236)', ha='right', va='center', fontsize=5.5)
    a.set_xscale('log'); a.set_xlim(.3, 320); a.set_xticks([.5, 1, 3, 10, 30, 100, 236]); a.set_xticklabels(['0.5', '1', '3', '10', '30', '100', '236']); a.minorticks_off(); a.set_yticks(range(4)); a.set_yticklabels([p[0] for p in P]); a.set_ylim(3.5, -1); a.set_xlabel('100 g 成品中的游离谷氨酸（mg，对数轴）' if z else 'Free glutamate in 100 g product (mg, log scale)'); st(a); ti(a, 'a  1% 紫菜能提供的鲜味' if z else 'a  Umami supplied by 1% nori')
    M = list(csv.DictReader(open(os.path.join(INPUTS, 'lit_dysB_measurements.csv'), encoding='utf-8-sig'))); Q = {}
    for r in M:
        if r['form_id'].startswith('E181') and r['property'] in ('hardness', 'adhesiveness', 'cohesiveness'): Q.setdefault(int(r['form_id'][6:]), {})[r['property']] = float(r['value'])
    pd.DataFrame(Q).T.sort_index().loc[:22].to_csv(os.path.join(DT, 'fig4b_E181.csv'), encoding='utf-8-sig')
    b.add_patch(Rectangle((1, .2), 14, .7, fc='#e3edf9', ec='none')); b.add_patch(Rectangle((2.5, .2), 7.5, .4, fc='#bcd5f2', ec='none')); b.text(14, .87, 'II 级' if z else 'grade II', ha='right', va='top', fontsize=5.5); b.text(9.4, .575, 'I 级' if z else 'grade I', ha='right', va='top', fontsize=5.5)
    for rng, mk, co, nm in [(range(9, 17), 'o', B, '普通琼脂' if z else 'ordinary agar'), (range(1, 9), '^', OR, '低强度琼脂' if z else 'low-gel-strength agar')]:
        h = [Q[i]['hardness'] for i in rng]; c = [Q[i]['cohesiveness'] for i in rng]; b.plot(h, c, mk, ms=4.5, color=co, mec='white', mew=.5, label=nm)
    b.set_xscale('log'); b.set_xlim(.3, 120); b.set_ylim(0, 1.12); b.set_yticks([0, .2, .4, .6, .8, 1]); b.set_xticks([.5, 1, 2.5, 10, 15, 50, 100]); b.set_xticklabels(['0.5', '1', '2.5', '10', '', '50', '100']); b.minorticks_off(); b.set_xlabel('硬度（10³ N/m²，对数轴）' if z else 'Hardness (10³ N/m², log scale)'); b.set_ylabel('凝聚性' if z else 'Cohesiveness'); b.legend(frameon=False, loc='upper left', ncol=2, fontsize=5.8, handletextpad=.2, borderaxespad=0); st(b); ti(b, 'b  琼脂凝胶与日本吞咽食品分级' if z else 'b  Agar gels against Japanese dysphagia grades')
    f.subplots_adjust(left=.2, right=.985, bottom=.17, top=.91); save(f, 'fig4_older', l)
def fig5(l):
    z = l == 'zh'; E = rd('case2_v42_heldout_E051.csv'); W = rd('case2_v42_routes.csv'); f, (a, b) = plt.subplots(1, 2, figsize=(183*MM, 66*MM), gridspec_kw=dict(wspace=.5, width_ratios=[1, 1.15]))
    y = np.arange(4); ob, pr = E.hard*100, E.pred_hard_v3*100
    for i in y: a.plot([ob[i], pr[i]], [i, i], color=GY, lw=1, zorder=1)
    a.plot(ob, y, 'o', ms=6, color=B, mec='white', label='实测' if z else 'observed'); a.plot(pr, y, 'D', ms=5, color=OR, mec='white', label='原模型预测' if z else 'predicted before refitting'); a.axvline(0, color=GY, lw=.6)
    a.set_yticks(y); a.set_yticklabels(E.species, style='italic'); a.set_ylim(3.5, -.9); a.set_xlim(-60, 2); a.set_xlabel('硬度变化（%）' if z else 'Change in hardness (%)'); a.legend(frameon=False, ncol=2, loc='upper right', fontsize=5.8, handletextpad=.2, columnspacing=1); st(a); ti(a, 'a  留出检验：1% 海藻、减盐 50%' if z else 'a  Held-out test: 1% seaweed, half the salt')
    W = W.iloc[:4]; nm = ['只减盐', '加 κ-卡拉胶', '加酸洗紫菜（≤1%）', '加伸长海条藻（≤1%）'] if z else ['salt cut only', '+ κ-carrageenan', '+ acid-washed nori (≤1%)', '+ Himanthalia (≤1%)']
    b.errorbar(W.red, range(4), xerr=[W.red-W.lo, W.hi-W.red], fmt='o', ms=6, color=B, elinewidth=1.4, mec='white')
    for i, r in W.iterrows(): b.text(r.red, i-.22, f'{r.red:.0f}%', ha='center', fontsize=6)
    b.set_yticks(range(4)); b.set_yticklabels(nm); b.set_ylim(3.5, -.6); b.set_xlim(0, 50); b.set_xlabel('可实现的降钠幅度（%，95% 区间）' if z else 'Attainable sodium reduction (%, 95% interval)'); st(b); ti(b, 'b  各方案的降钠幅度' if z else 'b  Sodium reduction by route'); f.subplots_adjust(left=.1, right=.985, bottom=.17, top=.91); save(f, 'fig5_sodium', l)
def fig6(l):
    z = l == 'zh'; f, (a, b) = plt.subplots(1, 2, figsize=(183*MM, 66*MM), gridspec_kw=dict(wspace=.28)); k = 2.63/1000   # g Ca per g bead
    V = [('中国，果冻（乳酸钙）' if z else 'China, jelly (Ca lactate)', 6/1000/(k/.13), '≤6.0 g/kg'), ('美国，甜品果冻（氯化钙）' if z else 'USA, dessert jelly (CaCl$_2$)', .0005/(k/.361), '≤0.05%'), ('美国（乳酸钙）' if z else 'USA (Ca lactate)', .5, ''), ('欧盟，非迷你杯' if z else 'EU, not mini-cup', .5, ''), ('韩国（乳酸钙）' if z else 'Korea (Ca lactate)', .5, ''), ('日本（钙 ≤1%）' if z else 'Japan (Ca ≤1%)', .5, '')]
    pd.DataFrame(V, columns=['scenario', 'bead_share', 'binding']).to_csv(os.path.join(DT, 'fig6a_beads.csv'), index=False, encoding='utf-8-sig'); print([(v[0], round(v[1], 3)) for v in V])
    for i, (n, v, t) in enumerate(V): a.barh(i, v*100, height=.55, color=B if t else '#cfe0f6', hatch=None if t else '////', ec='white', lw=0); a.text(v*100+1, i, f'{v*100:.0f}%  {t}' if t else ('未触及限量（模型上限）' if z else 'no limit reached (model ceiling)'), va='center', fontsize=5.6)
    a.set_yticks(range(6)); a.set_yticklabels([v[0] for v in V]); a.invert_yaxis(); a.set_xlim(0, 90); a.set_xticks([0, 10, 20, 30, 40, 50]); a.set_xlabel('胶珠占成品的最大比例（%）' if z else 'Maximum bead share of product (%)'); st(a); ti(a, 'a  胶珠用量由钙盐限量决定' if z else 'a  Calcium-salt limits set the bead share')
    w = rd('case3_warmgel.csv'); c = json.load(open(os.path.join(DT, 'case3_fits.json')))['kappa_Tm_fit']; x = np.linspace(8, 200, 200); b.axhspan(79, 99.6, color=LG, lw=0); b.text(198, 89, '琼脂（不加盐）' if z else 'agar, no added salt', ha='right', va='center', fontsize=5.8)
    b.plot(x, c['a']+c['b_ln']*np.log(x), color=B, lw=1.6); b.text(150, 62, 'κ-卡拉胶（拟合）' if z else 'κ-carrageenan (fit)', fontsize=5.8, color=INK); b.plot([110.2], [65], 'o', ms=6, color=OR, mec='white'); b.annotate('60 °C 供餐：约 110 mM K$^+$\n（430 mg/100 g）' if z else 'served at 60 °C: ~110 mM K$^+$\n(430 mg per 100 g)', (110.2, 65), (60, 33), fontsize=5.8, arrowprops=dict(arrowstyle='-', lw=.5, color=GY))
    b.set_ylim(20, 102); b.set_xlim(0, 200); b.set_xlabel('总钾浓度（mM）' if z else 'Total K$^+$ (mM)'); b.set_ylabel('熔化温度（°C）' if z else 'Melting temperature (°C)'); st(b); ti(b, 'b  热食凝胶的选择' if z else 'b  Choosing a gel for warm serving'); f.subplots_adjust(left=.18, right=.985, bottom=.17, top=.91); save(f, 'fig6_gastro', l)
for l in ('en', 'zh'): setup(l); [g(l) for g in (fig2, fig3, fig4, fig5, fig6)]
