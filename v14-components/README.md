# AES v1.4 optional component adapter · 1.4.0

Ask AES “Take the comparison and diagnosis from my portal film. Give me one slide clip, a closing illustration and an offline article version.” Give the agent your editable project. Retain the original. Review the first and last frames silently with the intended audience. A cut can preserve the drawing while losing the premise.

Use the host and workflow already suitable for the production. Existing project formats remain supported. No mandatory two-agent process.

## Choose the route

* Existing portable v0.6 production with beats and explicit outputs or canonical variants — extract one output, rebase its cue starts, keep local keyframes and copy the approved referenced assets. Keep audio projects in their original workflow until narration, cues and music can be recut. Review boundary fades, orphan references, noncontiguous cuts and final state manually.
* Editable web artwork — use a reviewed HTML template with an ordered scene list. The same SVG frame function supplies browser-native animation and optional silent raster capture. This route needs a template suited to the story. It does not automatically reinterpret legacy art.
* Only a finished movie — request source where available. A manual time cut remains flattened. A video player in an article is a distinct delivery route. Never imply that object editing or native artwork was recovered.

## Run from the development skill root

Use Python 3.11+. For the legacy example use the existing renderer environment including jsonschema, Pillow and python-pptx. The new web build needs only standard Python and a local template. Raster export additionally requires Node with sharp already resolvable by Node and FFmpeg with libx264 for MP4. Do not install automatically. Templates are executable code. Review both template and data before use. Rendering runs trusted JavaScript with local process privileges. This is not a sandbox. Retain the existing project approvals, rights, snapshot and dependency checks. Do not run code in unknown packages.

    python -B v14-components/test_components.py
    python -B v14-components/component.py examples/asset-backed-fixture.json /tmp/asset-demo --formats subset --ids trace --variant deck
    python -B scripts/portable_production.py render /tmp/asset-demo/subset.json --out /tmp/asset-demo/render
    python -B v14-components/component.py v14-components/example/source.json /tmp/fare-demo --formats web poster mp4
    python -B v14-components/loop.py /tmp/fare-demo/video.mp4 /tmp/fare-loop.gif
    python -B v14-components/component.py v14-components/example/source.json /tmp/one-scene --ids fare --formats web

Omit --ids for the full film. With a suitable multi-scene template, use --ids compare isolate for two named scenes in their original order. To revise, copy source and template to a new version, change one title and repeat the same selection into a new directory. Rebuild any deck that embeds the changed media. Compare build.json hashes and inspect the new frames. The exporter rebuilds the requested derivative in full. No incremental frame cache or automatic dependency watcher. Staging protects existing results if rendering fails. Use separate directories for concurrent jobs.

## Template agreement

Use UTF-8 source.json with title and scenes. Each row has unique id, positive duration in seconds, title, description and optional fallback. The current short experiment limits selected duration to 120 seconds. Add artist-defined state as needed. If assets are required declare asset_ids per scene and top-level assets with distinct id and relative path. Selected PNG, JPG or WebP assets become data URLs in src. The template must reference these by ID. Keep source records and editable originals separately. Inspect all shared fields and template code for unselected or sensitive information before handoff. Only the explicit scene list and asset inventory are filtered.

Place template.html beside the JSON. For artwork that renders exactly one scene, include the literal marker `<!-- AES:single-scene -->` as in the fare example. Selecting multiple scenes then raises an error. Include __AES_FALLBACK__ in a text node and a single __AES_DATA__ expression in the first plain script. For Node capture, that block must define a deterministic frame(seconds,mobile) returning standalone SVG, without DOM operations or network access. Escape text before injecting into markup. Bind UI actions in later scripts. Keep the terminal drawing meaningful. Default silent capture uses 1280 × 720 at 24 fps and renders the endpoint as the final frame. Width and height scale artwork with containment. Recompose for other shapes. Web layout can use different geometry for small widths. Local font choices and SVG rasterizers affect fidelity.

## Delivery

Open index.html offline or place it beside embed.html and test in the destination intranet. The iframe isolates styles. Match its height to the article width and transcript, check sandbox and inline script restrictions and keep a visible direct link. Offer poster.png or text when animation cannot play. Check keyboard, zoom, touch, motion preferences and no-script operation in actual browsers. The teaching example relies on manual play. The fare example derives a numerical no-script transcript from the same source. It starts on the finished split. Play, pause and replay are deliberate actions. A new reduced-motion preference stops active playback. Expanded transcripts may require scrolling. Raster capture uses the wide artwork with containment even when the target dimensions are narrow.

In a copy of the example, change rider to 4, export again and check the public fund contribution becomes $1.00 on screen and in the text. The optional split_summary names the total and part fields and supplies three labels and a unit. Each value must be between 0 and 9999.99 with at most two decimal places. The part may be zero or the full positive total. The bundled drawing uses dollars. Edit the template if changing currency. Check labels at the actual target size.

Reject ambiguous source files before rendering. The silent route declines declared audio, narration and soundtrack fields. Other custom fields require human review. A stalled local capture times out after 90 seconds for a poster or 600 seconds for a movie. Preserve originals, review the failing template locally, and retry into a new folder. The timeout is a recovery measure and provides no isolation. Never execute untrusted templates.

MP4 is flattened. Use an embedded copy for offline slide shows and test on the presentation machine. Linked media depends on its destination. Google Slides requires a separately accessible video and actual viewer checks. For an optional repeating diagram the GIF helper discards sound, scales to 640 pixels wide and uses 12 fps with palette reduction. Do not use this loop for a conclusion that should remain visible. No alpha channel in this MP4. Author a transparent SVG or PNG for a reviewed background if required. Native editable shapes are available through the earlier deck renderer. These limits survive successful file generation.
