# PB06 — Geographic departure, transit and arrival
Purpose: connect two places with spatial coherence. Sources: C01, C03, M03, E01, S01; PX-CAM, PX-STG, MP06; original editorial case B negative example.

Use where geographic relationship matters; avoid travel effects if a static labelled map communicates the point more clearly. Source map coordinates, projection, location names, landmarks and artwork rights. Use an accurate map rather than generic silhouettes.

**Composition and choreography:** establish regional map and markers; push to origin; reveal independent local architecture and context; retract local material; return to unobstructed overview; travel along route; align asset forward direction to path tangent; settle at destination; reveal local scene only after arrival. Text and landmarks need distinct spatial zones. Keep map labels readable during transit.

**Implementation pattern:** common world coordinates, camera keyframes, separate foreground layers, explicit start/end opacity and scale, path tangent orientation with asset-forward-axis correction, marker layer protection. Use supported camera/depth behavior, not invented physical lenses. At each transition inspect opacity, bounds and orientation; if tangent evaluation is unavailable, inspect sampled frames and correct authored rotation.

**Original example:** City A → City B; origin landmark retracts before flight; aircraft follows a route on a verified regional map; destination landmark appears after arrival. Counterexample: buildings visible throughout transit, backward aircraft or unreadable labels. Acceptance: map/projection verified, all markers legible, aircraft nose follows direction, no persistent architecture in transit, destination only appears after arrival, camera settles. Repair the smallest schedule/rotation/layout defect before replacing the renderer. Render a short sequence first. Not yet a validated executable EMGE recipe.
