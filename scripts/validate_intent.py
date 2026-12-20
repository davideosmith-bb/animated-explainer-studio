"""Optional host-internal intent validator. Does not select or constrain a renderer."""
import json, sys
from pathlib import Path

def validate(data):
    import jsonschema
    schema = json.loads((Path(__file__).resolve().parent.parent/'convergence/intent.schema.json').read_text())
    jsonschema.validate(data, schema)
    def unique(items):
        ids=[x['id'] for x in items]
        if len(set(ids)) != len(ids): raise ValueError('Duplicate IDs')
        return ids
    beats=unique(data['beats']); unique(data['outputs'])
    for output in data['outputs']:
        unique(output['shots']); seen=[]
        for shot in output['shots']:
            for beat in shot['beats']:
                if beat not in beats: raise ValueError('Unknown beat: '+beat)
                if beat not in seen: seen.append(beat)
        if seen != beats: raise ValueError('Missing or reordered narrative beats: '+output['id'])
    return True

if __name__=='__main__':
    try:
        validate(json.loads(Path(sys.argv[1]).read_text())); print('PASS: intent mapping only; no media or creative validation')
    except Exception as exc:
        print('FAIL:',exc,file=sys.stderr); sys.exit(1)
