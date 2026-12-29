# Do More Smart Meters Help? Accuracy and Attack Detection in a Low-Voltage Grid

**Short version of the results. The full report is [report/research_report.pdf](report/research_report.pdf).**

Author: [name, matriculation number] · Supervisor: [name] · 29 December 2026

## 1. Summary

**Question.** How does smart-meter coverage affect the accuracy and attack detection of low-voltage state estimation when six meters send false data?

**Answer for the grid studied**

- Without an attack, more coverage steadily improves the estimate. At 30 % coverage, the level recommended by VDE FNN, the current error is right at the 10 % limit across all lines, and above it (12.9 %) on the most loaded line.
- With six false meters, the error stays between 10.7 and 12.4 % at every coverage. More meters do not repair the accuracy.
- False power readings cause this error. They raise no additional alarms up to 90 % coverage. Only when every home is metered does the alarm rate jump, to 91 %.

**Rule for this study.** Ground truth is the power flow on public grid data, and every formula has a published source. Settings that a source leaves open are listed. No setting was tuned to match published results.

Base paper: Volkmann, Kaven, Skwarek. *Security Metrics for False Data Injection in Smart Grids*. IFIP SEC 2025, pp. 205–218. [doi](https://doi.org/10.1007/978-3-031-92886-4_14)

## 2. Replication: set-up

| Element | Value | Source |
|---|---|---|
| Grid | SimBench semi-urban low-voltage grid, 43 buses (`1-LV-semiurb4--0-sw`) | Paper p. 211; the exact code is our reading of "semi-urban, 43 buses" |
| Ground truth | AC power flow, pandapower | p. 212 |
| State estimation | Weighted least squares | Eq. 3 |
| Bad-data test | Chi-squared | Eq. 8 |
| Attack 1 | Random values at six meters, limits of Table 1 | Section 4.2 |
| Attack 2 | Random attack of Liu, Ning, Reiter (2009), B = H(HᵀH)⁻¹Hᵀ − I | Their section 3.2.1 |
| Measures | Overload factor, mean nodal deviation (MND) | Eqs. 15–17 |
| Duration | 96 steps of 15 minutes | p. 214 |

**Not reported in the paper, so chosen here**

| Setting | Choice |
|---|---|
| Meter noise | 2 % standard deviation, from the VDE FNN study (section 3.2.3); 1 % and 0.5 % as a check |
| Significance level of the test | 5 %, pandapower's default |
| Day, six buses, noise, Liu's free vector d | Drawn at random in each of 40 repetitions |
| Size of Liu's attack | Largest power change equals the 10 kW limit of Table 1 |
| Unit of the voltage limits | Printed as "0.95–1.05 kV"; read as per unit |

Four steps differ. The paper builds later measurements from the previous state estimate; here they always come from the power flow. The paper also set the attack limits with a different residual test (its Eq. 9), whose threshold it does not give; here the chi-squared test of its Eq. 8 is used. The paper computes the overload factor with the diagnostic tool of pandapower; here Eqs. 15 and 16 are computed directly. For the second attack, the paper refers to the appendix of the 2011 journal version of Liu et al.; here section 3.2.1 of their 2009 conference paper is used. This is a replication from the published description, not an exact copy.

**Check of the code:** with noise-free measurements, the estimate matches the true state (largest voltage error 2·10⁻⁹ p.u.).

## 3. Replication: result (40 repetitions)

Highest absolute MND, paper Table 2:

| | Paper | Ours: median [min, max] | Paper within our range |
|---|---|---|---|
| Random, voltage | 0.00169 | 0.00198 [0.00129, 0.00314] | yes |
| Random, angle | 0.00049 | 0.00082 [0.00047, 0.00116] | yes |
| Random, active power | 0.99987 | 0.90031 [0.70057, 0.99762] | **no**, slightly above |
| Random, reactive power | 0.96230 | 0.70756 [0.13506, 0.99880] | yes |
| Liu, voltage | 0.00015 | 0.00000 [0.00000, 0.00021] | yes |
| Liu, angle | 0.00005 | 0.00044 [0.00000, 0.00118] | yes |
| Liu, active power | 0.99998 | 1.00000 [0.74954, 1.00000] | yes |
| Liu, reactive power | 0.99998 | 0.99932 [0.98080, 1.00000] | yes |

- **Reproduced:** 7 of 8 values of Table 2 lie within our range. The overload factor is zero for both attacks, as in the paper.
- **Not reproduced:** the overall means printed in Figs. 2 and 3. Only 4 of 8 lie within our range. The clearest gap is active power under the random attack: −0.72 in the paper, +0.04 to +0.12 here. The cause is unknown; the authors would have to be asked.
- The ranges are wide because the paper does not name the day or the buses. "Within range" is therefore a weak test.
- **What is compared:** the comparison with the paper only checks whether our implementation behaves similarly. The conclusions on coverage compare our own runs with and without the attack, in the same set-up and against a known ground truth.

## 4. What the replication adds

Alarm rate of the chi-squared test, which the paper does not report:

| Meter noise | No attack | Random attack | Liu attack |
|---|---|---|---|
| 2 % (40 repetitions) | 4.5 % | 31 % | 4.5 % |
| 1 % (8 repetitions) | 6.1 % | 95 % | 6.1 % |
| 0.5 % (8 repetitions) | 6.1 % | 100 % | 6.1 % |

1. **The random attack can be detected.** The paper chose its limits so that its own test (Eq. 9) finds nothing. This does not contradict our result: whether the attack stays undetected depends on the test and on the meter noise, which the paper does not state.
2. **The alarms come from the voltage values.** At 2 % noise, false voltages alone give 33 %, while false active or reactive power alone gives about 4.5 %, the same as without an attack. This agrees with the paper's remark on p. 213.
3. **The MND can overstate an effect.** By Eq. 17 it is ±1 whenever a value changes sign or was close to zero, however small the change. The authors mention the second case themselves (p. 214).

## 5. Extension: set-up

The random attack of the base paper is kept. Only the share of homes with a smart meter is changed.

| Element | Choice | Source |
|---|---|---|
| Grid | SimBench `1-LV-semiurb4--2-sw`, 2034 scenario, 39 connection points | VDE FNN study, section 2.3.2, uses this scenario |
| Situations | 200 time steps on 45 days, drawn from the 1 % with the highest net load | VDE FNN study, section 3.1 |
| Metering | Transformer total plus smart meters at 15, 30, 50, 70, 90 and 100 % of connection points (6, 12, 20, 28, 36 and 39 meters); five random placements per situation | Zimmermann et al. (2026), constellation K2 |
| Homes without a meter | Transformer total minus meter readings, shared by annual consumption. Reactive power from the constant power factor of the SimBench loads (0.93; the source uses 0.95) | Zimmermann et al., Eqs. 6 and 8 |
| Accuracy limits | 10 % current, 2 % voltage, 99th percentile | VDE FNN study, Eqs. 1 and 2 |
| Noise: smart meter, transformer | 2 %, 1 % | VDE FNN study, sections 3.2.3 and 3.2.1 |
| Noise: estimated load, reference voltage | 25 %, 0.5 % | Zimmermann et al., section 5.1 |
| Attack | Random values at six meters, Table 1 | Volkmann et al., section 4.2 |

- **Runs:** 24,000. Each situation is estimated without false readings, all readings false, only power false, and only voltage false, using the same noise and placements. No estimation failed.
- **Uncertainty:** 95 % bootstrap intervals over days, because steps of one day resemble each other.
- **False meters:** always six. That is every meter at 15 % coverage, but only 15 % of them at full coverage.
- **Pilot:** 20 other situations were used to test the method. They are not part of these results. The hypotheses and the analysis were written down after the pilot and before the main results were available.
- **Check:** with exact inputs and full metering, the estimate matches the true state.

**Why overloads are not counted.** On its original data, this grid stays far below its limits. In the 400 steps with the highest load, the most loaded line reaches about 40 %. Creating overloads would need an invented scaling factor.

## 6. Extension: result

![Current error and alarm rate by smart-meter coverage](results/main_result.png)

*Bars show 95 % intervals. In the left chart, "False voltage only" lies on top of "No attack". In the right chart, "False power only" does so up to 90 %.*

Current error (99th percentile, limit 10 %) and alarm rate for the full attack:

| Coverage | Error, no attack | Error, attack | Change (points) | Alarm, no attack | Alarm, attack |
|---|---|---|---|---|---|
| 15 % | 11.7 [10.3, 13.1] | 11.0 [10.3, 11.8] | −0.7 [−2.1, 0.7] | 4.7 % | 54.1 % |
| 30 % | 10.0 [8.7, 11.4] | 10.7 [9.9, 11.5] | +0.7 [−0.8, 2.1] | 4.4 % | 44.7 % |
| 50 % | 7.7 [6.5, 8.9] | 10.8 [10.1, 11.6] | +3.1 [1.8, 4.5] | 4.6 % | 36.1 % |
| 70 % | 5.0 [4.6, 5.8] | 11.0 [10.5, 11.6] | +6.0 [5.1, 6.8] | 4.1 % | 29.2 % |
| 90 % | 2.1 [2.0, 2.3] | 12.4 [11.6, 13.2] | +10.3 [9.4, 11.1] | 5.0 % | 27.3 % |
| 100 % | 0.3 [0.3, 0.3] | 12.0 [11.4, 12.7] | +11.7 [11.1, 12.4] | 6.2 % | 94.2 % |

Which readings matter (change against no attack, percentage points):

| Coverage | False power: error | False power: alarm rate | False voltage: error | False voltage: alarm rate |
|---|---|---|---|---|
| 15 % | −0.8 [−2.2, 0.7] | +0.0 [−0.4, 0.4] | +0.05 [−0.02, 0.13] | +50.6 [47.5, 53.9] |
| 30 % | +0.7 [−0.8, 2.1] | −0.5 [−1.0, −0.1] | +0.02 [−0.02, 0.09] | +41.6 [38.2, 45.4] |
| 50 % | +3.0 [1.7, 4.4] | −0.2 [−0.6, 0.3] | +0.06 [−0.04, 0.08] | +32.2 [28.9, 35.4] |
| 70 % | +5.9 [5.0, 6.7] | +0.2 [−0.2, 0.8] | +0.02 [−0.03, 0.05] | +25.7 [22.9, 28.8] |
| 90 % | +10.2 [9.4, 11.1] | +0.0 [−0.3, 0.3] | +0.01 [−0.02, 0.03] | +22.6 [20.2, 25.6] |
| 100 % | +11.7 [11.1, 12.3] | +84.6 [82.2, 87.0] | +0.01 [0.00, 0.02] | +22.6 [19.7, 25.6] |

The voltage error stays below the 2 % limit in every case. All values are in `results/main_summary.json`.

**Check on the most loaded line.** The VDE FNN study evaluates the current error only on critical, highly loaded segments (principle P11). The analysis above uses all 42 lines. This check repeats it for the line with the highest true loading in each situation. It was added after the main results were known, so it is exploratory.

| Coverage | Error, no attack | Error, attack | Mean error, no attack (points) | Mean error, attack (points) |
|---|---|---|---|---|
| 15 % | 15.0 [12.7, 15.9] | 12.9 [11.6, 14.1] | +3.3 | −2.6 |
| 30 % | 12.9 [11.4, 13.7] | 12.7 [11.5, 14.8] | +2.6 | −3.3 |
| 50 % | 10.1 [9.0, 11.8] | 13.0 [11.7, 15.0] | +1.8 | −4.0 |
| 70 % | 7.5 [6.3, 8.6] | 13.4 [12.6, 15.6] | +0.9 | −4.5 |
| 90 % | 2.7 [2.6, 3.1] | 16.3 [14.6, 18.1] | +0.2 | −3.9 |
| 100 % | 0.6 [0.5, 0.6] | 11.4 [9.8, 12.3] | +0.0 | −1.5 |

The pattern is the same. Two things differ: at 30 % coverage, the 10 % limit is missed even without an attack, and under attack the line looks less loaded than it is. All values are in `results/critical_line.json`.

## 7. Interpretation

1. **H1 is supported.** Without an attack, the error falls from 11.7 to 0.3 % as coverage rises. Under attack it does not fall. The effect of the attack is clear from 50 % coverage upwards; at 15 and 30 % its interval includes zero.
2. **H2 is supported.** False power readings do not raise the alarm rate up to 90 % coverage. This follows from how missing homes are estimated: they absorb the difference, so the total always matches the transformer reading.
3. **Three estimated homes are enough to hide the attack.** At 90 % coverage, only 3 of 39 connection points have no meter, yet false power goes unnoticed.
4. **The alarms at partial coverage come from false voltage readings,** which barely affect the current estimate. An attacker who falsifies only power would cause the same error without extra alarms.
5. **The recommended 30 % is a level for accuracy, not for security.** Without an attack, the estimate just meets the limit across all lines (10.0 %, interval 8.7 to 11.4) and misses it on the most loaded line (12.9 %, interval 11.4 to 13.7).
6. **The principle is known, the measured effect is the contribution.** A NYSERDA report (2018, sections 7.4.1 and 10.1.2) already states that estimated loads do not help to detect bad data the way real measurements do. This study measures how large the effect is at the coverage levels of the German guideline.

For practice, this suggests that detection should not rely on the chi-squared test alone while some loads are estimated. Which additional check would work was not studied.

## 8. Limitations

- One synthetic grid, one attack and one metering set-up. The results show an effect and do not represent all German grids.
- The most loaded lines are well below their limits, so the study does not show that a real overload would be missed.
- The transformer reading is assumed to be trustworthy.
- The jump at 100 % needs a meter at every connection point, which is unlikely in practice.
- The simulation is balanced and uses 15-minute values. The regulation calls for one-minute values.
- Solar output is not estimated separately, although the VDE FNN study describes doing so.
- The number of false meters is fixed, so their share falls as coverage rises.
- The replication could not reproduce all printed values (section 3).
- The literature search was not systematic. Molnar and Vokony (2021), a close study, was assessed only from its abstract.

## Sources

- Volkmann, Kaven, Skwarek. IFIP SEC 2025, IFIP AICT 746, pp. 205–218. [doi](https://doi.org/10.1007/978-3-031-92886-4_14)
- Liu, Ning, Reiter. ACM CCS, 2009, pp. 21–32. [doi](https://doi.org/10.1145/1653662.1653666). Journal version: ACM TISSEC 14(1), 2011. [doi](https://doi.org/10.1145/1952982.1952995)
- Consentec, Bergische Universität Wuppertal. Study on grid state determination for VDE FNN. [PDF](https://www.vde.com/resource/blob/2362498/eb3ec76a6b56d6bdb0427c7baa50ddcf/vde-fnn-studie-netzzustandsermittlung-niederspannung-data.pdf)
- Zimmermann et al. Energies 19(15), 2026. [doi](https://doi.org/10.3390/en19153494)
- NYSERDA. Fundamental Research Challenges for Distribution State Estimation. Report 18-37, 2018. [PDF](https://www.nyserda.ny.gov/-/media/Project/Nyserda/Files/Publications/Research/Electic-Power-Delivery/18-37-Fundamental-Research-Challenges.pdf)
- Molnar, Vokony. IEEE EEEIC / I&CPS Europe, 2021. [doi](https://doi.org/10.1109/eeeic/icpseurope51590.2021.9584491)
- Efron, Tibshirani. *An Introduction to the Bootstrap*. Chapman and Hall, 1993.
- Full reference list: see [proposal.md](proposal.md)
