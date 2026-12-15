# Definition card (redacted for the verifier): `idle.logic.share`

- **Definition.** Share of installed scanners and tracks at China's AI logic fabs (SMIC's advanced fabs and the Huawei-linked fabs) that stand idle at t=0 (2027Q1): installed but unused capacity, as a share of that fleet (by tool count). Read only under the variant model.idle_tools, where it is netted against the slack the model already holds at t=0.
- **What the model does with it.** model/china.py (idle pool under model.idle_tools): idle tools at the AI fabs can cover a cut's shortfall of the same tool group. Unit: share of the group's installed fleet (0-1). Population: the AI logic fabs' tools, not all of a company's fabs; a share by book value or by wafers is not a share by tool count.
- Current values are withheld from the verifier.
