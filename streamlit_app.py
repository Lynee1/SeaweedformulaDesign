# -*- coding: utf-8 -*-
"""Streamlit front end for the seaweed food-design optimiser.

Run locally:   streamlit run streamlit_app.py
Deploy:        Streamlit Community Cloud -> New app -> this repository, main file `streamlit_app.py`.

The app reads a small snapshot of pipeline outputs in app_data/ (sensory limit, regulatory census, sodium training
set), so it starts without running pipelines/run_all.py. If results/ holds fresh pipeline outputs they are used instead."""
import os, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(HERE, 'results', 'sensory_cap.json')):
    os.environ.setdefault('SEAWEEDOPT_RESULTS', os.path.join(HERE, 'app_data'))

import streamlit as st
from seaweedopt import FormulationProblem, fit_through_origin, apply_legal_caps, add_iodine_budget
from seaweedopt.constraints import JURISDICTIONS, GUMS, IODINE_UL, regulatory_table, load_sensory_cap
from seaweedopt.paths import RESULTS, INPUTS

st.set_page_config(page_title='Seaweed food design optimiser', layout='wide')

# ------------------------------------------------------------------------------------------------------ language
LANG = st.sidebar.radio('Language / 语言', ['中文', 'English'], horizontal=True)
ZH = LANG == '中文'
def T(zh, en):
    return zh if ZH else en

JUR_ZH = {'China': '中国', 'EU': '欧盟', 'USA': '美国', 'ANZ': '澳新', 'Korea': '韩国', 'Japan': '日本'}
def jname(j):
    return f'{JUR_ZH[j]} {j}' if ZH else j


# ------------------------------------------------------------------------------------------------------ data
@st.cache_data
def load_data():
    slopes = pd.read_csv(os.path.join(RESULTS, 'sensory_constraint_slopes.csv'), index_col=0, encoding='utf-8-sig')
    census = regulatory_table()
    train = pd.read_csv(os.path.join(RESULTS, 'case2_v42_training.csv'), encoding='utf-8-sig')
    demo = pd.read_csv(os.path.join(INPUTS, 'demo_b_results.csv'), encoding='utf-8-sig')
    sens = pd.read_csv(os.path.join(RESULTS, 'sensory_sensitivity.csv'), encoding='utf-8-sig')
    return slopes, census, train, demo, sens, load_sensory_cap()

SLOPES, CENSUS, TRAIN, DEMO, SENS, CAP = load_data()
DIMS = ['colour', 'aroma', 'taste', 'texture']
DIM_ZH = {'colour': '色', 'aroma': '香', 'taste': '味', 'texture': '形'}


def sensory_limit(tol):
    """Highest dried-seaweed dose (%) at which no dimension loses more than `tol` of the hedonic scale."""
    caps = {d: tol / -SLOPES.loc[d, 'slope_per_pct'] for d in DIMS if SLOPES.loc[d, 'slope_per_pct'] < 0}
    d = min(caps, key=caps.get)
    return caps[d], d, caps


def show_solution(sol, unit, obj_label):
    if sol.status != 'optimal':
        st.error(T('无可行解：在当前约束下找不到满足全部条件的配方。请放宽容差或允许更多配料。',
                   'Infeasible: no formulation meets every constraint. Relax a tolerance or allow more ingredients.')
                 if sol.status == 'infeasible' else sol.status)
        return
    c1, c2 = st.columns([1, 2])
    with c1:
        st.metric(obj_label, f'{sol.objective:.2f} {unit}')
        st.dataframe(pd.DataFrame({T('配料', 'Ingredient'): list(sol.x), T('用量 (%)', 'Level (%)'): [round(v, 3) for v in sol.x.values()]}),
                     hide_index=True, width='stretch')
    with c2:
        st.markdown(T('**起作用的约束**（决定最优解的边界）', '**Binding constraints** (what limits the optimum)'))
        st.write('\n'.join(f'- {b}' for b in sol.binding) or T('无', 'none'))
        if sol.responses:
            st.markdown(T('**响应值**', '**Responses**'))
            st.dataframe(pd.DataFrame({T('响应', 'Response'): list(sol.responses),
                                       T('数值', 'Value'): [round(v, 4) for v in sol.responses.values()]}),
                         hide_index=True, width='stretch')


