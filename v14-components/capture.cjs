// Input contains executable artwork. Only run locally reviewed templates.
const sharp = require('sharp'), fs = require('node:fs'), path = require('node:path');
const [root, seconds, w, h, rate, formats] = process.argv.slice(2);
const source = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const code = source.match(/<script>([\s\S]*?)<\/script>/i);
if (!code) throw new Error('Expected a reviewed pure JS SVG renderer');
const frame = new Function('"use strict";\n'+code[1]+'\nreturn frame;')();
const render = t => sharp(Buffer.from(frame(t,false))).resize(+w,+h,{fit:'contain'}).png();
(async () => {
  if (formats.includes('poster')) await render(+seconds).toFile(path.join(root,'poster.png'));
  if (formats.includes('mp4')) {
    const count = Math.ceil(seconds*rate);
    for (let i=0;i<count;i++) {
      const pixels = await render(i===count-1 ? +seconds : i/rate).toBuffer();
      if (!process.stdout.write(pixels)) await require('node:events').once(process.stdout,'drain');
    }
  }
})().catch(e => {console.error(e); process.exitCode=1});
