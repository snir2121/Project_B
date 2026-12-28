# Notes: T-wave end and few leads

Research date: 2026-12-28. "Read" = page text was read. "Snippet" = only a search summary was seen, so check before quoting.

## Su, Soliman, Wu 2020, T-end signal quality index + optimal shrinkage (read, partly summarized)
https://pmc.ncbi.nlm.nih.gov/articles/PMC7763682/ | code: https://github.com/MagineZ/Tend-Project
- T-end quality index: run two T-end detectors and count beats where they agree within 50 ms. Tracks human quality labels (good 0.98, average 0.84, bad 0.68).
- When agreement is low, denoise the beat with its 19 most similar beats (SVD with optimal shrinkage), then detect again. Works on ONE lead, using time instead of extra leads.
- QTDB with added noise (Zhang detector): 10 dB 22.3 -> 17.4 ms, 5 dB 29.2 -> 18.4 ms.
- Warns against denoising clean beats: it can distort real beat-to-beat change. Gain on 14-day patch data was not significant.

## Park et al. 2026, QTANet, single-lead QT network (read)
https://www.mdpi.com/2076-3417/16/20/10301 | no public code or weights
- QT MAE vs experts: LUDB 23.4 ms (19 records), QTDB 34.9 ms (101 records), Korean hospital 23.7 ms (33 patients).
- NeuroKit2 (wavelet): 39.4 / 52.4 / 52.4 ms. T end dominates the error everywhere.
- A 4.1 M-parameter "modern U-Net" had a QTDB error about 3 ms lower than QTANet (automatic reference).
- 500 Hz input, one lead. Not directly comparable with our numbers.

## Hatano et al. 2025, Holter QT by clustering and template matching (read)
https://pmc.ncbi.nlm.nih.gov/articles/PMC11872472/ | code not public
- Groups all beats of a recording by shape (K-Shape, 12 clusters), marks T end once per cluster template, transfers it to each beat with time warping (DTW).
- QTDB, 79 of 105 records: difference 0.7 ms, SD 23.6 ms. Commercial Holter software on the same data: -16.4 ms, SD 42.8 ms.
- Templates were marked by a technician (13 min per 15-min record), and 25% of records were excluded, some because T end was unclear.

## Comparison of three T-wave methods 2011 (snippet)
https://pmc.ncbi.nlm.nih.gov/articles/PMC3135982/
- 250 Hz: SD 33.3 samples for wavelet, 8.0 PCA, 7.8 correlation (template) method.

## openecg (read: repo and benchmark page)
https://github.com/vitaldb/openecg | Apache-2.0, weights included, `pip install openecg`
- Small 1-lead network (about 1 M parameters), 250 Hz input. T-end median error 16 ms on ISP (NeuroKit2: 44 ms). No QT error published.
- Trained on LUDB + QTDB + ISP + synthetic, so it cannot be judged on LUDB/QTDB without checking its split files.

## Holter bin / selective beat averaging (snippets)
https://amps-llc.com/uploads/2017-12-11/chapter9.pdf | Badilini et al. 1999, Med Biol Eng Comput 37:71-79
- Average all beats with the same preceding RR (bins down to 5 ms; one study used 40 ms), then measure QT once per bin. Better signal-to-noise, and needs no correction formula.

## Two-dimensional signal warping, Schmidt et al. 2014 (snippet)
https://fis.tu-dresden.de/portal/en/publications/qt-interval-extraction-by-twodimensional-signal-warping(826fd06e-6eff-48e7-a5bb-dcb63f516502).html
- Fits a template to each beat by warping in time and amplitude. Reported robust to typical noise; tested on QTDB.

## Sampling rate, Baumert et al. 2016 (snippet)
https://www.sciencedirect.com/science/article/abs/pii/S1746809415001962
- Beat-to-beat QT VARIABILITY is falsely raised below 500 Hz. So 128 Hz is a poor basis for reporting QT variability. This is about variability, not about average QT.

## Hermans et al. 2017, automatic QT in LQTS patients (read)
https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0184352 | no code
- 73 LQTS (34 LQT1, 28 LQT2, 11 LQT3) + 54 controls. Very close to our design: tangent T end in every lead, drop outlier leads (>2 SD), then the MEDIAN of leads.
- Also measures 3 combined signals (RMS of leads, SD of leads, vector size) and adds them to the median. Ignores leads whose T wave is under 50 uV.
- Limits of agreement with 3 readers about +-25 ms, similar to reader vs reader (26-31 ms). 35% of beats had unusual T or U waves.

## Almeida et al. 2009, multilead delineation (read)
https://diec.unizar.es/~laguna/personal/publicaciones/MultileadDelineationECG.pdf
- Projects the leads onto the direction where the T end is clearest, and repeats until stable. Needs 3 (or 2) roughly perpendicular leads. Less spread than single leads; 3 leads did about as well as rules over 12.
- Common 12-lead rule: T end = the LAST lead that has 3 other leads within 12 ms. A middle way between "longest" and "median".
- In QTDB, a few extreme records cause a large part of the total error (same pattern as ours). 7 of 105 records have parallel leads, so the second lead adds little.

## QTNet, Alam et al. 2024 (read, partly summarized)
https://journals.plos.org/digitalhealth/article?id=10.1371%2Fjournal.pdig.0000539 | weights, MIT licence: https://github.com/mit-ccrg/QTNet
- Lead I only, 10 s, 250 Hz. Trained on about 3 million ECGs. QT error 12.6 / 12.3 ms, but against machine values, not experts. Not tested on Holter.
- The repository has only a weights file: no code or instructions, so we would have to rebuild the network from the paper.
