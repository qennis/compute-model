# Campaign brief: AI-first reallocation inside China's AI fabs (c17-mix)

Chosen by the lead (round 14): which of the brief's response rows applies is the largest open uncertainty (D-HC-21; none 10.5
months, mix 1.5, full 0.0 at 16 quarters). Campaign c4 recorded the direction (AI work put first inside fabs) but no speed or
extent. The value-of-information ranking cannot see these rows (the default reads none of them: realloc.mix.reach ranks 71st), so
this campaign is chosen on D-HC-11 item 4 (evidence that would settle a binding condition), not on rank. Rows (params/; derivations
in evidence/tables/derivations.csv; mechanism in model/china.py's allocate and the mix channel):

- `realloc.mix.reach` (0.3 | 0.8 | 1.0): the share of the AI fabs' non-AI advanced capacity (phone SoCs, other logic) that can be
  switched to AI chips. Observable: SMIC N+1/N+2 capacity split between Huawei's Kirin (phone) and Ascend (AI) and how it moved
  2023-2026; reports that Huawei or SMIC prioritised Ascend over Kirin (or the reverse) and by how much; capacity numbers by product.
- `realloc.mix.lag_q` (0 | 0 | 4) and `realloc.mix.ramp_q` (0 | 2 | 6): quarters after a shock before the switch starts and from
  then to full reach. Observable: dated records of such switches (announcement or report date to observed output change), e.g.
  after the December 2024 HBM controls, after the 2025 Nvidia H20 ban/unban episodes, or when Ascend 910C/950 ramped.
- `realloc.mix.ceiling` (0 | 1 | 1): the most of the AI shortfall the channel can fill.
Search English and Chinese (麒麟 昇腾 产能 分配, 中芯 N+2 产能 优先, 华为 优先 昇腾), SemiAnalysis, TrendForce, Reuters, FT, Nikkei,
The Information, CSIS, Chinese brokers' notes that are public. Earlier campaign c4-realloc and research/Q3 touched these: read their
notes and handoff first. Definition fit matters most: a capacity share switched between products at the same fabs, with dates.
