"""Optional muted GIF loop for approved short silent diagrams only."""
import argparse, subprocess, tempfile
from pathlib import Path

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    if args.output.exists() or args.output.suffix.lower()!='.gif':
        p.error('Use a new .gif file')
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        out=Path(tmp)/'preview.gif'
        subprocess.run(['ffmpeg','-v','error','-i',str(args.source.resolve()),'-filter_complex_threads','1',
            '-filter_complex','fps=12,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse',
            '-an','-loop','0',str(out)],check=True)
        out.rename(args.output)
