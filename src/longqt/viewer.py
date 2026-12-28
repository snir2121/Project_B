"""Inspect a local Long QT run and its exact median-beat waveforms."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from longqt.pipeline import LEADS, TEMPLATE_ARCHIVE, WINDOW_S, read, recording_key  # noqa: E402

STATUS_COLORS = {"High confidence": "#158073", "Low confidence": "#b46013", "Skipped": "#7c8797"}
INK = "#172c46"
QT_COLOR = "#9a3969"
LANDMARKS = (
    ("qrs_onset_ms", "QRS onset", 3, "left", 0.93),
    ("q_ms", "Q", -2, "right", 0.68),
    ("r_ms", "R", 0, "center", 0.77),
    ("s_ms", "S", 2, "left", 0.68),
    ("qrs_end_ms", "QRS end", 3, "left", 0.83),
    ("t_end_ms", "T end", -3, "right", 0.93),
)


@dataclass
class Template:
    time_ms: np.ndarray
    waveform_mv: np.ndarray
    leads: np.ndarray
    agreeing_leads: np.ndarray
    lead_qt_ms: np.ndarray | None = None
    contributor_time_ms: np.ndarray | None = None
    contributors_mv: np.ndarray | None = None


class Run:
    def __init__(self, folder):
        self.summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        if self.summary.get("median_beat_export") != TEMPLATE_ARCHIVE:
            raise ValueError("This run has no median-waveform export. Rerun with --export-templates.")
        with (folder / "windows.csv").open(newline="", encoding="utf-8") as file:
            self.windows = list(csv.DictReader(file))
        self.starts = np.array([int(row["start_s"]) for row in self.windows])
        if not len(self.starts):
            raise ValueError("The run has no complete 10-second windows.")
        with (folder / "wave_points.csv").open(newline="", encoding="utf-8") as file:
            self.points = {(int(row["start_s"]), row["lead"]): row for row in csv.DictReader(file)}
        self.archive_path = folder / TEMPLATE_ARCHIVE
        if not self.archive_path.is_file():
            raise ValueError(f"Missing median-waveform archive: {self.archive_path}")

    @lru_cache(maxsize=1)
    def template(self, start_s):
        with ZipFile(self.archive_path) as archive:
            try:
                data = archive.read(f"{start_s}.npz")
            except KeyError:
                raise ValueError(f"Missing median waveform for the measured window at {start_s} s.") from None
        with np.load(BytesIO(data), allow_pickle=False) as arrays:
            time = arrays["contributor_time_s"] * 1000 if "contributor_time_s" in arrays else None
            return Template(arrays["time_s"] * 1000, arrays["waveform_mv"], arrays["leads"],
                            arrays["agreeing_leads"], lead_qt_ms=arrays.get("lead_qt_ms"),
                            contributor_time_ms=time, contributors_mv=arrays.get("contributors_mv"))

    def lead_qt(self, start_s, template):
        if template is None:
            return {}
        if template.lead_qt_ms is not None:
            return {lead: float(qt) for lead, qt in zip(template.leads, template.lead_qt_ms) if np.isfinite(qt)}
        qt = {}
        for lead in LEADS:
            points = self.points.get((start_s, lead), {})
            if points.get("t_end_ms") and points.get("qrs_onset_ms"):
                qt[lead] = round(float(points["t_end_ms"]) - float(points["qrs_onset_ms"]), 1)
        return qt


def window_status(row):
    if row["status"] != "ok":
        return "Skipped"
    return "High confidence" if row["confidence"] == "high" else "Low confidence"


def clock_label(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


class ReviewFigure:
    def __init__(self, figure, run, raw_strip, lead, start_s, interactive, *,
                 compare_lead=None, show_contributors=False, zoom=False):
        self.figure, self.run, self.raw_strip = figure, run, raw_strip
        self.lead, self.compare_lead = lead, compare_lead
        self.show_landmarks = False
        self.show_contributors = show_contributors
        self.zoom = zoom
        self.index = int(np.argmin(np.abs(run.starts - start_s)))
        self.statuses = np.array([window_status(row) for row in run.windows])
        figure.set_facecolor("#f6f8fb")
        grid = figure.add_gridspec(2, 2, left=0.072, right=0.975, bottom=0.221, top=0.887,
                                   width_ratios=(3.25, 1), height_ratios=(1, 3.2),
                                   wspace=0.23, hspace=0.45)
        overview = grid[0, 0].subgridspec(2, 1, height_ratios=(4, 0.55), hspace=0.12)
        self.timeline = figure.add_subplot(overview[0])
        self.coverage = figure.add_subplot(overview[1], sharex=self.timeline)
        self.detail_grid = grid[1, 0].subgridspec(3, 2, hspace=0.64, wspace=0.29)
        self.raw = figure.add_subplot(self.detail_grid[0, 0])
        self.raw_compare = figure.add_subplot(self.detail_grid[0, 1], sharex=self.raw, sharey=self.raw)
        self.beat = figure.add_subplot(self.detail_grid[1, :])
        self.beat_compare = figure.add_subplot(self.detail_grid[2, :], sharex=self.beat, sharey=self.beat)
        if interactive:
            side = grid[:, 1].subgridspec(2, 1, height_ratios=(2.3, 1), hspace=0.30)
            self.lead_table = figure.add_subplot(side[0])
            self.set_up_controls(side[1])
            figure.canvas.mpl_connect("button_press_event", self.select_window)
            figure.canvas.mpl_connect("key_press_event", self.move_window)
        else:
            self.lead_table = figure.add_subplot(grid[:, 1])
        self.selection = self.draw_timeline()
        self.caption = figure.text(0.072, 0.161, "", fontsize=10, color=INK)
        self.detail_caption = figure.text(0.072, 0.137, "", fontsize=9, color="#42566d")
        self.set_up_calculations()
        figure.suptitle("Long QT recording review", x=0.072, y=0.969, ha="left",
                        fontsize=19, fontweight="bold", color=INK)
        self.draw_window()

    def set_up_calculations(self):
        panel = self.figure.add_axes([0.072, 0.028, 0.903, 0.088], facecolor="#e6edf5")
        panel.set(xticks=[], yticks=[])
        for spine in panel.spines.values():
            spine.set_visible(False)
        self.calculations = []
        for x, label in ((0.018, "Bazett correction"), (0.32, "Median agreeing leads"),
                         (0.66, "Longest agreeing lead")):
            panel.text(x, 0.71, label, fontsize=10, fontweight="bold", va="center", color=INK)
            self.calculations.append(panel.text(x, 0.31, "", fontsize=10, va="center", color=INK))

    def show_calculations(self, row):
        correction, median, longest = self.calculations
        if row["status"] != "ok":
            correction.set_text("QTc = QT / √RR")
            median.set_text("—")
            longest.set_text("—")
            return
        rr_s = float(row["rr_ms"]) / 1000
        correction.set_text(f"QTc = QT / √RR   ·   RR {rr_s:.4f} s")
        median.set_text(f"{row['qt_ms']} ms / √{rr_s:.4f} ≈ {row['qtc_ms']} ms")
        longest.set_text(f"{row['qt_longest_ms']} ms / √{rr_s:.4f} ≈ {row['qtc_longest_ms']} ms")

    def set_up_controls(self, spec):
        from matplotlib.widgets import Button, CheckButtons

        grid = spec.subgridspec(4, 1, height_ratios=(1, 0.29, 0.29, 0.29), hspace=0.22)
        toggles = self.figure.add_subplot(grid[0], facecolor="#f6f8fb")
        toggles.set_axis_off()
        self.checks = CheckButtons(toggles, ("Q/R/S detail", "Zoom to QT", "Overlay contributing beats"),
                                   (self.show_landmarks, self.zoom, self.show_contributors))
        self.checks.on_clicked(self.toggle_detail)
        self.navigation_buttons = []
        for slot, status in enumerate(STATUS_COLORS, start=1):
            axis = self.figure.add_subplot(grid[slot])
            button = Button(axis, f"Next {status.lower()}", color="#e6edf5", hovercolor="#d2e1f3")
            button.label.set_fontsize(9)
            button.on_clicked(lambda _, target=status: self.next_window(target))
            self.navigation_buttons.append(button)

    def draw_timeline(self):
        from matplotlib.ticker import FuncFormatter

        centers = (self.run.starts + WINDOW_S / 2) / 3600
        qtc = np.array([float(row["qtc_ms"]) if row["qtc_ms"] else np.nan for row in self.run.windows])
        for label, color in STATUS_COLORS.items():
            shown = self.statuses == label
            if label != "Skipped":
                self.timeline.scatter(centers[shown], qtc[shown], s=13, color=color, zorder=3)
            self.coverage.broken_barh([(start / 3600, WINDOW_S / 3600) for start in self.run.starts[shown]],
                                      (0, 1), facecolors=color)
            self.timeline.scatter([], [], s=16, label=f"{label} ({shown.sum():,})", color=color)
        if not np.isfinite(qtc).any():
            self.timeline.set_yticks([])
        self.timeline.margins(y=0.18)
        count = np.count_nonzero(self.statuses != "Skipped")
        self.timeline.set_title(f"Recording · {count / len(centers):.0%} measured",
                                loc="left", fontsize=11, fontweight="bold")
        self.timeline.set_ylabel("QTc (ms)")
        self.timeline.tick_params(axis="x", labelbottom=False)
        self.timeline.grid(alpha=0.20)
        self.timeline.legend(loc="lower right", bbox_to_anchor=(1, 1), fontsize=8, ncol=3, frameon=False)
        self.coverage.set(xlim=(self.run.starts[0] / 3600, (self.run.starts[-1] + WINDOW_S) / 3600),
                          ylim=(0, 1), yticks=())
        self.coverage.set_ylabel("Coverage", rotation=0, ha="right", va="center", fontsize=8, labelpad=6)
        self.coverage.tick_params(axis="x", labelsize=8)
        self.coverage.xaxis.set_major_formatter(FuncFormatter(lambda hour, _: clock_label(round(hour * 3600))))
        return [axis.axvline(centers[self.index], color=INK, lw=1, zorder=4)
                for axis in (self.timeline, self.coverage)]

    def toggle_detail(self, _):
        self.show_landmarks, self.zoom, self.show_contributors = self.checks.get_status()
        self.draw_window()

    def select_lead(self, lead, compare=False):
        if compare:
            if lead == self.lead or lead == self.compare_lead:
                self.compare_lead = None
            else:
                self.compare_lead = lead
        else:
            if lead == self.compare_lead:
                self.compare_lead = self.lead
            self.lead = lead
        self.draw_window()

    def select_window(self, event):
        toolbar = getattr(self.figure.canvas, "toolbar", None)
        if event.button != 1 or getattr(toolbar, "mode", "") or event.xdata is None:
            return
        if event.inaxes in (self.timeline, self.coverage):
            self.index = int(np.argmin(np.abs(self.run.starts + WINDOW_S / 2 - event.xdata * 3600)))
            self.draw_window()
        elif event.inaxes is self.lead_table and event.ydata is not None:
            row = len(LEADS) - 1 - round(event.ydata)
            if 0 <= row < len(LEADS):
                self.select_lead(LEADS[row], compare=event.xdata >= 0.84)

    def move_window(self, event):
        if event.key in ("left", "right"):
            step = 1 if event.key == "right" else -1
            self.index = max(0, min(len(self.run.windows) - 1, self.index + step))
            self.draw_window()

    def next_window(self, status):
        matches = np.flatnonzero(self.statuses == status)
        if not len(matches):
            self.detail_caption.set_text(f"No {status.lower()} windows in this recording.")
            self.figure.canvas.draw_idle()
            return
        pos = np.searchsorted(matches, self.index, side="right")
        self.index = int(matches[pos % len(matches)])
        self.draw_window()

    def draw_window(self):
        row = self.run.windows[self.index]
        start = int(self.run.starts[self.index])
        center = (start + WINDOW_S / 2) / 3600
        for cursor in self.selection:
            cursor.set_xdata([center, center])
        status = window_status(row)
        template = self.run.template(start) if status != "Skipped" else None
        qt = self.run.lead_qt(start, template)
        self.draw_lead_table(template, qt)
        self.draw_strips(start, template)
        reason = row["reasons"] if template else row["status"]
        notes = [reason.replace("_", " ").replace(";", " · ")] if reason else []
        if template and row["notched_t"] == "True":
            notes.append("Notched T detected")
        if self.show_contributors and template:
            if template.contributors_mv is None:
                notes.append("Overlay available after export with --export-contributors")
            else:
                notes.append(f"Faint traces: {len(template.contributors_mv)} contributing beats")
        self.caption.set_text(f"{self.index + 1} / {len(self.run.windows):,}  ·  {clock_label(start)}  ·  {status}")
        self.detail_caption.set_text(" · ".join(notes))
        self.show_calculations(row)
        self.figure.canvas.draw_idle()

    def draw_lead_table(self, template, qt):
        table = self.lead_table
        table.clear()
        table.set(xlim=(0, 1), ylim=(-0.6, len(LEADS) + 0.8))
        table.axis("off")
        table.set_title("Lead measurements", loc="left", fontsize=11, fontweight="bold", color=INK)
        table.text(0, len(LEADS) + 0.32, "Click a row to inspect · + to compare", fontsize=8, color="#42566d")
        for x, label in ((0.03, "Lead"), (0.23, "QT (ms)"), (0.47, "Role"), (0.85, "Comp.")):
            table.text(x, len(LEADS) - 0.45, label, fontsize=8, fontweight="bold", color=INK)
        markers = set(template.agreeing_leads) if template else set()
        longest = max((qt[lead] for lead in markers if lead in qt), default=None)
        for i, lead in enumerate(LEADS):
            y = len(LEADS) - 1 - i
            if lead == self.lead or lead == self.compare_lead:
                table.axhspan(y - 0.43, y + 0.43, color="#e0ebf6")
            table.axhline(y - 0.48, color="#dfe6ef", lw=0.55)
            if lead in markers:
                role = "Longest" if qt.get(lead) == longest else "Included"
            elif lead in qt:
                role = "Excluded"
            elif template and lead in template.leads:
                role = "No T end"
            else:
                role = "—"
            color = "#146054" if lead in markers else "#42566d"
            value = f"{qt[lead]:.1f}" if lead in qt else "—"
            table.text(0.03, y, lead, va="center", fontsize=9, color=INK,
                       fontweight="bold" if lead == self.lead else "normal")
            table.text(0.23, y, value, va="center", fontsize=8, color=INK)
            table.text(0.47, y, role, va="center", fontsize=8, color=color)
            if lead != self.lead:
                table.text(0.90, y, "✓" if lead == self.compare_lead else "+",
                           va="center", ha="center", fontsize=9, color="#145c86")

    def draw_strips(self, start, template):
        two = self.compare_lead is not None
        self.raw.set_subplotspec(self.detail_grid[0, 0] if two else self.detail_grid[0, :])
        self.beat.set_subplotspec(self.detail_grid[1, :] if two else self.detail_grid[1:, :])
        for axes in (self.raw, self.raw_compare, self.beat, self.beat_compare):
            axes.clear()
            axes.grid(alpha=0.17)
        self.raw_compare.set_visible(two)
        self.beat_compare.set_visible(two)
        time, signals = self.raw_strip(start)
        panels = [(self.lead, self.raw, self.beat)]
        if two:
            panels.append((self.compare_lead, self.raw_compare, self.beat_compare))
        for lead, raw, beat in panels:
            signal = signals[LEADS.index(lead)]
            raw.plot(time, signal, color=INK, lw=0.9)
            raw.set_title(f"Raw 10-second strip · Lead {lead}", loc="left",
                          fontsize=10, fontweight="bold", color=INK)
            raw.set_ylabel("mV")
            raw.xaxis.set_major_formatter("{x:g} s")
            if not np.isfinite(signal).any():
                raw.text(0.5, 0.5, "Lead unavailable", ha="center", transform=raw.transAxes)
            beat.set_title(f"Measured median beat · Lead {lead}", loc="left", fontsize=10,
                           fontweight="bold", color=INK)
            beat.set(xlabel="Time from beat anchor (ms)", ylabel="mV")
            self.draw_template(beat, lead, start, template)
        if two:
            self.beat.set_xlabel("")
            self.beat.tick_params(axis="x", labelbottom=False)
        self.raw.set_xlim(0, WINDOW_S)
        if template:
            lo, hi = template.time_ms[[0, -1]]
            if self.zoom:
                points = [self.run.points.get((start, lead), {}) for lead, _, _ in panels]
                onset = [float(p["qrs_onset_ms"]) for p in points if p.get("qrs_onset_ms")]
                ends = [float(p["t_end_ms"]) for p in points if p.get("t_end_ms")]
                if onset and ends:
                    lo, hi = max(lo, min(onset) - 45), min(hi, max(ends) + 60)
            self.beat.set_xlim(lo, hi)

    def draw_template(self, axes, lead, start, template):
        if template is None or lead not in template.leads:
            message = "Window skipped" if template is None else "Lead excluded from template"
            axes.text(0.5, 0.5, message, ha="center", transform=axes.transAxes)
            return
        index = list(template.leads).index(lead)
        points = self.run.points.get((start, lead), {})
        if points.get("qrs_onset_ms") and points.get("t_end_ms"):
            axes.axvspan(float(points["qrs_onset_ms"]), float(points["t_end_ms"]),
                         facecolor="#dcecef", alpha=0.64, zorder=0)
        if self.show_contributors and template.contributors_mv is not None:
            axes.plot(template.contributor_time_ms, template.contributors_mv[:, index].T,
                      color="#5a7792", lw=0.65, alpha=0.18)
        axes.plot(template.time_ms, template.waveform_mv[index], color=INK, lw=1.4)
        for key, label, offset, align, height in LANDMARKS:
            if not points.get(key) or (key in ("q_ms", "r_ms", "s_ms") and not self.show_landmarks):
                continue
            position = float(points[key])
            color = QT_COLOR if key == "t_end_ms" else "#145c86"
            axes.axvline(position, color=color, alpha=0.66, lw=0.9)
            axes.annotate(label, (position, height), xycoords=axes.get_xaxis_transform(),
                          xytext=(offset, 0), textcoords="offset points", ha=align, fontsize=8,
                          color=color, bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path, help="The original ISHNE recording for this run")
    parser.add_argument("--run", required=True, type=Path, help="Pipeline output folder")
    parser.add_argument("--holterai", required=True, type=Path, help="Amit’s holterai-1.5.0 folder")
    parser.add_argument("--lead", choices=LEADS, default="II")
    parser.add_argument("--compare-lead", choices=LEADS, help="Start with two leads on matched scales")
    parser.add_argument("--zoom", action="store_true", help="Focus the median plot on the QT interval")
    parser.add_argument("--show-contributors", action="store_true", help="Overlay the beats behind the median")
    parser.add_argument("--window-start", type=int, help="Start near this recording time in seconds")
    parser.add_argument("--save-figure", type=Path, help="Save a static figure instead of opening the viewer")
    args = parser.parse_args()
    if args.compare_lead == args.lead:
        parser.error("Choose a different lead for comparison.")
    try:
        run = Run(args.run)
        if run.summary.get("recording_key") != recording_key(args.recording):
            raise ValueError("The recording does not match the analysis output.")
        sys.path.insert(0, str(args.holterai / "src"))
        from holterai.io import canonical_array
        from holterai.ishne import read_header

        header = read_header(args.recording)
        if run.starts[-1] + WINDOW_S > header["duration_s"]:
            raise ValueError("The recording is shorter than the analysis output.")
    except (ImportError, OSError, ValueError) as error:
        parser.error(str(error))

    @lru_cache(maxsize=1)
    def raw_strip(start):
        values, first = read(args.recording, header, start, start + WINDOW_S)
        values = canonical_array(values, header["lead_names"])
        time = (np.arange(values.shape[1]) + first) / header["fs_hz"] - start
        return time, values

    if args.save_figure:
        import matplotlib

        matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    start = args.window_start
    if start is None:
        start = next((int(row["start_s"]) for row in run.windows if row["status"] == "ok"), run.starts[0])
    figure = plt.figure(figsize=(14, 8.5))
    figure.canvas.manager.set_window_title("Long QT recording review")
    review = ReviewFigure(figure, run, raw_strip, args.lead, start, interactive=not args.save_figure,
                          compare_lead=args.compare_lead, show_contributors=args.show_contributors, zoom=args.zoom)
    if args.save_figure:
        review.figure.savefig(args.save_figure, dpi=160)
    else:
        plt.show()


if __name__ == "__main__":
    main()
