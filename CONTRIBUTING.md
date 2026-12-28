# Tell us how your first attempt went

Open an issue where available or message [The Opportunity Lab](https://www.instagram.com/the_opportunity_lab/). Include the Studio version, host, what you wanted to explain, where you got stuck and one change that would help. Did you get a playable file? Could you revise it? A short, anonymous example helps. Share only work you have permission to disclose.

For a code change, include a small reproducible case, the expected result and a regression test. Keep changes focused on installation, accessibility, rendering, accuracy or reuse. Please skip new styles in this release. Submit only original contributions you can license under MIT. Report sensitive issues privately without sharing secrets.

## Local checks

Run these in a clean checkout with the example dependencies and python-pptx. Choose unused filenames.

```sh
python3 v10-integration/integration.py regression report.json --timeout 180
python3 v10-integration/smoke.py smoke.json
```

The next priorities are verifying imports with users on different hosts, fixing first-run problems and improving the handoff when a host cannot render.

## 1.2 RC2 checks

Use a new directory for the audio test. Run `python3 v10-integration/documentary_smoke.py audio-check` and `python3 scripts/test_documentary.py`. The latter is already included in the six-suite regression command. Count it only once. The historical 1.2 RC2 count was 318. For this revision use the actual suite totals and record failures, skips and timeouts separately. Inspect the returned result and run package-check against the actual ZIP. Check host import separately. Document missing prerequisites, creative defects and when a human actually listened.

## Release installation test

From a clean checkout run `python3 scripts/check_install.py`. In an empty temporary project use the official Skills CLI to install the checkout and compare every file. Use an absolute source path for AES_ROOT.

```sh
DISABLE_TELEMETRY=1 npx skills add "$AES_ROOT" -a codex --skill animated-explainer-studio -y
python3 "$AES_ROOT/scripts/check_install.py" .agents/skills/animated-explainer-studio
```

Repeat with the public GitHub source after publication. Run the README example and persistence tests in the installed copy. Refresh the official ZIP, checksums, agent catalogues, evidence and links. Retain prior published ZIPs and dated evidence. Check directory visibility separately from direct discovery.


## Candidate checks

Compare the 16 combinations of prior failure and current visibility, freshness, suitability and authentication. Retain the independent local candidate and verify no authorisation is granted. Test open and supplied stories, delegated selection and an inherited missing shot. Only distribute an immutable archive after version, full file inventory, regression, smoke and project-scoped installation checks. Refresh both public catalogues, website, release and discovery records together upon promotion.
