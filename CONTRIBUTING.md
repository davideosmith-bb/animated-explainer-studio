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