# ------------------------------------------------------------------------------------------------------ header
st.title(T('海藻食品配方设计优化平台', 'Seaweed food formulation optimiser'))
st.caption(T('以海藻及海藻衍生物为原料，在色香味形、法规与人群营养约束下求解最优配方（线性规划，HiGHS 求解器）。',
             'Optimal formulations with seaweed and seaweed derivatives under sensory, regulatory and nutritional '
             'constraints (linear programming, HiGHS solver).'))

st.sidebar.markdown('---')
st.sidebar.subheader(T('共享感官上限', 'Shared sensory limit'))
TOL = st.sidebar.slider(T('可接受的感官下降（占量表比例）', 'Tolerated hedonic loss (fraction of scale)'),
                        0.02, 0.12, float(CAP['tol']), 0.0025, format='%.4f')
SCAP, SDIM, SCAPS = sensory_limit(TOL)
st.sidebar.metric(T('干海藻添加上限', 'Dried-seaweed limit'), f'{SCAP:.2f} %',
                  help=T(f'基准容差 0.0625 时为 {CAP["cap"]:.2f}%（95% 区间 {CAP["cap_lo"]:.2f}–{CAP["cap_hi"]:.2f}）',
                         f'At the base tolerance 0.0625: {CAP["cap"]:.2f}% (95% interval {CAP["cap_lo"]:.2f}–{CAP["cap_hi"]:.2f})'))
st.sidebar.caption(T(f'起限制作用的维度：{DIM_ZH[SDIM]}（{SDIM}）', f'Binding dimension: {SDIM}'))

tabs = st.tabs([T('减钠肉制品', 'Reduced-sodium meat'), T('老年人鲜味凝胶', 'Umami gel for older adults'),
                T('法规查询', 'Regulatory lookup'), T('感官约束', 'Sensory constraint'), T('自定义配方', 'Custom problem')])

