/* Read the central directory of a single-volume ZIP32 archive. No member extraction. */
(function (global) {
  "use strict";
  const MAX_DIRECTORY = 16 * 1024 * 1024;
  const invalid = () => {
    throw Error("zipError");
  };
  async function readZipNames(file) {
    if (file.size < 22) invalid();
    // The classic EOCD occupies 22 bytes followed by at most 65535 comment bytes.
    const tailStart = Math.max(0, file.size - 22 - 65535);
    const tail = new DataView(await file.slice(tailStart).arrayBuffer());
    let end = tail.byteLength - 22;
    for (; end >= 0; end--) {
      if (
        tail.getUint32(end, true) === 0x06054b50 &&
        end + 22 + tail.getUint16(end + 20, true) === tail.byteLength
      )
        break;
    }
    if (end < 0) invalid();
    const count = tail.getUint16(end + 10, true);
    const length = tail.getUint32(end + 12, true);
    const offset = tail.getUint32(end + 16, true);
    if (
      tail.getUint32(end + 4, true) !== 0 ||
      tail.getUint16(end + 8, true) !== count ||
      count === 65535 ||
      offset + length !== tailStart + end ||
      length < 46 * count
    )
      invalid();
    if (count > 50000 || length > MAX_DIRECTORY) throw Error("large");
    const view = new DataView(
      await file.slice(offset, offset + length).arrayBuffer(),
    );
    const decoder = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });
    const names = [];
    let at = 0;
    for (let i = 0; i < count; i++) {
      if (
        at + 46 > length ||
        view.getUint32(at, true) !== 0x02014b50 ||
        view.getUint16(at + 34, true) !== 0
      )
        invalid();
      const flags = view.getUint16(at + 8, true);
      const bytes = view.getUint16(at + 28, true);
      const next =
        at +
        46 +
        bytes +
        view.getUint16(at + 30, true) +
        view.getUint16(at + 32, true);
      if (!bytes || next > length) invalid();
      const raw = new Uint8Array(view.buffer, at + 46, bytes);
      // Unflagged legacy encodings depend on the tool used to create the archive.
      if (!(flags & 0x800) && raw.some((b) => b >= 128))
        throw Error("encoding");
      let path;
      try {
        // Preserve the trailing slash to distinguish folders from same-name files.
        path = decoder.decode(raw);
      } catch {
        throw Error("encoding");
      }
      if (!path || path.includes("\0")) invalid();
      names.push(path);
      at = next;
    }
    if (at !== length) invalid();
    return names;
  }
  global.readZipNames = readZipNames;
})(globalThis);
