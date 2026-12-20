# v0.9.0 — Delivery intent, portable handoff and collaboration

Additive host-internal tooling; v0.6 creative policy, v0.7 persistence and v0.8 reuse/governance are unchanged. Use the best verified native, connected or code renderer for the brief. No mandatory renderer, software installation, new service, cloud API, credentials or infrastructure. Never confuse a detected tool with a verified capability. No new resource or brand approval.

## 1. Select deliverables before producing them

If the brief already specifies the deliverables, record them without asking again. Otherwise ask a concise, use-oriented question, e.g. "Where will you use this: a presentation, landscape video, vertical short/reel, or social feed graphic/video? Select any that you need now." Explain alternatives only where relevant. For an ambiguous feed, distinguish square (1:1) and tall feed (4:5), and static vs motion; the user need not know aspect ratios. The nine built-in profiles are examples with ordinary default dimensions, not current platform acceptance guarantees. Verify destination-specific restrictions when important. Presentation and landscape video are separate artifact types even when their aspect ratio is identical. Merge channels using an identical output instead of rendering duplicate files. Different cuts, languages or audience messages may need separate explicitly commissioned treatments. Support unusual dimensions/artifact types through a documented equivalent native contract; the supplied tool deliberately covers only its nine common profiles and their ratios.

```
python v09-portability/portable.py delivery request.json delivery.json
python v09-portability/portable.py select-spec original-spec.json delivery.json selected-spec.json
# Optional reference path, not mandatory:
python v09-portability/portable.py render-selected original-spec.json delivery.json out --asset-root approved-assets
python v09-portability/portable.py check-outputs delivery.json inventory.json --media-root /stage
```

A request with no selections returns a selection-required record and renders nothing. A channel hint never automatically commissions all corresponding layouts. Selection filters optional reference outputs/variants *before* compilation and rendering, without mutating the source. For custom/native engines dispatch only the explicitly selected outputs, not an all-format command; construct only necessary compositions and QA. Record actual render calls, outputs, failures and resource use. The CLI checks inventory declarations and measures actual file dimensions with ffprobe, Pillow or python-pptx; missing readers fail closed. PPTX measures actual slide EMU dimensions and aspect ratio rather than pixels. These checks do not replace full playback, media/layout/creative and accessibility QA. The lower-level verify_output_inventory Python function checks declarations only. Multiple PNGs for one graphics set are allowed. If a selected output is unavailable disclose the blocker, preserve work and issue an executable handoff; do not silently substitute an unrequested profile. Necessary representative style tests/previews are not new final outputs; keep them clearly labelled and separate. All prior style and narration gates still apply.

Preserve editable source and approved resources by default under the user's authorised storage policy, with explicit opt-out supported for one-off productions. No generation of unused compositions, masters or QA solely for future repurposing. Unselected formats are not failed outputs. Generate later only upon request using v0.8 deferred derivative planning and v0.7 version lineage. Do not delete earlier deliverables when creating derivatives. Old benchmark assignments that explicitly request all four formats remain legitimate; their tests are not a production default.

## 2. Host capability negotiation

```
python v09-portability/portable.py probe /approved/local/staging
```

The probe measures filesystem write/read/rename, exclusive local directory creation and a short FFmpeg encode/decode metadata check when available; lists detected optional modules. It does not measure connector, native image/video, GPU, synced-folder or distributed-lock functionality. Probe those separately using authorised minimal non-sensitive fixtures. Record host, model, platform, Python/runtime, file read/write/export limits, available creative paths, actual results and blockers. Use reference backend only where suited. No external requests or installs by the probe. Compare the final asset with QA evidence rather than equating byte-identical rendering with creative quality. Cross-host codec/library differences can yield valid nonidentical masters; measure full-frame comparisons and audio/duration/layout, report exact vs perceptual equivalence separately.

## 3. Storage interoperability (same canonical representation)

```
python v09-portability/portable.py export /repo/Projects/P/v001 /stage/bundle TRUSTED_MANIFEST_SHA --max-part-bytes 6500000
python v09-portability/portable.py import /received/bundle /new-repo/Projects/P/v001 TRUSTED_MANIFEST_SHA
```

Both use v0.7's complete snapshot and transport format, including independent expected manifest hash. Export verifies the source first. Copy a bundle by approved connector, synced folder, network share, removable media or local storage; re-import in a clean workspace and verify the entire tree. A synced folder is not automatically coherent, and local tests do not prove provider interoperability. Prefer whole bundles where the tested upload AND download limits allow; otherwise chunk below the smaller limit. Upload parts first and transport marker last. Record actual provider IDs separately; do not trust a self-describing transport record as its own identity. Maintain independent trusted hashes. No claim that the helper itself connects to Google Drive, OneDrive, Dropbox, SharePoint, NAS or an external service. No actual delta transport; complete self-contained archives remain canonical.

