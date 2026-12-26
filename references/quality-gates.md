# Mandatory quality gates — v0.4
Status vocabulary: PASS (actual evidence), FAIL (known defect), UNVERIFIED (no access or incomplete evidence), N/A (not applicable, reason required). Do not represent a file as ready for publication with known blocking defects or missing mandatory review. A draft may be delivered with explicit limitations; human approval of artistic quality is not a waiver of factual accuracy or rights.

| Gate | Requirement | Evidence |
|---|---|---|
| Q01 Source truth | All material claims, units, uncertainty, source scope accurate; no invented evidence | claim ledger + source checks |
| Q02 Art direction | Recognisable semantic identities, coherent illustration family, actual visual meaning, not repeated slides/cards | casting register + reviewed style frames |
| Q03 Geographic fidelity | Real data and marker projection, actual landmark reference or clearly conceptual alternative, appropriate attribution | map source + coordinates + review; N/A for no map |
| Q04 Layout | Every required label, text and protected subject inside safe region and intended container; no unintended clipping or occlusion | resolved per-frame bounds when available; inspect encoded frames; explicit intentional exceptions |
| Q05 Continuity | Motion advances meaning; orientation follows travel; no unintended persistence, abrupt unmotivated joins or misleading path states | transition/trajectory inspection + playback if available |
| Q06 Sound | Speech preserved, intelligible, no clipped ending, cues match intended meaning, permitted audio | cue sheet + measured peaks/levels + listening when available |
| Q07 Media integrity | Actual deliverable, expected resolution/rate/count/duration, required audio, full error-free decode | script report or native equivalent |
| Q08 Creative intent | Audience can follow story, contrast and payoff; not just animated slides | human evaluation + actual render evidence |
| Q09 Rights and privacy | Asset provenance and consent; no unauthorised third-party transmission or publication | manifest and release status |

| Q10 Narration acquisition | Intended human voice obtained and cue timing established before full render; explicit exception only for agreed non-human/silent or provisional test cut | recording reference, timing source and cue sheet, timeline-lock record or explicit exception |
| Q11 Capability/deliverable | Actual host supports promised production or clearly scoped alternative; complete agreed film not substituted with a shot; authorised costs and transfers | capability probe, shot ledger, output contract and verified deliverable |
| Q12 Directorial/audience review | Film serves communicative intent, narrative experience and agreed treatment; audience outcomes not asserted without evidence | actual motion review, deviations, human feedback and limitations |

Q10 is N/A only for a genuinely non-human-narrated assignment with recorded reason; an explicitly requested provisional cut is not a final narrated release. Q11 fails for a short clip misrepresented as a full explainer; honest blueprint remains incomplete for a film request. Q12 can remain UNVERIFIED for drafts awaiting human review; publication requires actual required review. Human audience responses are not technical measurements and cannot waive factual/rights gates.

## Enforceable layout practice
Reserve 5% canvas margins by default (adapt if approved). Use resolved ink bounds measured by actual font/layout renderer, including outline; include line spacing and text block extents. For essential objects check after crop, camera, depth and parent transformations. A container must contain its assigned text with padding. Test collisions between unrelated text and protected subjects, text and occluding artwork, and overlapping text. Use conservative AABBs or a more precise mask method. For intentional overlays, define explicit pair and reason, frame range and readable treatment; do not permit blanket overlap. Offscreen staging objects may be unprotected only when not essential to current action. Sample actual encoded output to catch instrumentation errors and defects bounds cannot see. Never mark all-frame checked unless all expected frame indices and declarations were actually emitted and inspected. Make fixes before final encode, then recheck encoded media.

## Geographic gate example
A real coastline with projected city coordinates is acceptable; hand-drawn random land masses presented as a map are not. Verify both endpoints, map scale/extent and path orientation. During transit local illustrations are absent unless a purposeful inset clearly independent of geography. If map source unavailable use a labelled conceptual comparison, not fictional cartography. This is a hard factual gate, not a style preference.

## Rejection protocol
When a preview is fundamentally wrong (style, geometry or narrative), restart from source and approved requirements rather than patching the defective composition. Do not recycle a rejected visual treatment simply because it rendered. Keep originals and compare revisions. Record scope of human approval. A good score in another domain cannot prove generalisation.


## Q13 — Comparative style selection
PASS: actual comparable rendered alternatives, recorded selection or explicit delegation, and approved visual standard; alternatively an explicitly approved existing style for this brief. UNVERIFIED: unavailable rendering or pending decision. FAIL: full production bypasses selection without specific delegation or prior approval, or materially departs from approved style. No full production while unresolved. See `references/style-selection.md`.


## v0.5 interpretation (same 13 gates)
Q02/Q13 require comparable environmental and explanatory frames where both are relevant, style-bible evidence and renewed approval for material deviations. Q05 includes focus, lighting, spatial continuity and semantic motion review; Q08/Q12 assess whether these improve audience attention, comprehension and resonance. Sampled images cannot establish motion or rhythm; actual human responses are needed for engagement. Record library component versions and shot-level technique tests. No new gate replaces existing hard stops.

## 1.2 clarification for Q06 and Q07

Record scene changes or a reason to sustain, plus planned silence. Require timing and decode evidence for the local materials used. Distinguish structural legacy checks, strict preflight, final mix measurements and actual listening. A successful duration check alone says nothing about repetition, emotional fit, speech intelligibility or synchronisation at a cut. Keep human listening unverified until it occurs. Apply [Q14](../convergence/visual-first.md) to the muted cut.
