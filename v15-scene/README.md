# Let the viewer start the animation

Ask AES to make a mobile New Year greeting with a lighthouse that wakes the coast when touched. Keep the stage in place and give the same action to keyboard users. Compare a wish lantern and a mechanical clock. Choose the emotional direction before polishing the artwork.

## Create a private copy

From the extracted studio root with Python 3.11 or later, use a fresh file name each time.

    python -B v15-scene/build.py island Coast.html
    python -B v15-scene/build.py lantern Wish.html --sender "David"
    python -B v15-scene/build.py clock Time.html
    python -BS v15-scene/test_scene.py

Open the HTML directly in a browser. Tap the lit object or use the matching control. With a keyboard, Tab to the object and press Enter or Space. Reset returns to the invitation. Replay starts the sequence again. Tap the artwork during playback or use Pause and Resume to hold both clocks. Background off controls idle motion separately. Object taps within 300 ms of activation are guarded. Reduced motion goes straight to the greeting. The basic message remains available without scripting.

## Personalisation

Select Add a name to preview a sender. Apply locally or save an HTML copy. Choose up to 28 letters, numbers or supported punctuation. A saved file includes the sender as text. Avoid sensitive information. Mobile attachment previews may require opening in a full browser. Check the saved copy before sending. Do not send or publish without permission.

On an approved HTTP or HTTPS page, the editor previews the current origin and path with a #from= fragment, drops the query string, and offers explicit copying or sharing if available. Use a stable page that does not need query parameters. A local file has no transferable web address. An invalid, duplicate or missing fragment uses an unsigned greeting unless a default name was compiled into the file. Browser and OS support varies. No tracking, remote requests, accounts or background transmission.

## Reuse and limits

Copy stories.json editorial values into a small JSON object containing only changed title, prompt, message or duration fields. For example, save {"message":"Wishing you light and laughter in 2027."} as wish.json and append --copy wish.json to the build command. Duration is 500–20000 milliseconds. Review long text and translations on a small viewport.

The three drawings are local trusted JavaScript. Each draw(ctx,w,h,t,p) paints in logical CSS pixels. Ambient time t is in seconds. The trigger clock p runs from zero to one. Return {x,y,r} each frame so the native button follows the object. To adapt a new subject, fork a drawing and its copy in a private source tree. Review the artwork, action label, timing, final meaning and fallback together. The controller exports mountScene with canvas, button, draw, duration and onState. It reports idle, running, complete or error and returns replay, reset, pauseAmbient and destroy. With the optional onToggle callback a second activation can pause and resume. Without it the original repeated-input guard remains. pauseMotion(boolean) holds both clocks. seek(seconds) changes action time. State lives in the current document. Reload starts over.

This build demonstrates a single primary object and a single chain per greeting. See v15-player for timed video exploration. No automatic reconstruction from a movie. Verify real phone operation, keyboard focus, normal and reduced motion, high zoom, offline opening and return after rotation. Keep a previous package and generated copy for rollback.
