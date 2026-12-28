# Noam Gouldman’s ECG segmentation handoff

For Yoav’s agent reviewing Amit Lotan’s ECG analyzer. This covers signal preprocessing, beat detection and wave delineation through QRS onset, R peak, QRS end and the T-wave landmarks. QT duration appears here as a segmentation metric.

**Recommendation.** Keep Noam’s attention U-Net and U-Net/SCFNet ensemble as learned baselines. Compare both with Amit’s method and a standard wavelet delineator on the same annotated beats. If the methods have complementary strengths, combine them at the beat or landmark level. The most promising first hybrid is a shared R-peak detector, Noam’s masks to locate candidate wave regions, and a native-rate T-end refinement method from Amit if his code supports it and the benchmark shows a gain.

## What Noam built

| Stage | Implementation |
| --- | --- |
| Training signals | The project combines LUDB and ISP. The supplied preparation scripts resample to 128 Hz using SciPy FFT resampling, apply wavelet denoising (sym6, level 5, soft thresholding) and z-score each lead. The presentation describes LUDB annotations as lead-specific and ISP annotations as global across leads. |
| Holter preprocessing | The GUI reads ISHNE ECG, resamples to 128 Hz, skips an initial calibration interval, applies a 50 Hz notch and a 0.5–63 Hz bandpass, then z-scores each lead. It takes 10-second windows of 1,280 samples with 50% overlap. The checkpoint it loads uses 12 ECG channels plus the normalized first derivative of each lead, in that order. The training preparation scripts and the GUI use different filters. |
| Per-sample segmentation | A 1-D attention U-Net uses gated skip connections. SCFNet fuses a local morphology stream and a dilated temporal stream. Both emit four scores per sample for background, P wave, QRS and T wave. The shipped GUI averages the two models’ softmax probabilities equally and takes the winning class. It emits one mask per window across the input leads. |
| Training and selection | The supplied code augments training data, including baseline drift, noise and dropped leads. The training scripts select checkpoints by validation Dice. Both 12-channel and 24-channel checkpoints are supplied. |
| From masks to beats | The GUI closes gaps and removes small fragments, extracts contiguous QRS and T regions, and matches each QRS with the first T region that ends before the next QRS. It calls the QRS midpoint the R peak. The model represents QRS as a single class and the GUI extracts T onset/end from the mask. Individual Q, R, S and T extrema require waveform logic if the downstream interface needs them. |

QT duration is T end minus QRS onset. QRS onset should be a distinct field from the Q extremum, since the QT measurement needs the start of the complex.

## What the timing results support

The final presentation and the shipped ensemble summary give the following **QT duration mean absolute errors** for the derivative-input ensemble trained on LUDB and ISP.

| Source | LUDB | ISP |
| --- | ---: | ---: |
| Final presentation | 21.8 ms (175 beats in the plot) | 15.7 ms (848 beats in the plot) |
| `trained_models/ensemble_alphas.json` | 21.79 ms | 18.63 ms |

