# Project Specification

## App name
Crane_Operator_1

## Platform
- Build a Python desktop application using Tkinter.
- The app runs in a resizable desktop window; mobile and browser support are out of scope.
- Use Tkinter widgets for controls and status, and a Tkinter Canvas for the crane, map, side view, and animations.
- Keep the interface responsive by scheduling game updates through Tkinter's event loop rather than blocking it.

## Purpose
The player operates a tower crane using the keyboard, picks up loads from a staging area, and places them on a building under construction before time expires, without reaching 100% crane capacity.

## Inputs and state
- L = attached load weight in pounds.
- R = radius from the crane in feet.
- LB = rated crane capacity at the current radius in pounds.
- P = percentage of crane capacity used.
- Load weights are predefined and adjustable with the per-load controls described below; the player does not enter arbitrary values.

### Crane layout
- The crane pivot is a fixed point at the center of the work area.
- X is horizontal position to the left or right of the crane pivot.
- Y is position on the overhead map.
- Z is hook height above the ground.
- Hook radius is limited to 50 to 150 feet.
- Hook height is limited to 0 to 300 feet.
- Radius guides are marked at 50, 75, 100, 125, and 150 feet.
- The hook starts centered over the staging area at a safe height.

### Keyboard controls
- A / D: move the trolley left or right, changing R and X.
- W / S: raise or lower the hook, changing Z.
- Q / E: rotate the crane in the overhead plane, changing Y.
- F or Space: pick up or set down a load.
- P: pause or resume.
- R: restart after confirmation.
- Left / Right arrows: trolley.
- Up / Down arrows: hook height.

Movement uses held-key input at a fixed speed. Show all controls in the window and support visible keyboard focus for interactive widgets.

## Calculations
Calculate the percentage of crane capacity used by the attached load:

```text
P = (L / LB) * 100
```

Look up LB from the crane load chart using the hook's current radius R. If R falls between chart radii, use the rating from the lower radius band.

Example:

```text
L = 350 lb
R = 50 ft
LB = 400 lb
P = (350 / 400) * 100 = 87.5%
```

### Capacity bands
- 0 to 89.9%: normal.
- 90 to 99.9%: warning.
- 100% or more: the crane tips and the run ends.
- Show the warning in amber with text. Show the tip state in red with a dramatic tip-over animation and visible text.

There is no swinging-load physics. The crane hook and load move directly to the same position. Weather and dynamic-load multipliers are ignored.

### Crane limits
- Trolley movement speed: 20 feet per second.
- Hook lift/lower speed: 15 feet per second.
- Rotation speed: 30 degrees per second.
- Movement stops at the 50-foot and 150-foot radius limits.
- Hook height stops at 0 feet and 300 feet.
- Pickup or drop actions work only in a clearly marked close-range zone.

## Window and display
- Use a resizable desktop window with the crane map and side view in the main area.
- Place the load chart beside the side view, and timer, score, and capacity status in a visible status panel.
- Keep controls and each load's weight slider visible and clearly labeled.
- Use the Canvas to draw the overhead view, side view, radius guides, crane, staging area, building, hook, loads, workers, and visual game effects.
- Keep key values and game states readable as text; do not rely on color alone.
- Adapt the desktop layout when the window is resized so the map, side view, status, and controls remain usable.

## Outputs
- Side view matching the hook, trolley, and attached load position.
- Overhead/map view showing the crane, staging area, building, hook, workers, and loads.
- Load chart for 50, 75, 100, 125, and 150 feet.
- Timer and cumulative score.
- Live percentage showing capacity in use.
- Faint radius guides at 50, 75, 100, 125, and 150 feet.
- Crane tip-over effect at 100% capacity or more.
- Normal, warning, success, and failure states that use text as well as color.
- A small skull graphic when a worker is hit.
- A final result dialog or panel showing the score and win/loss state.

