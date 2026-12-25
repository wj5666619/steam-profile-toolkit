let activeQueue = null;
importScripts('video-image.js','video-cloud.js','video-background.js');
let progressPagePort = null;
const uploadAbortWaiters = new Map();

const steamCloudQuotaExceededMessages = {
  en: "Steam Cloud quota exceeded. Remove some files from Steam Cloud and retry.",
  ru: "Превышена квота Steam Cloud. Удалите часть файлов из Steam Cloud и повторите попытку.",
  de: "Steam Cloud-Kontingent erreicht. Entferne einige Dateien aus Steam Cloud und versuche es erneut.",
  tr: "Steam Cloud kotası aşıldı. Steam Cloud'dan bazı dosyaları kaldırıp tekrar deneyin.",
  es: "Se ha superado la cuota de Steam Cloud. Elimina algunos archivos de Steam Cloud y vuelve a intentarlo.",
  fr: "Quota Steam Cloud dépassé. Supprimez quelques fichiers de Steam Cloud et réessayez.",
  pl: "Przekroczono limit Steam Cloud. Usuń część plików ze Steam Cloud i spróbuj ponownie.",
  "pt_BR": "A cota do Steam Cloud foi excedida. Remova alguns arquivos do Steam Cloud e tente novamente."
};

const errorMessages = {
  ru: {
    cannotOpenUploadTab: "Не удалось открыть вкладку загрузки",
    cannotReuseUploadTab: "Не удалось переиспользовать вкладку загрузки",
    cannotOpenUploadProgressPage: "Не удалось открыть страницу прогресса загрузки",
    uploadPageTimeout: "Страница загрузки Steam не открылась вовремя",
    uploadTabClosed: "Вкладка загрузки Steam была закрыта",
    uploadTabUnavailable: "Вкладка загрузки Steam недоступна",
    uploadTabMissing: "Вкладка загрузки отсутствует",
    contentScriptFailed: "Скрипт страницы не смог выполнить действие",
    contentScriptBlocked: "Браузер заблокировал доступ расширения к странице Steam. Чаще всего это Microsoft Edge со сломанным профилем: откройте edge://settings/resetProfileSettings и сбросьте настройки, либо используйте другой профиль или браузер.",
    contentScriptNoResponse: "Скрипт страницы не ответил",
    uploadTimeout: "Steam не завершил загрузку вовремя",
    uploadWorkerInterrupted: "Процесс загрузки был прерван. Запустите загрузку снова.",
    uploadFailed: "Не удалось загрузить файл",
    steamProcessingError: "Steam отклонил файл во время обработки. Откройте debug log: там будет URL, title и снимок полей формы."
  },
  en: {
    cannotOpenUploadTab: "Could not open upload tab",
    cannotReuseUploadTab: "Could not reuse upload tab",
    cannotOpenUploadProgressPage: "Could not open the upload progress page",
    uploadPageTimeout: "Steam upload page did not load in time",
    uploadTabClosed: "Steam upload tab was closed",
    uploadTabUnavailable: "Steam upload tab is not available",
    uploadTabMissing: "Upload tab is missing",
    contentScriptFailed: "The page script could not complete the action",
    contentScriptBlocked: "The browser blocked the extension from accessing the Steam page. This is usually a broken Microsoft Edge profile: open edge://settings/resetProfileSettings and reset the settings, or use another profile or browser.",
    contentScriptNoResponse: "The page script did not respond",
    uploadTimeout: "Steam did not finish the upload in time",
    uploadWorkerInterrupted: "Upload worker was interrupted. Start the upload again.",
    uploadFailed: "Upload failed",
    steamProcessingError: "Steam rejected the upload while processing the file. Open the debug log to see the URL, page title and form field snapshot."
  },
  de: {
    cannotOpenUploadTab: "Upload-Tab konnte nicht geöffnet werden",
    cannotReuseUploadTab: "Upload-Tab konnte nicht wiederverwendet werden",
    cannotOpenUploadProgressPage: "Upload-Fortschrittsseite konnte nicht geöffnet werden",
    uploadPageTimeout: "Die Steam-Uploadseite wurde nicht rechtzeitig geladen",
    uploadTabClosed: "Der Steam-Upload-Tab wurde geschlossen",
    uploadTabUnavailable: "Der Steam-Upload-Tab ist nicht verfügbar",
    uploadTabMissing: "Upload-Tab fehlt",
    contentScriptFailed: "Das Seitenskript konnte die Aktion nicht abschließen",
    contentScriptBlocked: "Der Browser hat den Zugriff der Erweiterung auf die Steam-Seite blockiert. Meist liegt es an einem defekten Microsoft-Edge-Profil: Öffne edge://settings/resetProfileSettings und setze die Einstellungen zurück, oder nutze ein anderes Profil bzw. einen anderen Browser.",
    contentScriptNoResponse: "Das Seitenskript hat nicht geantwortet",
    uploadTimeout: "Steam hat den Upload nicht rechtzeitig abgeschlossen",
    uploadWorkerInterrupted: "Der Upload-Prozess wurde unterbrochen. Starte den Upload erneut.",
    uploadFailed: "Upload fehlgeschlagen",
    steamProcessingError: "Steam hat die Datei während der Verarbeitung abgelehnt. Öffne das Debug-Log für URL, Titel und Formulardaten."
  },
  tr: {
    cannotOpenUploadTab: "Yükleme sekmesi açılamadı",
    cannotReuseUploadTab: "Yükleme sekmesi yeniden kullanılamadı",
    cannotOpenUploadProgressPage: "Yükleme ilerleme sayfası açılamadı",
    uploadPageTimeout: "Steam yükleme sayfası zamanında yüklenmedi",
    uploadTabClosed: "Steam yükleme sekmesi kapatıldı",
    uploadTabUnavailable: "Steam yükleme sekmesi kullanılamıyor",
    uploadTabMissing: "Yükleme sekmesi eksik",
    contentScriptFailed: "Sayfa betiği işlemi tamamlayamadı",
    contentScriptBlocked: "Tarayıcı, uzantının Steam sayfasına erişimini engelledi. Bu genellikle bozuk bir Microsoft Edge profilinden kaynaklanır: edge://settings/resetProfileSettings adresini açıp ayarları sıfırlayın ya da başka bir profil veya tarayıcı kullanın.",
    contentScriptNoResponse: "Sayfa betiği yanıt vermedi",
    uploadTimeout: "Steam yüklemeyi zamanında bitirmedi",
    uploadWorkerInterrupted: "Yükleme işlemi kesildi. Yüklemeyi tekrar başlatın.",
    uploadFailed: "Yükleme başarısız oldu",
    steamProcessingError: "Steam dosyayı işlerken reddetti. URL, başlık ve form alanları için debug logu açın."
  },
  es: {
    cannotOpenUploadTab: "No se pudo abrir la pestaña de subida",
    cannotReuseUploadTab: "No se pudo reutilizar la pestaña de subida",
    cannotOpenUploadProgressPage: "No se pudo abrir la página de progreso de subida",
    uploadPageTimeout: "La página de subida de Steam no cargó a tiempo",
    uploadTabClosed: "La pestaña de subida de Steam se cerró",
    uploadTabUnavailable: "La pestaña de subida de Steam no está disponible",
    uploadTabMissing: "Falta la pestaña de subida",
    contentScriptFailed: "El script de la página no pudo completar la acción",
    contentScriptBlocked: "El navegador bloqueó el acceso de la extensión a la página de Steam. Suele deberse a un perfil de Microsoft Edge dañado: abre edge://settings/resetProfileSettings y restablece la configuración, o usa otro perfil o navegador.",
    contentScriptNoResponse: "El script de la página no respondió",
    uploadTimeout: "Steam no terminó la subida a tiempo",
    uploadWorkerInterrupted: "El proceso de subida se interrumpió. Inicia la subida de nuevo.",
    uploadFailed: "La subida falló",
    steamProcessingError: "Steam rechazó el archivo durante el procesamiento. Abre el debug log para ver URL, título y campos del formulario."
  },
  fr: {
    cannotOpenUploadTab: "Impossible d'ouvrir l'onglet de téléversement",
    cannotReuseUploadTab: "Impossible de réutiliser l'onglet de téléversement",
    cannotOpenUploadProgressPage: "Impossible d'ouvrir la page de progression du téléversement",
    uploadPageTimeout: "La page de téléversement Steam n'a pas chargé à temps",
    uploadTabClosed: "L'onglet de téléversement Steam a été fermé",
    uploadTabUnavailable: "L'onglet de téléversement Steam n'est pas disponible",
    uploadTabMissing: "L'onglet de téléversement est manquant",
    contentScriptFailed: "Le script de la page n'a pas pu terminer l'action",
    contentScriptBlocked: "Le navigateur a bloqué l'accès de l'extension à la page Steam. C'est généralement un profil Microsoft Edge corrompu : ouvre edge://settings/resetProfileSettings et réinitialise les paramètres, ou utilise un autre profil ou navigateur.",
    contentScriptNoResponse: "Le script de la page n'a pas répondu",
    uploadTimeout: "Steam n'a pas terminé le téléversement à temps",
    uploadWorkerInterrupted: "Le processus de téléversement a été interrompu. Relance le téléversement.",
    uploadFailed: "Le téléversement a échoué",
    steamProcessingError: "Steam a rejeté le fichier pendant le traitement. Ouvre le debug log pour voir l’URL, le titre et les champs du formulaire."
  },
  pl: {
    cannotOpenUploadTab: "Nie udało się otworzyć karty przesyłania",
    cannotReuseUploadTab: "Nie udało się ponownie użyć karty przesyłania",
    cannotOpenUploadProgressPage: "Nie udało się otworzyć strony postępu przesyłania",
    uploadPageTimeout: "Strona przesyłania Steam nie załadowała się na czas",
    uploadTabClosed: "Karta przesyłania Steam została zamknięta",
    uploadTabUnavailable: "Karta przesyłania Steam jest niedostępna",
    uploadTabMissing: "Brakuje karty przesyłania",
    contentScriptFailed: "Skrypt strony nie mógł wykonać działania",
    contentScriptBlocked: "Przeglądarka zablokowała rozszerzeniu dostęp do strony Steam. Zwykle powodem jest uszkodzony profil Microsoft Edge: otwórz edge://settings/resetProfileSettings i zresetuj ustawienia albo użyj innego profilu lub przeglądarki.",
    contentScriptNoResponse: "Skrypt strony nie odpowiedział",
    uploadTimeout: "Steam nie zakończył przesyłania na czas",
    uploadWorkerInterrupted: "Proces przesyłania został przerwany. Uruchom przesyłanie ponownie.",
    uploadFailed: "Przesyłanie nie powiodło się",
    steamProcessingError: "Steam odrzucił plik podczas przetwarzania. Otwórz dziennik debugowania, aby zobaczyć adres URL, tytuł strony i stan pól formularza."
  },
  pt_BR: {
    cannotOpenUploadTab: "Não foi possível abrir a aba de envio",
    cannotReuseUploadTab: "Não foi possível reutilizar a aba de envio",
    cannotOpenUploadProgressPage: "Não foi possível abrir a página de progresso do envio",
    uploadPageTimeout: "A página de envio do Steam não carregou a tempo",
    uploadTabClosed: "A aba de envio do Steam foi fechada",
    uploadTabUnavailable: "A aba de envio do Steam não está disponível",
    uploadTabMissing: "A aba de envio está ausente",
    contentScriptFailed: "O script da página não conseguiu concluir a ação",
    contentScriptBlocked: "O navegador bloqueou o acesso da extensão à página do Steam. Normalmente é um perfil do Microsoft Edge corrompido: abra edge://settings/resetProfileSettings e redefina as configurações, ou use outro perfil ou navegador.",
    contentScriptNoResponse: "O script da página não respondeu",
    uploadTimeout: "O Steam não terminou o envio a tempo",
    uploadWorkerInterrupted: "O processo de envio foi interrompido. Inicie o envio novamente.",
    uploadFailed: "Falha no envio",
    steamProcessingError: "O Steam rejeitou o arquivo durante o processamento. Abra o debug log para ver URL, título e campos do formulário."
  }
};

