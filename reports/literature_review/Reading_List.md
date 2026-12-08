# Literature Reading List: SCADA Data Readiness for AI

Started 16 Nov 2026, after Supervisor Meeting 2 (10 Nov) where the literature review was introduced.
For: Draft Research Proposal (Task 2, due 7 Dec 2026), Research Proposal (Task 3, due 1 Feb 2027), Literature Review (Task 4, due 1 Feb 2027).

Every citation below was checked against Crossref or arXiv (authors, year, journal, DOI). Notes on each paper come from its abstract and summaries, **not a full read**, so check any number before you quote it. BibTeX for all of them is in `references.bib` in this folder.

---

## 1. Where to find papers

| Tool | Use it for | Tip |
|---|---|---|
| [Google Scholar](https://scholar.google.com) | Broad search, "Cited by" chains | Settings → Library links → add **Durham University**. A "Find it @ Durham" link then appears next to results you can access through the library. |
| [Durham Library Discover](https://www.dur.ac.uk/library/) | Full text of paywalled journals (Elsevier, IET, IEEE, Springer) | Sign in with your CIS account. Works off campus over the VPN. |
| [Scopus](https://www.scopus.com) / Web of Science | A systematic search you can describe in the method section ("searched Scopus for …, N results") | Through Durham library. Examiners like a reproducible search. |
| [Wind Energy Science (WES)](https://wes.copernicus.org) | Main open-access wind journal | Free. The review discussion (referee comments) is public and worth reading. |
| [Semantic Scholar](https://www.semanticscholar.org) / [Connected Papers](https://www.connectedpapers.com) / [ResearchRabbit](https://www.researchrabbit.ai) | Map what cites what, starting from one paper | Start from Gück et al. 2024 (CARE to Compare) to see everyone using your dataset. |
| arXiv, university repositories (CORA, Strathprints, Loughborough, White Rose) | Free accepted-manuscript versions of paywalled papers | Search the exact title plus "pdf". |

**Search strings to use** (Scholar or Scopus, 2015 onwards):
- `"wind turbine" SCADA "data quality"`
- `"normal behaviour model" OR "normal behavior model" "wind turbine" SCADA`
- `"wind turbine" "sensor fault" (frozen OR stuck OR flatline OR drift)`
- `"wind turbine" SCADA "data cleaning" OR "outlier detection" "power curve"`
- `"data quality" "machine learning" "error injection" OR "data corruption" robustness`
- `"CARE to Compare" OR "CARE score" wind turbine`

---

## 2. Start here: the five most useful papers

1. **Gück, Roelofs & Faulstich (2024)**: *CARE to Compare: A Real-World Benchmark Dataset for Early Fault Detection in Wind Turbine Data.* Data 9(12), 138.
   [doi:10.3390/data9120138](https://doi.org/10.3390/data9120138) · free: [arXiv 2404.10320](https://arxiv.org/abs/2404.10320)
   Your dataset. It defines the CARE score and gives an autoencoder baseline (0.66). You must cite it if you use the data.
2. **Tautz-Weinert & Watson (2017)**: *Using SCADA data for wind turbine condition monitoring – a review.* IET Renewable Power Generation 11(4), 382–394.
   [doi:10.1049/iet-rpg.2016.0248](https://doi.org/10.1049/iet-rpg.2016.0248) · free: [Loughborough repository](https://dspace.lboro.ac.uk/dspace-jspui/handle/2134/22713)
   The standard review. It sorts methods into five groups: trending, clustering, normal behaviour modelling, damage modelling, and alarms/expert systems. Use it to place your project in the field.
3. **Leahy, Gallagher, O'Donovan & O'Sullivan (2019)**: *Issues with Data Quality for Wind Turbine Condition Monitoring and Reliability Analyses.* Energies 12(2), 201.
   [doi:10.3390/en12020201](https://doi.org/10.3390/en12020201) (open access)
   The paper closest to your project title. It argues that unreliable logs, alarms and unstandardised SCADA hold back data-driven monitoring. Your strongest "why this matters" citation.
4. **Letzgus (2020)**: *Change-point detection in wind turbine SCADA data for robust condition monitoring with normal behaviour models.* Wind Energy Science 5, 1375–1397.
   [doi:10.5194/wes-5-1375-2020](https://doi.org/10.5194/wes-5-1375-2020) (open access)
   Looked at 600 signals from 33 turbines and found about a third contain structural changes that contaminate NBM training data. Its open-source code is worth a look. **Closest in spirit to your project**: a data problem that breaks an ML model.
5. **Chesterman, Nowé & Helsen (2026)**: *Sensor-error-robust normal-behavior modeling for wind turbine drive train failure prediction using a masked autoencoder.* Wind Energy Science 11, 1163–1183.
   [doi:10.5194/wes-11-1163-2026](https://doi.org/10.5194/wes-11-1163-2026) (open access)
   Very recent, from four operational farms. It shows that one corrupted input can spread through an NBM and damage detection, and it fixes this by masking signals flagged as unreliable. **The most direct prior work to your idea, so read it closely and say how yours differs.**

---

## 3. The dataset: what CARE to Compare gives you

**Where:** Zenodo, [Wind Turbine SCADA Data For Early Fault Detection](https://zenodo.org/records/14006163) (use the "latest version" link; v6 corrected some labels). Mirror: [Fordatis doi:10.24406/fordatis/343](http://dx.doi.org/10.24406/fordatis/343). Licence CC BY-SA 4.0. The archive is 5.5 GB.

| | Farm A | Farm B | Farm C |
|---|---|---|---|
| Location | Onshore, Portugal (EDP open data) | Offshore, Germany | Offshore, Germany |
| Turbines | 5 | 9 | 22 |
| Datasets (anomaly / normal) | 22 (11 / 11) | 15 (6 / 9) | 58 (27 / 31) |
| Features / sensors | 86 / 54 | 257 / 63 | 957 / 238 |

- 10-minute data. Every sensor has an average, and some also have min, max and standard deviation. Each dataset has about one year of training data plus a 4–98 day prediction window (`train_test` column).
- **Status IDs:** 0 = normal, 1 = derated, 2 = idling, 3 = service, 4 = down/fault, 5 = other. Only 0 and 2 count as normal.
- Each dataset comes with feature description files (text, unit, and flags for counter or angle signals) and event information.
- Counts differ slightly between versions: 44/51 anomaly/normal in the paper, 45/50 on the current Zenodo page after the v6 label corrections. Say which version you used.

**Data quality caveats the authors document themselves.** These matter for your project:
- **Farms B and C replaced missing values with 0.** Long runs of zeros are therefore gaps, not real readings. This overlaps directly with your frozen and zero-variance checks.
- **Farm A status IDs were invented, not logged.** The 14 days before each fault in the EDP logbook were marked 4 and the 3 days after marked 3. The authors suggest checking power and wind speed as well. This ties directly to your "status normal but no power in 5 m/s+ wind" finding.
- The Zenodo page lists implausible min/max/std values: std larger than the maximum possible, min above the average, max below the average, and features that are all zero. Pitch angle in Farm A shows wrapping between 0° and 360°. In Farm B most min/max/std features are affected, so the authors recommend using **averages only**. Farm C has 17 sensors with about 20–30% of points affected.
- Event start times are uncertain. For Farm A the true start may differ from the label. The authors accept that wrong labels "cannot be completely eliminated".
- Timestamps were shifted by random numbers of years. Seasonality is kept, but the order across datasets is lost.

**Your angle:** the benchmark has known, documented quality problems, and no paper I found measures how those problems (or similar injected ones) change the CARE score. That is a clear, testable gap.

**Other open SCADA datasets for a second validation set:**
- Kelmarsh (6 × Senvion MM92) and Penmanshiel (14 × MM82), 10-minute SCADA plus events, CC BY 4.0, from Cubico: [Kelmarsh on Zenodo](https://zenodo.org/records/8253010), [Penmanshiel on Zenodo](https://doi.org/10.5281/zenodo.5946808).
- EDP Open Data, the source of Farm A, which you already have in raw form on the SQL server.
- For a survey of datasets: **Effenberger & Ludwig (2022)**, *A collection and categorization of open-source wind and wind power datasets*, Wind Energy 25(10), 1659–1683, [doi:10.1002/we.2766](https://doi.org/10.1002/we.2766), and **Akhtar, Mohammadi-Ivatloo & Lassila (2026)**, *Datasets for wind energy forecasting applications: A comprehensive review and benchmarking perspective*, RSER 236, 116941, [doi:10.1016/j.rser.2026.116941](https://doi.org/10.1016/j.rser.2026.116941).

---

## 4. SCADA condition monitoring and normal behaviour models (the ML side)

| Paper | Why read it | Link |
|---|---|---|
| Schlechtingen, Santos & Achiche (2013). *Wind turbine condition monitoring based on SCADA data using normal behavior models. Part 1.* Applied Soft Computing 13, 259–270 | Foundational NBM paper: the "predict a healthy temperature and watch the residual" approach | [doi:10.1016/j.asoc.2012.08.033](https://doi.org/10.1016/j.asoc.2012.08.033) |
| Bangalore & Tjernberg (2015). *An ANN approach for early fault detection of gearbox bearings.* IEEE Trans. Smart Grid 6(2), 980–987 | Classic neural-network NBM, often cited. Discusses how SCADA data has to be filtered first | [doi:10.1109/TSG.2014.2386305](https://doi.org/10.1109/TSG.2014.2386305) |
| Stetco et al. (2019). *Machine learning methods for wind turbine condition monitoring: A review.* Renewable Energy 133, 620–635 | Broad ML review. Most studies use SCADA, about two-thirds use classification. Open access | [doi:10.1016/j.renene.2018.10.047](https://doi.org/10.1016/j.renene.2018.10.047) |
| Helbing & Ritter (2018). *Deep Learning for fault detection in wind turbines.* RSER 98, 189–198 | Deep learning review. Notes that the low dimensionality of SCADA limits deep learning | [doi:10.1016/j.rser.2018.09.012](https://doi.org/10.1016/j.rser.2018.09.012) |
| Roelofs, Lutz, Faulstich & Vogt (2021). *Autoencoder-based anomaly root cause analysis for wind turbines.* Energy and AI 4, 100065 | The Fraunhofer autoencoder NBM behind the CARE baseline. **Probably the model to reproduce** | [doi:10.1016/j.egyai.2021.100065](https://doi.org/10.1016/j.egyai.2021.100065) |
| Roelofs, Gück & Faulstich (2024). *Transfer learning applications for autoencoder-based anomaly detection in wind turbines.* Energy and AI 17, 100373 | Same group. Training on several turbines did not beat training on one; adjusting only the threshold can be enough | [doi:10.1016/j.egyai.2024.100373](https://doi.org/10.1016/j.egyai.2024.100373) · [arXiv](https://arxiv.org/abs/2404.03011) |
| Wang, Vidal & Pozo (2026). *Recent advances in wind turbine condition monitoring using SCADA data: A state-of-the-art review.* Reliability Eng. & System Safety 267, 111838 | **Most up-to-date review**, already widely cited. Use it to bring Tautz-Weinert up to date | [doi:10.1016/j.ress.2025.111838](https://doi.org/10.1016/j.ress.2025.111838) |

---

## 5. SCADA data quality, cleaning and sensor faults

| Paper | Why read it | Link |
|---|---|---|
| Morrison, Liu & Lin (2022). *Anomaly detection in wind turbine SCADA data for power curve cleaning.* Renewable Energy 184, 473–486 | Compares iForest, LOF, GMM and kNN for cleaning, with and without removing obvious errors first. Removing them first helped. Gives you baseline cleaning methods | [doi:10.1016/j.renene.2021.11.118](https://doi.org/10.1016/j.renene.2021.11.118) · free: [Glasgow eprints](https://eprints.gla.ac.uk/260595/) |
| Kini, Harrou, Madakyaru & Sun (2023). *Enhancing Wind Turbine Performance: Statistical Detection of Sensor Faults Based on Improved Dynamic ICA.* Energies 16(15), 5793 | Tests **bias, precision degradation and freezing** faults, the same kinds you could inject. Uses simulated faults on real data, much like your error-injection idea | [doi:10.3390/en16155793](https://doi.org/10.3390/en16155793) (open access) |
| Luo et al. (2026). *A representation-enhanced graph TCN under complex missing patterns for equipment anomaly detection.* ISA Transactions 170, 115–128 | Anomaly detection when data are missing in complex patterns. Cites CARE to Compare | [doi:10.1016/j.isatra.2026.01.024](https://doi.org/10.1016/j.isatra.2026.01.024) |
| Haneef et al. (2026). *Uncertainty-Calibrated Residual Conformal Monitoring of Wind Turbine SCADA Data … Under Distribution Shift.* Information 17, 930 | Recent work on CARE to Compare that deals with distribution shift and thresholds | [doi:10.3390/info17090930](https://doi.org/10.3390/info17090930) |
| Tool: Perr-Sauer et al. (2021). *OpenOA: An Open-Source Codebase for Operational Analysis of Wind Farms.* JOSS 6, 2171 | NREL's open-source code for filtering and analysing SCADA. Use it as a reference implementation for your checks or compare against it | [doi:10.21105/joss.02171](https://doi.org/10.21105/joss.02171) |

---

## 6. Data quality and machine learning (the error-injection method)

This literature comes from computer science and is rarely cited in wind papers. Bringing it into wind work is part of what makes your project original.

| Paper | Why read it | Link |
|---|---|---|
| Mohammed, Budach et al. (2025). *The effects of data quality on machine learning performance on tabular data.* Information Systems 132, 102549 | Injects errors from six data-quality dimensions and tests 15 algorithms, separating dirty training data, dirty test data and both. **A template for your experiment design** | [doi:10.1016/j.is.2025.102549](https://doi.org/10.1016/j.is.2025.102549) · [arXiv 2207.14529](https://arxiv.org/abs/2207.14529) |
| Schelter, Rukat & Biessmann (2021). *JENGA – A Framework to Study the Impact of Data Errors on the Predictions of ML Models.* EDBT 2021 | An open-source Python framework for injecting errors. You could reuse its ideas or code for SCADA | [EDBT proceedings PDF](https://edbt2021proceedings.github.io/docs/p134.pdf) |
| Jouseau, Salva & Samir (2023). *A Novel Metric for Measuring Data Quality in Classification Applications.* arXiv | Injects controlled error rates. Finds accuracy drops non-linearly, with outliers and missing values doing the most damage | [arXiv 2312.08066](https://arxiv.org/abs/2312.08066) |
| Whang, Roh, Song & Lee (2023). *Data collection and quality challenges in deep learning: a data-centric AI perspective.* VLDB Journal 32, 791–813 | The "data-centric AI" survey covering validation, cleaning and robust training. Good for framing | [doi:10.1007/s00778-022-00775-9](https://doi.org/10.1007/s00778-022-00775-9) · [arXiv](https://arxiv.org/abs/2112.06409) |
| Lawrence (2017). *Data Readiness Levels.* arXiv | Data readiness graded like Technology Readiness Levels: Band C accessibility, Band B validity, Band A utility. **Fits your project title, "Data Readiness for AI", exactly.** You could build your toolkit's output around these bands | [arXiv 1705.02245](https://arxiv.org/abs/1705.02245) |

---

## 7. Wider context and motivation (for the introduction)

- **Clifton et al. (2023)**, *Grand challenges in the digitalisation of wind energy*, Wind Energy Science 8, 947–974, [doi:10.5194/wes-8-947-2023](https://doi.org/10.5194/wes-8-947-2023). Names **data (FAIR data frameworks)** as one of three grand challenges for the sector. A good opening citation.
- Leahy et al. (2019), above. Calls for unified standards for SCADA, alarms and maintenance data.
- Effenberger & Ludwig (2022), above. Public data is scarce, which makes methods hard to reproduce. That is why benchmarks like CARE exist.

---

## 8. What this means for your proposal

What the literature already shows:
- NBMs (especially autoencoders) are the standard way to detect early faults from SCADA (Tautz-Weinert 2017, Schlechtingen 2013, Roelofs 2021, Wang 2026).
- Everyone agrees SCADA data quality is a problem, but most papers treat cleaning as an unreported pre-processing step (Leahy 2019, Letzgus 2020).
- A few papers make models more robust to bad data (Letzgus with change points, Chesterman with masking sensor errors, Kini with detecting sensor faults).
- Computer science has methods for measuring how data errors affect ML (Mohammed/Budach 2025, Jenga), but these have not been applied to wind SCADA anomaly detection.

**The gap you can claim (check it against Chesterman 2026 and the CARE citing papers):**
> No study has systematically measured how specific, realistic SCADA data errors (frozen sensors, zero-filled gaps, impossible values, mislabelled status) affect early-fault-detection performance on a public labelled benchmark with a standard metric (the CARE score), or tested whether a rule-based data-readiness toolkit recovers that performance.

**Possible research questions:**
1. How common is each type of data error in CARE to Compare (and raw EDP), and do those errors cluster around fault events? (Your existing notebooks are a start.)
2. When frozen, gap/zero-fill, spike and drift errors are injected at controlled rates into training and test data, how does the CARE score of a reproduced autoencoder NBM change? Which error type does the most damage?
3. Does a transparent rule-based toolkit (range, flatline, status-versus-power consistency checks) recover the lost performance, and how does it compare with statistical cleaning (Morrison 2022) or masking (Chesterman 2026)?
4. Can the results be summarised as a data readiness level per dataset (Lawrence 2017)?

Each one is measurable, uses public data and builds on cited baselines, which suits the 40% Depth & Rigour weighting.

---

## 9. Recent papers that use CARE to Compare (check for overlap)

About 40 papers cited the dataset by Nov 2026. Most propose new detectors (CNN-LSTM, graph networks, transformers, XGBoost) rather than studying data quality. Skim these titles to confirm nobody has done your idea:
- Ata et al. (2026). *Early prediction of wind turbine anomalies using 1D-CNN and temporal feature engineering on multi-source SCADA data.* Scientific Reports 16, 9667. [doi:10.1038/s41598-026-41571-7](https://doi.org/10.1038/s41598-026-41571-7)
- *Physics-Informed Validation of an XGBoost Decision Layer for SCADA-Based Wind Turbine Anomaly Detection.* Energies (2026). [doi:10.3390/en19133142](https://doi.org/10.3390/en19133142)
- *Weather-Based Anomaly Detection for Wind-Turbine Monitoring: A Case Study Using Public EDP Data.* Eng. Proc. (2026). [doi:10.3390/engproc2026152021](https://doi.org/10.3390/engproc2026152021). Uses the same EDP source as your Farm A.
- *Detecting Changes in Normal Wind Turbine Operations Using Data Driven Approaches.* J. Phys. Conf. Ser. 3224 (2026). [doi:10.1088/1742-6596/3224/6/062018](https://doi.org/10.1088/1742-6596/3224/6/062018)
- For the full, current list: [Semantic Scholar "cited by" for Gück et al.](https://www.semanticscholar.org/search?q=CARE%20to%20Compare%20real-world%20benchmark%20dataset%20early%20fault%20detection%20wind%20turbine) or Google Scholar's "Cited by" link.

---

## 10. Next steps

- [ ] Read the five "start here" papers properly. Make one summary card per paper (aim, data, method, finding, relevance to me, limitation).
- [ ] Set up Durham library links in Google Scholar and run the search strings in Scopus. Record the date and hit counts for the method section.
- [ ] Put `references.bib` into your proposal LaTeX project.
- [ ] Write a logbook entry for Meeting 2 (10 Nov). There isn't one in `Logbook/Meeting Notes/` yet.
- [ ] Draft the gap statement and two or three aims for the Task 2 one-page proposal (7 Dec).
