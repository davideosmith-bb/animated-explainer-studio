# Lightweight validation utilities (optional, renderer-neutral)
These are local, inspectable Python scripts, not a rendering engine. Run from the extracted skill directory. Python 3.11+ recommended. `check_layout.py` uses only the standard library; `check_media.py` requires installed FFmpeg and ffprobe. Exit 0 = pass, exit 2 = failed/invalid/unavailable. The scripts do not fetch network resources or send data externally. Use equivalent native checks if needed, report missing evidence. Do not execute untrusted third-party asset code or install dependencies without permission.

## Layout log contract
The renderer (not a post-hoc guessed report) must emit one JSON object per line. First line is a header, then one record per output frame with contiguous zero-based frame indices. Coordinates are pixels in final output space, after all world/group/camera transforms. Bounds = `[left, top, right, bottom]` of actual visible ink or projected object before clipping; measure text with actual font and wrapping, include stroke. Only explicit `visible:false` omits an inactive object. All visible text must be protected. Use `subject` for protected focal objects, `artwork` and `decoration` for other foreground items, `background` for non-occluding backdrop, `container` for a panel. A container relationship grants an exemption only between child and its actual parent, and checks containment plus padding. Declare visibility schedule for each essential text or object across its intended frame interval (minimum one required). Other protected objects are checked whenever visible. Do not reclassify occluding objects as background to force passing. `clip` is optional rectangular resolved clip; use pixel/mask checks separately for nonrectangular masks. Explicit, scoped pair exceptions require a reason and start/end frames; visually inspect exceptions. Tolerance is 0–1 pixel; margin defaults to 5%. The checker does not see pixel data or infer omitted objects. Conservative AABBs can over-report irregular artwork; resolve or justify, never ignore blindly.

Example header and frame records: `examples/layout-pass.jsonl` and `examples/layout-fail.jsonl`. Run:

```sh
python scripts/self_test.py
python scripts/check_layout.py examples/layout-pass.jsonl --output layout-report.json
python scripts/check_media.py final.mp4 --width 1280 --height 720 --fps 24 --frames 2160 --audio required --output media-report.json
```

The failing sample should exit 2; it includes a mid-motion overflow/collision. In a real film export a record for every frame including transitions. Check actual encoded frames to catch bad logs, hidden text, incorrect colours and glyph issues. Media validation checks declared profile, average fps, decoded frame count, stream duration within documented tolerances and fail-on-error full decode, not exact packet cadence or perceptual sync; stricter cadence checks can be added using backend frame timestamps where necessary. The caller must set expected values from the production plan, not from the final output. If no audio requested, use `--audio absent`.

## Documentary edits and scene audio version 1

Work in a new local project. Copy [the template](../templates/documentary.json) as edit.json beside the media and fill every placeholder. Use only trusted and reviewed local sources. Times are programme seconds. Each list starts at zero, ends at seconds and has consecutive non-overlapping spans. Visual cuts and audio changes may occur at different times. All times and levels must be finite numbers.

```sh
python3 scripts/documentary.py project/edit.json --strict-audio
python3 scripts/documentary.py project/edit.json --extract project/trims --bed project/bed.wav
```

- The shots list accepts title, graphic, map, photo, document and archive. Each requires in, out, type and evidence. Archive needs a nonnegative source offset. For external stills, archive and audible cues supply file, source, creator, date, rights, credit and boolean reviewed set to true only after actual review. Keep more detailed licence and date records with the project. Resolve all placeholders. These checks cannot establish provenance or truth.
- Still images and single document pages use Pillow verification and full raster decode. Use a PNG export for a PDF page or unsupported format. Preserve the original separately. Archive validation uses FFprobe and decodes the selected video interval with FFmpeg. Extraction writes silent FFV1 MKV files with shot indices. Use frame-aligned cuts and independently check variable-rate material. FFmpeg calls time out after 180 seconds per operation.
- Set scene_audio to the string "1". The music list retains its original name. Every entry requires in, out, cue, purpose, change and mode. Choose music, effects, ambience or silence. For silence omit file, offset, gain_db and fades. For a silent film use one silence entry over the whole runtime. No WAV is required.
- For sound, offset defaults to zero seconds, gain_db to 0 (range −96 to 0), fade_in and fade_out to zero seconds. Fades must fit the cue. An unbroken audible cue across multiple shots or adjacent cues with identical mode, file and gain require continuity_reason. Describe the choice and listen for repetition. Legacy cue-only files get structural review with a warning. Strict mode or bed output requires structured cues.
- Optional --bed writes a new 48 kHz, 16-bit stereo WAV by trimming existing material, applying fades and gain, and filling planned silence. One sequential layer only. Keep narration separate. Preserve the sign-off and recheck final peaks and cue timing after mixing. New outputs require unused names. Files already written by an earlier step can remain if a later step fails.
- Example of an intentional quiet interval for a two-second film

```json
{"seconds":2,"scene_audio":"1","shots":[{"in":0,"out":2,"type":"title","evidence":"Original end card"}],"music":[{"in":0,"out":2,"mode":"silence","cue":"Closing hold","purpose":"Read the names","change":"Keep the card silent"}]}
```
