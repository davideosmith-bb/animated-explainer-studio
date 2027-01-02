# Optional interactive sound · 1.5.0

Use one editable JSON file beside authorised audio clips. Keep the originals, transcripts, sourcing and permissions in your production folder. For a speech-led film, export the visual track without a pre-existing voice mix. A finished soundtrack inside a video follows master mute and volume where supported. It cannot be separated or ducked by the Voice and Background switches. Check that both video encodings carry the same intended mix. Avoid doubling up on speech.

## Build a private offline copy

From the package root run `python -B v15-audio/audio.py original.html media/mix.json narrated.html`. Add `<!--AES_AUDIO-->` in the HTML where controls and captions belong. The optional `<!--AES_AUDIO_JS-->` marker positions the player script after those controls and before scripts that need the API. By default it is inserted at the end of the body. Use a trusted production template and unique IDs prefixed with aes-. Keep a text alternative in the original HTML for viewers without scripts.

```json
{
  "video": "video",
  "bed": "coast.mp3",
  "cues": [{"start": 0, "end": 5, "text": "Watch the light cross the water.", "src": "opening.mp3"}],
  "effects": [{"start": 1, "end": 3, "text": "[Ship bell]", "src": "bell.wav"}],
  "triggers": {"tower": {"text": "A lens directs the beam.", "src": "lens.mp3"}}
}
```

Every top-level field is optional. Supply at least one useful element. Times in seconds start at zero and exclude the end instant. Keep each lane ordered with no overlaps. A sound effect can overlap a voice. An early end cuts the clip short. Check actual durations during authoring. Narration and triggered explanations need caption text. Omit src for text alone. Include descriptions of important effects. Use local files inside the mix directory. Clips are embedded once per path and decoded into memory on sound activation. Prefer small MP3 or PCM WAV files and check device support. File names and extensions are validated, actual decoding depends on the browser. No speech engine, hosting or live connection is required.

## Connect the clock

Set video to "video" or "#movieId" for automatic tracking. For a scripted animation omit video and call `window.AESAudio?.sync(seconds, playing)` on every frame and immediately after seek, play, pause, restart, visibility or suspension changes. Use the actual production time. A seek starts within a clip. The scheduler realigns drift above 160 ms on a clock update. This threshold is not a measured guarantee. The bed loops at 38% and ducks to 10% during timed speech. Start with balanced source levels and listen for clipping.

Pause the host first, then call `window.AESAudio?.trigger('tower')` for supplementary narration. Another trigger replaces it. Use `.stop()` on close or scene changes, then restore the host clock. The window event `aes-audio-ended` carries the trigger key in detail after natural audio completion. Text-only, muted or unavailable clips need an explicit dismissal. While muted, triggering displays text with captions on. Enabling audio can start that pending clip. Re-enabling a silenced trigger restarts it. Voice and Background control only added stems. Use `.enable()` only from an explicit viewer request for sound. The default is muted with captions visible.

## Acceptance

Run `python -B v15-audio/test_audio.py`. For playback use an offline copy, first muted, then with Sound on. Verify caption wording, levels and intelligibility, seeking mid-word, late sound activation, rapid chapter changes, scene interruption and restore, replay, keyboard and touch operation, and a deliberately corrupt clip. Test multiple engines and phones. Inspect `AESAudio.state()` for active routing and context. A running graph alone cannot establish perceived loudness, synchronisation or accessibility. Browsers may block audio without a gesture or reserve media volume for device controls. If playback fails retain captions, controls and a readable explanation. The injector adds no requests and does not remove connections already present in the source.
