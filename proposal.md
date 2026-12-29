# Do More Smart Meters Help? Accuracy and Attack Detection in a Low-Voltage Grid

**Replication and extension of a false data injection study at different levels of smart-meter coverage**

Research proposal, 5 ECTS, MSc Information and Communication Technology

Author: [name, matriculation number] · Supervisor: [name] · 29 December 2026

## 1. What changed after the feedback

The first proposal was judged too broad. This version studies **one attack, on one grid, with one variable**.

| | First proposal | This proposal |
|---|---|---|
| Attacks | False data injection and replay | One: random false data at six meters, taken from a published study |
| Tools | pandapower, ns-3, HELICS, MQTT | pandapower only |
| Grid | IEEE 13/34-node feeder with solar | One public German low-voltage grid (SimBench) |
| Focus | Solar inverters and voltage instability | Accuracy of the estimated grid state, and detection of the attack |
| Main output | Co-simulation testbed, optional data sets | An answer to one research question |

False data injection remains the topic. Solar inverters and the network simulation are dropped.

## 2. Problem

German grid operators may throttle heat pumps and wallboxes when a low-voltage grid is congested, but only on the basis of a calculated grid state [1]. Few connections have a smart meter, so the load of the others is estimated. A guideline by VDE FNN recommends how many smart meters are needed. For radial grids with a measurement of the transformer total, it is 30 % of the suitable connections [2].

These levels were derived for accuracy, assuming that no meter is manipulated. It is open whether they still hold when some meters send false data, and whether the operator would notice.

## 3. Related work and gap

- Attackers who know the grid model can bypass the usual bad-data detection [3]. Later work extends such attacks to distribution grids [4].
- Kaven et al. [5] simulate false data injection on a German low-voltage grid. They report how far the estimate shifts, but not how often the attack is detected.
- **Base paper:** Volkmann et al. [9] add two measures of attack impact and compare two attacks on six meters over one day. The attacks were built to stay undetected, so no detection rate is given, and meter coverage is not varied. The authors suggest that additional measurement equipment would make detection easier, at a higher cost, but do not test this.
- Two further studies are close. Molnar and Vokony [10] analyse the impact and detectability of false data in distribution state estimation, also with pandapower. According to its abstract, it compares cases with and without solar power; coverage is not mentioned. Radoglou-Grammatikis et al. [11] attack a smart meter on a laboratory low-voltage grid and detect this in the network traffic, without state estimation.
- That estimated loads are weak evidence against bad data is known [12]. What is missing is how large the effect is at the recommended coverage levels.
- The coverage levels have been tested for accuracy [6, 7], not with manipulated meters.
- A recent review [8] notes that most studies of these attacks use transmission benchmarks, which limits their transfer to low-voltage grids.

In the search for this proposal, no study was found that measures accuracy and detection under attack at different coverage levels. The search was based on keywords. It will be repeated systematically in the first work phase, and [10] will be read in full.

## 4. Research question

> **How does smart-meter coverage affect the accuracy and attack detection of low-voltage state estimation when six meters send false data?**

1. Does the estimate still meet the published accuracy limits under attack?
2. How often does the standard bad-data test raise an alarm?
3. Which false readings cause the error and the alarms: power or voltage?

**Hypotheses**

- **H1:** Without an attack, the error falls as coverage rises. Under attack, it does not.
- **H2:** False power readings do not raise the alarm rate while some homes are estimated, but do so at full coverage.

**Reasoning.** The load of homes without a meter is calculated as *transformer total minus smart-meter readings* [7]. If a meter reports a false load, the difference is assigned to other homes. The total still matches, so the test has little to notice. With full coverage, no home is estimated and the mismatch becomes visible.

## 5. Method

**Rule:** every formula and parameter comes from a published source, and the ground truth is the power flow on the public grid data. Settings that a source leaves open are listed in the report.

**Step 1: Replication.** Both attacks and both measures of the base paper [9] are rebuilt and compared with its printed results.

**Step 2: Extension.** The random attack of [9] is kept, and only the meter coverage is changed. Each situation is calculated with and without the attack, using the same loads, meter positions and noise.

| Element | Choice | Source |
|---|---|---|
| Grid | SimBench *semiurb4*, 2034 scenario, 39 connection points | [6], [9] |
| Metering | Transformer total, assumed trustworthy, plus smart meters | [6, 7] |
| **Variable** | **Coverage: 15, 30, 50, 70, 90, 100 %** | 15, 30 and 70 %: [2] |
| Homes without a meter | Transformer total minus readings, shared by annual consumption | [7], Eq. 8 |
| Attack | Random values at six meters within published limits | [9], Table 1 |
| Attack variants | All readings; power only; voltage only | For sub-question 3 |
| Situations | 200 time steps from the 1 % with the highest net load, five random meter placements each | [6], section 3.1 |
| Noise | Meters 2 %, transformer 1 %; estimated loads 25 %, reference voltage 0.5 % | [6]; [7] |
| Estimation and test | Weighted least squares, chi-squared test at 5 % | [9], Eqs. 3 and 8 |

