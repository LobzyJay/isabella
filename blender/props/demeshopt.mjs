import fs from 'fs';
import { MeshoptDecoder } from '/Users/lobzy/Documents/GitHub/ISABELLA/node_modules/meshoptimizer/index.js';
const [,, inp, out] = process.argv;
await MeshoptDecoder.ready;
const b = fs.readFileSync(inp);
let off = 12, json, bin;
while (off < b.length) { const len = b.readUInt32LE(off), type = b.readUInt32LE(off + 4); const d = b.subarray(off + 8, off + 8 + len);
  if (type === 0x4E4F534A) json = JSON.parse(d.toString()); else bin = d; off += 8 + len; }
const parts = []; let cur = 0;
for (const bv of json.bufferViews) {
  const ext = bv.extensions && bv.extensions.EXT_meshopt_compression; let data;
  if (ext) { const src = bin.subarray(ext.byteOffset || 0, (ext.byteOffset || 0) + ext.byteLength);
    data = new Uint8Array(ext.count * ext.byteStride);
    MeshoptDecoder.decodeGltfBuffer(data, ext.count, ext.byteStride, src, ext.mode, ext.filter || 'NONE');
    delete bv.extensions.EXT_meshopt_compression; if (!Object.keys(bv.extensions).length) delete bv.extensions;
  } else data = bin.subarray(bv.byteOffset || 0, (bv.byteOffset || 0) + bv.byteLength);
  const pad = (4 - cur % 4) % 4; if (pad) { parts.push(new Uint8Array(pad)); cur += pad; }
  bv.buffer = 0; bv.byteOffset = cur; bv.byteLength = data.length; parts.push(data); cur += data.length;
}
const pad = (4 - cur % 4) % 4; if (pad) { parts.push(new Uint8Array(pad)); cur += pad; }
json.buffers = [{ byteLength: cur }];
for (const k of ['extensionsUsed', 'extensionsRequired']) if (json[k]) { json[k] = json[k].filter(e => e !== 'EXT_meshopt_compression'); if (!json[k].length) delete json[k]; }
let js = Buffer.from(JSON.stringify(json)); const jp = (4 - js.length % 4) % 4; js = Buffer.concat([js, Buffer.alloc(jp, 0x20)]);
const B = Buffer.concat(parts.map(p => Buffer.from(p.buffer, p.byteOffset, p.byteLength)));
const h = Buffer.alloc(12); h.writeUInt32LE(0x46546C67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(12 + 8 + js.length + 8 + B.length, 8);
const c1 = Buffer.alloc(8); c1.writeUInt32LE(js.length, 0); c1.writeUInt32LE(0x4E4F534A, 4);
const c2 = Buffer.alloc(8); c2.writeUInt32LE(B.length, 0); c2.writeUInt32LE(0x004E4942, 4);
fs.writeFileSync(out, Buffer.concat([h, c1, js, c2, B])); console.log('ok', out, json.extensionsUsed || []);
