# Wind Turbine Data Readiness for AI

Ben Bingham, MEng Research and Development Project (ENGI 4093), Durham University.
Supervisor: Dr Peter Matthews.

This project builds a toolkit that finds errors in wind turbine SCADA data. I then inject controlled errors into clean data and measure how much they hurt a normal behaviour model used for fault detection. Everything is tested on the labelled events in the CARE to Compare dataset.

## What is in each folder

| Folder | What it holds |
|---|---|
| `analysis/exploration/` | First look at the data, the suspicious value checks and the Farm A 205 °C work |
| `analysis/care_baseline/` | The CARE score and the autoencoder baseline for all three farms |
| `logbook/` | Logbook entries in LaTeX, with templates and a build script |
| `meetings/` | Agendas and summaries for supervisor meetings |
| `reports/` | LaTeX sources for the draft proposal and the literature review notes |

## Running the code

1. Make a Python environment and install the packages:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Copy `sql_cred.example.json` to `sql_cred.json` and fill in the database login. This file is never committed.
3. Connect to the Durham VPN for the first run. The notebooks download the data once and keep it in local `cache/` folders, which are not stored in the repo.

A good starting point is `analysis/exploration/meeting_2/findings_evidence.ipynb`, which downloads the Farm A, B and C data that the other notebooks reuse.

## Building the logbook

```bash
cd logbook
./build.sh
```

This makes `logbook/build/Logbook_Master.pdf`. Older logbook entries refer to the folder names I used before this repo was set up. `Data Exploration` is now `analysis/exploration`, `CARE Baseline` is now `analysis/care_baseline` and the `Task` folders hold coursework briefs that I keep locally.
