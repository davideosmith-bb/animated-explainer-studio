# Optional capabilities

Before proposing an external shot, briefly explain the creative gap in the existing shot plan. What can a viewer see, understand or feel with this route that the best feasible local approach misses? Consider footage, reusable rigs, hand animation, procedural movement and tools already on the host. Use a small local study when it would settle a real uncertainty. If the local result serves the brief, use it unless another route offers a clear benefit or the user specifically requests a comparison.

Match the scale of motion to the brief. A street coming alive may need several related actions with different rhythms. A single gesture may need a clear view of one action and its response. Inspecting evidence may need only a closer view. A small moving area does not prove a convincing result. When a take exceeds its brief, compare the whole scene and a selective edit if useful. Judge each against its actual purpose and seek approval before changing that purpose.

Animating a real photograph beyond camera movement or directing a person’s weight shift, a handoff or an animal’s gait may justify a generated insert. Check source detail, identity, permission, anatomy, contact, occlusion, timing and drift. A rig or authentic recording may work better. Balance the expected gain with editability, time, cost, privacy and the consequences of invented action. A connected model or spare credits establish no quality advantage. Keep alternatives recoverable and state what a fallback would lose.

Trace the whole limb from the torso through each joint to the point of contact at rest, first contact, full reach and release. Watch the transitions at normal speed. Check the shoulder or hip attachment even when the grip or foot placement looks right. Judge deliberate stylisation against the intended effect.

At brief intake and when changing host, account, scope or material settings, use host-visible tools to enumerate relevant operations. Start from the creative requirement, intended viewer, assets, timing and selected deliverables. Inspect native reasoning, research, asset sources, image creation/editing, I2V/T2V, speech, sound and music, editing, export and inspection. Consider MCP tools, plugins, local 3D, browser scenes, procedural graphics and existing work. Consult only authorised metadata. Do not invoke generation, disclose inputs, install, or assume subscriptions during discovery. If the host cannot enumerate tools, mark unknown. Verify local paths with v10 preflight and route as before.

If an expected Model Context Protocol (MCP) operation is missing, refresh the host’s tool list and search by capability as well as provider. Recheck after a connection or account change. Distinguish an exposed operation from verified access. If evidence is still missing, report what is unknown and offer a local alternative. Never request credentials in chat or submit a job to test discovery.

Optional helper: run python v10-integration/options.py for PATH hints, or pass one private JSON file for advice. Never feed it secrets. Treat the resulting options as hypotheses, never permissions. Example using simulated inputs:

    {"task":{"operation":"still-to-shot","session":"example","external":false,"spend":false},
     "options":[{"id":"local-01","operation":"still-to-shot","session":"example","available":true,
     "evidence":"simulation only","authenticated":true,"external":false,"cost":0,
     "output":true,"fit":true,"tested":true}]}

Mint a new session per discovery. Use an independent ID per route including account, model and settings. Record evidence origin, time and scope in the private brief. Set fit only after reviewing source shape, achievable duration and framing, quality, continuity, rights, privacy and export. For local work authenticated means access confirmed. Output means retrieval supported, then recheck actual bytes. Use failure=true on failure. Cost and balance must share one unit (add unit and balance for paid options). Unknown stays unknown. Classify unusable operations as unavailable, unsuitable, unknown, awaiting authorisation or requiring expenditure. A usable local suggestion requires fresh independent verification. External and paid routes always require independent review. Never infer consent from this record.

Rank matching options by contribution to the shot, editability, quality risk, time, cost, exposure and resource use. Present meaningful differences, including an agreed local path. Honour explicit refusals and verified prior scoped permission. Before sending anything identify destination, material and digest, processing and retention, rights, expected result and alternatives. Obtain specific permission including upload even if quotation requires hosting. Separately verify current model, duration, aspect, quote, units, balance, maximum total and retry count before generation. Bind owner approval to those exact inputs and purpose. A combined decision may cover both gates. Recheck if terms change. No autonomous substitutions, replenishment or chargeable retries. Reconcile uncertain tasks by ID, never resubmit blindly. Save and inspect the authorised returned bytes promptly. If unavailable, preserve originals and use agreed fallback or hand off. No program here authenticates decisions, transfers assets or spends credits.