function queueLang() {
  return activeQueue?.lang || normalizeErrorLang(chrome.i18n?.getUILanguage?.()) || "en";
}

function qmsg(key, lang = queueLang()) {
  const normalizedLang = normalizeErrorLang(lang);
  return errorMessages[normalizedLang]?.[key] || errorMessages.en[key] || key;
}

function normalizeErrorLang(lang) {
  const normalizedLang = String(lang || "").toLowerCase().replace("_", "-");
  if (normalizedLang === "pt" || normalizedLang === "pt-br") return "pt_BR";
  const shortLang = normalizedLang.split("-")[0];
  return errorMessages[shortLang] ? shortLang : "en";
}

chrome.runtime.onConnect.addListener(port => {
  if (port.name !== "upload-progress") return;

  progressPagePort = port;
  port.onMessage.addListener(() => {});
  port.onDisconnect.addListener(() => {
    if (progressPagePort === port) {
      progressPagePort = null;
    }
  });
});

chrome.tabs.onRemoved.addListener(removedTabId => {
  if (!activeQueue) return;
  if (!["starting", "running"].includes(activeQueue.status)) return;
  if (removedTabId !== activeQueue.uploadTabId) return;

  handleUploadTabClosed(removedTabId);
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "openTabWithFile") {
    openLegacyUploadTab(message)
      .then(() => sendResponse({ ok: true }))
      .catch(error => {
        sendResponse({ ok: false, error: error?.message || String(error) });
      });
    return true;
  }

  if (message.action === "startUploadQueue") {
    startUploadQueue(message);
    sendResponse({ ok: true });
    return true;
  }

  if (message.action === "getUploadProgress") {
    chrome.storage.local.get(["uploadProgress"], data => {
      const progress = markInterruptedProgress(data.uploadProgress || null);
      if (progress !== data.uploadProgress) {
        chrome.storage.local.set({ uploadProgress: progress });
      }
      sendResponse(progress);
    });
    return true;
  }

  if (message.action === "uploadError") {
    handleUploadErrorMessage(message, sender);
    sendResponse({ ok: true });
    return true;
  }

  if (message.action === "cancelUploadQueue") {
    cancelUploadQueue();
    sendResponse({ ok: true });
    return true;
  }

  if (message.action === "uploadStage") {
    updateUploadStage(message, sender);
    sendResponse({ ok: true });
    return true;
  }

});

