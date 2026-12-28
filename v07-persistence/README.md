# Creative Studio v0.7 — Integrated persistence
This integrated release retains the accepted RC3 creative policy and adds persistence hardening.

Copy [the project template](templates/project-metadata.json) outside the skill folder. Supply the completed copy with --metadata. Existing project metadata and snapshots remain valid.

## Quick start (Python 3.11+; standard library only)
From this folder:
```
python persistence/studio.py init /path/to/repository
python persistence/studio.py snapshot /path/to/repository /path/to/staged-project CS-001 v001 --metadata /path/to/metadata.json
python persistence/studio.py verify /path/to/repository/Projects/CS-001/v001
python persistence/studio.py restore /path/to/repository/Projects/CS-001/v001 /path/to/new-workspace
python persistence/studio.py catalogue /path/to/repository
python -m unittest discover -s tests -v
```
Use `--max-part-bytes 6500000` only if the host's tested limit requires it. Zero (default) means whole-file storage. Snapshot and restoration use a new directory, verify contents and then rename locally. The manifest records logical paths, file roles, size, SHA-256 and physical locations. Chunk filenames are content-addressed within each snapshot; hashes and sequence order are verified. The commit marker hashes the manifest. This is integrity checking, not a cryptographic signature or authorization mechanism.

## Project staging
Prepare Brief/, Source/, Assets/, Audio/, Configuration/, Deliverables/, Documentation/, QA/, README.md and HANDOFF.md as appropriate. Only README, HANDOFF and a declared entrypoint are mechanically required; additional completeness requires human/agent review. Metadata template is supplied. The staging directory must be outside the repository. Keep metadata outside staging or include it intentionally. Record source rights, fonts/licenses and missing resources. Use relative paths and avoid absolute host paths. Prefer the original project entrypoint, not a generic forced rendering engine.

## Storage and interoperability
The CLI operates on normal local directories and synced mounts. For connector-only Drive, prefer bundled transport as described below. Legacy folder transfer remains supported: preserve logical paths, upload the commit marker last, then retrieve and verify. The CLI does not itself authenticate, upload, download, enumerate connector pages or detect connector quotas. A local lock does not guarantee concurrent cloud safety. Use a single writer, unique versions, no destructive changes, and report connector failures. The canonical snapshot is a folder, not necessarily a ZIP; ZIP is a transport option. Never assume a split file plays in Drive.

## Scope
Included: initialization, immutable snapshots, whole/chunk storage, verification, restore, parent version linkage, rebuildable catalogue and operating skill. Deferred: provider-specific adapters, distributed locks, automatic asset discovery and reuse, cross-host complete production QA. No final production readiness claim. The original Stones manifest is a legacy input, not this schema; hydrate its files and stage them with metadata before snapshotting. Do not copy fonts into the distributed overlay.

## RC2 transport and lineage
For connector-only hosts, prefer the following commands (paths are local):
```
python persistence/studio.py bundle /repo/Projects/P/v001 /staging/transport --max-part-bytes 6500000
python persistence/studio.py unbundle /download/transport /hydrated/v001 --expect-manifest-sha256 "$TRUSTED_MANIFEST_SHA256"
python persistence/studio.py restore /hydrated/v001 /work/project
```
Upload bundle parts first, TRANSPORT.json last. Retain an external mapping of names to connector IDs. Retrieve all parts, preserve their exact filenames, then unbundle. A whole ZIP is preferred if supported. No automatic connector API calls or quota discovery are claimed. For a new derivative, retrieve the parent manifest and COMMITTED.json into a receipt directory and pass `--parent-receipt /receipt` with metadata containing `parent_version` and `parent_manifest_sha256` independently recorded from an accepted catalogue or trusted record. This validates identity and commitment, not the parent payload. For full parent verification omit the receipt and hydrate the parent locally. Never treat hashes as authentication. Old snapshots and file-by-file transfer remain supported. No cloud concurrency guarantee. Empty project folders may remain intentionally to prevent a race with another writer; they are ignored by the catalogue.

Final v0.7: CLI unbundle requires `--expect-manifest-sha256` from an independently trusted catalogue or approval record, not TRANSPORT.json. Python API callers must supply `expect_manifest_sha256` for identity-sensitive retrieval; omission retains legacy integrity-only behavior. Catalogue entries expose `parent_verification` (full-local, manifest-only, or null for no recorded mode). Hashes do not establish authenticity if the trusted record is compromised. Synced mounts must not add OS metadata files inside immutable snapshots.