# ------------------------------------------------------------------------------------------------------ 1 sodium
with tabs[0]:
    st.subheader(T('碎肉制品减钠：食盐 + κ-卡拉胶 + 酸洗紫菜', 'Comminuted meat: salt + kappa-carrageenan + acid-washed nori'))
    st.caption(T('目标：最小化钠含量。约束：硬度、蒸煮损失、总体可接受度相对 1.5% NaCl 对照的变化不超过容差；'
                 '代理模型为文献数据拟合的过原点线性模型。',
                 'Objective: minimise sodium. Constraints: changes in hardness, cooking loss and overall acceptability '
                 'versus the 1.5% NaCl reference stay within tolerance; through-origin linear surrogates fitted to published data.'))
    NA_PCT, NA_MEAT, REF = 393.4, 19.67, 1.5
    a, b, c = st.columns(3)
    with a:
        use_carr = st.checkbox(T('允许卡拉胶', 'Allow carrageenan'), True)
        use_nori = st.checkbox(T('允许酸洗紫菜', 'Allow acid-washed nori'), True)
    with b:
        t_hard = st.slider(T('硬度下降容差', 'Hardness loss tolerance'), 0.0, 0.3, 0.10, 0.01)
        t_cook = st.slider(T('蒸煮损失增加容差', 'Cooking-loss increase tolerance'), 0.0, 0.3, 0.10, 0.01)
        t_oa = st.slider(T('可接受度下降容差', 'Acceptability loss tolerance'), 0.0, 0.15, 0.0625, 0.0025, format='%.4f')
    with c:
        foods = ['—', 'poultry sausage', 'hamburger patty, raw', 'fish balls / surimi']
        food = st.selectbox(T('法规食品类别（可选）', 'Census food (optional)'), foods)
        jur = st.selectbox(T('法域', 'Jurisdiction'), JURISDICTIONS, format_func=jname, key='na_j')

    coefs = fit_through_origin(TRAIN, ['dNaCl', 'carr', 'sw'], ['hard', 'cook', 'oa'])
    nori_na = float(DEMO.query("option=='nori_acidwash'").na_mg100_dw.iloc[0])

    def sodium_problem(carr, nori):
        p = FormulationProblem()
        p.add_variable('NaCl', 0, REF, T('对照盐量', 'reference salt'))
        p.add_variable('carrageenan', 0, 2.0 if carr else 0, T('数据范围', 'data range'))
        p.add_variable('nori', 0, SCAP if nori else 0, T('共享感官上限', 'shared sensory limit'))
        if food != '—':
            apply_legal_caps(p, food, {'carrageenan': 'carrageenan'}, jur)
        lab = {'hard': T('硬度变化', 'hardness change'), 'cook': T('蒸煮损失变化', 'cooking-loss change'), 'oa': T('可接受度变化', 'acceptability change')}
        for y, lo, up in [('hard', -t_hard, None), ('cook', None, t_cook), ('oa', -t_oa, None)]:
            p.add_response(lab[y], {'NaCl': -coefs[y, 'dNaCl'], 'carrageenan': coefs[y, 'carr'], 'nori': coefs[y, 'sw']},
                           const=coefs[y, 'dNaCl'] * REF, lower=lo, upper=up)
        p.minimise({'NaCl': NA_PCT, 'nori': nori_na / 100}, const=NA_MEAT)
        return p

    sol = sodium_problem(use_carr, use_nori).solve()
    base = NA_MEAT + NA_PCT * REF
    show_solution(sol, 'mg/100 g', T('钠含量', 'Sodium'))
    if sol.status == 'optimal':
        st.success(T(f'相对对照（{base:.0f} mg/100 g）减钠 {100 * (1 - sol.objective / base):.1f}%',
                     f'Sodium cut versus reference ({base:.0f} mg/100 g): {100 * (1 - sol.objective / base):.1f}%'))
    rows = []
    for lab, kw in [(T('仅减盐', 'salt only'), (False, False)), (T('+ 卡拉胶', '+ carrageenan'), (True, False)),
                    (T('+ 紫菜', '+ nori'), (False, True)), (T('+ 两者', '+ both'), (True, True))]:
        s = sodium_problem(*kw).solve()
        rows.append({T('方案', 'Route'): lab, T('减钠 (%)', 'Sodium cut (%)'): round(100 * (1 - s.objective / base), 1) if s.status == 'optimal' else None})
    st.markdown(T('**不同路线对比**', '**Routes compared**'))
    st.bar_chart(pd.DataFrame(rows).set_index(T('方案', 'Route')), horizontal=True)

