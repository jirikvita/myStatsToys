#!/usr/bin/env python3
"""Generate Gaussian data, fit a Gaussian, report chi2/ndf, save PNG+PDF, keep plot open."""

import argparse
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
from scipy.stats import chi2 as chi2_dist

# Uncomment if plt.show() returns instantly / no window appears in your IDE:
# matplotlib.use("TkAgg")   # or "QtAgg"


def gauss(x, amp, mu, sigma):
    return amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def main():
    ap = argparse.ArgumentParser(description="Generate + fit Gaussian data")
    ap.add_argument("-n", "--nsamples", type=int, default=20_000)
    ap.add_argument("-N", "--nbins", type=int, default=60)
    ap.add_argument("--mu", type=float, default=1.5, help="true mean")
    ap.add_argument("--sigma", type=float, default=2.0, help="true std dev")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=str, default="gauss_fit", help="output basename")
    args = ap.parse_args()

    # ---- 1. Data -----------------------------------------------------------
    rng = np.random.default_rng(args.seed)
    data = rng.normal(args.mu, args.sigma, size=args.nsamples)

    lo, hi = args.mu - 5 * args.sigma, args.mu + 5 * args.sigma
    counts, edges = np.histogram(data, bins=args.nbins, range=(lo, hi))
    centers = 0.5 * (edges[1:] + edges[:-1])
    errors = np.sqrt(counts)              # Poisson (unweighted histogram)
    good = counts > 0                     # empty bins have sigma=0 -> drop

    # ---- 2. Fit ------------------------------------------------------------
    p0 = [counts.max(), centers[np.argmax(counts)], args.sigma]
    popt, pcov = curve_fit(
        gauss, centers[good], counts[good],
        sigma=errors[good], absolute_sigma=True, p0=p0, maxfev=20_000,
    )
    perr = np.sqrt(np.diag(pcov))

    # ---- 3. chi2 / ndf -----------------------------------------------------
    yfit = gauss(centers, *popt)
    chi2 = float(np.sum(((counts[good] - yfit[good]) / errors[good]) ** 2))
    ndf = int(good.sum() - len(popt))     # bins used minus fitted parameters
    p_value = float(chi2_dist.sf(chi2, ndf)) if ndf > 0 else float("nan")

    print(f"N samples      : {args.nsamples}")
    print(f"True values    : mu = {args.mu:.3f}, sigma = {args.sigma:.3f}")
    print(f"Fitted values  : amp   = {popt[0]:.3f} +- {perr[0]:.3f}")
    print(f"                 mu    = {popt[1]:.4f} +- {perr[1]:.4f}")
    print(f"                 sigma = {popt[2]:.4f} +- {perr[2]:.4f}")
    print(f"chi2/ndf       = {chi2:.2f}/{ndf} = {chi2 / max(ndf, 1):.3f}  (p = {p_value:.3f})")
    print(f"Pulls (mu)     = {(popt[1] - args.mu) / perr[1]:+.2f} sigma")
    print(f"Pulls (sigma)  = {(popt[2] - args.sigma) / perr[2]:+.2f} sigma")

    # ---- 4. Plot -----------------------------------------------------------
    fig, (ax, axr) = plt.subplots(
        2, 1, figsize=(8, 6), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )

    ax.errorbar(centers[good], counts[good], yerr=errors[good],
                fmt="o", ms=4, lw=1, capsize=2, color="black",
                label="data", zorder=2)
    xg = np.linspace(lo, hi, 500)
    ax.plot(xg, gauss(xg, *popt), "-", color="crimson", lw=2,
            label="gaussian fit", zorder=3)
    ax.text(0.03, 0.95,
            r"$\mu = %.3f \pm %.3f$" % (popt[1], perr[1]) + "\n" +
            r"$\sigma = %.3f \pm %.3f$" % (popt[2], perr[2]) + "\n" +
            r"$\chi^2/\mathrm{ndf} = %.2f/%d = %.2f$" % (chi2, ndf, chi2 / max(ndf, 1)),
            transform=ax.transAxes, va="top", ha="left", fontsize=10,
            bbox=dict(fc="white", ec="0.7", alpha=0.9))
    ax.set_ylabel("Counts / bin")
    ax.set_title(f"Gaussian fit, N = {args.nsamples:,} (seed {args.seed})")
    ax.legend(loc="upper right")

    residuals = np.full_like(counts, np.nan, dtype=float)
    residuals[good] = (counts[good] - yfit[good]) / errors[good]
    axr.errorbar(centers, residuals, yerr=1, fmt="o", ms=3, lw=0.8,
                 capsize=1.5, color="black")
    axr.axhline(0, color="crimson", lw=1)
    axr.set_ylim(-4, 4)
    axr.set_xlabel("x")
    axr.set_ylabel(r"$\frac{\mathrm{data}-\mathrm{fit}}{\sigma}$")

    fig.tight_layout()

    # ---- 5. Save + keep window open ---------------------------------------
    fig.savefig(f"{args.out}.png", dpi=200)
    fig.savefig(f"{args.out}.pdf")
    print(f"Saved {args.out}.png and {args.out}.pdf")

    plt.show()   # blocking: window stays open until you close it


if __name__ == "__main__":
    main()

    
