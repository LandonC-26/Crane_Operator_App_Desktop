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