# ------------------------------------------------------------------------------------------------------ 2 umami
with tabs[1]:
    st.subheader(T('老年人粥类凝胶：紫菜 + 海带高汤提升鲜味', 'Porridge gel: nori and kombu dashi for umami'))
    st.caption(T('目标：最大化游离谷氨酸。约束：每餐碘 ≤ 每日可耐受最高摄入量（UL）的一定比例；紫菜不超过共享感官上限。每份 100 g。',
                 'Objective: maximise free glutamate. Constraints: iodine per meal ≤ a share of the tolerable upper intake '
                 'level (UL); nori within the shared sensory limit. 100 g serving.'))
    a, b = st.columns(2)
    with a:
        jur2 = st.selectbox(T('法域（决定碘 UL）', 'Jurisdiction (sets iodine UL)'), JURISDICTIONS, format_func=jname, key='u_j')
        share = st.slider(T('每餐可用 UL 比例', 'Share of daily UL per meal'), 0.1, 1.0, 1 / 3, 0.01, format='%.2f')
    with b:
        grades = {T('低（晚采）', 'low (late harvest)'): 2.8, T('干紫菜片', 'dried sheets'): 6.75, T('高（头水）', 'high (first harvest)'): 25.5}
        g = st.radio(T('紫菜谷氨酸等级（mg / 1% 添加）', 'Nori glutamate grade (mg per 1%)'), list(grades), index=1)
        i_nori = st.number_input(T('紫菜碘（µg / 1% 添加）', 'Nori iodine (µg per 1%)'), 0.0, 500.0, 14.0)
        i_dashi = st.number_input(T('海带高汤碘（µg / 1% 添加）', 'Kombu dashi iodine (µg per 1%)'), 0.0, 1000.0, 110.0)
    p = FormulationProblem()
    p.add_variable('nori', 0, None).cap('nori', SCAP, T('共享感官上限', 'shared sensory limit'))
    p.add_variable('kombu_dashi', 0, 100, T('不超过整份', 'whole serving'))
    add_iodine_budget(p, {'nori': i_nori, 'kombu_dashi': i_dashi}, jur2, share_of_ul=share)
    p.maximise({'nori': grades[g], 'kombu_dashi': 0.25})
    st.info(T(f'碘预算：{IODINE_UL[jur2]} µg/天 × {share:.2f} = {IODINE_UL[jur2] * share:.0f} µg/餐',
              f'Iodine budget: {IODINE_UL[jur2]} µg/day × {share:.2f} = {IODINE_UL[jur2] * share:.0f} µg per meal'))
    show_solution(p.solve(), 'mg/100 g', T('游离谷氨酸', 'Free glutamate'))

# ------------------------------------------------------------------------------------------------------ 3 regulations
with tabs[2]:
    st.subheader(T('海藻胶在 21 类食品中的法定限量（六法域）', 'Legal maxima for seaweed gums in 21 foods (six jurisdictions)'))
    a, b = st.columns(2)
    food3 = a.selectbox(T('食品', 'Food'), sorted(CENSUS.food.unique()))
    gum3 = b.selectbox(T('海藻胶', 'Gum'), GUMS)
    r = CENSUS[(CENSUS.food == food3) & (CENSUS.gum == gum3)].set_index('jurisdiction').reindex(JURISDICTIONS)
    def fmt(v):
        if pd.isna(v): return T('未确定', 'unresolved')
        if np.isinf(v): return T('允许，无数值限量', 'permitted, no number')
        if v == 0: return T('未获许可', 'not authorised')
        return f'≤ {v:g} %'
    st.dataframe(pd.DataFrame({T('法域', 'Jurisdiction'): [jname(j) for j in JURISDICTIONS],
                               T('限量', 'Maximum'): [fmt(v) for v in r.max_pct],
                               T('依据', 'Basis'): r.basis.fillna('').values}), hide_index=True, width='stretch')
    st.markdown(T('**该食品全部海藻胶 × 法域**', '**All gums × jurisdictions for this food**'))
    m = CENSUS[CENSUS.food == food3].pivot(index='gum', columns='jurisdiction', values='max_pct').reindex(index=GUMS, columns=JURISDICTIONS)
    st.dataframe(m.apply(lambda col: col.map(fmt)).rename(columns=jname), width='stretch')
    st.caption(T('数据来自各法域官方法规条文的人工整理（截至 2026 年），仅供研究参考，不构成合规意见。',
                 'Hand-coded from official regulations (as of 2026); for research use, not compliance advice.'))

# ------------------------------------------------------------------------------------------------------ 4 sensory
with tabs[3]:
    st.subheader(T('共享感官约束：色香味形四个维度', 'Shared sensory constraint across colour, aroma, taste and texture'))
    st.caption(T('每个维度的斜率 = 每添加 1% 干海藻，喜好度下降占量表的比例（文献数据，过原点回归）。上限 = 容差 ÷ |斜率|，取四者最小值。',
                 'Slope = hedonic change (fraction of scale) per 1% dried seaweed, through-origin fit to published data. '
                 'Limit = tolerance ÷ |slope|, the smallest of the four.'))
    tb = pd.DataFrame({T('维度', 'Dimension'): [f'{DIM_ZH[d]} {d}' if ZH else d for d in DIMS],
                       T('斜率 (/1%)', 'Slope (per 1%)'): [round(SLOPES.loc[d, 'slope_per_pct'], 4) for d in DIMS],
                       T('研究数', 'Studies'): [int(SLOPES.loc[d, 'studies']) for d in DIMS],
                       T('该维度上限 (%)', 'Limit from this dimension (%)'): [round(SCAPS.get(d, np.inf), 2) for d in DIMS]})
    st.dataframe(tb, hide_index=True, width='stretch')
    st.markdown(T('**敏感性分析**（论文补充表 2）', '**Sensitivity analysis** (Supplementary Table 2)'))
    st.dataframe(SENS, hide_index=True, width='stretch')

