// Shared byte-based format/dimension checks for the page and upload worker.
function spVideoImageInfo(bytes) {
  if (!(bytes instanceof Uint8Array) || bytes.length < 13) return null;
  const view = new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  if (bytes[0] === 71 && bytes[1] === 73 && bytes[2] === 70 && bytes[3] === 56 &&
      (bytes[4] === 55 || bytes[4] === 57) && bytes[5] === 97)
    return {extension:'gif',mime:'image/gif',width:view.getUint16(6,true),height:view.getUint16(8,true)};
  if ([137,80,78,71,13,10,26,10].every((b,i) => bytes[i] === b)) {
    if (bytes.length < 33 || view.getUint32(8) !== 13 || view.getUint32(12) !== 0x49484452) return null;
    const info = {extension:'png',mime:'image/png',width:view.getUint32(16),height:view.getUint32(20)};
    let offset = 8, hasData = false;
    while (offset + 12 <= bytes.length) {
      const length = view.getUint32(offset), type = view.getUint32(offset + 4);
      if (length > bytes.length - offset - 12) return null;
      if (type === 0x49444154 && length) hasData = true;
      if (type === 0x49454e44) {
        // Also recognize the exact nonstandard IEND used by Steam's PNG compatibility patch.
        const patched = length === 1 && bytes[offset + 8] === 0 && view.getUint32(offset + 9) === 0xd11a4fe1;
        return hasData && (!length || patched) ? info : null;
      }
      offset += length + 12;
    }
    return null;
  }
  if (bytes[0] === 0xff && bytes[1] === 0xd8) {
    let offset = 2;
    while (offset + 1 < bytes.length) {
      if (bytes[offset++] !== 0xff) return null;
      while (bytes[offset] === 0xff) offset++;
      const marker = bytes[offset++];
      if (marker === 0xd9 || marker === 0xda || !marker) return null;
      if (marker === 0x01 || marker >= 0xd0 && marker <= 0xd7) continue;
      if (offset + 2 > bytes.length) return null;
      const length = view.getUint16(offset);
      if (length < 2 || length > bytes.length - offset) return null;
      if ([0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf].includes(marker)) {
        if (length < 8 || length !== 8 + 3 * bytes[offset + 7]) return null;
        return {extension:'jpg',mime:'image/jpeg',width:view.getUint16(offset + 5),height:view.getUint16(offset + 3),progressive:[0xc2,0xc6,0xca,0xce].includes(marker)};
      }
      offset += length;
    }
  }
  return null;
}

function spVideoPrepareImageBytes(bytes) {
  const info = spVideoImageInfo(bytes), extension = info?.extension;
  if (extension === 'gif' && bytes[bytes.length - 1] === 0x3b) {
    const result = bytes.slice(); result[result.length - 1] = 0x21;
    return result;
  }
  if (extension === 'jpg' && info.progressive &&
      bytes[bytes.length - 5] === 0xff && bytes[bytes.length - 4] === 0xfe &&
      bytes[bytes.length - 3] === 0 && bytes[bytes.length - 2] === 2 && bytes[bytes.length - 1] === 0x21) return bytes;
  if (extension === 'jpg' && bytes[bytes.length - 2] === 0xff && [0xd9,0x21,0].includes(bytes[bytes.length - 1])) {
    // Keep JPEG image data intact while preventing Steam's thumbnail conversion.
    // End a progressive scan with an empty COM marker before the compatibility tail.
    if (info.progressive) {
      const result = new Uint8Array(bytes.length + 3);
      result.set(bytes.subarray(0,-2)); result.set([0xff,0xfe,0,2,0x21],bytes.length - 2);
      return result;
    }
    if (bytes[bytes.length - 1] === 0x21) return bytes;
    const result = bytes.slice();
    result[result.length - 1] = 0x21;
    return result;
  }
  if (extension !== 'png') return bytes;
  const view = new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  for (let offset = 8; offset + 12 <= bytes.length;) {
    const length = view.getUint32(offset), type = view.getUint32(offset + 4);
    if (type === 0x49454e44) {
      if (length) return bytes;
      // Prevent Steam's thumbnail conversion without re-encoding any image data.
      // Nonempty IEND is intentionally outside the PNG spec; CRC covers IEND + 00.
      const result = new Uint8Array(bytes.length + 1);
      result.set(bytes.subarray(0,offset));
      result.set([0,0,0,1,73,69,78,68,0,209,26,79,225],offset);
      result.set(bytes.subarray(offset + 12),offset + 13);
      return result;
    }
    offset += length + 12;
  }
  return bytes;
}
