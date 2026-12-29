# Animated Explainer Studio 1.4.0

**The Opportunity Lab · Presentation components and web-native animation**

Use a capable AI assistant to turn a source, brief or dataset into an animated explanation. Keep the code and assets so you can revise the story later. This skill includes production guidance, example renderers and tools for checking and preserving projects. The host supplies the AI and execution environment.

[Watch the 12-second example](https://aes.opportunitylab.co/shortlist.mp4) · [Send feedback](https://www.instagram.com/the_opportunity_lab/)

## Choose a story and a visual treatment

Try an open brief.

> Explain why a smaller increase can still leave a shopper paying more. Offer three ways to tell the story. Explain why each could work, and let me choose the story before showing me visual samples.

Already have an approved script? Supply it directly. For hands-off direction, explicitly delegate both story and visual selection. You can combine ideas or request a revision. Authorisation to spend, transfer assets or publish remains separate.

If a clip is missing, ask the Studio to preserve completed scenes, report outstanding job and charge status, and assess a local substitute. See [creative choices](references/creative-choice.md) and [recovery](references/production-recovery.md).

## Try a component

> Take the second and third scenes of my training film. Keep the comparison and conclusion together. Give me an offline slide clip, a closing still and a phone-friendly animated diagram for the intranet. Preserve my originals and explain how to replace a label.

Use the [component guide](v14-components/README.md) to try the bundled fictional fare example. Keep production code alongside the editable source. Run only reviewed templates. No platform, hosted service or second agent is required. Older projects retain their existing renderers. A saved movie alone cannot supply editable layers.

Extract the release ZIP into a fresh private folder. Verify the checksum against the published release checksum, compare versions in SKILL.md and manifest.json, and run `python3 scripts/check_install.py` from that folder. To roll back, return to the separate prior installation and original project snapshot.

## Install with the Skills CLI

From a project with Node.js and npm, review the source and run

```sh
npx skills add davideosmith-bb/animated-explainer-studio --skill animated-explainer-studio
```

Select your agent and project scope. To inspect the available release without installing, run `npx skills add https://aes.opportunitylab.co --list`. For existing installations, preserve local changes and check `npx skills check` before updating. For ZIP users, extract into a fresh folder. Confirm the version in SKILL.md and manifest.json, then run `python3 scripts/check_install.py` from the skill root.

[Agent guide](https://aes.opportunitylab.co/agents/) · [Current release record](https://aes.opportunitylab.co/skill.json) · [Example data](https://aes.opportunitylab.co/examples.json)

## Use the tools you already have

Try this with a photograph you have permission to use.

> Read SKILL.md. I want viewers to feel the street in this photograph come to life, then see the original again. What can we do with the tools and assets already available? Compare a local treatment with any useful alternative. Keep the original and label imagined movement. Wait for my choice. Do not transfer files or spend credits.

See the [capability review](v10-integration/OPTIONS.md) and [documentary guide](playbooks/13-documentary.md). Access and costs vary by host and account. The optional checks cannot grant permission or run a provider for you.

## Try Living Sketch

Attach the release ZIP in a file-enabled session with code execution. Try this prompt.

> Read SKILL.md. Use Living Sketch for a 12-second silent animation of a Barbadian chattel house at Christmas. I approve coloured ink on cream paper. Let the Christmas lights twinkle at the end. Render a 1280 × 720 MP4 at 24 fps and return the editable source.

[MC-030](motion-cinematography-library/techniques/MC-030.md) guides the drawing strokes, local colouring and optional motion. It works with different illustration styles. The host supplies the drawing and rendering tools.

For a portrait of your own family, pet or home, provide clear photos and identify details to preserve. Have someone familiar with the subject approve the uncoloured sketch before painting. Without photos, expect a generic interpretation. Keep personal references private.

## Start with a working example

Confirm that SKILL.md and manifest.json both identify 1.4.0.

- In a file-enabled ChatGPT or Claude session with code execution, attach the ZIP if allowed. Ask the assistant to unpack it in a fresh workspace and read SKILL.md. For a custom skill importer, follow its folder requirements. If it requires a parent directory, put the contents inside animated-explainer-studio and zip that folder.
- In a coding agent such as Codex or Claude Code, unpack into a new project directory. Open that directory and ask the agent to read SKILL.md. This works as a project brief without a global install.
- For Copilot or another managed environment, confirm that policy permits file access and execution. A knowledge upload alone cannot run Python. If rendering is unavailable, request the editable project and instructions for an authorised renderer.

Try this prompt in a fresh conversation.

> Read SKILL.md and use the included fictional scholarship example. I approve the supplied example treatment for this test. Render examples/scholarships.json with examples/editorial_funnel.py as a silent portrait MP4. Check the final count and duration. Return the video and editable source. If you cannot run it, tell me which capability is missing.

Expect 12 seconds and 12 of 100 applications shortlisted. Change the last count to 18 in a copy, render to a different filename and check both the final label and the bar. Then try a different subject with your own approved data.

## Run the example locally

For developers with Python 3.11+, Pillow, NumPy, FFmpeg with libx264, ffprobe, and DejaVu Sans Bold and Mono Bold fonts available, run from the extracted directory in a fresh workspace.

```sh
python3 examples/editorial_funnel.py examples/scholarships.json shortlist.mp4
ffprobe -v error -show_entries stream=width,height,duration shortlist.mp4
```

The example needs no account or network. Other workflows depend on host capabilities and may incur usage charges. The optional editable presentation probe uses python-pptx. Import and rendering depend on the host. Check the output before sharing.

## Bring your own story

> Explain [one change] to [audience] using [source]. In 20 seconds, show why it matters. Show three comparable visual approaches and wait for my choice. Use [format], keep the source editable and verify every number. Use only material I have authorised.

See the [style catalogue](visual-style-library/index.json), [motion catalogue](motion-cinematography-library/index.json) and [production guide](SKILL.md). The catalogues include written guidance. Some techniques require custom code. Legacy version labels inside component guides describe earlier milestones. Historical evidence and private reference boards are omitted.

## Help improve it

[Report a result](CONTRIBUTING.md), including failed attempts. See [release notes](RELEASE-NOTES.md) and [MIT licence](LICENSE). External software, fonts and linked materials remain subject to their own terms. Review scripts before execution. Keep private data, credentials and unlicensed material out of submissions.

## Test a documentary and its sound

Read [PB13](playbooks/13-documentary.md) and [the edit contract](references/tooling.md). Use actual reviewed local sources. The template contains deliberate placeholders and must fail until completed. A silent film needs no audio file. The optional bed editor cuts, fades and levels existing audio. It does not supply music or narration.

For an offline four-second diagnostic run `python3 v10-integration/documentary_smoke.py new-check`. Expect a moving test pattern, a still at two seconds, two short diagnostic pulses at different levels and a JSON report. Keep this fixture out of audience-facing work. See [contributor checks](CONTRIBUTING.md), [version history](CHANGELOG.md) and [style history](visual-style-library/README.md).
