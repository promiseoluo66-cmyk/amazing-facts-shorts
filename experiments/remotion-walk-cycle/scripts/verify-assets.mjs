import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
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
console.log('Verified ' + listed.size + '/14 mascot PNG files: dimensions and SHA-256 checksums match the Stage 4.7 manifest.');

const walkCycle = readFileSync(resolve(process.cwd(), 'src/WalkCycle.tsx'), 'utf8');
const leftSleeve = walkCycle.indexOf('<Sprite name="upper_arm_left"');
const torsoLayer = walkCycle.indexOf('<Sprite name="torso"');
const forearmLayer = walkCycle.indexOf('{arms.map(');
const legLayer = walkCycle.indexOf('{legs.map(');
if (torsoLayer < 0 || forearmLayer < 0 || legLayer < 0 ||
    !(legLayer < torsoLayer && torsoLayer < forearmLayer) ||
    walkCycle.includes('<Sprite name="upper_arm_left"')) {
  throw new Error('Character layer order is invalid: legs behind torso, forearms in front, hoodie sleeves remain part of torso');
}
console.log('Verified Python-compatible torso sleeves and limb draw order.');

if (!walkCycle.includes('anchor.x + Math.sin(radians) * length')) {
  throw new Error('Limb endpoint direction must match the existing Python rig');
}
console.log('Verified Python-compatible limb endpoint direction.');

if (!walkCycle.includes("' rotate(' + (-angle) + ') translate(' +")) {
  throw new Error('SVG sprite rotation must invert Pillow angles to preserve Python rig visual direction');
}
console.log('Verified SVG sprite rotation is inverted to match the Python rig visual direction.');