function openLegacyUploadTab(message) {
  const { fileBase64, index, selectedType, autoUploadEnabled, fileType, useVisibleTitles, lang } = message;
  const url = getUploadStartUrl(selectedType, index);

  return new Promise((resolve, reject) => {
    chrome.tabs.create({ url }, tab => {
      if (chrome.runtime.lastError || !tab?.id) {
        reject(new Error(qmsg("cannotOpenUploadTab")));
        return;
      }

      sendUploadToTab(tab.id, {
        index,
        fileBase64,
        selectedType,
        autoUploadEnabled: autoUploadEnabled || false,
        useVisibleTitles: useVisibleTitles !== false,
        lang,
        fileType
      }).then(resolve).catch(reject);
    });
  });
}

function startUploadQueue(message) {
  if (activeQueue?.uploadTabId) {
    removeTabSilently(activeQueue.uploadTabId);
  }

  const items = (message.items || []).map((item, position) => ({
    position,
    index: item.index,
    fileBase64: item.fileBase64,
    fileType: item.fileType,
    fileName: item.fileName || `File ${position + 1}`,
    fileSize: item.fileSize || 0,
    base64Length: item.base64Length || 0,
    base64Hash: item.base64Hash || "",
    thumb: item.thumb || "",
    status: "pending",
    stage: "pending",
    progress: 0,
    url: "",
    error: ""
  }));

  activeQueue = {
    id: Date.now().toString(),
    selectedType: message.selectedType,
    lang: normalizeErrorLang(message.lang || chrome.i18n?.getUILanguage?.()),
    items,
    currentIndex: -1,
    completed: 0,
    failed: 0,
    status: "starting",
    progressTabId: null,
    uploadTabId: null,
    profileUrl: "https://steamcommunity.com/my/"
  };

  publishProgress();

  chrome.tabs.create({
    url: chrome.runtime.getURL(`upload.html?queue=${activeQueue.id}`),
    active: true
  }, tab => {
    if (chrome.runtime.lastError || !tab?.id) {
      if (!activeQueue) return;
      activeQueue.status = "completed_with_errors";
      activeQueue.currentIndex = -1;
        activeQueue.items.forEach(item => {
        if (item.status === "pending") {
          item.status = "error";
          item.stage = "error";
          item.error = qmsg("cannotOpenUploadProgressPage");
        }
      });
      activeQueue.failed = activeQueue.items.filter(item => item.status === "error").length;
      publishProgress();
      return;
    }
    if (!activeQueue) return;
    activeQueue.progressTabId = tab.id || null;
    activeQueue.status = "running";
    publishProgress();
    processNextQueueItem();
  });
}

