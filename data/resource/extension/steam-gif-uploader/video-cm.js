// Runs in Steam Chat's MAIN world; credentials stay inside Steam's own connection.
window.SteamProfileConnectVideo = expected => {
  const client = window.g_FriendsUIApp?.m_CMInterface;
  if (!client?.BIsConnected() || client.m_steamid.ConvertTo64BitString() !== expected)
    throw new Error('Steam account changed or disconnected');
  if (!/^7656119\d{10}$/.test(expected)) throw new Error('Invalid Steam account');
  const utf8 = new TextEncoder();
  const concat = (...parts) => {
    const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
    let offset = 0;
    for (const p of parts) { out.set(p, offset); offset += p.length; }
    return out;
  };
  const vi = value => {
    let n = BigInt(value); const out = [];
    if (n < 0n || n > 0xffffffffffffffffn) throw new Error('Invalid uint64');
    do { let b = Number(n & 127n); n >>= 7n; out.push(b | (n ? 128 : 0)); } while (n);
    return Uint8Array.from(out);
  };
  const field = (id, wire, value) => {
    let b;
    if (wire === 0) b = vi(value);
    else if (wire === 1) { b = new Uint8Array(8); new DataView(b.buffer).setBigUint64(0, BigInt(value), true); }
    else if (wire === 2) { const raw = typeof value === 'string' ? utf8.encode(value) : value; b = concat(vi(raw.length), raw); }
    else throw new Error('Unsupported encoder wire type');
    return concat(vi(id * 8 + wire), b);
  };
  const encode = fields => concat(...fields.map(f => field(...f)));
  const decode = bytes => {
    let offset = 0; const result = {};
    const read = () => {
      let n = 0n;
      for (let shift = 0n; shift < 70n; shift += 7n) {
        if (offset >= bytes.length) throw new Error('Truncated protobuf');
        const b = bytes[offset++]; n |= BigInt(b & 127) << shift;
        if (!(b & 128)) return n;
      }
      throw new Error('Oversized varint');
    };
    while (offset < bytes.length) {
      const tag = Number(read()), id = tag >>> 3, wire = tag & 7;
      if (!id) throw new Error('Invalid protobuf tag');
      let value;
      if (wire === 0) value = read();
      else if (wire === 1 || wire === 5) {
        const n = wire === 1 ? 8 : 4;
        if (offset + n > bytes.length) throw new Error('Truncated fixed field');
        const view = new DataView(bytes.buffer, bytes.byteOffset + offset, n);
        value = wire === 1 ? view.getBigUint64(0, true) : BigInt(view.getUint32(0, true)); offset += n;
      } else if (wire === 2) {
        const length = Number(read());
        if (length > bytes.length - offset) throw new Error('Truncated bytes');
        value = bytes.slice(offset, offset + length); offset += length;
      } else throw new Error('Unsupported decoder wire type');
      (result[id] ||= []).push(value);
    }
    return result;
  };
  const assert = (v, message) => { if (!v) throw new Error(message); };
  const fixture = decode(encode([[1, 0, 300], [2, 1, expected], [3, 2, 'test']]));
  assert(fixture[1][0] === 300n && fixture[2][0] === BigInt(expected) && new TextDecoder().decode(fixture[3][0]) === 'test', 'Protobuf self-check');
  let malformed = false;
  try { decode(Uint8Array.of(10, 9, 1)); } catch { malformed = true; }
  assert(malformed, 'Truncated input self-check');
  const pending = new Map(); let sequence = crypto.getRandomValues(new BigUint64Array(1))[0] & 0x7fffffffffffffffn;
  const transportError = (code, message) => Object.assign(new Error(message), {code});
  const socket = client.m_Socket;
  const receive = async (bytes, depth = 0) => {
    if (depth > 8) throw new Error('Nested CM messages');
    if (bytes.length < 8 || bytes.length > 8 * 1024 * 1024) return;
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const message = view.getUint32(0, true) & 0x7fffffff;
    const headerLength = view.getUint32(4, true);
    if (headerLength > bytes.length - 8) return;
    const header = decode(bytes.slice(8, 8 + headerLength));
    const body = bytes.slice(8 + headerLength);
    if (message === 1) {
      const multi = decode(body); let raw = multi[2]?.[0];
      if (!raw) return;
      if (multi[1]?.[0]) {
        if (multi[1][0] > 8n * 1024n * 1024n) throw new Error('Multi too large');
        raw = new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
      }
      if (raw.length > 8 * 1024 * 1024) throw new Error('Multi too large');
      let i = 0;
      while (i + 4 <= raw.length) {
        const n = new DataView(raw.buffer, raw.byteOffset + i, 4).getUint32(0, true); i += 4;
        if (!n || i + n > raw.length) throw new Error('Malformed multi');
        await receive(raw.slice(i, i + n), depth + 1); i += n;
      }
      return;
    }
    const job = header[11]?.[0]?.toString();
    const request = pending.get(job);
    if (!request) return;
    pending.delete(job); clearTimeout(request.timer);
    try { request.resolve({message, result:Number(header[13]?.[0] ?? 0n), fields:decode(body)}); }
    catch { api.parseErrors++; request.reject(transportError('CM_RESPONSE_INVALID','Invalid Steam response')); }
  };
  const listener = event => {
    Promise.resolve(event.data instanceof Blob ? event.data.arrayBuffer() : event.data)
      .then(data => receive(new Uint8Array(data))).catch(() => { api.parseErrors++; });
  };
  socket.addEventListener('message', listener);
  const disconnected = () => {
    for (const request of pending.values()) { clearTimeout(request.timer); request.reject(transportError('CM_DISCONNECTED','Steam connection closed')); }
    pending.clear();
  };
  socket.addEventListener('close', disconnected);
  let disposed = false;
  const send = (message, fields, method, routingApp, deadline) => new Promise((resolve, reject) => {
    if (disposed || client.m_steamid.ConvertTo64BitString() !== expected || socket.readyState !== 1)
      return reject(Object.assign(transportError('CM_DISCONNECTED','Account or connection changed'),{notSent:true}));
    if (window.g_FriendsUIApp?.m_CMInterface !== client || client.m_Socket !== socket)
      return reject(Object.assign(transportError('CM_SOCKET_CHANGED','Steam connection changed'),{notSent:true}));
    const job = (++sequence).toString();
    const h = [[1, 1, expected], [2, 0, BigInt.asUintN(64, BigInt(client.m_Session.m_nSessionID))], [10, 1, job]];
    if (routingApp !== undefined) {
      if (routingApp !== 730) return reject(new Error('Unexpected test app'));
      h.push([3, 0, routingApp]);
    }
    if (method) h.push([12, 2, method]);
    const header = encode(h), body = encode(fields), prefix = new Uint8Array(8);
    const view = new DataView(prefix.buffer);
    view.setUint32(0, (message | 0x80000000) >>> 0, true); view.setUint32(4, header.length, true);
    // A live BeginHTTPUpload reply took 19.4s; 15s discarded a successful allocation.
    const timeout = deadline ?? (message === 7311 || ['Cloud.BeginHTTPUpload#1','Cloud.CommitHTTPUpload#1'].includes(method) ? 45000 : 15000);
    const timer = setTimeout(() => { pending.delete(job); reject(transportError('CM_TIMEOUT','CM response timeout')); }, timeout);
    pending.set(job, {resolve, reject, timer});
    try { socket.send(concat(prefix, header, body)); } catch (error) { clearTimeout(timer); pending.delete(job); reject(Object.assign(error,{notSent:true})); }
  });
  const api = {encode, decode, parseErrors:0, send, call:(method, fields, deadline) => send(151, fields, method, undefined, deadline),
    dispose() { disposed = true; socket.removeEventListener('message', listener); socket.removeEventListener('close', disconnected); for (const p of pending.values()) { clearTimeout(p.timer); p.reject(new Error('Connection closed')); } pending.clear(); }};
  // Showcase uploads publish into the app whose cloud holds the file, so the app id
  // travels with every cloud call instead of being fixed to CS2.
  api.cancelPreview = async (filename, sha, app = 730) => {
    try { await api.call('Cloud.CommitHTTPUpload#1',[[1,0,0],[2,0,app],[3,2,sha],[4,2,filename]],10000); }
    catch { /* Best effort: the connection may already be gone. */ }
  };
  api.preparePreview = async (size, sha, extension = 'gif', app = 730) => {
    if (!['gif','png','jpg'].includes(extension)) throw new Error('Unsupported image format');
    // Steam rotates storage providers. Reallocate before transfer, never retry publication.
    let last;
    for (let attempt = 0; attempt < 4; attempt++) {
      const filename = 'steamprofile_video_' + crypto.randomUUID() + '.' + extension;
      const response = await api.call('Cloud.BeginHTTPUpload#1',[
        [1,0,app],[2,0,size],[3,2,filename],[4,2,sha],[5,0,0]
      ]);
      if (response.result !== 1) throw new Error('Подготовка загрузки: код Steam ' + response.result);
      const fields = response.fields, host = new TextDecoder().decode(fields[3]?.[0] || new Uint8Array());
      try {
        const path = new TextDecoder().decode(fields[4]?.[0] || new Uint8Array());
        if (fields[5]?.[0] !== 1n || !spVideoCloudProvider(host) || !path.startsWith('/') || path.startsWith('//'))
          throw Object.assign(new Error('Unsupported storage'),{code:'CLOUD_REQUEST_UNSUPPORTED',storageHost:spVideoCloudSafeHost(host),storageReason:fields[5]?.[0] !== 1n ? 'HTTPS' : 'DESTINATION'});
        const headers = (fields[6] || []).map(b => decode(b)).map(h => [1,2].map(n => new TextDecoder().decode(h[n]?.[0] || new Uint8Array())))
          .filter(([name]) => !['content-length','host'].includes(name.toLowerCase()));
        spVideoCloudRequest('https://' + host + path,headers,size);
        return {filename,host,fields};
      } catch (error) {
        await api.cancelPreview(filename,sha,app);
        if (error.code !== 'CLOUD_REQUEST_UNSUPPORTED') throw error;
        last = error;
      }
    }
    throw Object.assign(transportError('CM_STORAGE_UNSUPPORTED','Steam не выдал поддерживаемое хранилище после 4 запросов. Попробуйте позже.'),
      {storageHost:last?.storageHost || '',storageReason:last?.storageReason || ''});
  };
  return api;
};
