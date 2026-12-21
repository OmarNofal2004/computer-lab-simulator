# Computer Laboratory Usage Simulation

A local English-language simulator for UCAS project P7. It models students sharing identical computers through one FIFO queue. All default inputs are **synthetic assumptions**, not measured laboratory data.

## Start on Windows

Use Python 3.12 or newer. Open PowerShell in this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Alternatively run `setup.ps1` once and then `start.ps1`. No account, API key or database is required. The application binds to localhost. Installation needs internet access; ordinary simulation does not.

On the original prepared computer, use the `Open Simulator.cmd` launcher one directory above this folder. It uses the environment already prepared in the workspace.

## Workflow

1. **Settings:** change computers, admission hours, optional session cap, first-arrival rule and probability tables.
2. **Run simulation:** choose automatic or manual digits and run. Download the student table.
3. **Results:** inspect waiting times, occupancy, complete measures, events and saved settings. Download a complete ZIP.
4. **Compare scenarios:** use the four saved examples or save current settings under a name. Run repeated experiments and export results and configuration. Download/import scenarios to preserve them between browser sessions.

Results remain associated with their original settings. Changing an input displays a stale-results warning until another successful run. Invalid inputs or exhausted manual digits preserve the previous result and display an error.

## Reproduce and test

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe run_experiments.py
```

The second command rebuilds `results/`: four scenarios, 30 replications each, seeds 1000 through 1029, baseline detail at seed 20261219, three figures, a reference-table comparison and input-mean checks. `requirements.txt` pins the directly used libraries; `requirements-lock.txt` records the complete tested environment.

## Default assumptions

| Setting | Value |
|---|---|
| Admission window | 480 minutes, [0, 480) |
| Baseline capacity | 20 identical computers |
| First arrival | After a sampled interarrival time |
| Queue | Single FIFO, unlimited waiting space, no abandonment |
| Opening | Empty laboratory, every computer available |
| Closing | Stop admitting arrivals, finish every admitted student's session |
| Computer choice | Lowest currently available computer ID |
| Event ties | Departures before arrivals, arrival order by student ID |
| Session cap | Disabled by default; optional truncation of requested duration |

| Interarrival minutes | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Probability | 0.30 | 0.35 | 0.20 | 0.10 | 0.05 |

| Requested session minutes | 20 | 30 | 45 | 60 | 90 |
|---|---|---|---|---|---|
| Probability | 0.10 | 0.20 | 0.35 | 0.25 | 0.10 |

The expected interval is 2.25 minutes (about 26.7 arrivals/hour). Expected requested use is 47.75 minutes. Their ratio is about 21.2 computers of offered workload. These assumptions represent a busy open-access teaching laboratory for exploration, not an estimate verified by field observation. Empty-day startup reduces finite-day load relative to this long-run ratio. Replace the tables with measured data before operational decisions.

## Random digits and manual verification

The app maps equally likely integers **0000–9999** to cumulative probability ranges. Probabilities must be exact multiples of 0.0001 and total 1 within tolerance. Zero-probability rows receive no digits. This explicitly zero-based convention differs from some course tables that use 1-based digits; translate external digits before comparing.

Python's `random.Random` provides the standard Mersenne Twister generator. The arrival stream uses the recorded seed. The requested-session stream uses `seed XOR 0x5DEECE66D`. Separate streams keep inputs paired when capacities or caps change. Different replication seeds define independent simulation replications; scenarios share each replication's inputs for comparison.

For the reference case, set **2 computers**, **10 minutes**, first arrival **At opening**, no cap, maximum manual students **5**. Change arrival rows to `(1, .5), (2, .5)` and session rows to `(3, .5), (5, .5)`. Enter:

```text
Arrival digits: 0 0 0 5000
Session digits: 5000 0 0 5000 0
```

| Student | Arrival | Computer | Start | End | Wait |
|---|---|---|---|---|---|
| 1 | 0 | 1 | 0 | 5 | 0 |
| 2 | 1 | 2 | 1 | 4 | 0 |
| 3 | 2 | 2 | 4 | 7 | 2 |
| 4 | 3 | 1 | 5 | 10 | 2 |
| 5 | 5 | 2 | 7 | 10 | 2 |

The wait sum is 6, mean wait is 1.2 minutes, probability of waiting is 3/5, mean wait among waiters is 2 minutes, occupied time is 19 computer-minutes out of 20, and mean queue length is 6/10. This is an AI-prepared reference calculation for checking the code; it is not evidence of student-authored hand work. Recalculate it yourselves for the course.

If a manual run is stopped by time rather than student count, supply an additional arrival digit that reaches the cutoff. The terminal digit is retained in `random_draws.csv`. At-opening mode consumes no initial arrival digit. A session digit is consumed only for an admitted student. Exhaustion raises an explicit error; the simulator never silently substitutes generated digits.

## Metric definitions

- Student waiting: `start - arrival`. All admitted students are eventually served, including after closing.
- Opening-hours utilization: occupied computer-minutes clipped to `[0, cutoff] / (computers * cutoff)`.
- Mean queue: integral of waiting students over opening hours divided by cutoff.
- Maximum queue: largest queue held for a positive duration during opening hours. Instantaneous bookkeeping states do not count.
- Completed by close: sessions ending at or before cutoff. Throughput per hour uses this number.
- Overtime: last departure time minus cutoff, bounded below by zero.
- Limited fraction and unmet minutes: how often and how much the session cap truncates requested use. These do not measure completed academic work.
- Replication SD: sample standard deviation of each daily measure. It is not a confidence interval.
- Per-run input means: all sampled draws, including the terminal arrival interval. Their stopping rule can introduce finite-run effects. Separate fixed-size 50,000-draw checks provide the input-generator verification.

## Files

| Module | Responsibility |
|---|---|
| `app.py` | Four Streamlit tabs, validation feedback and session state |
| `config.py` | Synthetic defaults and authoritative input validation |
| `probability.py` | PMFs, expectations, cumulative ranges and mapping |
| `simulation.py` | Students, resource heaps, FIFO queue, event processing and logs |
| `metrics.py` | Student measures and time integrals |
| `experiments.py` | Scenario definitions and repeated runs |
| `charts.py` | Matplotlib figures |
| `exports.py` | CSV and JSON ZIP downloads |
| `run_experiments.py` | Rebuild numerical evidence and figures |
| `tests/` | Unit, invariant, export and Streamlit interaction tests |

## Scope and academic review

This package contains substantial AI-generated implementation and draft explanatory material. The supplied course specification, Section 8, restricts AI use beyond small programming assistance. Do not sign a declaration that says assistance was limited to small code segments. `docs/AI_USE_RECORD.md` records what was actually produced; confirm acceptability with the lecturer and prepare your own assessed modeling, analysis and writing as required. Team identities and signatures are deliberately blank.

No real UCAS observations, independent stakeholder validation, hardware failures, group arrivals, abandonment, time-varying traffic or cost model are claimed. Chapter 4 covers inventory systems and is background, not a model artificially added to this queueing project. Chapter 5 was referenced by the specification but was not among the supplied files.

## References

- UCAS, *Modeling and Simulation Course Project Specification*, student version 2026/2027, P7 and Sections 5–12.
- *Computer Laboratory Usage Simulation Guide*, supplied seven-page guide.
- Supplied Chapters 1–4, particularly Chapter 2 (PMFs/CDFs) and Chapter 3 (multi-server queue, slide 76 onward).
- [Streamlit data editor](https://docs.streamlit.io/develop/api-reference/data/st.data_editor) and [AppTest](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest).
