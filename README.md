# Do More Smart Meters Help? Accuracy and Attack Detection in a Low-Voltage Grid

University research project, 5 ECTS, MSc Information and Communication Technology.

**Research question:** How does smart-meter coverage affect the accuracy and attack detection of low-voltage state estimation when six meters send false data?

**Main result:** More smart meters improve the estimate only if none of them is manipulated. False power readings stay unnoticed until every home is metered.

![Current error and alarm rate by smart-meter coverage](results/main_result.png)

| File | Content |
|---|---|
| [report/research_report.pdf](report/research_report.pdf) | **Full report** (LaTeX source in the same folder) |
| [proposal.md](proposal.md) | Problem, research gap, question, method, references |
| [report.md](report.md) | Short version of the results |
| `code/` | Simulation, analysis and figure |
| `results/` | Results, including the raw data of the main experiment |

## Reproduce

Python 3.11. Random seeds are fixed.

```
pip install -r requirements.txt

# from the stored results, about a minute
python code/summarise_replication.py
python code/analyse_main.py
python code/check_critical_line.py
python code/plot_main.py
python code/make_report_tables.py
cd report && latexmk -pdf research_report.tex && cd ..

# everything from the start
python code/replicate_volkmann2025.py 40 6
python code/replicate_volkmann2025.py 8 2 0.01
python code/replicate_volkmann2025.py 8 2 0.005
python code/pilot_coverage.py 20 10 9 pqv
python code/pilot_coverage.py 20 5 9 pq
python code/pilot_coverage.py 20 5 9 v
python code/main_experiment.py 20 200 5 9
```

The main experiment has 24,000 runs and took 34 minutes with nine processes on a laptop.

Base paper: Volkmann, Kaven, Skwarek. *Security Metrics for False Data Injection in Smart Grids*. IFIP SEC 2025. [doi](https://doi.org/10.1007/978-3-031-92886-4_14)
