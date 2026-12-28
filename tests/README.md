# tests

- `test_longqt.py`: automatic tests of the wave-point code on synthetic beats. Run with `python -m pytest tests/test_longqt.py`.
- `benchmark_public.py`: measures the QT error of our method and of Amit's on public ECGs with marked wave points (LUDB and QTDB), at 128 Hz. Public data is for testing only, never for training. Download the databases outside the repo:

```
python tests/benchmark_public.py --holterai <Amit's holterai-1.5.0 folder> --ludb <LUDB data folder> --qtdb <QTDB folder>
```
