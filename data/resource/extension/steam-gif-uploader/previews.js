// Shared preview storage for the popup (writer) and the progress page (reader).
//
// The original files are kept as Blobs in IndexedDB rather than being carried
// through chrome.storage or the service worker: a workshop queue is five files
// of up to 5 MB each, which would blow past the storage quota and fatten the
// worker enough for the browser to evict it mid-upload. IndexedDB keeps them on
// disk, and the progress page turns them into blob: URLs so previews animate.

const SGU_PREVIEW_DB = "sgu-previews";
const SGU_PREVIEW_STORE = "files";

function sguOpenPreviewDb() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(SGU_PREVIEW_DB, 1);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(SGU_PREVIEW_STORE)) {
        db.createObjectStore(SGU_PREVIEW_STORE);
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
    request.onblocked = () => reject(new Error("preview db blocked"));
  });
}

// Each helper resolves on its own request, not on transaction completion, and
// reports failures instead of swallowing them — a silent preview store is
// impossible to debug from a bug report.
function sguPreviewRequest(mode, run) {
  return sguOpenPreviewDb().then(db => new Promise((resolve, reject) => {
    const tx = db.transaction(SGU_PREVIEW_STORE, mode);
    const request = run(tx.objectStore(SGU_PREVIEW_STORE));
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
    tx.oncomplete = () => db.close();
    tx.onabort = () => {
      db.close();
      reject(tx.error);
    };
  }));
}

// Called by the popup before a new queue starts: only the current queue's
// previews are ever needed, so the store never grows past one upload.
function sguClearPreviews() {
  return sguPreviewRequest("readwrite", store => store.clear())
    .catch(error => console.warn("[SGU] preview clear failed", error));
}

function sguSavePreview(index, file) {
  return sguPreviewRequest("readwrite", store => store.put(file, String(index)))
    .catch(error => console.warn("[SGU] preview save failed", index, error));
}

function sguLoadPreview(index) {
  return sguPreviewRequest("readonly", store => store.get(String(index)))
    .then(value => value || null)
    .catch(error => {
      console.warn("[SGU] preview load failed", index, error);
      return null;
    });
}