async function processNextQueueItem() {
  if (!activeQueue) return;

  const queueId = activeQueue.id;
  const nextIndex = activeQueue.items.findIndex(item => item.status === "pending");
  if (nextIndex === -1) {
    activeQueue.status = activeQueue.failed > 0 ? "completed_with_errors" : "completed";
    activeQueue.currentIndex = -1;
    publishProgress();
    closeUploadTab();
    return;
  }

  activeQueue.currentIndex = nextIndex;
  const item = activeQueue.items[nextIndex];
  item.status = "opening";
  item.stage = "opening_page";
  item.progress = 8;
  publishProgress();
  let tabId = null;

  try {
    tabId = await openOrReuseUploadTab(item.index);
    if (!activeQueue || activeQueue.id !== queueId) return;
    const uploadAbortPromise = createUploadAbortPromise(tabId);
    activeQueue.uploadTabId = tabId;
    item.status = "uploading";
    item.stage = "page_ready";
    item.progress = 15;
    publishProgress();

    await Promise.race([
      sendUploadToTab(tabId, {
        index: item.index,
        fileBase64: item.fileBase64,
        fileName: item.fileName,
        fileSize: item.fileSize,
        base64Length: item.base64Length,
        base64Hash: item.base64Hash,
        selectedType: activeQueue.selectedType,
        autoUploadEnabled: true,
        useVisibleTitles: true,
        lang: activeQueue.lang,
        fileType: item.fileType
      }),
      uploadAbortPromise
    ]);
    if (!activeQueue || activeQueue.id !== queueId) return;

    // The content script owns the bytes from here on; holding a second copy of
    // every file for the whole queue is what makes this worker fat enough for
    // the browser to evict it mid-upload.
    item.fileBase64 = "";

    const previousResultUrls = activeQueue.items
      .map(queueItem => queueItem.url)
      .filter(Boolean);
    const resultUrl = await Promise.race([
      waitForResultUrl(tabId, previousResultUrls, activeQueue.selectedType),
      uploadAbortPromise
    ]);
    if (!activeQueue || activeQueue.id !== queueId) return;

    item.status = "done";
    item.stage = "done";
    item.progress = 100;
    item.url = resultUrl;
    activeQueue.completed += 1;
    publishProgress();

    setTimeout(processNextQueueItem, 700);
  } catch (error) {
    clearUploadAbortPromise(tabId);
    if (!activeQueue || activeQueue.id !== queueId) return;
    if (!item || item._backgroundHandledUploadTabClosed) {
      item && (item._backgroundHandledUploadTabClosed = false);
      return;
    }
    if (item._backgroundHandledSteamError) {
      item._backgroundHandledSteamError = false;
      setTimeout(processNextQueueItem, 700);
      return;
    }
    item.status = "error";
    item.stage = "error";
    item.progress = Math.max(item.progress || 0, 100);
    item.error = error?.message || qmsg("uploadFailed");
    item.errorKind = error?.code || "";
    activeQueue.failed += 1;
    publishProgress();
    setTimeout(processNextQueueItem, 700);
  } finally {
    if (activeQueue?.id === queueId) {
      clearUploadAbortPromise(activeQueue.uploadTabId);
    }
  }
}