**Measures**

- **Accuracy:** 99th percentile of the current error (limit 10 %) and voltage error (limit 2 %) [6].
- **Alarm rate:** share of runs with an alarm. Without an attack, this is the false-alarm rate.

The effect of the attack is the difference between runs with and without it. The 95 % intervals come from a bootstrap over days, because time steps of one day resemble each other. The pilot situations are not used again.

**Why overloads are not counted.** On its original data, this grid stays far below its limits: the most loaded line reaches about 40 % in the 400 steps with the highest load. Overloads would require an invented scaling factor.

## 6. What the result would mean

| Result | Conclusion |
|---|---|
| Limits still met at 30 % under attack | The recommended level is robust against this attack |
| Limits missed at 30 %, met at higher coverage | Security needs more meters than accuracy does |
| Limits missed at every level | More meters alone do not protect accuracy; detection matters |

## 7. Work plan (about 130 hours)

| Phase | Hours |
|---|---|
| Systematic literature check | 25 |
| Replication | 30 |
| Pilot with 20 situations | 10 |
| Main experiment | 15 |
| Analysis | 20 |
| Report and presentation | 30 |

## 8. Limitations

- One attack, one synthetic grid and one metering set-up: the results do not represent all German grids.
- The simulation is balanced and uses 15-minute load profiles. Real low-voltage grids are unbalanced, and the regulation calls for one-minute values [1].
- The number of false meters is fixed at six, as in [9]. How an attacker gains access is not studied.
- An error above the limit is not proof that an overload would be missed.

**Not included:** network simulation, other attacks, solar inverters, machine learning, new detection methods.

## 9. Reproducibility and ethics

Code, settings, random seeds and results are published with the report. Everything runs in simulation on public synthetic data; no real system is tested.

## References

1. Bundesnetzagentur. BK6-22-300, Annex 1, 2023. [PDF](https://www.bundesnetzagentur.de/DE/Beschlusskammern/1_GZ/BK6-GZ/2022/BK6-22-300/Beschluss/BK6-22-300_Beschluss_Anlage1.pdf?__blob=publicationFile&v=1)
2. VDE FNN. Hinweis Netzzustandsermittlung. [PDF](https://www.vde.com/resource/blob/2383942/463b8b623a5394e189434660ce2dc7e6/vde-fnn-hinweis-netzustandsermittlung-data.pdf)
3. Liu, Ning, Reiter. False data injection attacks against state estimation in electric power grids. ACM TISSEC 14(1), 2011. [doi](https://doi.org/10.1145/1952982.1952995)
4. Deng, Zhuang, Liang. False Data Injection Attacks Against State Estimation in Power Distribution Systems. IEEE Trans. Smart Grid 10(3), 2019. [doi](https://doi.org/10.1109/TSG.2018.2813280)
5. Kaven, Volkmann, Skwarek. Assessing Effects of Cyber-Attacks on Smart Grids through Power Grid and Communication Co-Simulation. KuVS FG NetSoft, 2025. [doi](http://dx.doi.org/10.15496/publikation-105115)
6. Consentec, Bergische Universität Wuppertal. Study on grid state determination in low-voltage grids for VDE FNN. [PDF](https://www.vde.com/resource/blob/2362498/eb3ec76a6b56d6bdb0427c7baa50ddcf/vde-fnn-studie-netzzustandsermittlung-niederspannung-data.pdf)
7. Zimmermann et al. Coupling Scenario-Based Grid Simulations with State Estimation. Energies 19(15), 2026. [doi](https://doi.org/10.3390/en19153494)
8. Krämer, Stadler, Waffenschmidt. Review of state estimation methods for low-voltage distribution grids: observability and operational challenges. Energy Conversion and Management 372, 122282, 2027. [doi](https://doi.org/10.1016/j.enconman.2026.122282)
9. Volkmann, Kaven, Skwarek. Security Metrics for False Data Injection in Smart Grids. IFIP SEC 2025, IFIP AICT 746, pp. 205–218. [doi](https://doi.org/10.1007/978-3-031-92886-4_14)
10. Molnar, Vokony. Impact analysis of false data injection attacks on distribution system state estimation. IEEE EEEIC / I&CPS Europe, 2021. [doi](https://doi.org/10.1109/eeeic/icpseurope51590.2021.9584491)
11. Radoglou-Grammatikis et al. False Data Injection Attacks against Low Voltage Distribution Systems. IEEE GLOBECOM, 2022, pp. 1856–1861. [doi](https://doi.org/10.1109/globecom48099.2022.10000880), [preprint](https://zenodo.org/records/8355396)
12. NYSERDA. Fundamental Research Challenges for Distribution State Estimation to Enable High-Performing Grids. Report 18-37, 2018, sections 7.4.1 and 10.1.2. [PDF](https://www.nyserda.ny.gov/-/media/Project/Nyserda/Files/Publications/Research/Electic-Power-Delivery/18-37-Fundamental-Research-Challenges.pdf)
