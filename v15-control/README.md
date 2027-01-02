# Exploring a quantity · 1.5.0

Ask AES “Let a learner move both wheels halfway down the track and compare the turns. Keep the original animation.” Or ask “Let my class change the Sun’s elevation and read the length of the shadow.” Supply the reviewed source, intended observation and meaningful range. Prefer steps for a sequence of observations. Use this control when an individual quantity explains a relationship.

## Try the supplied models

From the AES root with Python 3.11+ and fresh destinations, run

    python -BS v15-control/control.py v15-control/wheels.json WheelStudy
    python -BS v15-control/control.py v15-control/shadow.json ShadowStudy
    python -BS v15-control/test_control.py

Open the resulting index.html offline. Use the slider, arrow keys, presets and Reset. Read the explanation and compare it with the diagram. With scripting off, a still and two paragraphs remain. If an active model throws or yields a nonfinite reading, the controller restores the opening still, displays a notice and opens the explanation. If scripting is blocked or fails to initialise, the original static content remains. The control only moves in response to input. No external libraries, telemetry, autoplay or background services are needed.

For an article, use a titled iframe pointing at the generated index.html with a visible direct link alongside. Test its actual width, height with details expanded, scripts policy and keyboard access. Parent-page scrolling is independent of this control. Keep the existing film or slide output for linear viewing.

- **Wheels.** Move from 0% through 100% of one large circumference in 1% steps. At 50%, the large wheel has made half a turn and the smaller wheel one. White marks show rotation. Dots mark completed turns. Both wheels roll without slipping. The smaller diameter is half the larger one.
- **Shadow.** Raise the Sun from 45° to 63.4° in 0.1° steps over a vertical 2 m post on level ground. Divide 2 m by the tangent of the elevation. The upper bound gives approximately 1 m, rounded to two decimal places. The exact angle for a 1 m shadow is arctan(2), slightly above 63.4°.

## Revise and recover

Copy one JSON specification. Edit title, label, why, two explanation paragraphs or one to six distinct named presets. Include a return to the starting value. Keep model, min, max, step and start matched to the supplied physical domain. Recheck visible text, preset names and units after every change. The compiler cannot verify prose. Build into a new folder and keep the original project and matching AES package. The output saves control.json and a hash record. The file index.html is self-contained. Hashes support change detection, not proof of authorship.

The builder stages its output and rejects existing destinations, malformed grids, duplicate fields, missing files and inputs changed at the final recheck. Use one writer per destination. Correct errors at source and retry with a fresh name. A hard shutdown can leave temporary material. Preserve it for diagnosis. There is no lock or automatic recovery from a power failure.

## Add a reviewed model

Wheels and Shadow are built in. To try the separate fictional fare example from the package root, run

    python -B v15-control/control.py v15-control/fare/control.json ../my-fare --reviewed-model v15-control/fare

Keep the following files together for regeneration. Only use a directory whose executable artwork you have reviewed. Data alone cannot select scripts. The builder packages local code for execution in the viewer’s browser.

1. Copy fare and define the question, unit, explanatory text, meaningful presets and fallback in control.json. Match domain.json with model, min, max, step and start. Require a finite positive step, at most eight decimal places and at most 10,000 intervals. Keep the start and presets on the grid.
2. Adapt drawing.js and implement synchronous sample(value, mobile) in sample.js returning label, summary and svg strings. Escape any content entering SVG. Keep the mathematics independent of the drawing. For example, in Fare the public contribution plus rider payment always equals BBD 5. Do not assume elapsed time equals the quantity. Wheels and Shadow invert specific easing curves. Cuts or non-monotonic motion require separate treatment.
3. Refresh start.svg at the opening value. Review the still and fallback with scripts disabled. Validation cannot verify truth or visual equivalence. Test both bounds, intermediate values, reset and changes of viewport before use. Preserve the reviewed directory alongside the source and record any changes to assumptions.

### Custom model checklist

Keep the literal declaration `function frame(` in drawing.js and `function sample(` in sample.js. For example use `function frame(value,mobile){…}` and call it from `function sample(value,mobile){…}`. The validator checks those declaration strings even when a differently named helper would work in JavaScript. Keep the question visible in the phone prompt or artwork and verify the starting still with scripts disabled.