function createUploadAbortPromise(tabId) {
  if (!tabId) return Promise.reject(new Error(qmsg("uploadTabMissing")));
  const existing = uploadAbortWaiters.get(tabId);
  if (existing) return existing.promise;

  let reject;
  const promise = new Promise((_, rejectFn) => {
    reject = rejectFn;
  });
  uploadAbortWaiters.set(tabId, { promise, reject, settled: false });
  return promise;
}

function abortUploadPromise(tabId, error) {
  const waitEntry = uploadAbortWaiters.get(tabId);
  if (!waitEntry || waitEntry.settled) return false;
  waitEntry.settled = true;
  waitEntry.reject(error instanceof Error ? error : new Error(String(error || qmsg("uploadFailed"))));
  uploadAbortWaiters.delete(tabId);
  return true;
}

function clearUploadAbortPromise(tabId) {
  const waitEntry = uploadAbortWaiters.get(tabId);
  if (!waitEntry) return false;
  waitEntry.settled = true;
  uploadAbortWaiters.delete(tabId);
  return true;
}

function handleUploadErrorMessage(message, sender) {
  if (!activeQueue || !sender?.tab?.id) return;
  if (activeQueue.uploadTabId !== sender.tab.id) return;

  const item = activeQueue.items[activeQueue.currentIndex];
  if (!item || item.status === "done" || item.status === "error") return;

  item.status = "error";
  item.stage = "error";
  item.progress = Math.max(item.progress || 0, 100);
  item.error = resolveUploadErrorMessage(message, activeQueue?.lang);
  item._backgroundHandledSteamError = true;
  activeQueue.failed += 1;
  publishProgress();

  abortUploadPromise(sender.tab.id, new Error(item.error));
}

function resolveUploadErrorMessage(message, lang) {
  const normalizedLang = normalizeErrorLang(lang || queueLang());
  const errorType = String(message?.errorType || "").trim();

  if (errorType === "steamCloudQuotaExceeded") {
    return steamCloudQuotaExceededMessages[normalizedLang] || steamCloudQuotaExceededMessages.en;
  }

  const localizedErrorTypeMessage = qmsg(errorType, lang);
  if (errorType && localizedErrorTypeMessage !== errorType) {
    return localizedErrorTypeMessage;
  }

  if (message?.message) return message.message;

  return qmsg("uploadFailed", lang);
}

function openOrReuseUploadTab(index) {
  const selectedType = activeQueue?.selectedType || "";
  const url = getUploadStartUrl(selectedType, index);

  return new Promise((resolve, reject) => {
    if (activeQueue?.uploadTabId) {
      chrome.tabs.update(activeQueue.uploadTabId, { url, active: false }, tab => {
        if (chrome.runtime.lastError || !tab?.id) {
          reject(new Error(qmsg("cannotReuseUploadTab")));
          return;
        }
        waitForEditUploadPage(tab.id, index, selectedType).then(resolve).catch(reject);
      });
      return;
    }

    chrome.tabs.create({ url, active: false }, tab => {
      if (chrome.runtime.lastError || !tab?.id) {
        reject(new Error(qmsg("cannotOpenUploadTab")));
        return;
      }
      waitForEditUploadPage(tab.id, index, selectedType).then(resolve).catch(reject);
    });
  });
}

