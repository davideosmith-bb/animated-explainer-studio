# Renderer-neutral production handoff

The director produces intent, not raw engine commands. The production author translates into a validated supported backend, preserving intent. Separate the creative plan from implementation.

```yaml
shot_id: gate-02
beat: resolution
purpose: show that pilots cannot become routine operations without review
claim_status: proposed
start_state: pilot token approaching review; live service continues
end_state: token waits; possible outcomes visible; no approval asserted
focal_target: review gate
staging: two independent tracks; labels outside paths; one pilot token
camera: stable view through decision; no unmotivated orbit
choreography: [approach, stop, expose outcome routes, hold]
audio_anchor: human review narration; timing must be verified
continuity: retain track coordinates and token identity from prior shot
acceptance: [live path remains continuous, pilot does not pass gate, only standardisation connects to live track]
```

This is an illustrative YAML plan, not an EMGE input schema. The author's job: confirm each property against versioned backend documentation, use supported scene/camera/layer/path/keyframe primitives, validate, preview, check QA, report deviations and secure approval. For unsupported optics, use supported graphic staging or flag the gap; never label a 2D simulation physically accurate 3D. Store reusable components and validated recipes outside the universal skill. Do not mutate EMGE or its schema during creative benchmarking.

## Minimum machine-readable fields
project ID, revision, source IDs, audience, desired action, claim status, beat ID, shot ID, duration/time source, intended response, focal subject, assets and rights, initial/terminal states, camera/framing, motion/visibility, continuity anchor, audio timing status, acceptance criteria, implementation status, evidence links and review status. A single shot may require multiple authored scenes; a rendered video segment may require compositing. Do not assume the backend supports all features.

## v0.1.1: asset identity and clipping contract
Record concept ID, asset ID, semantic role, silhouette/material, motion behaviour, style family and provenance. For each shot, declare protected content, intended crop exceptions and target-profile safe region. Evaluate projected bounds after camera and group transforms; inspect entry, exit, extrema, transition and hold frames. Where a backend lacks automated bounds inspection, use targeted frame sampling and human playback; do not claim a full automated check.

## v0.4 handoff extension
Include communication outcomes and questions, audience expectation/revelation, emotional progression, world/continuity anchor, motif state, exact claim/caveat, artistic treatment, shot-level method and commissioning brief, timing source, actual clip in/out, audio acquisition gate and deliverable contract. Include directorial deviations and unresolved dependencies. A receiving host may execute with different technologies but must retain approved meaning and disclose creative changes. See `templates/commissioning-record.json`.
