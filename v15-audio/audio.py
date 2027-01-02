"""Embed a local, optional sound mix in a trusted AES production."""
import argparse
import base64
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
MIME = {'.mp3': 'mpeg', '.wav': 'wav', '.ogg': 'ogg', '.m4a': 'mp4', '.opus': 'ogg', '.webm': 'webm', '.aac': 'aac'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "Duplicate JSON key")
    return dict(pairs)


def prepare(manifest):
    manifest = Path(manifest)
    base = manifest.resolve().parent
    data = json.loads(manifest.read_text(encoding='utf8'), object_pairs_hook=unique)
    require(isinstance(data, dict) and set(data) <= {'bed', 'video', 'cues', 'effects', 'triggers'}, "Invalid mix keys")
    files = {}

    def asset(name):
        require(isinstance(name, str) and name.strip() and ':' not in name and not Path(name).is_absolute(), "Supply a relative audio file")
        path = (base / name).resolve()
        require(base in path.parents and path.is_file(), f"Missing or outside mix folder: {name}")
        require(path.suffix.lower() in MIME and path.stat().st_size, f"Unsupported or empty file: {name}")
        if name not in files:
            files[name] = base64.b64encode(path.read_bytes()).decode('ascii')

    def entry(cue, timed=True, effect=False):
        allowed = {'text', 'src'} | ({'start', 'end'} if timed else set())
        require(isinstance(cue, dict) and set(cue) <= allowed, 'Invalid cue keys')
        if 'src' in cue or effect:
            asset(cue.get('src'))
        if 'text' in cue or not effect:
            require(isinstance(cue.get('text'), str) and cue['text'].strip(), 'Missing caption text')

    for kind in ('cues', 'effects'):
        previous = 0
        require(isinstance(data.setdefault(kind, []), list), f"Expected array for {kind}")
        for cue in data[kind]:
            entry(cue, effect=kind == 'effects')
            start, end = cue.get('start'), cue.get('end')
            require(all(type(t) in (int, float) and math.isfinite(t) for t in (start, end))
                    and previous <= start < end, f"Invalid timing or overlap in {kind}")
            previous = end
    require(isinstance(data.setdefault('triggers', {}), dict), 'Expected trigger map')
    for key, cue in data['triggers'].items():
        require(key.strip(), 'Empty trigger name')
        entry(cue, timed=False)
    if 'bed' in data:
        asset(data['bed'])
    if 'video' in data:
        require(isinstance(data['video'], str) and re.fullmatch(r'(video|#[A-Za-z][\w-]*)', data['video']), 'Use video or #id')
    require(files or data['cues'] or data['triggers'] or data.get('video'), 'Empty mix')
    data['files'] = files
    return data


def inject(html, manifest):
    mix = prepare(manifest)
    marker = '<!--AES_AUDIO-->'
    require(html.count(marker) <= 1 and 'id="aes-audio"' not in html, 'Use one mix per page')
    ui = (ROOT / 'controls.html').read_text(encoding='utf8')
    if marker in html:
        html = html.replace(marker, ui)
        ui = ''
    js = (ROOT / 'audio.js').read_text(encoding='utf8')
    payload = json.dumps(mix, separators=(',', ':')).replace('<', r'\u003c')
    script = ui + '<script>\n' + js.replace('/*AES_MIX*/null', 'JSON.parse(' + json.dumps(payload) + ')') + '\n</script>\n'
    marker = '<!--AES_AUDIO_JS-->'
    if marker in html:
        require(html.count(marker) == 1, 'Use one script marker')
        return html.replace(marker, script)
    offset = html.lower().rfind('</body>')
    if offset < 0:
        offset = html.lower().rfind('</html>')
    if offset < 0:
        offset = len(html)
    return html[:offset] + script + html[offset:]


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('input', 'manifest', 'output'):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    try:
        require(args.output.resolve() not in (args.input.resolve(), args.manifest.resolve()) and args.output.suffix.lower() in ('.html','.htm'), 'Use a separate HTML output')
        args.output.write_text(inject(args.input.read_text(encoding='utf8'), args.manifest), encoding='utf8')
    except (ValueError, OSError) as err:
        p.error(str(err))
