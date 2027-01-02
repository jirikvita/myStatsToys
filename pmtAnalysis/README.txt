
JK:

===
--- plot oscilloscope waveforms, e.g.
readLecroyMultiWaveforms.py C4--mezzanine.txt

=== July 2026

--- DRs from the WUT fwk json file:
./darkRatesAnalyze.py ./TESTER_0_pmt_test_20260629_151733_63hDR/test_results_20260626_151733.json
Pairwise 2D correlations are disabled by default; enable them with
--pairwise-correlations or the checkbox in masterGui.py. Use
--no-pairwise-correlations to override an enabled PLOT_PAIRWISE_CORRELATIONS default.
The spike-center time differences use 10 s bins (SPIKE_DELTA_BIN_WIDTH). A separate summed-channel
plot zooms to 3500-6500 s and reports the mean and population standard deviation
of the differences in that interval. Use --spike-dt-zoom-output to name its PNG.

--- DRs from WebMonitor's sqlite file, e.g.
./sqliteAnalyze.py Sqlite/20260713/158.194.88.101_monitor.sqlite

--- peak-to-valey, e.g.
./analyzePeakValley.py 1pe_measurement/28cm/test_run_thr30_att825_20260629_141522.root

--- analytical test of fittability of a convolution of Gauss and a rectangular opulse function, to emaulate native TTS comvolution with a fibre time spread:
python plotConv.py

=== August 2026
--- timewalk and TTS:

./timeWalkAnalysis.py TESTER_0_pmt_test_20260812_115919_MCP_3p05kV_dataTaking_Thr15mV/data_run_20260812_121315_data_taking_run.root
./timeWalkAnalysis.py TESTER_0_pmt_test_20260812_125451_3p05kV_dataTaking_Thr10mV/data_run_20260812_130404_data_taking_run.root

The runCorrs_noLEDdata.py launcher lists ROOT files directly inside TESTER* or
test_run* directories whose names contain noLED (case-insensitive).
The later-peaks launcher uses unwrapped option1 timestamps and counts a reference
hit when a test hit follows it within the inclusive interval [t1, t2], default
[2.5, 4] ns. Both bounds are adjustable and must satisfy 0 < t1 <= t2. It
evaluates each direction separately, including same-channel later hits, and
saves plots with a _later_peaks_only suffix.
With "Look earlier, not later" checked (CLI: --look-earlier), test hits are
instead searched before the reference, within [tref - t2, tref - t1], and plots
are saved with an _earlier_peaks_only suffix.

13.8.2026:
analysis of channels 1 (PMT) and 6 (MCP):
./timeWalkAnalysis.py TESTER_0_pmt_test_20260813_153745_MCP6_PMT1_Thr15mV/data_run_20260813_154552_data_taking_run.root
./timeWalkAnalysis.py TESTER_0_pmt_test_20260813_155612_MCP6_PMT1_Thr30mV/data_run_20260813_160422_data_taking_run.root

10/2026:
./timeWalkAnalysis.py test_run_20261001_154916/test_run_thr30_att790_20261001_155010.root
./timeWalkAnalysis.py test_run_20261001_175725/test_run_thr30_att790_20261001_175819.root
./timeWalkAnalysis.py test_run_20261001_180423/test_run_thr30_att790_20261001_180517.root

