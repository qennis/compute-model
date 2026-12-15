"""F2: 600,000 H200 in the model's units, per draw of run p6-423ef162465e (draw_parameters, draw_info only)."""
import sys, pandas as pd, numpy as np
d = 'runs/p6-423ef162465e/outputs/'
p = pd.read_parquet(d + 'draw_parameters.parquet')
i = pd.read_parquet(d + 'draw_info.parquet')
X = 0.30                      # nonfab.x_unit_mh100e (fixed row): M H100e per quarter = 1.0x
N = 0.60                      # 600,000 H200 at 1.0 H100e each (dense FP8 basis, RCC-024)
out = pd.DataFrame({'draw': p['draw']})
out['stock_x'] = N / X                                        # quarters of 2027Q1 output, x-unit basis
out['stock_x_drawn'] = N / p['conv.output_mh100e_q']          # on the drawn output row
fu_add = N * p['nonfab.licensed.fu_share.T2k']                # FU H100e the stock would add
out['fu_stock_mh100e'] = p['conv.fu.N_Z0_quarters.T2k'] * X
out['share_of_fu_stock'] = fu_add / out['fu_stock_mh100e']
out['share_of_fu_stock_drawn_out'] = fu_add / (p['conv.fu.N_Z0_quarters.T2k'] * p['conv.output_mh100e_q'])
out['q_of_domestic_fu_adds'] = fu_add / (p['conv.fu.share_new.T2k'] * X)
out['cap_mh100e'] = p['nonfab.licensed.cap']
out['cap_after_rise'] = p['nonfab.licensed.cap'] * (1 + p['concession.cap_rise'])
out['stock_over_cap'] = N / out['cap_mh100e']
out['share_fill_x'] = p['nonfab.licensed.share_fill']
out['q_to_ship_at_fill'] = (N / X) / p['nonfab.licensed.share_fill']
add_f, add_r, ramp = p['concession.licensed_add_fill'], p['concession.licensed_add_ration'], 4.0
yr1 = np.array([0.25, .5, .75, 1.]).sum()                     # ramp over 4 quarters: 2.5 quarter-equivalents in year 1
out['deal_add_fill_yr1_mh100e'] = add_f * yr1 * X
out['deal_add_fill_yr2_mh100e'] = add_f * (yr1 + 4) * X
out['deal_add_ration_yr2_mh100e'] = add_r * (yr1 + 4) * X
out['fill_state'] = (p['nonfab.licensed.u'] < p['nonfab.licensed.fill_prob']).astype(int)
out['nonfab_licensed_2027'] = i['nonfab_licensed_2027'].values
out.to_csv(sys.argv[1], index=False)
q = [.05, .25, .5, .75, .95]
print(out.drop(columns='draw').quantile(q).T.round(3).to_string())
print('fill-state share', out.fill_state.mean())
for hi in (0.4, 0.26):
    print('add_fill', hi, 'yr1 MH100e', hi*yr1*X, 'yr2', hi*(yr1+4)*X)
print('add_ration 0.07 yr2', 0.07*(yr1+4)*X)
print('licensed 2027 flow in fill vs ration (median x):', out.groupby('fill_state').nonfab_licensed_2027.median().to_dict())