The ISP figures differ across artifacts. The exact evaluation inputs behind that difference are unverified. The presentation also reports 14.04 ms for a 500 Hz experiment. The supplied GUI uses the 128 Hz checkpoints. The 128 Hz output grid has 7.8125 ms spacing, and preprocessing, labels and waveform morphology can introduce additional error. [Noam’s final presentation](final%20report%20%2B%20presentation/Final%20Presentation.md#analyzing-interval-timing-errors)

The metric measures the length of the QT interval. Opposite effects on the interval can cancel when QRS onset and T end shift in the same direction. The supplied evaluator computes timing errors on matched predictions and excludes unmatched beats and QT pairs rejected by its duration rules. It also calculates QTc error using reference RR, so its QTc results omit beat-detection and RR errors. The separate ~30 ms figure is the systematic offset Noam and Itamar reported on two Rambam Holters. Compare Amit’s and Noam’s raw per-beat outputs under one protocol.

## Review findings that affect reuse

- **Check label provenance before retraining.** The archived LUDB preparation script reads an `.atr` annotation and builds fixed-width QRS and T regions around peak markers. PhysioNet LUDB provides manually annotated boundaries per lead. Verify which data and labels produced the shipped checkpoints and test results. For a new benchmark, build the reference from the actual boundary annotations and document any choice of lead or rule for combining leads. [PhysioNet LUDB](https://physionet.org/content/ludb/1.0.1/)
- **Use a real beat anchor and stitch predictions before measuring intervals.** The GUI estimates R at the QRS midpoint and treats beat timestamps within 50 samples (about 391 ms) as duplicates. Synthetic checks on the extracted GUI logic showed a 23.4 ms R-peak displacement on an asymmetric example and a separate beat dropped at a 351.6 ms interval. Blend overlapping window probabilities or prefer well-centered predictions, then pair waves around detected beat anchors. Carry the original time origin through any calibration skip and resampling.
- **Preserve and evaluate the hard cases.** Log missing and rejected measurements by reason. The GUI drops QT outliers by their position in the recording’s QT distribution, so inspect those rejected beats before reusing that rule. For offline delineation, test whether using the same preprocessing for training and inference improves timing and whether a native-rate refinement stage improves T end. Preserve the 128 Hz input expected by the shipped model during the initial comparison.

## Compare and combine with Amit’s method

1. **Freeze a shared benchmark.** Use a subject-disjoint split and the same original signals, lead policy, reference markers and beat IDs for all methods. Use QTDB as a public check and held-out Rambam Holter strips for the project decision. Agree with Miri on the T-end convention and which leads to use. Include clean and noisy strips, ectopic beats, and low-amplitude, notched or biphasic T waves. [PhysioNet QT Database](https://physionet.org/content/qtdb/1.0.0/)
2. **Run the original implementations first.** Compare Noam’s U-Net alone, the ensemble, Amit’s delineator and WFDB’s `xqrs_detect` plus `delineate`. Run once with reference beat anchors to isolate boundary accuracy and once with each pipeline’s detected beats to measure end-to-end performance. [WFDB wave delineation](https://wfdb.readthedocs.io/en/latest/processing.html#wave-delineation)
3. **Score each endpoint and report coverage.** Report detection sensitivity and precision, plus signed bias, MAE and 95th-percentile absolute error for R peak, QRS onset/end, T end and QT duration wherever reference annotations exist. Count false, missed and rejected outputs against the full reference set. Compare error at similar coverage and break results down by patient, lead and waveform type.
4. **Test one hybrid component at a time.** Normalize each method’s output to recording-relative timestamps with beat ID, lead, QRS onset, R peak, QRS end, T end, and confidence or reason for a missing mark. If Amit provides a waveform-based T-end rule, test it within Noam’s T region on the native-rate signal. If Amit is stronger on beat detection, test his anchors with Noam’s masks. Benchmark each swap separately and keep it if it improves held-out T-end accuracy or coverage without degrading beat detection. Keep the simpler standalone pipeline when the hybrid shows no consistent gain.

## Source map

Paths below are relative to `Prog/longQT/` in Noam’s handoff.

| What to inspect | Files |
| --- | --- |
| Filtering, normalization and annotation masks | `1_preprocessing/prepare_ludb_128hz.py`, `prepare_isp_128hz.py`, `dwt_denoiser.py`, `prepare_derivatives.py` |
| Models, training and weights | `2_models/unet_attention.py`, `2_models/scfnet_dual_stream.py`, `3_training/train_unet.py`, `3_training/train_scfnet.py`, `trained_models/*_best.pth` |
| Holter preprocessing and landmark extraction | `5_inference/holter_analyzer_gui.py` (loading and preprocessing around line 154, beat extraction around line 345), `5_inference/postprocessing.py` |
| Evaluation and reported runs | `4_evaluation/boundary_metrics.py`, `4_evaluation/cross_dataset_evaluation.py`, `trained_models/ensemble_alphas.json`, [final presentation](final%20report%20%2B%20presentation/Final%20Presentation.md) |

This handoff is based on the supplied source, checkpoints by filename, presentation, saved summary and synthetic checks of two postprocessing behaviors. No patient recordings were used for this review. The model runs and Amit’s timing result still need reproduction on the shared benchmark.