## Simplified game loop
- The round starts with a 3-minute timer and three loads in the staging area.
- Load weights start between 300 and 400 pounds.
- Provide one Tkinter Scale (slider) per load to adjust that load in 10-pound increments between 300 and 400 pounds.
- Changing a load's slider updates capacity immediately when that load is attached.
- The player moves the hook over a load, lowers it, and presses F or Space.
- The player carries the load to a marked building position and lowers the hook.
- Pressing F or Space again places the load.
- A successful placement adds 100 points plus 10 points per full remaining second.
- A failed drop adds no points and leaves the load attached.
- The round is won after all three loads are placed before time expires.
- The round is lost if the crane reaches 100% capacity, a worker is hit, or time reaches zero.

## Score and timer
- Starting timer: 180 seconds.
- Successful placement: 100 points.
- Time bonus: 10 points per full remaining second.
- Incorrect drop: no points.
- Tipping, a worker hit, or timer expiration ends the round immediately.
- The end panel shows the final score and win/loss state.
- Persist the best score locally when possible; if persistence is unavailable, keep it for the current app session.
- Restart clears score, timer, placements, and crane position.
- Pause stops crane movement, workers, and the timer.

## Summary files
- Provide File-menu actions to save a game summary as CSV, export it as an Excel `.xlsx` workbook, and open a previously exported summary.
- Also provide CSV and Excel export actions from the end-of-round dialog.
- Include these columns: record type, load ID, load weight in pounds, time per load in seconds, score, time remaining in seconds, and round status.
- Record one row for each delivered load, with its elapsed active play time from pickup to delivery, its score after delivery, and time remaining at delivery. Paused time is excluded.
- If a load is attached but not delivered when the summary is saved, include its elapsed active time so far as an in-progress load row.
- Include a round summary row with final/current score, time remaining, and round status.
- Opening a summary displays its rows in a window; it does not resume or restore a game.

## Workers
- Two construction workers move continuously at a fixed horizontal speed across the building.
- A worker is considered hit when an attached or released load overlaps the worker's position and footprint.
- A hit shows a small skull, ends the current round, and requires a restart before play continues.

## Validation
Validate capacity calculations with hand calculations and test simple boundary cases.

Example calculations:

```text
350 / 400 * 100 = 87.5%
360 / 400 * 100 = 90.0%
400 / 400 * 100 = 100.0%
350 / 300 * 100 = 116.7%
```

Required test cases:
- Hook movement stops at each radius and height limit.
- A load can be picked up only while the hook is in the staging zone.
- A load can be set down only at a marked building position.
- An empty hook reports 0% capacity.
- A radius change updates capacity immediately.
- 89.9% remains normal, 90% warns, and 100% tips.
- Warning and tip states include visible text.
- Timer expiration ends the round.
- A successful delivery adds score and removes the load from staging.
- Restart clears score, timer, placements, and crane position.
- Pause stops crane movement, workers, and the timer.
- Keyboard controls work while the game window is active.
- The desktop layout remains usable after resizing.
- Rapid pickup/drop presses cannot duplicate an action or load.
- Invalid load data is ignored and does not score or tip.
- A load/worker collision ends the round and displays the skull.
- Slider changes use 10-pound increments and update capacity immediately.
- CSV and Excel exports contain per-load timing and score/time-remaining data plus a round summary.
- An exported CSV or Excel summary opens in the summary viewer.

## Accessibility
- Status values include visible text, not only a meter or color.
- Warning and tip states include plain-language text.
- Capacity changes are announced in the interface with a visible status message.
- Success and failure dialogs use plain, visible text.
- Interactive widgets have visible keyboard focus.
- Reduced-motion preference disables or reduces crane and tip animation when supported.
- Every primary action is available from the keyboard.

## Out of scope
This app does not account for weather, wind, dynamic forces, crane internal forces, load swing, cable stretch, boom deflection, or multi-crane operations. Browser and mobile/touch interfaces are also out of scope.

## Crane and scene details
- The staging area and building appear in shared X/Y coordinates with the crane hook and side view.
- The crane tower base is positioned at the boundary between the construction ground and brown worksite section.
- The crane cable starts visibly at the jib trolley and ends at the hook.
- The crane control speeds are 15% slower than the original 35 ft/s, 25 ft/s, and 75 deg/s values.