# ------------------------------------------------------------------------------------------------------ 5 custom
with tabs[4]:
    st.subheader(T('自定义线性配方问题', 'Your own linear formulation problem'))
    st.caption(T('在表格里编辑配料、约束和系数，点击“求解”。默认内容为老年人鲜味凝胶案例（中国碘 UL）。'
                 '响应 = 常数 + Σ 系数 × 用量；留空表示不设该侧限制。',
                 'Edit ingredients, constraints and coefficients, then press Solve. Defaults reproduce the umami-gel case '
                 '(China iodine UL). Response = constant + Σ coefficient × level; leave a limit blank for none.'))
    ING = T('配料', 'Ingredient'); LO = T('下限 (%)', 'Lower (%)'); UP = T('上限 (%)', 'Upper (%)'); OBJ = T('目标系数', 'Objective coef.')
    ing = st.data_editor(pd.DataFrame({ING: ['nori', 'kombu_dashi'], LO: [0.0, 0.0], UP: [round(SCAP, 4), 100.0], OBJ: [6.75, 0.25]}),
                         num_rows='dynamic', width='stretch', key='ing')
    sense = st.radio(T('目标', 'Objective'), [T('最大化', 'maximise'), T('最小化', 'minimise')], horizontal=True)
    names = [str(n) for n in ing[ING].dropna() if str(n).strip()]
    NAME = T('约束名', 'Constraint'); CL = T('下限', 'Lower'); CU = T('上限', 'Upper'); K0 = T('常数', 'Constant')
    cons0 = pd.DataFrame({NAME: [T('碘 (µg/份)', 'iodine (µg/serving)')], K0: [0.0], CL: [np.nan], CU: [200.0]})
    for n in names:
        cons0[n] = {'nori': 14.0, 'kombu_dashi': 110.0}.get(n, 0.0)
    cons = st.data_editor(cons0, num_rows='dynamic', width='stretch', key=f'cons_{"|".join(names)}')
    if st.button(T('求解', 'Solve'), type='primary'):
        try:
            p = FormulationProblem()
            for _, r in ing.dropna(subset=[ING]).iterrows():
                up = None if pd.isna(r[UP]) else float(r[UP])
                p.add_variable(str(r[ING]), 0.0 if pd.isna(r[LO]) else float(r[LO]), up, T('用户设定', 'user bound'))
            for _, r in cons.dropna(subset=[NAME]).iterrows():
                p.add_response(str(r[NAME]), {n: float(r.get(n, 0) or 0) for n in names},
                               const=float(r[K0] or 0), lower=None if pd.isna(r[CL]) else float(r[CL]),
                               upper=None if pd.isna(r[CU]) else float(r[CU]))
            obj = {str(r[ING]): float(r[OBJ] or 0) for _, r in ing.dropna(subset=[ING]).iterrows()}
            (p.maximise if sense == T('最大化', 'maximise') else p.minimise)(obj)
            show_solution(p.solve(), '', T('目标值', 'Objective'))
        except Exception as e:
            st.error(f'{type(e).__name__}: {e}')

st.sidebar.markdown('---')
st.sidebar.caption(T('研究原型，数值来自已发表文献与官方数据库；仅供研究参考。',
                     'Research prototype; values from published studies and official databases. For research use only.'))
