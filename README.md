# Animated Explainer Studio

**The Opportunity Lab · v1.1.0 · Public beta**

Use a capable AI assistant to turn a source, brief or dataset into an animated explanation. Keep the code and assets so you can revise the story later. This skill includes production guidance, example renderers and tools for checking and preserving projects. The host supplies the AI and execution environment.

[Watch the 12-second example](https://animated-explainer-studio.inquisitiveelderberry7.chatgpt.site/shortlist.mp4) · [Get the skill ZIP](https://animated-explainer-studio.inquisitiveelderberry7.chatgpt.site/Animated-Explainer-Studio-v1.1.0.zip) · [Send feedback](https://www.instagram.com/the_opportunity_lab/)

## Start with a working example

Download the skill ZIP from the link above. A GitHub source archive has an extra enclosing directory. Use the skill ZIP for root-level imports.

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

The example needs no account or network. Other workflows depend on host capabilities and may incur usage charges. The optional editable presentation probe uses python-pptx. Host imports are unverified for this beta.

## Bring your own story

> Explain [one change] to [audience] using [source]. In 20 seconds, show why it matters. Propose two visual approaches and wait for my choice. Use [format], keep the source editable and verify every number. Use only material I have authorised.

See the [style catalogue](visual-style-library/index.json), [motion catalogue](motion-cinematography-library/index.json) and [production guide](SKILL.md). The catalogues include written guidance. Some techniques require custom code. Legacy version labels inside component guides describe earlier milestones. Historical evidence and private reference boards are omitted.

## Help improve it

[Report a result](CONTRIBUTING.md), including failed attempts. See [release notes](RELEASE-NOTES.md) and [MIT licence](LICENSE). External software, fonts and linked materials remain subject to their own terms. Review scripts before execution. Keep private data, credentials and unlicensed material out of submissions.
