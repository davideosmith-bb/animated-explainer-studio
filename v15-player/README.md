# Watch and explore

Ask the author which decisions need a closer look. For a brief greeting, keep the single action in v15-scene. For a longer 16:9 film, start with one continuous cut and use named chapters to revisit a question. Link objects only while they are visible. Check the labels, evidence dates and rights. Do not infer object coordinates or claims from a storyboard without looking at the exported frames.

Run from the extracted root using Python 3.11 or later with a new destination.

    python -B v15-player/player.py film.webm chapters.json private.html --title "A closer look" --subtitle "Snapshot date and attribution" --alternate film.mp4 --poster cover.jpg

The local movie can be WebM or MP4. Poster and alternate are optional. Media are embedded for offline viewing. Use short clips and check memory and decoding on the target device. The player does not transcode. A trusted silent visual explanation with equivalent notes is the reference use. Add captions and audio-specific controls separately for narrated material.

Use a UTF-8 JSON array in increasing seconds beginning at zero. For example

    [{"start":0,"title":"A comparison","items":[{"label":"Left bar","at":2,"until":4,"x":30,"y":50,"detail":"The left bar represents the starting value.","source":"Replace this sample","url":"https://example.org/"}]}]

x and y are percentages from the upper left. Use an empty items list for a plain chapter. The optional until value shows the ring during playback from at until that time. Check the entire interval and avoid overlap. At a reviewed still, all items sharing the same time can be selected. Choose a detail to hold its frame. Return restores the original point paused. Resume restores it and plays. Explicit navigation leaves exploration. Online sources open separately and require connectivity. Reloading clears position. No telemetry or account is needed.

Place the file directly in a browser or use a titled responsive iframe on an authorised host that permits scripts, embedded media and external links. Use native video controls and scene notes if scripting is unavailable. Review short screens, focus, source return, fast input and browser policies. Short or zoomed screens can require scrolling to read longer notes. No automatic scrolling. Rebuild the chapter map after any timing, layout or evidence change. Keep the earlier movie, map and output together.

## Upgrade one chapter to an interactive illustration

Keep the movie and its existing map. Add this field inside one chapter with two reviewed items ordered customer then government.

    "explore": {"title":"Who covers the rise?", "invite":"Try the electricity example", "keys":["house","government"]}

Run the earlier command with --scene v15-player/relief.html and a new destination. Each key corresponds to one item. Choose a valid still at an absolute time within the chapter. The button opens the model from anywhere, including before playback. The pictured rings and equivalent labelled buttons open the appropriate detail within the chapter. The original film remains a conventional deliverable. To recover plain playback use the previous map without explore and omit --scene.

This example is a historical proposal, not a bill calculator. Half of a hypothetical increase above the March 2026 fuel adjustment goes to each party. June or December observations do not prove implementation of the proposal. The author controls the factual context and links in the map. Keep them consistent with the model, dates, source notes and video on every revision. The example computes in whole BBD with half-dollar results. Changing its calculation requires a fresh review of the claims.

Supply only trusted self-contained HTML, CSS and JS. Scope selectors, avoid global collisions and avoid network calls. The fragment runs in the same document. Define window.aesShow(key) to display a selection without emitting a new action, and call window.aesSelect(key) when a viewer selects an object. Keep its underlying state intact on switches. Expose all essential facts in the map for the static notes. The packer checks structure, not behaviour, factual accuracy or code safety. No browser storage or analytics are required.

Return restores the exact film position paused. Resume film continues from there. Sources open in a separate tab. The original tab must stay open. A full reload or a discarded tab clears the state. Short displays and high zoom may require accessible reflow. Verify portrait, landscape, keyboard and touch with final artwork. Keep earlier versions until playback and handover have been confirmed.