function getUploadStartUrl(selectedType, index) {
  if (selectedType === "guide") {
    return "https://steamcommunity.com/sharedfiles/editguide/?appid=760";
  }
  if (selectedType === "workshop") {
    // Workshop showcase upload uses the regular artwork edit form plus hidden workshop fields.
    // This mirrors the known manual Steam console snippet flow.
    return `https://steamcommunity.com/sharedfiles/edititem/767/3/#${index}`;
  }
  return `https://steamcommunity.com/sharedfiles/edititem/767/3/#${index}`;
}

function waitForEditUploadPage(tabId, index, selectedType) {
  return new Promise((resolve, reject) => {
    const timeoutMs = 30000;
    let settled = false;

    const cleanup = () => {
      clearTimeout(timeoutId);
      chrome.tabs.onUpdated.removeListener(onUpdated);
      chrome.tabs.onRemoved.removeListener(onRemoved);
    };

    const fail = error => {
      if (settled) return;
      settled = true;
      cleanup();
      reject(error);
    };

    const timeoutId = setTimeout(() => {
      fail(new Error(qmsg("uploadPageTimeout")));
    }, timeoutMs);

    const finish = () => {
      if (settled) return;
      settled = true;
      cleanup();
      setTimeout(() => resolve(tabId), 400);
    };

    const isTargetReady = tab => {
      const url = tab?.url || "";
      return tab?.status === "complete" && isEditUploadUrl(url, index, selectedType);
    };

    const onUpdated = (updatedTabId, changeInfo, tab) => {
      if (updatedTabId !== tabId) return;
      if (changeInfo.status === "complete" && isEditUploadUrl(tab?.url || "", index, selectedType)) {
        finish();
      }
    };

    const onRemoved = removedTabId => {
      if (removedTabId === tabId) {
        fail(new Error(qmsg("uploadTabClosed")));
      }
    };

    chrome.tabs.onUpdated.addListener(onUpdated);
    chrome.tabs.onRemoved.addListener(onRemoved);
    chrome.tabs.get(tabId, tab => {
      if (chrome.runtime.lastError) {
        fail(new Error(qmsg("uploadTabUnavailable")));
        return;
      }
      if (isTargetReady(tab)) finish();
    });
  });
}

function isEditUploadUrl(url, index, selectedType) {
  if (selectedType === "guide") {
    return url.includes("steamcommunity.com/sharedfiles/editguide/");
  }
  if (selectedType === "workshop") {
    return url.includes("steamcommunity.com/sharedfiles/edititem/767/3/")
      || url.includes("steamcommunity.com/workshop/edititem/767/3/")
      || url.includes("steamcommunity.com/workshop/edititem/");
  }

  return url.includes("steamcommunity.com/sharedfiles/edititem/767/3/");
}

function sendUploadToTab(tabId, payload) {
  return new Promise((resolve, reject) => {
    const maxRetries = 30;
    const delay = 300;
    // A page that is merely slow eventually answers. A content script that the
    // browser refused to run never does, and every single retry comes back with
    // "receiving end does not exist" — that signature earns its own message.
    let sawOnlyNoReceiver = true;

    const trySend = (retry = 0) => {
      if (!tabId) {
        reject(new Error(qmsg("uploadTabMissing")));
        return;
      }

      chrome.tabs.sendMessage(tabId, {
        type: "uploadGif",
        index: payload.index,
        fileBase64: payload.fileBase64,
        fileName: payload.fileName,
        fileSize: payload.fileSize,
        base64Length: payload.base64Length,
        base64Hash: payload.base64Hash,
        selectedType: payload.selectedType,
        autoUploadEnabled: payload.autoUploadEnabled,
        useVisibleTitles: payload.useVisibleTitles !== false,
        lang: normalizeErrorLang(payload.lang || queueLang()),
        fileType: payload.fileType
      }, response => {
        const lastError = chrome.runtime.lastError?.message || "";
        if (lastError && isMissingTabError(lastError)) {
          reject(new Error(qmsg("uploadTabClosed")));
          return;
        }

        if (response?.ok === false) {
          reject(new Error(response.error || qmsg("contentScriptFailed")));
          return;
        }

        if (lastError || response !== "ok" && !response?.ok) {
          if (!isNoReceiverError(lastError)) sawOnlyNoReceiver = false;

          if (retry < maxRetries) {
            setTimeout(() => trySend(retry + 1), delay);
            return;
          }
          const blocked = !response?.error && sawOnlyNoReceiver;
          const failure = new Error(
            response?.error
            || qmsg(blocked ? "contentScriptBlocked" : "contentScriptNoResponse")
          );
          if (blocked) failure.code = "blocked";
          reject(failure);
          return;
        }

        resolve();
      });
    };

    trySend();
  });
}

