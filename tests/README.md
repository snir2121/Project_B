# tests

- `test_longqt.py`: automatic tests of the wave-point code on synthetic beats. Run with `python -m pytest tests/test_longqt.py`.
- `public_data.py`: loads four public ECG databases from PhysioNet (`ludb`, `qtdb`, `ecgrdvq`, `ecgdmmld`) at 128 Hz and splits them into a design half and a test half. Public data is for testing only, never for training.
- `benchmark_public.py`: QT error of our method and of Amit's on these databases, by T-wave shape and number of leads:

```
python tests/benchmark_public.py --data <public data folder> --holterai <Amit's holterai-1.5.0 folder> --half design
```

Use the design half while working on the method. Use `--half test` only for a final score.
`--other <file>` adds another version of `delineation.py` to the comparison.

The data is on the project's external drive, in `projectB_data/public_data`, one folder per database.
For `ecgdmmld` only 831 of the 4,211 ECGs were downloaded: all the flat T waves and a random 600 of the rest. It has no notched T waves.
