# Project logbook

Wind Turbine Data Readiness for AI -- ENGI 4093 (Ben Bingham)

## How to add an entry
1. Copy a template from `Templates/` into the matching folder and rename it with the date first:
   - `Meeting Notes/YYYY-MM-DD_Meeting-NN_Short-Title.tex`
   - `Work Sessions/YYYY-MM-DD_Session-NNN_Short-Title.tex`
2. Fill it in the same day. Tag every activity: `\act{LIT}`, `\act{CODE}`, `\act{DATA}`, `\act{WRITE}`, `\act{ADMIN}`, `\act{MEET}`, `\act{PLAN}`, `\act{LEARN}`.
3. Run `./build.sh` to build every entry and merge them into `build/Logbook_Master.pdf` (the single PDF to submit with Tasks 2 and 6).

The meeting template follows the Department's required fields (meeting details, previous feedback, previous actions, goals achieved, reflection, discussion, agreed actions, updated plan).
`Templates/mengproj.sty` holds the shared style; change your name or supervisor there once.