function waitForResultUrl(tabId, ignoredUrls = [], selectedType = "") {
  return new Promise((resolve, reject) => {
    const timeoutMs = selectedType === "workshop" ? 30000 : 120000;
    const ignored = new Set(ignoredUrls);
    const ignoredIds = new Set(ignoredUrls.map(getResultId).filter(Boolean));
    let settled = false;

    const cleanup = () => {
      clearTimeout(timeoutId);
      chrome.tabs.onUpdated.removeListener(onUpdated);
      chrome.tabs.onRemoved.removeListener(onRemoved);
    };

    const fail = error => {
      if (settled) return;
      settled = true;
      cleanup();
      reject(error);
    };

    const timeoutId = setTimeout(() => {
      fail(new Error(qmsg("uploadTimeout")));
    }, timeoutMs);

    const finish = url => {
      if (settled) return;
      settled = true;
      cleanup();
      resolve(url);
    };

    const onUpdated = (updatedTabId, changeInfo, tab) => {
      if (updatedTabId !== tabId) return;

      const url = changeInfo.url || tab?.url || "";
      if (isNewResultUrl(url, ignored, ignoredIds, selectedType)) {
        finish(url);
        return;
      }

      if (changeInfo.status === "complete") {
        if (isSteamProcessingErrorTab(tab, selectedType)) {
          fail(new Error(qmsg("steamProcessingError")));
          return;
        }
        chrome.tabs.get(tabId, currentTab => {
          if (chrome.runtime.lastError) return;
          if (isSteamProcessingErrorTab(currentTab, selectedType)) {
            fail(new Error(qmsg("steamProcessingError")));
          }
        });
      }
    };

    const onRemoved = removedTabId => {
      if (removedTabId === tabId) {
        fail(new Error(qmsg("uploadTabClosed")));
      }
    };

    chrome.tabs.onUpdated.addListener(onUpdated);
    chrome.tabs.onRemoved.addListener(onRemoved);

    chrome.tabs.get(tabId, tab => {
      if (chrome.runtime.lastError) {
        fail(new Error(qmsg("uploadTabUnavailable")));
        return;
      }
      if (isNewResultUrl(tab?.url || "", ignored, ignoredIds, selectedType)) {
        finish(tab.url);
        return;
      }
      if (isSteamProcessingErrorTab(tab, selectedType)) {
        fail(new Error(qmsg("steamProcessingError")));
      }
    });
  });
}

function isResultUrl(url, selectedType = "") {
  const value = String(url || "");
  if (/steamcommunity\.com\/sharedfiles\/filedetails\/\?id=\d+/i.test(value)) return true;

  // Steam Workshop uploads can briefly land on fileuploadsuccess=25 and still
  // use the page title "Steam Community :: Error". In practice the item may
  // already be created, so for Workshop this URL is the safest success signal.
  if (selectedType === "workshop" && /steamcommunity\.com\/sharedfiles\/filedetails\/\?fileuploadsuccess=25/i.test(value)) {
    return true;
  }

  return false;
}

function isWorkshopUploadSuccessUrl(url) {
  return /steamcommunity\.com\/sharedfiles\/filedetails\/\?.*fileuploadsuccess=\d+/i.test(String(url || ""));
}

function isSteamProcessingErrorTab(tab, selectedType = "") {
  const url = String(tab?.url || "");
  const title = String(tab?.title || "");

  // For Workshop this URL can be a false-negative page title: Steam says Error
  // while the workshop/artwork entry is already created. Do not fail the queue.
  if (selectedType === "workshop" && isWorkshopUploadSuccessUrl(url)) return false;

  return /steamcommunity\.com/i.test(url) && /\berror\b/i.test(title);
}

function isNewResultUrl(url, ignoredUrls, ignoredIds, selectedType = "") {
  if (!isResultUrl(url, selectedType) || ignoredUrls.has(url)) return false;
  if (selectedType === "guide" && /[?&]preview=true/i.test(url)) return false;

  // Workshop success sometimes has no id in the URL, only fileuploadsuccess=25.
  // Treat it as a completed upload so the UI does not show a false error.
  if (selectedType === "workshop" && isWorkshopUploadSuccessUrl(url)) return true;

  const resultId = getResultId(url);
  return !resultId || !ignoredIds.has(resultId);
}

function getResultId(url) {
  const match = String(url || "").match(/[?&]id=(\d+)/i);
  return match ? match[1] : "";
}

function updateUploadStage(message, sender) {
  if (!activeQueue || sender.tab?.id !== activeQueue.uploadTabId) return;

  const item = activeQueue.items[activeQueue.currentIndex];
  if (!item || item.status === "done" || item.status === "error") return;

  item.status = message.status || item.status || "uploading";
  item.stage = message.stage || item.stage || "uploading";
  item.progress = Math.max(item.progress || 0, normalizeItemProgress(message.progress));
  publishProgress();
}

