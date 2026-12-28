# tests

- `test_longqt.py`: automatic tests of the wave-point code on synthetic beats. Run with `python -m pytest tests/test_longqt.py`.
- `public_data.py`: loads six public ECG databases (`ludb`, `qtdb`, `ecgrdvq`, `ecgdmmld` and `ptbdb` from PhysioNet, `isp` from Zenodo) at 128 Hz and splits them into a design half and a test half. Public data is for testing only, never for training.
- `benchmark_public.py`: QT error of our method and of Amit's on these databases, by T-wave shape and number of leads:

```
python tests/benchmark_public.py --data <public data folder> --holterai <Amit's holterai-1.5.0 folder> --half design
```

Use the design half while working on the method. Use `--half test` only for a final score. All test halves were used up by version 3 on 2026-12-28. Results on them are now development results, and a final score needs new test data.
ISP record names repeat between its train and test folders, so our IDs start with the folder name (`train_7`, `test_7`).
`--other <file>` adds another version of `delineation.py` to the comparison.

The data is on the project's external drive, in `projectB_data/public_data`, one folder per database.
For `ecgdmmld` only 831 of the 4,211 ECGs were downloaded: all the flat T waves and a random 600 of the rest. It has no notched T waves.
The `isp` doctors mark the T end about 27 ms later than the others, so look at the spread there, not at the bias.
