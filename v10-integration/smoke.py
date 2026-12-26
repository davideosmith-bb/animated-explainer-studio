#!/usr/bin/env python3
"""Local integration fixture, not a cinematic benchmark or cross-host acceptance."""
import argparse, json, subprocess, sys, tempfile, time
from pathlib import Path
from integration import p, digest, dump

RENDER_SOURCE='''import subprocess, sys
from pathlib import Path
profile, destination = sys.argv[1:]
width,height={'landscape':(160,90),'portrait':(90,160)}[profile]
subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'testsrc2=size={width}x{height}:rate=12:duration=1','-c:v','libx264','-pix_fmt','yuv420p',destination],check=True)
'''
def main():
    cli=argparse.ArgumentParser(); cli.add_argument('report'); a=cli.parse_args(); start=time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); repo=root/'repo'; src=root/'source'; src.mkdir(); (src/'Deliverables').mkdir()
        (src/'README.md').write_text('Synthetic one-second procedural integration fixture; no creative quality claim.\n'); (src/'HANDOFF.md').write_text('Run render.py landscape or portrait with output path.\n'); (src/'render.py').write_text(RENDER_SOURCE)
        first=p.delivery({'project_id':'Smoke','selections':[{'profile':'landscape-video','width':160,'height':90}]}); second=p.delivery({'project_id':'Smoke','selections':[{'profile':'vertical-video','width':90,'height':160}]})
        meta=dict(title='Synthetic integration smoke',harness=json.loads((Path(__file__).resolve().parents[1]/'manifest.json').read_text())['version'],host='local fixture',entrypoint='render.py',intent='technical verification only',status='draft',qa={})
        landscape=src/'Deliverables/landscape.mp4'; subprocess.run([sys.executable,str(src/'render.py'),'landscape',str(landscape)],check=True,timeout=20)
        first_measure=p.measure_media(landscape,first['outputs'][0]); landscape_sha=digest(landscape); parent=p.studio.snapshot(repo,src,'Smoke','v001',meta); parent_sha=digest(parent/'manifest.json'); bundle=p.export_bundle(parent,root/'bundle',parent_sha,4096)
        imported=p.import_bundle(bundle,root/'received',parent_sha); assert p.studio.verify(imported)==p.studio.verify(parent)
        order=p.handoff(parent,second,'fixture-001','local-coordinator','local-receiver','add portrait only',parent_sha,'v002'); orderpath=root/'order.json'; ordersha=p.write_new(orderpath,order); p.reserve_handoff(repo,orderpath,ordersha,parent); p.verify_handoff(orderpath,ordersha,imported)
        restored=root/'restored'; p.studio.restore(imported,restored); portrait=restored/'Deliverables/portrait.mp4'; subprocess.run([sys.executable,str(restored/'render.py'),'portrait',str(portrait)],check=True,timeout=20)
        assert digest(restored/'Deliverables/landscape.mp4')==landscape_sha
        child=p.studio.snapshot(repo,restored,'Smoke','v002',{**meta,'parent_version':'v001'}); child_sha=digest(child/'manifest.json'); inventory=[dict(second['outputs'][0],path='Deliverables/portrait.mp4')]; receipt=p.complete_handoff(orderpath,ordersha,parent,child,child_sha,inventory,{'status':'synthetic media dimensions verified; no human creative assessment'},repo)
        assert digest(parent/'manifest.json')==parent_sha and len(receipt['deliverables'])==1 and not receipt['removed_deliverables']
        try: p.complete_handoff(orderpath,ordersha,parent,child,child_sha,inventory,{'status':'synthetic'},repo)
        except FileExistsError: duplicate_rejected=True
        else: raise AssertionError('Duplicate completion accepted')
        result=dict(schema='creative-studio.smoke/1',status='pass',scope='same-host synthetic technical fixture only',initial_measurement=first_measure,parent_manifest_sha256=parent_sha,child_manifest_sha256=child_sha,first_render_calls=1,derivative_render_calls=1,original_landscape_sha256=landscape_sha,original_preserved=True,bundle_files=len(list(bundle.iterdir())),receipt=receipt,duplicate_completion_rejected=duplicate_rejected,elapsed_seconds=round(time.monotonic()-start,3))
    dump(a.report,result); print(json.dumps(result,indent=2))
if __name__=='__main__': main()
