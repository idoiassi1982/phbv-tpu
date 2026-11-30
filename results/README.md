# results/

This directory is created empty in the deposit. It is populated by the scripts in
`scripts/`, in this order:

    results/raw/<comp>__seed<S>.txt      run_all.py         raw disintegration curves
    results/model_daily.csv              analyze.py         seed-averaged curves
    results/comparison_5pt.csv           analyze.py         model vs experiment, 5 days
    results/rmse_summary.csv             analyze.py         RMSE per composition + global
    results/replicate_stats.csv          replicate_stats.py Table 3: mean, SD, CV, range
    results/replicate_rmse.csv           replicate_stats.py RMSE of every individual replicate
    results/morris_v28.csv               run_morris.py      mu* and sigma per parameter
    results/thermal_v28.csv              run_thermal.py     t50 and CTMI factor per T
    results/morph/<comp>/snap_dayNN.bin  run_morphology.py  morphology snapshots
    results/fig1...fig6.(png|pdf)        make_figures.py    figures at 600 dpi

Raw simulation output is not archived here because it is regenerated deterministically from
the fixed seeds recorded in scripts/run_all.py.

[VERIFICAR] Consider archiving the derived tables (model_daily.csv, comparison_5pt.csv,
rmse_summary.csv, morris_v28.csv, thermal_v28.csv) in the deposit. They are small, and they
let a reviewer check the reported numbers without running 600 simulations.