## Preserve a pending job

Keep the original provider ID and receipt in the authorised private project record. Never put credentials, raw provider IDs, customer details or temporary URLs into the helper. Use an opaque local alias linked to that record. The following simulated timeout adds fields to the affected option or paid request.

    {"failure":true, "prior_submission":true, "job_alias":"K19",
     "job_status":"unknown", "charge_status":"unknown"}

Carry these fields forward on every probe, even when access disappears. For a missing route keep its option with `available:false`. The helpers are stateless. A missing record cannot be recovered from the host inventory. Keep unaffected alternatives on separate options. A verified, agreed local route may continue while remote work is on hold.

- Use one to six uppercase letters, an optional hyphen and one to eight digits for the alias. Invalid aliases return null. The helper never echoes a raw job ID.
- Record job status as pending, failed, cancelled, completed or unknown. Record charge status independently as pending, charged, not_charged, refunded or unknown. A missing response does not establish a failed job or a zero charge.
- A failure flag, possible prior submission or job metadata keeps a separate `prior_job` warning alongside current access advice. The paid check also holds a conflicting request. Advice cannot authorise or execute anything.

Use authorised read-only status and billing evidence to reconcile the original job. If access is lost, preserve the warning and report any open questions. Check for existing usable output before considering a replacement. Keep the receipt and outcome in the private handoff. Only assess a genuinely new request after resolving the old one and rechecking scope, permissions, cost and rights. Never clear a hold by simply omitting fields.

## Optional local verification

Use the existing integration preflight once through `python v10-integration/review.py --discover WORKSPACE` to record PATH hints and real local probes. The host separately inspects its native tools and connected operations. A shell cannot infer account entitlements. Do not run probes outside an authorised workspace. Follow the existing delivery and route steps for a final deliverable.

For an advisory options file as above, give each local option a requires list of existing preflight keys. For example, a procedural documentary insert may need ["local-files","procedural-video","raster-graphics"]. Use `python v10-integration/review.py --match OPTIONS.json` to check proposed local building blocks again. Missing, unsupported or failed keys do not qualify. Even an exact match does not prove creative suitability, storage, transfers or production-scale success.

Use `python v10-integration/review.py --review REQUEST.json LIMITS.json` to compare a single external, paid submission to separately established limits. This optional cross-check deliberately cannot authorise execution. A hold exits 2. Every apparent match still requires independent verification of the owner's decision and current host evidence. Never convert a self-authored example, copied record or untrusted input into consent. For a free external service, follow the ordinary transfer and processing review without the paid submission helper.

Both records need the exact session, provider, account_alias, model, operation, purpose, unit, source_sha256 and settings_sha256. Hash the complete approved request settings including prompt, format and destination from the same stable UTF-8 representation, omitting secrets and temporary links. Pin all approved input bytes through a manifest when there are multiple files. A change requires reassessment. The REQUEST adds authenticated, terms_checked, rights_checked, output_supported, quote_confirmed (booleans), quote_expiry (timezone-aware ISO time), cost, balance and prior_submission. LIMITS adds transfer, processing, spend (separate booleans), ceiling and decision_expiry. Use current verified monetary or credit units consistently. Never invent expiry or permission to satisfy the helper. Use human revalidation when the evidence does not support automation. Verify that a prior job has not been submitted. Never automatically resubmit.


The match report retains proposed_local only as an audit trail. A failed required local check overrides an initial usable suggestion and marks it unavailable. Missing, unverified or unsupported proof yields unknown. Only a route appearing in local_probe_matches with state usable has passed its declared building-block checks. Always inspect representative output before production.
