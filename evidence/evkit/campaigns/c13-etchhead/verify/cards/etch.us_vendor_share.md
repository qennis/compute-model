# Definition card (redacted for the verifier): `etch.us_vendor_share`

- **Definition.** Share of the Western (non-Chinese) etch and deposition tools in China's AI-fab fleet that come from US vendors (Lam Research, Applied Materials), whose service stops with the US lever; the rest (TEL, Hitachi High-Tech, Kokusai, ASM etc.) stops with the Japanese lever. Domestic tools (AMEC, Naura) are outside both numerator and denominator.
- **What the model does with it.** configs/toy.yaml (fleet etch: service_levers / vendors): this share of the etch fleet's foreign tools follows the US lever and 1 minus it follows the Japanese lever, at t=0 (2027Q1). Unit: share (0-1) of installed tools (a stock), not of one year's purchases.
- Current values are withheld from the verifier.