function normalizeItemProgress(progress) {
  const value = Number(progress);
  if (!Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(99, Math.round(value)));
}

function publishProgress() {
  if (!activeQueue) return;

  const progress = {
    id: activeQueue.id,
    selectedType: activeQueue.selectedType,
    lang: activeQueue.lang,
    status: activeQueue.status,
    total: activeQueue.items.length,
    completed: activeQueue.completed,
    failed: activeQueue.failed,
    currentIndex: activeQueue.currentIndex,
    profileUrl: activeQueue.profileUrl,
    items: activeQueue.items.map(item => ({
      position: item.position,
      index: item.index,
      fileName: item.fileName,
      fileType: item.fileType,
      fileSize: item.fileSize,
      base64Length: item.base64Length,
      base64Hash: item.base64Hash,
      thumb: item.thumb,
      errorKind: item.errorKind || "",
      status: item.status,
      stage: item.stage,
      progress: item.progress,
      url: item.url,
      error: item.error
    }))
  };

  chrome.storage.local.set({ uploadProgress: progress });
}

function markInterruptedProgress(progress) {
  if (activeQueue || !progress || !["starting", "running"].includes(progress.status)) {
    return progress;
  }

  const items = (progress.items || []).map(item => {
    if (["done", "error", "cancelled"].includes(item.status)) return item;

    return {
      ...item,
      status: "error",
      stage: "error",
      progress: Math.max(Number(item.progress) || 0, 100),
      error: qmsg("uploadWorkerInterrupted", progress?.lang)
    };
  });

  return {
    ...progress,
    status: "completed_with_errors",
    currentIndex: -1,
    failed: items.filter(item => item.status === "error").length,
    completed: items.filter(item => item.status === "done").length,
    items
  };
}

function closeUploadTab() {
  if (!activeQueue?.uploadTabId) return;

  const tabId = activeQueue.uploadTabId;
  if (activeQueue.selectedType === "guide") {
    chrome.tabs.sendMessage(tabId, { type: "cancelGuideUpload" }, () => {
      void chrome.runtime.lastError;
    });
  }
  activeQueue.uploadTabId = null;
  clearUploadAbortPromise(tabId);
  removeTabSilently(tabId);
}

function handleUploadTabClosed(closedTabId) {
  if (!activeQueue || activeQueue.uploadTabId !== closedTabId) return;
  if (!["starting", "running"].includes(activeQueue.status)) return;

  const message = qmsg("uploadTabClosed");
  const currentItem = activeQueue.items[activeQueue.currentIndex];
  if (currentItem && !["done", "error", "cancelled"].includes(currentItem.status)) {
    currentItem.status = "error";
    currentItem.stage = "error";
    currentItem.progress = Math.max(currentItem.progress || 0, 100);
    currentItem.error = message;
    currentItem._backgroundHandledUploadTabClosed = true;
    activeQueue.failed = Math.max(activeQueue.failed, 0) + 1;
  }

  activeQueue.completed = activeQueue.items.filter(item => item.status === "done").length;
  const hasPending = activeQueue.items.some(item => item.status === "pending");
  activeQueue.status = hasPending ? "running" : "completed_with_errors";
  activeQueue.currentIndex = hasPending ? -1 : -1;
  activeQueue.uploadTabId = null;
  abortUploadPromise(closedTabId, new Error(message));
  clearUploadAbortPromise(closedTabId);
  publishProgress();

  if (hasPending) {
    setTimeout(processNextQueueItem, 700);
  }
}

function removeTabSilently(tabId) {
  if (!tabId) return;

  chrome.tabs.remove(tabId, () => {
    // The tab may already be gone if Steam or the user closed it.
    void chrome.runtime.lastError;
  });
}

function isMissingTabError(message) {
  return /no tab with id|tab.*not found|cannot find tab/i.test(String(message || ""));
}

function isNoReceiverError(message) {
  return /could not establish connection|receiving end does not exist/i.test(String(message || ""));
}

function cancelUploadQueue() {
  if (!activeQueue) return;

  activeQueue.status = "cancelled";
  activeQueue.currentIndex = -1;
  activeQueue.items.forEach(item => {
    if (["pending", "opening", "uploading", "saving"].includes(item.status)) {
      item.status = "cancelled";
      item.stage = "cancelled";
    }
  });
  publishProgress();
  if (activeQueue.selectedType === "guide" && activeQueue.uploadTabId) {
    chrome.tabs.sendMessage(activeQueue.uploadTabId, { type: "cancelGuideUpload" }, () => {
      void chrome.runtime.lastError;
    });
  }
  closeUploadTab();
  activeQueue = null;
}
