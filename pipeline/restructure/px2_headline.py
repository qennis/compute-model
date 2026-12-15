"""The effect of the D-RS-PX2-01 value changes on the lead slice (item 7), old vs new, paired: pt_headline's run
(pipeline.restructure.pt_headline: p central, defect-limited operating point, M x TC, installed, configs/toy.yaml, seed 1 x 1,000,
China / West / relative delay at q8 / q16 / q28 and the West core's levels), written to validation/restructure/px/<tag>.csv instead.
Usage: python -m pipeline.restructure.px2_headline --tag px2_effect --old "litho.N_W0=330|390|420" ..."""

from pipeline.restructure import pt_headline

pt_headline.OUT = pt_headline.ROOT / "validation" / "restructure" / "px"

if __name__ == "__main__":
    pt_headline.main()
