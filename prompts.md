# Project Prompts

Keep prompts used to plan or work on this project in this file.

## Project setup

- **Asked:** Set up the project folders and document the layout in `AGENTS.md`.
- **Changed:** Added the numbered folders with README files, plus root-level `AGENTS.md` and this `prompts.md`.
- **Worked:** Yes; verified the requested files and folders are present.

## Prompt tracking

- **Asked:** Add an entry to this file after each request, recording what was asked, changed, and whether it worked.
- **Changed:** Added this tracking entry and documented the previous setup request.
- **Worked:** Yes; this file now records both requests and their outcomes.

## Tkinter desktop app specification

- **Asked:** Update `spec.md` to describe a Python desktop app using Tkinter; do not build it.
- **Changed:** Reframed the requirements for a resizable Tkinter desktop app while retaining the crane-game rules and removing web/mobile-specific requirements.
- **Worked:** Yes; verified the specification describes Tkinter and requests no app implementation.

## Tkinter desktop app implementation

- **Asked:** Build the desktop app described in `spec.md`, using `index.html` as a behavioral reference.
- **Changed:** Added `crane_operator_app.py` with the Tkinter game interface and mechanics, plus focused model tests in `02_validation/test_crane_operator_app.py`.
- **Worked:** Yes; all 11 tests passed, Python compilation passed, and the Tk window, event loop, and keyboard movement smoke checks passed.

## Opening the desktop app

- **Asked:** Explain how to open the desktop app.
- **Changed:** Provided the command to run it from the project folder.
- **Worked:** Yes; the launch instructions use the verified app entry point.

## Specification validation run

- **Asked:** Run all validation cases in `spec.md` against the app's calculations and report expected versus actual values.
- **Changed:** Ran the existing test suite plus targeted model and Tkinter checks for the documented calculations, limits, zones, score, timer, pause, restart, workers, sliders, keyboard, and resizing.
- **Worked:** Yes; all checks passed after accounting for the 1280x720 test display's vertical size limit.

## Summary file exports

- **Asked:** Save game summaries with per-load time, score, and remaining time; also export results to CSV or Excel.
- **Changed:** Added CSV and `.xlsx` exports, opening exported summaries in a table, per-load active-time tracking, and documented the file format in `spec.md`.
- **Worked:** Yes; all 15 tests passed, including CSV/XLSX round trips, and the summary viewer displayed exported rows.

## Summary export formats

- **Asked:** Add Excel export alongside the summary-file feature.
- **Changed:** Added a standard-library `.xlsx` workbook export, File-menu save/open actions, and CSV/Excel save options in the end-of-round dialog.
- **Worked:** Yes; all 17 tests passed, and both formats saved and reopened with the expected summary rows.

## CSV file appearance

- **Asked:** Explain why the saved CSV appears as an Excel file in File Explorer.
- **Changed:** Verified the saved file has a `.csv` extension and comma-separated text contents; no app code change was needed.
- **Worked:** Yes; the file is a CSV, and Windows is displaying it with Excel's associated file type/icon.
