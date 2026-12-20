/**
 * Zero-dependency Node ESM Deflate ZIP builder & integrity verifier.
 */

import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const CRC_TABLE = new Uint32Array(256);
for (let i = 0; i < 256; i++) {
  let c = i;
  for (let k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
  CRC_TABLE[i] = c >>> 0;
}

function crc32(buf) {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

function dosDateTime(d) {
  const dt = d instanceof Date ? d : new Date();
  const dosTime = ((dt.getHours() & 0x1f) << 11) | ((dt.getMinutes() & 0x3f) << 5) | ((dt.getSeconds() >> 1) & 0x1f);
  const dosDate = (((Math.max(1980, dt.getFullYear()) - 1980) & 0x7f) << 9) | (((dt.getMonth() + 1) & 0x0f) << 5) | (dt.getDate() & 0x1f);
  return { dosTime, dosDate };
}

export function verifyZip(zipPath) {
  const buf = fs.readFileSync(zipPath);
  let eocdOffset = -1;
  for (let i = Math.max(0, buf.length - 65557); i <= buf.length - 22; i++) {
    if (buf.readUInt32LE(i) === 0x06054b50) eocdOffset = i;
  }
  if (eocdOffset < 0) throw new Error(`Invalid ZIP (missing EOCD): ${zipPath}`);

  const totalEntries = buf.readUInt16LE(eocdOffset + 10);
  const cdOffset = buf.readUInt32LE(eocdOffset + 16);
  let ptr = cdOffset;
  const entries = [];

  for (let i = 0; i < totalEntries; i++) {
    if (buf.readUInt32LE(ptr) !== 0x02014b50) {
      throw new Error(`Corrupt Central Directory signature at ${ptr}`);
    }
    const method = buf.readUInt16LE(ptr + 10);
    const expectedCrc = buf.readUInt32LE(ptr + 16);
    const compSize = buf.readUInt32LE(ptr + 20);
    const uncompSize = buf.readUInt32LE(ptr + 24);
    const nameLen = buf.readUInt16LE(ptr + 28);
    const extraLen = buf.readUInt16LE(ptr + 30);
    const commentLen = buf.readUInt16LE(ptr + 32);
    const localOff = buf.readUInt32LE(ptr + 42);
    const name = buf.subarray(ptr + 46, ptr + 46 + nameLen).toString('utf8');

    if (buf.readUInt32LE(localOff) !== 0x04034b50) {
      throw new Error(`Corrupt local header for ${name}`);
    }
    const lNameLen = buf.readUInt16LE(localOff + 26);
    const lExtraLen = buf.readUInt16LE(localOff + 28);
    const dataStart = localOff + 30 + lNameLen + lExtraLen;
    const compData = buf.subarray(dataStart, dataStart + compSize);

    let raw;
    if (method === 0) raw = compData;
    else if (method === 8) raw = zlib.inflateRawSync(compData);
    else throw new Error(`Unsupported compression method ${method} on ${name}`);

    if (raw.length !== uncompSize || crc32(raw) !== expectedCrc) {
      throw new Error(`CRC/size mismatch on ${name}`);
    }
    entries.push(name);
    ptr += 46 + nameLen + extraLen + commentLen;
  }

  return { ok: true, entries: entries.length, names: entries, bytes: buf.length };
}

export function buildZip(srcDir, outZip, { arcPrefix = 'applied', skipPre = true } = {}) {
  if (!fs.existsSync(srcDir) || !fs.statSync(srcDir).isDirectory()) {
    throw new Error(`Source directory not found: ${srcDir}`);
  }
  const files = fs
    .readdirSync(srcDir)
    .sort()
    .map((name) => path.join(srcDir, name))
    .filter((fp) => {
      const st = fs.statSync(fp);
      if (!st.isFile()) return false;
      const stem = path.parse(fp).name.toLowerCase();
      return !skipPre || !stem.includes('_pre');
    });

  if (!files.length) throw new Error(`No files found to zip in ${srcDir}`);
  fs.mkdirSync(path.dirname(path.resolve(outZip)), { recursive: true });
  if (fs.existsSync(outZip)) fs.unlinkSync(outZip);

  const localChunks = [];
  const cdChunks = [];
  let offset = 0;

  for (const fp of files) {
    const raw = fs.readFileSync(fp);
    const comp = zlib.deflateRawSync(raw, { level: 6 });
    const useDeflate = comp.length < raw.length;
    const payload = useDeflate ? comp : raw;
    const method = useDeflate ? 8 : 0;
    const crc = crc32(raw);
    const stat = fs.statSync(fp);
    const { dosTime, dosDate } = dosDateTime(stat.mtime);
    const base = path.basename(fp);
    const arcName = arcPrefix ? `${arcPrefix}/${base}` : base;
    const nameBuf = Buffer.from(arcName, 'utf8');

    const lfh = Buffer.alloc(30);
    lfh.writeUInt32LE(0x04034b50, 0);
    lfh.writeUInt16LE(20, 4);
    lfh.writeUInt16LE(0x0800, 6); // UTF-8
    lfh.writeUInt16LE(method, 8);
    lfh.writeUInt16LE(dosTime, 10);
    lfh.writeUInt16LE(dosDate, 12);
    lfh.writeUInt32LE(crc, 14);
    lfh.writeUInt32LE(payload.length, 18);
    lfh.writeUInt32LE(raw.length, 22);
    lfh.writeUInt16LE(nameBuf.length, 26);
    lfh.writeUInt16LE(0, 28);

    const cdh = Buffer.alloc(46);
    cdh.writeUInt32LE(0x02014b50, 0);
    cdh.writeUInt16LE(20, 4);
    cdh.writeUInt16LE(20, 6);
    cdh.writeUInt16LE(0x0800, 8);
    cdh.writeUInt16LE(method, 10);
    cdh.writeUInt16LE(dosTime, 12);
    cdh.writeUInt16LE(dosDate, 14);
    cdh.writeUInt32LE(crc, 16);
    cdh.writeUInt32LE(payload.length, 20);
    cdh.writeUInt32LE(raw.length, 24);
    cdh.writeUInt16LE(nameBuf.length, 28);
    cdh.writeUInt16LE(0, 30);
    cdh.writeUInt16LE(0, 32);
    cdh.writeUInt16LE(0, 34);
    cdh.writeUInt16LE(0, 36);
    cdh.writeUInt32LE(0, 38);
    cdh.writeUInt32LE(offset, 42);

    localChunks.push(lfh, nameBuf, payload);
    cdChunks.push(cdh, nameBuf);
    offset += lfh.length + nameBuf.length + payload.length;
  }

  const cdBuf = Buffer.concat(cdChunks);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(0, 4);
  eocd.writeUInt16LE(0, 6);
  eocd.writeUInt16LE(files.length, 8);
  eocd.writeUInt16LE(files.length, 10);
  eocd.writeUInt32LE(cdBuf.length, 12);
  eocd.writeUInt32LE(offset, 16);
  eocd.writeUInt16LE(0, 20);

  fs.writeFileSync(outZip, Buffer.concat([...localChunks, cdBuf, eocd]));
  const check = verifyZip(outZip);
  return { zip: path.resolve(outZip), bytes: check.bytes, entries: check.entries, verified: true };
}

if (path.resolve(process.argv[1] || '') === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  if (args[0] === '--verify' && args[1]) {
    const v = verifyZip(args[1]);
    console.log(`ZIP VERIFY OK: ${args[1]} | entries=${v.entries} | bytes=${v.bytes}`);
  } else if (args.length >= 2) {
    let prefix = 'applied';
    const pIdx = args.indexOf('--prefix');
    if (pIdx >= 0 && args[pIdx + 1] !== undefined) prefix = args[pIdx + 1];
    const res = buildZip(args[0], args[1], { arcPrefix: prefix });
    console.log(`ZIP OK: ${res.zip} | entries=${res.entries} | bytes=${res.bytes} | verified=${res.verified}`);
  } else {
    console.error('Usage: node zip_and_verify.mjs <src_dir> <out_zip> [--prefix applied] | --verify <zip>');
    process.exit(1);
  }
}
