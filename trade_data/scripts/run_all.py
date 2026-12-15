"""Entry script: pull (cached), cross-check, describe, then build tables and charts.

Run from trade_data/scripts with the china-ir conda env. Reruns hit raw/ instead of the APIs.
"""
import census
import comext
import estat
import gacc
import hts_desc
import pull

if __name__ == "__main__":
    pull.main()
    comext.main()
    hts_desc.main()
    census.main()  # needs CENSUS_API_KEY (project .env)
    estat.main()  # needs ESTAT_API_KEY (project .env)
    gacc.main()  # hand-downloaded files in raw/gacc/
    import analysis  # imported after the pull so it reads the fresh clean file

    analysis.main()
