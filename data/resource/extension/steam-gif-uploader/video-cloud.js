// Shared by the Steam page and worker so destination rules cannot drift apart.
function spVideoCloudProvider(host) {
  if (typeof host !== 'string' || host.length > 253) return '';
  if (/^steamcloud[a-z0-9]+\.blob\.core\.windows\.net$/.test(host)) return 'azure';
  if (/^steamcloud-[a-z0-9]+(?:-[a-z0-9]+)*\.s3(?:(?:\.dualstack)?\.[a-z]{2}(?:-[a-z0-9]+)+-\d|-[a-z]{2}(?:-[a-z0-9]+)+-\d|-accelerate(?:\.dualstack)?)?\.amazonaws\.com$/.test(host)) return 's3';
  if (/^steamcloud-[a-z0-9]+(?:-[a-z0-9]+)*\.storage\.googleapis\.com$/.test(host)) return 'google';
  if (/^steamcloud-[a-z0-9]+(?:-[a-z0-9]+)*\.oss-(?:accelerate(?:-overseas)?|[a-z]{2}(?:-[a-z0-9]+)+)\.aliyuncs\.com$/.test(host) && !host.includes('-internal.')) return 'oss';
  return '';
}

function spVideoCloudSafeHost(host) {
  return typeof host === 'string' && host.length <= 253 && /^[a-z0-9]+(?:[.-][a-z0-9]+)*$/.test(host) ? host : '';
}

function spVideoTransferDeadline(size) {
  return Math.min(180000,Math.max(45000,30000 + Math.ceil(size / 32768) * 1000));
}

function spVideoValidateUpload(m) {
  if (typeof m.base64 !== 'string' || m.base64.length > 6990508 || !/^[A-Za-z0-9+/]+={0,2}$/.test(m.base64)) throw new Error('Недопустимый файл');
  const raw = atob(m.base64);
  if (raw.length > 5242880) throw new Error('Нужен GIF, PNG или JPEG не больше 5 МБ');
  const body = Uint8Array.from(raw,c => c.charCodeAt(0)), image = spVideoImageInfo(body);
  if (!image || !image.width || !image.height || image.width > 16384 || image.height > 16384 || image.width * image.height > 30000000)
    throw new Error('Нужен корректный GIF, PNG или JPEG допустимого размера');
  return {...spVideoCloudRequest(m.url,m.headers,raw.length),body};
}

// Inspect the whole issued request before choosing an allocation, not only its region.
function spVideoCloudRequest(value, pairs, size) {
  let url;
  const fail = reason => { throw Object.assign(new Error('Неподдерживаемый запрос Steam Cloud'), {
    code:'CLOUD_REQUEST_UNSUPPORTED',storageHost:spVideoCloudSafeHost(url?.hostname),storageReason:reason
  }); };
  try { url = new URL(value); } catch { fail('URL'); }
  const provider = spVideoCloudProvider(url.hostname);
  if (url.protocol !== 'https:' || !provider || url.port || url.username || url.password || url.hash || url.pathname === '/') fail('DESTINATION');
  const common = ['content-type','content-disposition','authorization'];
  const extra = provider === 'azure' ? ['x-ms-blob-content-disposition','x-ms-date','x-ms-version','x-ms-blob-type'] :
    provider === 's3' ? ['x-amz-date','x-amz-content-sha256','x-amz-security-token'] :
    provider === 'google' ? ['x-goog-content-length-range'] : [];
  if (!Array.isArray(pairs) || pairs.length > 12) fail('HEADERS');
  const headers = new Headers();
  for (const pair of pairs) {
    if (!Array.isArray(pair) || pair.length !== 2 || typeof pair[0] !== 'string' || typeof pair[1] !== 'string' ||
        ![...common,...extra].includes(pair[0].toLowerCase()) || pair[1].length > 8192 || /[\r\n]/.test(pair[1]) || headers.has(pair[0])) fail('HEADERS');
    headers.set(pair[0],pair[1]);
  }
  if (headers.has('x-goog-content-length-range')) {
    const range = headers.get('x-goog-content-length-range').match(/^(\d{1,12}),(\d{1,12})$/);
    if (!range || size < Number(range[1]) || size > Number(range[2])) fail('HEADERS');
  }
  const single = key => url.searchParams.getAll(key).length === 1 ? url.searchParams.get(key) : '';
  if (provider === 'google' || provider === 'oss') {
    if (!/^[^\s]{1,512}$/.test(single(provider === 'google' ? 'GoogleAccessId' : 'OSSAccessKeyId')) ||
        !/^\d{10,12}$/.test(single('Expires')) || !/^[A-Za-z0-9+/]{16,2048}={0,2}$/.test(single('Signature'))) fail('SIGNATURE');
  } else if (provider === 's3') {
    const query = single('X-Amz-Algorithm') === 'AWS4-HMAC-SHA256' && /^[a-f0-9]{64}$/.test(single('X-Amz-Signature'));
    const auth = headers.get('authorization') || '';
    const signed = /^AWS4-HMAC-SHA256 Credential=[^\s,]{1,512},\s*SignedHeaders=([a-z0-9;-]{1,512}),\s*Signature=[a-f0-9]{64}$/.exec(auth);
    const header = signed && /^\d{8}T\d{6}Z$/.test(headers.get('x-amz-date') || '') &&
      /^(UNSIGNED-PAYLOAD|[a-fA-F0-9]{64})$/.test(headers.get('x-amz-content-sha256') || '');
    if ((!query && !header) || (query && auth)) fail('SIGNATURE');
    const names = query ? single('X-Amz-SignedHeaders') : signed[1];
    if (names && (!/^[a-z0-9;-]{1,512}$/.test(names) || !names.split(';').every(name => ['host','content-length'].includes(name) || headers.has(name)))) fail('HEADERS');
  } else if (!headers.get('authorization')) fail('SIGNATURE');
  return {url:url.href,headers};
}
