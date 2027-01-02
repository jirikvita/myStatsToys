#!/usr/bin/env python3
"""Per-channel ADC, pedestal-shifted ADC, raw pulse-time and cross-hit plots of a `pmt_events` ROOT file.

Per-channel pedestals are read from `json_results_to_db/channel_??.json`
(key `adc_pedestal`) instead of being fitted.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re

import matplotlib.pyplot as plt
import numpy as np
import uproot

try:
    import tkinter as tk
except ImportError:
    tk = None

DEFAULT_INPUT = "1pe_measurement/28cm/test_run_thr30_att825_20260629_141522.root"
TREE_NAME = "pmt_events"

# ADC axis limits for raw ADC histograms.
ADC_RANGE = (0, 1000)
ADC_HIST_BINS = (ADC_RANGE[1] - ADC_RANGE[0]) // 2  # 2 ADC counts per bin
ADC_PLOT_LOGY = True

# ADC axis limits for pedestal-shifted ADC histograms.
ADC_CORRECTED_RANGE = (-10, 990)
ADC_CORRECTED_HIST_BINS = (ADC_CORRECTED_RANGE[1] - ADC_CORRECTED_RANGE[0]) // 2

# Time definitions for pulse-time plots.
TDC_LSB_NS = 0.25
PMT_TIME_TICK_NS = 4.0
PMT_PULSE_MODULO_TICKS = 25_000

# Time axis ranges (ns) for raw pulse-time histograms.
# Set to None to auto-infer from data.
PULSE_TIME_RANGE_OPTION1_NS: tuple[float, float] | None = (2.0, 2030.0)
PULSE_TIME_RANGE_OPTION2_NS: tuple[float, float] | None = (140.0, 160.0)

# Optional per-channel range overrides (display channel indexing: 1, 2, ...).
PULSE_TIME_RANGE_OPTION1_BY_CHANNEL_NS: dict[int, tuple[float, float]] = {
    1: (210.0, 235.0),
}
PULSE_TIME_RANGE_OPTION2_BY_CHANNEL_NS: dict[int, tuple[float, float]] = {}

# Base bin width (ns) for 1D pulse-time histograms.
# Final 1D width is this value multiplied by --rebin-time.
PULSE_TIME_1D_BIN_WIDTH_NS = 0.25

# Coincidence-analysis globals (can be adjusted here).
COINCIDENCE_WINDOW_NS_DEFAULT = 4.0
LATER_MIN_DELAY_NS_DEFAULT = 2.5
CROSSHIT_THRESHOLD_REF_DEFAULT = 50.0
CROSSHIT_THRESHOLD_TEST_DEFAULT = 40.0
CROSSHIT_CHANNEL_MIN = 0
CROSSHIT_CHANNEL_MAX = 20
CROSSHIT_CHANNEL_BINS = CROSSHIT_CHANNEL_MAX - CROSSHIT_CHANNEL_MIN

PEDESTAL_JSON_SUBDIR = "json_results_to_db"
ITERATE_STEP_SIZE_DEFAULT = "100 MB"


def load_pedestals_from_json(pedestal_dir: str, raw_channels: list[int]) -> dict[int, float]:
    """Read 'adc_pedestal' from channel_<display channel>.json (display = raw + 1)."""
    pedestals: dict[int, float] = {}
    for raw_ch in raw_channels:
        display_ch = raw_ch + 1
        path = os.path.join(pedestal_dir, f"channel_{display_ch:02d}.json")
        if not os.path.isfile(path):
            print(f"Channel {display_ch:02d}: pedestal file {path} not found.")
            continue
        with open(path) as f:
            value = json.load(f).get("adc_pedestal")
        if isinstance(value, (int, float)) and np.isfinite(value):
            pedestals[display_ch] = float(value)
        else:
            print(f"Channel {display_ch:02d}: no valid 'adc_pedestal' in {path}.")
    return pedestals


def load_events(root_file: str, tree_name: str = TREE_NAME) -> dict:
    """Read ADC and pulse-time branches as numpy arrays."""
    with uproot.open(root_file) as f:
        tree = f[tree_name]
        arrays = tree.arrays(["channel", "adc", "pmt_time", "tdc_start"], library="np")
    return arrays


def pulse_time_axis_label(pulse_time_source: str, pmt_pulse_modulo_ticks: int) -> str:
    """Return a human-readable pulse-time axis label."""
    if pulse_time_source == "option1":
        return "Pulse time [ns] = ((pmt_time << 4) + tdc_start) * 0.25"
    if pulse_time_source == "option2":
        return (
            "Pulse time [ns] = (pmt_time % "
            f"{pmt_pulse_modulo_ticks}) * {PMT_TIME_TICK_NS:.0f}"
            f" + tdc_start * {TDC_LSB_NS:.2f}"
        )
    raise ValueError(f"Unsupported pulse_time_source: {pulse_time_source}")


def pulse_time_range_for_channel(
    pulse_time_source: str, display_channel: int
) -> tuple[float, float] | None:
    """Resolve pulse-time histogram range for a channel."""
    if pulse_time_source == "option1":
        return PULSE_TIME_RANGE_OPTION1_BY_CHANNEL_NS.get(display_channel, PULSE_TIME_RANGE_OPTION1_NS)
    if pulse_time_source == "option2":
        return PULSE_TIME_RANGE_OPTION2_BY_CHANNEL_NS.get(display_channel, PULSE_TIME_RANGE_OPTION2_NS)
    raise ValueError(f"Unsupported pulse_time_source: {pulse_time_source}")


def compute_pulse_time_ns(
    pmt_time: np.ndarray,
    tdc_start: np.ndarray,
    pulse_time_source: str,
    pmt_pulse_modulo_ticks: int,
) -> tuple[np.ndarray, str]:
    """Compute raw pulse time in nanoseconds using one of the two definitions."""
    pmt_time_i64 = pmt_time.astype(np.int64)
    tdc_start_i64 = tdc_start.astype(np.int64)

    if pulse_time_source == "option1":
        # option1: ((pmt_time << 4) + tdc_start) * 0.25 ns
        T = (pmt_time_i64 << np.int64(4)) + tdc_start_i64
        pulse_time_ns = T.astype(np.float64) * TDC_LSB_NS
        label = "Pulse time [ns] = ((pmt_time << 4) + tdc_start) * 0.25"
    elif pulse_time_source == "option2":
        # option2: (pmt_time % 25000) * 4 ns + tdc_start * 0.25 ns
        modulo_i64 = np.int64(pmt_pulse_modulo_ticks)
        pulse_time_ticks = np.mod(pmt_time_i64, modulo_i64)
        pulse_time_ns = (
            pulse_time_ticks.astype(np.float64) * PMT_TIME_TICK_NS
            + tdc_start_i64.astype(np.float64) * TDC_LSB_NS
        )
        label = (
            "Pulse time [ns] = (pmt_time % "
            f"{pmt_pulse_modulo_ticks}) * {PMT_TIME_TICK_NS:.0f}"
            f" + tdc_start * {TDC_LSB_NS:.2f}"
        )
    else:
        raise ValueError(f"Unsupported pulse_time_source: {pulse_time_source}")

    return pulse_time_ns, label


def analyze_channel(
    raw_channel: int,
    pedestal_adc: float | None,
    adc_ch: np.ndarray,
    pmt_time_ch: np.ndarray,
    tdc_start_ch: np.ndarray,
    pulse_time_source: str,
    pmt_pulse_modulo_ticks: int,
) -> dict | None:
    """Collect per-channel arrays and the externally supplied pedestal."""
    display_ch = raw_channel + 1

    if pedestal_adc is None or not np.isfinite(pedestal_adc):
        print(f"Channel {display_ch:02d}: no adc_pedestal in JSON, skipping.")
        return None

    finite_mask = np.isfinite(adc_ch) & np.isfinite(pmt_time_ch) & np.isfinite(tdc_start_ch)
    adc_ch = adc_ch[finite_mask]
    pmt_time_ch = pmt_time_ch[finite_mask]
    tdc_start_ch = tdc_start_ch[finite_mask]

    if adc_ch.size == 0:
        print(f"Channel {display_ch:02d}: no finite ADC data, skipping.")
        return None

    pulse_time_ns, pulse_time_label = compute_pulse_time_ns(
        pmt_time_ch,
        tdc_start_ch,
        pulse_time_source=pulse_time_source,
        pmt_pulse_modulo_ticks=pmt_pulse_modulo_ticks,
    )

    n_entries = adc_ch.size
    adc_rms = float(np.std(adc_ch))
    print(f"Channel {display_ch:02d}: entries={n_entries:,}, ADC RMS={adc_rms:.2f}, pedestal={pedestal_adc:.2f}")

    return {
        "channel": display_ch,
        "adc": adc_ch,
        "adc_pedestal_shifted": adc_ch - pedestal_adc,
        "pulse_time_ns": pulse_time_ns,
        "pulse_time_label": pulse_time_label,
        "pedestal_adc": pedestal_adc,
        "entries": n_entries,
        "adc_rms": adc_rms,
        "adc_shifted_rms": float(np.std(adc_ch - pedestal_adc)),
    }


def _grid_shape(n_items: int) -> tuple[int, int]:
    """Pick a roughly-square (rows, cols) grid layout for n_items subplots."""
    ncols = math.ceil(math.sqrt(n_items))
    nrows = math.ceil(n_items / ncols)
    return nrows, ncols


def extract_threshold_tag_from_path(path: str) -> str | None:
    """Extract threshold tag from a file path, e.g. Thr15mV or thr30mV.

    Returns a canonical tag like "Thr15mV" when a match is found,
    otherwise returns None.
    """
    match = re.search(r"thr\s*[_-]?\s*(\d+)\s*mv", path, flags=re.IGNORECASE)
    if match is None:
        return None
    return f"Thr{match.group(1)}mV"


def save_figure_dual_format(fig: plt.Figure, output_dir: str, base_name: str) -> None:
    """Save figure as both PNG and PDF under png/ and pdf/ subdirectories."""
    png_dir = os.path.join(output_dir, "png")
    pdf_dir = os.path.join(output_dir, "pdf")
    os.makedirs(png_dir, exist_ok=True)
    os.makedirs(pdf_dir, exist_ok=True)
    fig.savefig(os.path.join(png_dir, f"{base_name}.png"), dpi=150)
    fig.savefig(os.path.join(pdf_dir, f"{base_name}.pdf"))


def plot_adc_grid(
    channel_data: list[dict],
    output_dir: str,
    stem: str,
    adc_key: str = "adc",
    rms_key: str = "adc_rms",
    adc_range: tuple[float, float] = ADC_RANGE,
    adc_bins: int = ADC_HIST_BINS,
    title: str = "ADC by channel",
    output_suffix: str = "adc_grid",
    dataset_tag: str | None = None,
) -> plt.Figure:
    """Plot ADC histogram of every channel as a single grid figure."""
    nrows, ncols = _grid_shape(len(channel_data))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.5 * ncols, 3.8 * nrows), squeeze=False)

    for idx, data in enumerate(channel_data):
        ax = axes[idx // ncols][idx % ncols]
        hist_key = f"{adc_key}_hist_counts"
        if hist_key in data:
            counts = np.asarray(data[hist_key], dtype=np.float64)
            bin_centers = np.linspace(
                adc_range[0] + (adc_range[1] - adc_range[0]) / (2 * adc_bins),
                adc_range[1] - (adc_range[1] - adc_range[0]) / (2 * adc_bins),
                adc_bins,
            )
            ax.hist(
                bin_centers,
                bins=adc_bins,
                range=adc_range,
                weights=counts,
                histtype="stepfilled",
                color="indianred",
                alpha=0.6,
                edgecolor="black",
                linewidth=0.3,
                label=f"RMS={data[rms_key]:.1f}",
            )
        else:
            ax.hist(
                data[adc_key],
                bins=adc_bins,
                range=adc_range,
                histtype="stepfilled",
                color="indianred",
                alpha=0.6,
                edgecolor="black",
                linewidth=0.3,
                label=f"RMS={data[rms_key]:.1f}",
            )

        if adc_key == "adc":
            ax.axvline(
                data["pedestal_adc"],
                color="royalblue",
                linewidth=1.5,
                label=f"pedestal={data['pedestal_adc']:.1f}",
            )

        ax.set_xlim(*adc_range)
        if ADC_PLOT_LOGY:
            ax.set_yscale("log")
            ax.set_ylim(bottom=0.5)
        ax.set_title(f"Ch {data['channel']:02d}")
        ax.set_xlabel("ADC")
        ax.set_ylabel("Counts")
        ax.grid(True, linestyle="--", alpha=0.4)
        if dataset_tag is not None:
            ax.plot([], [], " ", label=dataset_tag)
        ax.legend(fontsize=7, loc="upper right")

    for idx in range(len(channel_data), nrows * ncols):
        axes[idx // ncols][idx % ncols].axis("off")

    fig.suptitle(title)
    fig.tight_layout()
    save_figure_dual_format(fig, output_dir, f"{stem}_{output_suffix}")
    return fig


def plot_pulse_time_hist_grid(
    channel_data: list[dict],
    output_dir: str,
    stem: str,
    pulse_time_source: str,
    rebin_time: int = 1,
    time_bin_width_ns: float = PULSE_TIME_1D_BIN_WIDTH_NS,
    dataset_tag: str | None = None,
) -> plt.Figure:
    """Plot raw (uncut) 1D pulse-time histograms for each channel as a grid."""
    nrows, ncols = _grid_shape(len(channel_data))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.5 * ncols, 3.8 * nrows), squeeze=False)

    if pulse_time_source == "option1":
        default_range = PULSE_TIME_RANGE_OPTION1_NS
        overrides = PULSE_TIME_RANGE_OPTION1_BY_CHANNEL_NS
    else:
        default_range = PULSE_TIME_RANGE_OPTION2_NS
        overrides = PULSE_TIME_RANGE_OPTION2_BY_CHANNEL_NS

    if default_range is None:
        if channel_data and "pulse_time_hist_counts" in channel_data[0]:
            raise ValueError(
                "Pulse-time range auto-inference is unsupported for histogram-only channel data."
            )
        finite_all = [
            data["pulse_time_ns"][np.isfinite(data["pulse_time_ns"])] for data in channel_data
        ]
        merged = np.concatenate(finite_all) if finite_all else np.array([])
        if merged.size > 0:
            t_lo, t_hi = float(np.min(merged)), float(np.max(merged))
            if t_hi <= t_lo:
                t_hi = t_lo + 1.0
            pad = max((t_hi - t_lo) * 0.05, TDC_LSB_NS)
            default_range = (t_lo - pad, t_hi + pad)
        else:
            default_range = (0.0, 1.0)

    bin_width_ns = time_bin_width_ns * float(rebin_time)
    for idx, data in enumerate(channel_data):
        ax = axes[idx // ncols][idx % ncols]
        if "pulse_time_hist_counts" in data:
            t_min, t_max = data["pulse_time_range"]
            n_bins = int(data["pulse_time_bins"])
            counts = np.asarray(data["pulse_time_hist_counts"], dtype=np.float64)
            centers = np.linspace(
                t_min + (t_max - t_min) / (2 * n_bins),
                t_max - (t_max - t_min) / (2 * n_bins),
                n_bins,
            )
            ax.hist(
                centers,
                bins=n_bins,
                range=(t_min, t_max),
                weights=counts,
                histtype="stepfilled",
                color="steelblue",
                alpha=0.65,
                edgecolor="black",
                linewidth=0.3,
            )
            mean_t = float(data["pulse_time_mean_ns"])
            if np.isfinite(mean_t):
                legend_label = f"mean={mean_t:.2f} ns"
                if dataset_tag is not None:
                    legend_label += f"\n{dataset_tag}"
                ax.axvline(mean_t, color="darkred", linestyle="--", linewidth=1.2, label=legend_label)
                ax.legend(fontsize=7, loc="upper right")
        else:
            t_min, t_max = overrides.get(data["channel"], default_range)
            t = data["pulse_time_ns"]
            t = t[np.isfinite(t)]

            if t.size > 0:
                n_bins = max(1, int(np.ceil(max(t_max - t_min, bin_width_ns) / bin_width_ns)))
                mean_t = float(np.mean(t))
                ax.hist(
                    t,
                    bins=n_bins,
                    range=(t_min, t_max),
                    histtype="stepfilled",
                    color="steelblue",
                    alpha=0.65,
                    edgecolor="black",
                    linewidth=0.3,
                )
                legend_label = f"mean={mean_t:.2f} ns"
                if dataset_tag is not None:
                    legend_label += f"\n{dataset_tag}"
                ax.axvline(mean_t, color="darkred", linestyle="--", linewidth=1.2, label=legend_label)
                ax.legend(fontsize=7, loc="upper right")
            else:
                ax.text(
                    0.5,
                    0.5,
                    "No finite points",
                    transform=ax.transAxes,
                    ha="center",
                    va="center",
                    fontsize=8,
                    color="dimgray",
                )

        ax.set_xlim(t_min, t_max)
        ax.set_title(f"Ch {data['channel']:02d}")
        ax.set_xlabel(data["pulse_time_label"])
        ax.set_ylabel("Counts")
        ax.grid(True, linestyle="--", alpha=0.4)

    for idx in range(len(channel_data), nrows * ncols):
        axes[idx // ncols][idx % ncols].axis("off")

    fig.suptitle(f"Raw pulse time by channel ({pulse_time_source})")
    fig.tight_layout()
    save_figure_dual_format(fig, output_dir, f"{stem}_pulse_time_{pulse_time_source}_hist_grid")
    return fig


def _build_cross_hit_counts(
    available_channels: list[int],
    ref_times_by_channel: dict[int, np.ndarray],
    test_times_by_channel: dict[int, np.ndarray],
    coincidence_window_ns: float,
    later_peaks_only: bool,
    later_min_delay_ns: float,
    look_earlier: bool = False,
) -> list[dict]:
    """Count reference hits with at least one matching test hit per channel pair.

    In the directional (later_peaks_only) mode, look_earlier mirrors the test
    interval from [t_ref + t1, t_ref + t2] to [t_ref - t2, t_ref - t1].
    """
    if later_peaks_only and (
        not math.isfinite(later_min_delay_ns)
        or not math.isfinite(coincidence_window_ns)
        or not 0 < later_min_delay_ns <= coincidence_window_ns
    ):
        raise ValueError("Later delays must satisfy 0 < t1 <= t2 and be finite.")
    if later_peaks_only and look_earlier:
        start_offset_ns, end_offset_ns = -coincidence_window_ns, -later_min_delay_ns
    else:
        start_offset_ns, end_offset_ns = later_min_delay_ns, coincidence_window_ns
    counts_matrix = np.zeros((CROSSHIT_CHANNEL_BINS, CROSSHIT_CHANNEL_BINS), dtype=np.int64)
    total_refs = len(available_channels)
    half_window_ns = 0.5 * coincidence_window_ns
    if total_refs:
        print(f"\rCross-hit analysis: [{'-' * 30}] 0/{total_refs} (  0.0%)", end="", flush=True)
    for idx_ref, ref_ch in enumerate(available_channels):
        ref_times = ref_times_by_channel[ref_ch]
        test_channels = available_channels if later_peaks_only else available_channels[idx_ref + 1:]
        for test_ch in test_channels:
            if not later_peaks_only and test_ch == ref_ch:
                continue
            test_times = test_times_by_channel[test_ch]
            if ref_times.size == 0 or test_times.size == 0:
                continue

            match_count = 0
            for t_ref in ref_times:
                if later_peaks_only:
                    left = np.searchsorted(test_times, t_ref + start_offset_ns, side="left")
                    right = np.searchsorted(test_times, t_ref + end_offset_ns, side="right")
                else:
                    left = np.searchsorted(test_times, t_ref - half_window_ns, side="left")
                    right = np.searchsorted(test_times, t_ref + half_window_ns, side="right")
                if right > left:
                    match_count += 1

            counts_matrix[ref_ch, test_ch] = match_count
            if not later_peaks_only:
                counts_matrix[test_ch, ref_ch] = match_count

        done = idx_ref + 1
        fraction = done / total_refs
        filled = min(30, max(0, int(round(fraction * 30))))
        bar = "#" * filled + "-" * (30 - filled)
        print(
            f"\rCross-hit analysis: [{bar}] {done}/{total_refs} ({fraction * 100.0:5.1f}%)",
            end="",
            flush=True,
        )
    if available_channels:
        print()
    return [
        {
            "channel": ref_ch,
            "counts_by_test_channel": counts_matrix[ref_ch, :].copy(),
            "n_ref_hits": int(ref_times_by_channel[ref_ch].size),
        }
        for ref_ch in available_channels
    ]


def build_channel_data_and_cross_hit_chunked(
    root_file: str,
    tree_name: str,
    pedestal_by_channel: dict[int, float],
    pulse_time_source: str,
    pmt_pulse_modulo_ticks: int,
    rebin_time: int,
    time_bin_width_ns: float,
    threshold_ref: float,
    threshold_test: float,
    coincidence_window_ns: float,
    step_size: str,
    later_peaks_only: bool = False,
    later_min_delay_ns: float = LATER_MIN_DELAY_NS_DEFAULT,
    look_earlier: bool = False,
) -> tuple[list[dict], list[dict]]:
    """Build per-channel plot inputs and cross-hit counts with chunked ROOT reads."""
    pulse_label = pulse_time_axis_label(pulse_time_source, pmt_pulse_modulo_ticks)
    effective_time_bin_width_ns = time_bin_width_ns * float(rebin_time)

    channel_state: dict[int, dict] = {}
    for display_ch, pedestal in sorted(pedestal_by_channel.items()):
        if not CROSSHIT_CHANNEL_MIN <= display_ch < CROSSHIT_CHANNEL_MAX:
            continue
        pulse_range = pulse_time_range_for_channel(pulse_time_source, display_ch)
        if pulse_range is None:
            raise ValueError(
                "Pulse-time range cannot be auto-inferred in chunked mode. "
                f"Set an explicit range for {pulse_time_source}."
            )
        t_min, t_max = pulse_range
        n_pulse_bins = max(
            1, int(np.ceil(max(t_max - t_min, effective_time_bin_width_ns) / effective_time_bin_width_ns))
        )
        channel_state[display_ch] = {
            "pedestal_adc": float(pedestal),
            "entries": 0,
            "adc_sum": 0.0,
            "adc_sum_sq": 0.0,
            "adc_hist_counts": np.zeros(ADC_HIST_BINS, dtype=np.int64),
            "adc_pedestal_shifted_hist_counts": np.zeros(ADC_CORRECTED_HIST_BINS, dtype=np.int64),
            "pulse_time_range": (float(t_min), float(t_max)),
            "pulse_time_bins": n_pulse_bins,
            "pulse_time_hist_counts": np.zeros(n_pulse_bins, dtype=np.int64),
            "pulse_time_sum": 0.0,
            "pulse_time_count": 0,
            "ref_times_chunks": [],
            "test_times_chunks": [],
        }

    if not channel_state:
        return [], []

    with uproot.open(root_file) as root_handle:
        tree = root_handle[tree_name]
        for arrays in tree.iterate(
            ["channel", "adc", "pmt_time", "tdc_start"], library="np", step_size=step_size
        ):
            channel_chunk = arrays["channel"].astype(np.int16, copy=False)
            adc_chunk = arrays["adc"].astype(np.float32, copy=False)
            pmt_time_chunk = arrays["pmt_time"].astype(np.int64, copy=False)
            tdc_start_chunk = arrays["tdc_start"].astype(np.int64, copy=False)

            for display_ch, state in channel_state.items():
                raw_ch = display_ch - 1
                mask = channel_chunk == raw_ch
                if not np.any(mask):
                    continue

                adc_ch = adc_chunk[mask]
                pmt_time_ch = pmt_time_chunk[mask]
                tdc_start_ch = tdc_start_chunk[mask]
                finite_mask = np.isfinite(adc_ch) & np.isfinite(pmt_time_ch) & np.isfinite(tdc_start_ch)
                if not np.any(finite_mask):
                    continue

                adc_finite = adc_ch[finite_mask].astype(np.float64, copy=False)
                pmt_time_finite = pmt_time_ch[finite_mask]
                tdc_start_finite = tdc_start_ch[finite_mask]
                pulse_time_ns, _ = compute_pulse_time_ns(
                    pmt_time_finite,
                    tdc_start_finite,
                    pulse_time_source=pulse_time_source,
                    pmt_pulse_modulo_ticks=pmt_pulse_modulo_ticks,
                )
                pulse_finite_mask = np.isfinite(pulse_time_ns)
                if not np.any(pulse_finite_mask):
                    continue

                adc_valid = adc_finite[pulse_finite_mask]
                pulse_valid = pulse_time_ns[pulse_finite_mask].astype(np.float64, copy=False)
                shifted_valid = adc_valid - state["pedestal_adc"]

                state["entries"] += int(adc_valid.size)
                state["adc_sum"] += float(np.sum(adc_valid, dtype=np.float64))
                state["adc_sum_sq"] += float(np.sum(adc_valid * adc_valid, dtype=np.float64))

                state["adc_hist_counts"] += np.histogram(
                    adc_valid, bins=ADC_HIST_BINS, range=ADC_RANGE
                )[0].astype(np.int64)
                state["adc_pedestal_shifted_hist_counts"] += np.histogram(
                    shifted_valid, bins=ADC_CORRECTED_HIST_BINS, range=ADC_CORRECTED_RANGE
                )[0].astype(np.int64)

                state["pulse_time_hist_counts"] += np.histogram(
                    pulse_valid,
                    bins=state["pulse_time_bins"],
                    range=state["pulse_time_range"],
                )[0].astype(np.int64)
                state["pulse_time_sum"] += float(np.sum(pulse_valid, dtype=np.float64))
                state["pulse_time_count"] += int(pulse_valid.size)

                if later_peaks_only:
                    # Folded option2 timestamps cannot establish chronological order.
                    match_times, _ = compute_pulse_time_ns(
                        pmt_time_finite[pulse_finite_mask],
                        tdc_start_finite[pulse_finite_mask],
                        pulse_time_source="option1",
                        pmt_pulse_modulo_ticks=pmt_pulse_modulo_ticks,
                    )
                else:
                    match_times = pulse_valid

                ref_times = match_times[shifted_valid >= threshold_ref]
                if ref_times.size > 0:
                    state["ref_times_chunks"].append(
                        ref_times if later_peaks_only else ref_times.astype(np.float32, copy=False)
                    )
                test_times = match_times[shifted_valid >= threshold_test]
                if test_times.size > 0:
                    state["test_times_chunks"].append(
                        test_times if later_peaks_only else test_times.astype(np.float32, copy=False)
                    )

    channel_data: list[dict] = []
    ref_times_by_channel: dict[int, np.ndarray] = {}
    test_times_by_channel: dict[int, np.ndarray] = {}
    for display_ch, state in sorted(channel_state.items()):
        n_entries = int(state["entries"])
        if n_entries == 0:
            continue
        mean_adc = state["adc_sum"] / n_entries
        variance = max(0.0, state["adc_sum_sq"] / n_entries - mean_adc * mean_adc)
        adc_rms = float(np.sqrt(variance))
        pulse_count = int(state["pulse_time_count"])
        pulse_mean = state["pulse_time_sum"] / pulse_count if pulse_count > 0 else float("nan")

        print(
            f"Channel {display_ch:02d}: entries={n_entries:,}, "
            f"ADC RMS={adc_rms:.2f}, pedestal={state['pedestal_adc']:.2f}"
        )

        channel_data.append(
            {
                "channel": display_ch,
                "pedestal_adc": state["pedestal_adc"],
                "entries": n_entries,
                "adc_rms": adc_rms,
                "adc_shifted_rms": adc_rms,
                "adc_hist_counts": state["adc_hist_counts"],
                "adc_pedestal_shifted_hist_counts": state["adc_pedestal_shifted_hist_counts"],
                "pulse_time_hist_counts": state["pulse_time_hist_counts"],
                "pulse_time_bins": state["pulse_time_bins"],
                "pulse_time_range": state["pulse_time_range"],
                "pulse_time_mean_ns": float(pulse_mean),
                "pulse_time_label": pulse_label,
            }
        )

        ref_times_by_channel[display_ch] = (
            np.sort(np.concatenate(state["ref_times_chunks"]).astype(np.float64))
            if state["ref_times_chunks"]
            else np.array([], dtype=np.float64)
        )
        test_times_by_channel[display_ch] = (
            np.sort(np.concatenate(state["test_times_chunks"]).astype(np.float64))
            if state["test_times_chunks"]
            else np.array([], dtype=np.float64)
        )

    available_channels = [data["channel"] for data in channel_data]
    if not available_channels:
        return [], []

    cross_hit_data = _build_cross_hit_counts(
        available_channels, ref_times_by_channel, test_times_by_channel,
        coincidence_window_ns, later_peaks_only, later_min_delay_ns, look_earlier,
    )
    return channel_data, cross_hit_data


def build_cross_hit_histograms(
    channel: np.ndarray,
    adc: np.ndarray,
    pmt_time: np.ndarray,
    tdc_start: np.ndarray,
    pedestal_by_channel: dict[int, float],
    threshold_ref: float,
    threshold_test: float,
    coincidence_window_ns: float,
    later_peaks_only: bool = False,
    later_min_delay_ns: float = LATER_MIN_DELAY_NS_DEFAULT,
    look_earlier: bool = False,
) -> list[dict]:
    """Build per-channel cross-hit counts versus test channel using option1 time in ns."""
    times_by_channel: dict[int, np.ndarray] = {}
    shifted_adc_by_channel: dict[int, np.ndarray] = {}
    available_channels: list[int] = []

    raw_channels = np.unique(channel.astype(np.int64))
    for raw_ch in raw_channels:
        display_ch = int(raw_ch) + 1
        if not CROSSHIT_CHANNEL_MIN <= display_ch < CROSSHIT_CHANNEL_MAX:
            raise ValueError(f"Channel {display_ch} is outside the cross-hit histogram range")
        pedestal = pedestal_by_channel.get(display_ch)
        if pedestal is None or not np.isfinite(pedestal):
            continue

        mask = channel == raw_ch
        adc_ch = adc[mask]
        pmt_time_ch = pmt_time[mask]
        tdc_start_ch = tdc_start[mask]
        finite_mask = np.isfinite(adc_ch) & np.isfinite(pmt_time_ch) & np.isfinite(tdc_start_ch)
        if not np.any(finite_mask):
            continue

        adc_ch = adc_ch[finite_mask]
        pmt_time_ch = pmt_time_ch[finite_mask]
        tdc_start_ch = tdc_start_ch[finite_mask]
        pulse_time_ns, _ = compute_pulse_time_ns(
            pmt_time_ch,
            tdc_start_ch,
            pulse_time_source="option1",
            pmt_pulse_modulo_ticks=PMT_PULSE_MODULO_TICKS,
        )

        times_by_channel[display_ch] = pulse_time_ns
        shifted_adc_by_channel[display_ch] = adc_ch - pedestal
        available_channels.append(display_ch)

    available_channels = sorted(set(available_channels))
    if not available_channels:
        return []

    test_times_by_channel: dict[int, np.ndarray] = {}
    for ch in available_channels:
        ch_times = times_by_channel[ch]
        ch_adc_shifted = shifted_adc_by_channel[ch]
        test_mask = ch_adc_shifted >= threshold_test
        test_times = ch_times[test_mask]
        if test_times.size > 0:
            test_times = np.sort(test_times.astype(np.float64))
        else:
            test_times = np.array([], dtype=np.float64)
        test_times_by_channel[ch] = test_times

    ref_times_by_channel: dict[int, np.ndarray] = {}
    for ref_ch in available_channels:
        ref_times = times_by_channel[ref_ch]
        ref_adc_shifted = shifted_adc_by_channel[ref_ch]
        ref_mask = ref_adc_shifted >= threshold_ref
        ref_times_by_channel[ref_ch] = ref_times[ref_mask].astype(np.float64)

    return _build_cross_hit_counts(
        available_channels, ref_times_by_channel, test_times_by_channel,
        coincidence_window_ns, later_peaks_only, later_min_delay_ns, look_earlier,
    )


def _window_label(
    coincidence_window_ns: float,
    later_peaks_only: bool,
    later_min_delay_ns: float,
    look_earlier: bool,
) -> str:
    if not later_peaks_only:
        return f"window={coincidence_window_ns:g} ns"
    difference = "ref - test" if look_earlier else "test - ref"
    return f"{later_min_delay_ns:g} <= {difference} <= {coincidence_window_ns:g} ns"


def plot_cross_hit_grid(
    cross_hit_data: list[dict],
    output_dir: str,
    stem: str,
    threshold_ref: float,
    threshold_test: float,
    coincidence_window_ns: float,
    dataset_tag: str | None = None,
    later_peaks_only: bool = False,
    pulse_time_source: str = "option1",
    later_min_delay_ns: float = LATER_MIN_DELAY_NS_DEFAULT,
    look_earlier: bool = False,
) -> plt.Figure:
    """Plot per-reference-channel cross-hit histograms for integer channels in [0, 20)."""
    nrows, ncols = _grid_shape(len(cross_hit_data))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.8 * ncols, 3.8 * nrows), squeeze=False)
    bin_centers = np.arange(CROSSHIT_CHANNEL_MIN, CROSSHIT_CHANNEL_MAX, dtype=np.float64)

    for idx, data in enumerate(cross_hit_data):
        ax = axes[idx // ncols][idx % ncols]
        counts = np.asarray(data["counts_by_test_channel"], dtype=np.int64)
        ax.hist(
            bin_centers,
            bins=CROSSHIT_CHANNEL_BINS,
            range=(CROSSHIT_CHANNEL_MIN - 0.5, CROSSHIT_CHANNEL_MAX - 0.5),
            weights=counts,
            histtype="stepfilled",
            color="mediumpurple",
            alpha=0.7,
            edgecolor="black",
            linewidth=0.4,
        )
        ax.axvline(float(data["channel"]), color="black", linestyle="--", linewidth=1.0)
        ax.set_xlim(float(CROSSHIT_CHANNEL_MIN), float(CROSSHIT_CHANNEL_MAX))
        ax.set_xticks(np.arange(CROSSHIT_CHANNEL_MIN, CROSSHIT_CHANNEL_MAX + 1))
        ax.set_title(f"Ref Ch {data['channel']:02d}")
        ax.set_xlabel("Test channel")
        ax.set_ylabel("Cross-hits")
        legend_label = (
            f"Ref hits={data['n_ref_hits']}\n"
            f"Total cross={int(np.sum(counts))}"
        )
        if dataset_tag is not None:
            legend_label += f"\n{dataset_tag}"
        ax.plot([], [], " ", label=legend_label)
        ax.legend(fontsize=7, loc="upper right")
        ax.grid(True, linestyle="--", alpha=0.4)

    for idx in range(len(cross_hit_data), nrows * ncols):
        axes[idx // ncols][idx % ncols].axis("off")

    window_label = _window_label(
        coincidence_window_ns, later_peaks_only, later_min_delay_ns, look_earlier
    )
    fig.suptitle(
        "Cross-channel coincidence counts "
        f"({pulse_time_source} time, {window_label}, "
        f"ref ADC>={threshold_ref:g}, test ADC>={threshold_test:g})"
    )
    fig.tight_layout()
    save_figure_dual_format(fig, output_dir, f"{stem}_cross_hit_grid")
    return fig


def plot_cross_hit_2d(
    cross_hit_data: list[dict],
    output_dir: str,
    stem: str,
    threshold_ref: float,
    threshold_test: float,
    coincidence_window_ns: float,
    dataset_tag: str | None = None,
    later_peaks_only: bool = False,
    pulse_time_source: str = "option1",
    later_min_delay_ns: float = LATER_MIN_DELAY_NS_DEFAULT,
    look_earlier: bool = False,
) -> plt.Figure:
    """Plot a 2D cross-hit map: reference channel vs test channel."""
    matrix = np.zeros((CROSSHIT_CHANNEL_BINS, CROSSHIT_CHANNEL_BINS), dtype=np.float64)
    for row in cross_hit_data:
        ref_ch = int(row["channel"])
        if not (CROSSHIT_CHANNEL_MIN <= ref_ch < CROSSHIT_CHANNEL_MAX):
            continue
        counts = np.asarray(row["counts_by_test_channel"], dtype=np.float64)
        max_test = min(counts.size, CROSSHIT_CHANNEL_BINS)
        for test_ch in range(max_test):
            if not later_peaks_only and test_ch == ref_ch:
                continue
            count = counts[test_ch]
            matrix[ref_ch, test_ch] = count
            if not later_peaks_only:
                matrix[test_ch, ref_ch] = count

    fig, ax = plt.subplots(figsize=(8.5, 7.0))
    image = ax.imshow(
        matrix,
        origin="lower",
        interpolation="nearest",
        aspect="auto",
        extent=(
            CROSSHIT_CHANNEL_MIN - 0.5,
            CROSSHIT_CHANNEL_MAX - 0.5,
            CROSSHIT_CHANNEL_MIN - 0.5,
            CROSSHIT_CHANNEL_MAX - 0.5,
        ),
    )
    cbar = fig.colorbar(image, ax=ax)
    cbar.set_label("Cross-hit count")

    ax.set_xlabel("Test channel")
    ax.set_ylabel("Reference channel")
    ax.set_xlim(CROSSHIT_CHANNEL_MIN, CROSSHIT_CHANNEL_MAX)
    ax.set_ylim(CROSSHIT_CHANNEL_MIN, CROSSHIT_CHANNEL_MAX)
    ax.set_xticks(np.arange(CROSSHIT_CHANNEL_MIN, CROSSHIT_CHANNEL_MAX + 1))
    ax.set_yticks(np.arange(CROSSHIT_CHANNEL_MIN, CROSSHIT_CHANNEL_MAX + 1))
    ax.grid(True, linestyle="--", alpha=0.2)
    window_label = _window_label(
        coincidence_window_ns, later_peaks_only, later_min_delay_ns, look_earlier
    )
    title = (
        "Cross-hit 2D map "
        f"({pulse_time_source} time, {window_label}, "
        f"ref ADC>={threshold_ref:g}, test ADC>={threshold_test:g})"
    )
    if dataset_tag is not None:
        title += f"\n{dataset_tag}"
    ax.set_title(title)
    fig.tight_layout()
    save_figure_dual_format(fig, output_dir, f"{stem}_cross_hit_2d")
    return fig


def dump_trigger_hit_counts(cross_hit_data: list[dict]) -> None:
    """Print per-trigger (reference) channel hit counts used in cross-hit analysis."""
    print("Trigger-channel hit counts (reference PMT hits):")
    for row in sorted(cross_hit_data, key=lambda item: int(item["channel"])):
        trigger_ch = int(row["channel"])
        n_hits = int(row["n_ref_hits"])
        print(f"  Trigger Ch {trigger_ch:02d}: {n_hits}")


def run_exit_gui() -> None:
    """Open a tiny control GUI in the top-right; Exit closes all and quits."""
    if tk is None:
        print("Tkinter is not available; skipping GUI.")
        return

    try:
        root = tk.Tk()
    except tk.TclError:
        print("Tkinter GUI could not start (no display?).")
        return

    root.title("PMT ADC Analysis")
    window_width = 320
    window_height = 140
    margin = 20
    screen_width = root.winfo_screenwidth()
    x_pos = max(0, screen_width - window_width - margin)
    y_pos = margin
    root.geometry(f"{window_width}x{window_height}+{x_pos}+{y_pos}")

    label = tk.Label(root, text="Plots are running. Click Exit to close everything.")
    label.pack(pady=12)

    def _exit_all() -> None:
        plt.close("all")
        root.quit()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", _exit_all)

    exit_button = tk.Button(
        root,
        text="Exit",
        width=12,
        command=_exit_all,
        bg="#f28a8a",
        fg="white",
        activebackground="#e06f6f",
        activeforeground="white",
    )
    exit_button.pack(pady=8)

    root.mainloop()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Per-channel ADC, pedestal-shifted ADC, raw time and cross-hit "
            "plots of a pmt_events ROOT file."
        )
    )
    parser.add_argument("input", nargs="?", default=DEFAULT_INPUT, help="Path to input ROOT file.")
    parser.add_argument(
        "--output-dir",
        default=None,
        help=(
            "Base directory for outputs (default: alongside the input file). "
            "Plots are saved as PNG and PDF under png/ and pdf/ subdirectories."
        ),
    )
    parser.add_argument(
        "--pulse-time-source",
        choices=("option1", "option2"),
        default="option2",
        help=(
            "Pulse-time definition: "
            "option1=((pmt_time<<4)+tdc_start)*0.25 ns, "
            "option2=(pmt_time%%25000)*4 ns + tdc_start*0.25 ns."
        ),
    )
    parser.add_argument(
        "--pmt-pulse-modulo-ticks",
        type=int,
        default=PMT_PULSE_MODULO_TICKS,
        help="Modulo period for option2 pulse time (default: %(default)s).",
    )
    parser.add_argument(
        "--rebin-time",
        type=int,
        default=1,
        help=(
            "Rebin factor for 1D pulse-time histograms (default: %(default)s). "
            "Effective 1D time-bin width is --time-bin-width * rebin-time."
        ),
    )
    parser.add_argument(
        "--time-bin-width",
        type=float,
        default=PULSE_TIME_1D_BIN_WIDTH_NS,
        help="Base 1D pulse-time histogram bin width in ns (default: %(default)s).",
    )
    parser.add_argument(
        "--crosshit-threshold-ref",
        type=float,
        default=CROSSHIT_THRESHOLD_REF_DEFAULT,
        help=(
            "Pedestal-shifted ADC threshold for the reference channel hit "
            "(default: %(default)s)."
        ),
    )
    parser.add_argument(
        "--crosshit-threshold-test",
        type=float,
        default=CROSSHIT_THRESHOLD_TEST_DEFAULT,
        help=(
            "Pedestal-shifted ADC threshold for the test channel hit "
            "(default: %(default)s)."
        ),
    )
    parser.add_argument(
        "--crosshit-window-ns",
        type=float,
        default=COINCIDENCE_WINDOW_NS_DEFAULT,
        help=(
            "Full coincidence time window in ns for cross-hit matching "
            "(default: %(default)s); in directional mode this is the maximum delay t2."
        ),
    )
    parser.add_argument(
        "--later-peaks-only",
        action="store_true",
        help="Count test peaks within the inclusive later-delay interval.",
    )
    parser.add_argument(
        "--look-earlier",
        action="store_true",
        help=(
            "Count test peaks earlier than the reference, within "
            "[t_ref - t2, t_ref - t1]; implies --later-peaks-only."
        ),
    )
    parser.add_argument(
        "--later-min-delay-ns",
        type=float,
        default=LATER_MIN_DELAY_NS_DEFAULT,
        help="Minimum delay t1 in ns, inclusive (default: %(default)s).",
    )
    parser.add_argument(
        "--pedestal-dir",
        default=None,
        help=(
            "Directory with channel_??.json files holding the 'adc_pedestal' key "
            f"(default: <input dir>/{PEDESTAL_JSON_SUBDIR})."
        ),
    )
    parser.add_argument(
        "--step-size",
        default=ITERATE_STEP_SIZE_DEFAULT,
        help=(
            "Chunk size for reading ROOT branches through uproot.iterate "
            "(default: %(default)s). Lower values reduce peak memory usage."
        ),
    )
    args = parser.parse_args()
    # Looking earlier is the mirrored variant of the directional search.
    args.later_peaks_only = args.later_peaks_only or args.look_earlier

    if args.pmt_pulse_modulo_ticks <= 0:
        raise ValueError("--pmt-pulse-modulo-ticks must be > 0")
    if args.rebin_time <= 0:
        raise ValueError("--rebin-time must be > 0")
    if not np.isfinite(args.time_bin_width) or args.time_bin_width <= 0:
        raise ValueError("--time-bin-width must be finite and > 0")
    if not np.isfinite(args.crosshit_threshold_ref):
        raise ValueError("--crosshit-threshold-ref must be finite")
    if not np.isfinite(args.crosshit_threshold_test):
        raise ValueError("--crosshit-threshold-test must be finite")
    if not np.isfinite(args.crosshit_window_ns) or args.crosshit_window_ns <= 0:
        raise ValueError("--crosshit-window-ns must be finite and > 0")
    if args.later_peaks_only and (
        not np.isfinite(args.later_min_delay_ns)
        or not 0 < args.later_min_delay_ns <= args.crosshit_window_ns
    ):
        raise ValueError("Later delays must satisfy 0 < t1 <= t2 and be finite.")

    input_file = args.input
    dataset_tag = extract_threshold_tag_from_path(input_file)
    output_dir = args.output_dir or os.path.dirname(os.path.abspath(input_file))
    os.makedirs(output_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(input_file))[0]
    if args.later_peaks_only:
        stem += "_earlier_peaks_only" if args.look_earlier else "_later_peaks_only"

    pedestal_dir = args.pedestal_dir or os.path.join(
        os.path.dirname(os.path.abspath(input_file)), PEDESTAL_JSON_SUBDIR
    )
    pedestal_raw_channels = [
        display_ch - 1 for display_ch in range(max(CROSSHIT_CHANNEL_MIN + 1, 1), CROSSHIT_CHANNEL_MAX)
    ]
    pedestal_by_channel = load_pedestals_from_json(pedestal_dir, pedestal_raw_channels)

    print(f"Reading {input_file} in chunks (step_size={args.step_size}) ...")
    channel_data, cross_hit_data = build_channel_data_and_cross_hit_chunked(
        root_file=input_file,
        tree_name=TREE_NAME,
        pedestal_by_channel=pedestal_by_channel,
        pulse_time_source=args.pulse_time_source,
        pmt_pulse_modulo_ticks=args.pmt_pulse_modulo_ticks,
        rebin_time=args.rebin_time,
        time_bin_width_ns=args.time_bin_width,
        threshold_ref=args.crosshit_threshold_ref,
        threshold_test=args.crosshit_threshold_test,
        coincidence_window_ns=args.crosshit_window_ns,
        step_size=args.step_size,
        later_peaks_only=args.later_peaks_only,
        later_min_delay_ns=args.later_min_delay_ns,
        look_earlier=args.look_earlier,
    )

    if not channel_data:
        print("No channel data available to plot.")
        return

    print(f"Saving PNG/PDF plots under {output_dir}/png and {output_dir}/pdf")
    plot_adc_grid(channel_data, output_dir, stem, dataset_tag=dataset_tag)
    plot_adc_grid(
        channel_data,
        output_dir,
        stem,
        adc_key="adc_pedestal_shifted",
        rms_key="adc_shifted_rms",
        adc_range=ADC_CORRECTED_RANGE,
        adc_bins=ADC_CORRECTED_HIST_BINS,
        title="Pedestal-shifted ADC by channel",
        output_suffix="adc_pedestal_shifted_grid",
        dataset_tag=dataset_tag,
    )
    plot_pulse_time_hist_grid(
        channel_data,
        output_dir,
        stem,
        pulse_time_source=args.pulse_time_source,
        rebin_time=args.rebin_time,
        time_bin_width_ns=args.time_bin_width,
        dataset_tag=dataset_tag,
    )
    if cross_hit_data:
        dump_trigger_hit_counts(cross_hit_data)
        plot_cross_hit_grid(
            cross_hit_data,
            output_dir,
            stem,
            threshold_ref=args.crosshit_threshold_ref,
            threshold_test=args.crosshit_threshold_test,
            coincidence_window_ns=args.crosshit_window_ns,
            dataset_tag=dataset_tag,
            later_peaks_only=args.later_peaks_only,
            pulse_time_source="option1" if args.later_peaks_only else args.pulse_time_source,
            later_min_delay_ns=args.later_min_delay_ns,
            look_earlier=args.look_earlier,
        )
        plot_cross_hit_2d(
            cross_hit_data,
            output_dir,
            stem,
            threshold_ref=args.crosshit_threshold_ref,
            threshold_test=args.crosshit_threshold_test,
            coincidence_window_ns=args.crosshit_window_ns,
            dataset_tag=dataset_tag,
            later_peaks_only=args.later_peaks_only,
            pulse_time_source="option1" if args.later_peaks_only else args.pulse_time_source,
            later_min_delay_ns=args.later_min_delay_ns,
            look_earlier=args.look_earlier,
        )
    else:
        print("No channels available for cross-hit analysis.")

    if tk is None:
        plt.show()
    else:
        plt.show(block=False)
        run_exit_gui()


if __name__ == "__main__":
    main()