## 4. Cross-host work orders and completion receipts

For one project, a designated coordinator serialises assignments to prevent two cloud writers changing the same version. Use separate staging and immutable version IDs. On cloud connectors, do not assume exclusive directory creation, filesystem locks or sync state prevent concurrent edits. The coordinator explicitly hands off the next version only after verification of the preceding completion. Separate projects can be worked on in parallel, with distinct authorised staging/targets. Never silently overwrite an existing version, create a conflicting version under the same ID, or claim cloud transaction support.

```
python v09-portability/portable.py handoff /repo/Projects/P/v001 delivery.json task-001 ChatGPT Claude 'adapt selected output' TRUSTED_SOURCE_SHA assignment.json --reserved-version v002 --completion-repo /coordinator/repo
# Coordinator independently records assignment file SHA-256 and gives receiver that hash.
python v09-portability/portable.py verify-handoff assignment.json TRUSTED_ASSIGNMENT_SHA /received/Projects/P/v001
# Receiver verifies source, plans and approvals separately, creates a NEW snapshot and verifies it.
python v09-portability/portable.py complete assignment.json TRUSTED_ASSIGNMENT_SHA /received/Projects/P/v001 /repo/Projects/P/v002 TRUSTED_CHILD_SHA inventory.json qa-summary.json completion.json --completion-repo /coordinator/repo
```

Completion checks exact work-order identity, reserved child version, source and child integrity, direct lineage, selected inventory, actual media geometry, and all new/changed deliverables. All prior deliverables must remain unless explicitly retired with repeated --retire PATH options in the original handoff. The receipt reports removed deliverables and before/after hashes of all non-deliverable changes. A coordinator creates an exclusive local reservation record per project/version, then a single completion record per task in Exchange/Completions; the coordinator must protect and use one authoritative local registry, not each worker’s own copy. CLI output is a copy; the canonical receipt is authoritative if copying fails. A reservation failure leaves the draft work-order file, which must not be dispatched. An interrupted registry entry fails closed pending authorised incident recovery. RC1 handoffs/receipts remain historical evidence; reissue old work orders under schema /2 before new completion. The receipt does not fully decode media, certify creative QA assertions, authenticate human identity, automatically execute received code, or approve resources. Inspect untrusted source before any execution; use appropriate sandbox and permissions. The receiver's task does not grant publication, payment, or approval authority. Store exchange records outside snapshots, under authorised permissions; write once, use unique names; independently verify their hashes. An interrupted record is invalid until verified; do not overwrite it. A completion receipt is evidence, not acceptance; coordinator reviews and records the decision separately.

## 5. Local coordination and provider permissions

```
python v09-portability/portable.py local-lock /local/repo P actor task-001
# Keep returned token privately in this trusted local workspace; do not upload the token.
python v09-portability/portable.py local-unlock /local/repo P TOKEN
```

Local advisory lock uses exclusive mkdir, records owner, a SHA-256 hash of a private random release token, host, PID and boot identifier where available; refuses competing claims and wrong tokens. `local-lock-status /local/repo P` reports advisory PID/boot status, not definitive liveness (PID reuse, CLI process exit, OS limitations). Never automatically expire or recover a lock based on this alone. Existing v0.7 snapshot locks remain independent. These helpers require cooperating trusted local participants and are not security controls, cloud leases, or distributed locks. No automatic expiry or stale-lock deletion; after a crash an authorised operator must verify the writer is no longer active before manually recovering the lock, retaining incident evidence. Never apply this mechanism to a synced mount as if it guaranteed distributed exclusion. Until real provider locking and fencing are tested, require coordinator-mediated sequential writes. Keep shared repository, private scopes and approval ledger in storage protected by actual access controls, not merely by directory names or application-level filters. The approver supplies the latest ledger SHA and trusted minimum sequence independently. No approval by AI authors. No production reuse before actual approval. Real identity/permissions and rollback checkpoint protection must be verified with authorised test accounts in v0.9 acceptance; don't simulate them and call them verified.

See TEAM-DEPLOYMENT.md for the institutional boundary and RC1-ACCEPTANCE.md for independent acceptance. Local fixture validation does not establish remote multi-host operation. Remaining goals: actual host/OS matrix, true provider permissions and controlled concurrency/fencing; optional delta transport if safely justified; final creative benchmark and human review at v1.0.
