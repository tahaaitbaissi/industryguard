package com.industryguard.drift.service;

import com.industryguard.drift.domain.DriftStatus;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Population Stability Index (PSI) over stored measurement windows.
 *
 * <p>Two complementary distributions are compared between the reference windows (oldest
 * of the retained history) and the current windows (newest):</p>
 * <ol>
 *   <li><b>amplitude</b> — each window is z-scored (zero mean, unit variance) so only the
 *   waveform shape matters; all z-scored samples of each group are pooled and binned into
 *   ten equal-width bins derived from the reference min/max (values outside are clamped to
 *   the outer bins).</li>
 *   <li><b>spectrum</b> — a simple DFT splits each window's positive-frequency energy into
 *   eight bands; the mean share of every band is compared across groups as a categorical
 *   distribution.</li>
 * </ol>
 * <p>PSI is computed as sum((p - q) * ln(p / q)) with a 1e-6 floor on empty bins. The
 * report score is the mean of the two PSI values. At least {@code minimumWindows} valid
 * windows (>= 4 samples each) are required, otherwise the result is
 * {@code INSUFFICIENT_DATA} with no score.</p>
 */
@Component
public class DriftCalculator {

    private static final int AMPLITUDE_BINS = 10;
    private static final int SPECTRAL_BANDS = 8;
    private static final double EPSILON = 1e-6;
    private static final int MIN_POINTS_PER_WINDOW = 4;

    public Assessment assess(List<List<Double>> chronologicalWindows, double threshold,
                             int referenceLimit, int minimumWindows) {
        List<List<Double>> valid = chronologicalWindows.stream()
                .filter(window -> window != null && window.size() >= MIN_POINTS_PER_WINDOW)
                .toList();
        int total = valid.size();
        int refSize = Math.min(referenceLimit, total / 2);
        int curSize = Math.max(0, Math.min(referenceLimit, total - refSize));

        if (total < minimumWindows || refSize == 0 || curSize == 0) {
            return new Assessment(DriftStatus.INSUFFICIENT_DATA, null, refSize, curSize,
                    Map.of());
        }

        List<List<Double>> reference = valid.subList(0, refSize);
        List<List<Double>> current = valid.subList(total - curSize, total);

        double amplitudePsi = continuousPsi(poolStandardized(reference),
                poolStandardized(current), AMPLITUDE_BINS);
        double spectrumPsi = categoricalPsi(meanBandShares(reference),
                meanBandShares(current));

        Map<String, Double> featureScores = new LinkedHashMap<>();
        featureScores.put("amplitude", round(amplitudePsi));
        featureScores.put("spectrum", round(spectrumPsi));
        double score = round((amplitudePsi + spectrumPsi) / 2.0);
        DriftStatus status = score >= threshold ? DriftStatus.DRIFT_DETECTED : DriftStatus.HEALTHY;
        return new Assessment(status, score, refSize, curSize, featureScores);
    }

    /** Pools z-scored samples of every window, so amplitude offsets/scales are ignored. */
    private List<Double> poolStandardized(List<List<Double>> windows) {
        List<Double> pooled = new ArrayList<>();
        for (List<Double> window : windows) {
            int n = window.size();
            double mean = 0;
            for (double value : window) {
                mean += value;
            }
            mean /= n;
            double variance = 0;
            for (double value : window) {
                double centered = value - mean;
                variance += centered * centered;
            }
            double std = Math.sqrt(variance / n);
            for (double value : window) {
                pooled.add(std > 1e-12 ? (value - mean) / std : 0.0);
            }
        }
        return pooled;
    }

    private double continuousPsi(List<Double> reference, List<Double> current, int bins) {
        if (reference.isEmpty() || current.isEmpty()) {
            return 0.0;
        }
        double min = reference.stream().mapToDouble(Double::doubleValue).min().orElse(0);
        double max = reference.stream().mapToDouble(Double::doubleValue).max().orElse(0);
        double lower = min;
        double upper = max;
        if (upper - lower < 1e-12) {
            lower -= 1e-9;
            upper += 1e-9;
        }
        double[] expected = new double[bins];
        double[] actual = new double[bins];
        for (double value : reference) {
            expected[clampBin(value, lower, upper, bins)]++;
        }
        for (double value : current) {
            actual[clampBin(value, lower, upper, bins)]++;
        }
        double psi = 0;
        for (int i = 0; i < bins; i++) {
            double q = Math.max(EPSILON, expected[i] / reference.size());
            double p = Math.max(EPSILON, actual[i] / current.size());
            psi += (p - q) * Math.log(p / q);
        }
        return Math.max(0, psi);
    }

    private int clampBin(double value, double lower, double upper, int bins) {
        double ratio = (value - lower) / (upper - lower);
        if (ratio <= 0) {
            return 0;
        }
        if (ratio >= 1) {
            return bins - 1;
        }
        return Math.min(bins - 1, (int) Math.floor(ratio * bins));
    }

    private double[] meanBandShares(List<List<Double>> windows) {
        double[] sums = new double[SPECTRAL_BANDS];
        for (List<Double> window : windows) {
            double[] shares = bandShares(window);
            for (int band = 0; band < SPECTRAL_BANDS; band++) {
                sums[band] += shares[band];
            }
        }
        for (int band = 0; band < SPECTRAL_BANDS; band++) {
            sums[band] /= windows.size();
        }
        return sums;
    }

    private double[] bandShares(List<Double> window) {
        int n = window.size();
        int half = n / 2;
        double[] energies = new double[SPECTRAL_BANDS];
        double total = 0;
        for (int k = 1; k < half; k++) {
            double real = 0;
            double imaginary = 0;
            double angle = 2.0 * Math.PI * k / n;
            for (int i = 0; i < n; i++) {
                real += window.get(i) * Math.cos(angle * i);
                imaginary -= window.get(i) * Math.sin(angle * i);
            }
            double energy = real * real + imaginary * imaginary;
            int band = Math.min(SPECTRAL_BANDS - 1,
                    (k - 1) * SPECTRAL_BANDS / Math.max(1, half - 1));
            energies[band] += energy;
            total += energy;
        }
        double[] shares = new double[SPECTRAL_BANDS];
        if (total > 1e-12) {
            for (int band = 0; band < SPECTRAL_BANDS; band++) {
                shares[band] = energies[band] / total;
            }
        }
        return shares;
    }

    private double categoricalPsi(double[] reference, double[] current) {
        double psi = 0;
        for (int band = 0; band < reference.length; band++) {
            double q = Math.max(EPSILON, reference[band]);
            double p = Math.max(EPSILON, current[band]);
            psi += (p - q) * Math.log(p / q);
        }
        return Math.max(0, psi);
    }

    private double round(double value) {
        return Math.round(value * 10_000.0) / 10_000.0;
    }

    /**
     * Result of one drift assessment.
     */
    public record Assessment(DriftStatus status, Double score, int referenceWindows,
                             int currentWindows, Map<String, Double> featureScores) {
    }
}
