import {createHash} from 'node:crypto';
import {readFileSync, readdirSync} from 'node:fs';
import {join, resolve} from 'node:path';

const assetDir = resolve(process.cwd(), '../../assets/stickman/characters/fact-shock-mascot-v1');
const manifest = JSON.parse(readFileSync(join(assetDir, 'asset-manifest.json'), 'utf8'));
if (manifest.asset_set !== 'fact-shock-mascot-v1' || manifest.sprite_count !== 14 || manifest.sprites.length !== 14) {
  throw new Error('Unexpected mascot asset manifest or sprite count');
}
const listed = new Set();
for (const sprite of manifest.sprites) {
  if (listed.has(sprite.file) || !/^[a-z_]+\.png$/.test(sprite.file)) throw new Error('Duplicate or unsafe sprite filename');
  listed.add(sprite.file);
  const bytes = readFileSync(join(assetDir, sprite.file));
  const sha256 = createHash('sha256').update(bytes).digest('hex');
  const width = bytes.readUInt32BE(16);
  const height = bytes.readUInt32BE(20);
  if (sha256 !== sprite.sha256) throw new Error('SHA-256 mismatch: ' + sprite.file);
  if (width !== sprite.width || height !== sprite.height) throw new Error('PNG dimensions mismatch: ' + sprite.file);
  if (bytes.toString('ascii', 1, 4) !== 'PNG') throw new Error('Not a PNG file: ' + sprite.file);
}
const actualPngs = readdirSync(assetDir).filter((name) => name.endsWith('.png'));
if (actualPngs.length !== 14 || actualPngs.some((name) => !listed.has(name))) throw new Error('Asset folder does not contain exactly the 14 manifest sprites');
console.log('Verified 14/14 mascot PNG files: dimensions and SHA-256 checksums match the Stage 4.7 manifest.');
