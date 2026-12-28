"""Check a clean AES installation against the source tree. No network or telemetry."""
import hashlib, json, re, sys
from pathlib import Path

def inventory(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file() and not set(p.relative_to(root).parts).intersection({'.git','__pycache__'})}

def check(root):
    manifest=json.loads((root/'manifest.json').read_text())
    version=manifest['version']
    entry=(root/'SKILL.md').read_text()
    if not re.search(r"(?m)^  version: '"+re.escape(version)+"'$",entry) or manifest['components'][0]['version']!=version:
        raise ValueError('Inconsistent release version')
    template='v07-persistence/templates/project-metadata.json'
    if template not in entry or not json.loads((root/template).read_text())['title']:
        raise ValueError('Missing project template or reference')
    files=inventory(root)
    for ref in re.findall(r"(?<![\w/-])(?:[\w.-]+/)+[\w.-]+[.]md\b", entry):
        if ref not in files:
            raise ValueError("Missing guidance file: " + ref)
    if any(Path(f).name=='metadata.json' for f in files):
        raise ValueError('The Skills CLI filters metadata.json')
    return files

if __name__=='__main__':
    source=Path(__file__).resolve().parents[1]
    expected=check(source)
    if len(sys.argv)>1:
        actual=check(Path(sys.argv[1]))
        diff=sorted(k for k in set(expected)|set(actual) if expected.get(k)!=actual.get(k))
        if diff: raise SystemExit('Installation differs: '+', '.join(diff))
    print('Verified',len(expected),'files')
