// Accessing localStorage throws SecurityError when the browser blocks storage
// for the page. Unguarded, that kills the whole content script before the
// onMessage listener below is ever registered.
const sguStore = {
    get(key) {
        try { return window.localStorage.getItem(key); } catch (_) { return null; }
    },
    set(key, value) {
        try { window.localStorage.setItem(key, value); } catch (_) {}
    },
    remove(key) {
        try { window.localStorage.removeItem(key); } catch (_) {}
    }
};

let guideUploadInProgress = sguStore.get('guideUploadInProgress') === 'true';
const GUIDE_AUTO_UPLOAD_KEY = "guideAutoUploadEnabled";
const GUIDE_AUTO_STEP_KEY = "guideAutoStep";
const STEAM_CLOUD_QUOTA_ERROR_TEXTS = [
    "You have exceeded your Steam Cloud quota"
];

let steamCloudQuotaMonitorId = null;
let steamCloudQuotaObserver = null;
let steamCloudQuotaNotified = false;
let steamCloudQuotaObservedType = "";

const WORKSHOP_STEAM_TITLE = " ᠌᠌ ᠌᠌ ᠌᠌ ᠌᠌ ᠌᠌ ᠌";

function selectorInfo(selector) {
    const el = document.querySelector(selector);
    if (!el) return { selector, found: false };
    return {
        selector,
        found: true,
        tag: el.tagName,
        id: el.id || "",
        name: el.getAttribute("name") || "",
        type: el.getAttribute("type") || "",
        value: typeof el.value === "string" ? el.value : "",
        checked: typeof el.checked === "boolean" ? el.checked : undefined,
        files: el.files ? Array.from(el.files).map(file => ({ name: file.name, size: file.size, type: file.type })) : undefined
    };
}

function collectWorkshopSnapshot() {
    const selectors = [
        "#ConsumerAppID", "[name=ConsumerAppID]", "#consumer_app_id", "[name=consumer_app_id]", "#appid", "[name=appid]",
        "#file_type", "[name=file_type]",
        "#visibility", "[name=visibility]",
        "#title", "[name=title]",
        "#agree_terms", "[name=agree_terms]",
        "#file", "#file_1", "input[type=file]"
    ];
    const form = document.querySelector("form") || document.querySelector("#SubmitItemForm");
    const buttons = Array.from(document.querySelectorAll("[onclick], button, input[type=submit], a[href]"))
        .slice(0, 30)
        .map(el => ({ tag: el.tagName, id: el.id || "", text: (el.innerText || el.value || "").trim().slice(0, 80), onclick: (el.getAttribute("onclick") || "").slice(0, 160), href: (el.getAttribute("href") || "").slice(0, 160) }));
    return {
        href: location.href,
        title: document.title,
        readyState: document.readyState,
        bodyTextStart: (document.body?.innerText || "").replace(/\s+/g, " ").slice(0, 700),
        form: form ? { id: form.id || "", name: form.getAttribute("name") || "", action: form.getAttribute("action") || "", method: form.getAttribute("method") || "", enctype: form.getAttribute("enctype") || "" } : null,
        fields: selectors.map(selectorInfo),
        buttons
    };
}

function base64DebugInfo(dataUrl) {
    try {
        const raw = atob(String(dataUrl || "").split(",")[1] || "");
        const toHex = s => Array.from(s).map(ch => ch.charCodeAt(0).toString(16).padStart(2, "0")).join(" ");
        return { rawBytes: raw.length, first16: toHex(raw.slice(0, 16)), last16: toHex(raw.slice(Math.max(0, raw.length - 16))) };
    } catch (error) {
        return { error: error?.message || String(error) };
    }
}

function detectSteamProcessingErrorPage() {
    const title = document.title || "";
    const text = (document.body?.innerText || "").replace(/\s+/g, " ");
    if (/steamcommunity\.com/i.test(location.href) && (/(^|\b)error(\b|$)/i.test(title) || /sorry|error processing|processing the file|there was a problem/i.test(text))) {
        const details = collectWorkshopSnapshot();
        try {
            chrome.runtime.sendMessage({
                action: "uploadError",
                errorType: "steamProcessingError",
                message: "Steam rejected the upload while processing the file",
                details
            });
        } catch (_) {}
    }
}
setTimeout(detectSteamProcessingErrorPage, 700);
setTimeout(detectSteamProcessingErrorPage, 2500);


const contentMessages = {
    ru: {
        steamFileInputNotFound: "Не найдено поле выбора файла Steam",
        steamSaveButtonNotFound: "Не найдена кнопка сохранения Steam",
        steamGuideButtonNotFound: "Не найдена кнопка руководства Steam",
steamCloudQuotaExceeded: "Превышена квота Steam Cloud. Удалите часть файлов из Steam Cloud и повторите попытку.",
        guideButtonTimeout: "Не удалось дождаться кнопки Steam Guide",
        elementNotFound: "{selector} не найден после {timeout} мс",
        pageFunctionUnavailable: "{name} недоступна на этой странице Steam",
        unknownGuideAction: "Неизвестное действие руководства: {action}",
        emptyGuideAction: "пусто"
    },
    en: {
        steamFileInputNotFound: "Steam file input not found",
        steamSaveButtonNotFound: "Steam save button not found",
        steamGuideButtonNotFound: "Steam guide button not found",
        steamCloudQuotaExceeded: "Steam Cloud quota exceeded. Remove some files from Steam Cloud and retry.",
        guideButtonTimeout: "Steam guide button was not found in time",
        elementNotFound: "{selector} not found after {timeout}ms",
        pageFunctionUnavailable: "{name} is not available on this Steam page",
        unknownGuideAction: "Unknown guide action: {action}",
        emptyGuideAction: "empty"
    },
    de: {
        steamFileInputNotFound: "Steam-Dateifeld nicht gefunden",
        steamSaveButtonNotFound: "Steam-Speichern-Schaltfläche nicht gefunden",
        steamGuideButtonNotFound: "Steam-Guide-Schaltfläche nicht gefunden",
steamCloudQuotaExceeded: "Steam Cloud-Kontingent erreicht. Entferne einige Dateien aus Steam Cloud und versuche es erneut.",
        guideButtonTimeout: "Steam-Guide-Schaltfläche wurde nicht rechtzeitig gefunden",
        elementNotFound: "{selector} nach {timeout} ms nicht gefunden",
        pageFunctionUnavailable: "{name} ist auf dieser Steam-Seite nicht verfügbar",
        unknownGuideAction: "Unbekannte Guide-Aktion: {action}",
        emptyGuideAction: "leer"
    },
    tr: {
        steamFileInputNotFound: "Steam dosya alanı bulunamadı",
        steamSaveButtonNotFound: "Steam kaydetme düğmesi bulunamadı",
        steamGuideButtonNotFound: "Steam rehber düğmesi bulunamadı",
steamCloudQuotaExceeded: "Steam Cloud kotası aşıldı. Steam Cloud'dan bazı dosyaları kaldırıp tekrar deneyin.",
        guideButtonTimeout: "Steam rehber düğmesi zamanında bulunamadı",
        elementNotFound: "{selector}, {timeout} ms sonra bulunamadı",
        pageFunctionUnavailable: "{name} bu Steam sayfasında kullanılamıyor",
        unknownGuideAction: "Bilinmeyen rehber işlemi: {action}",
        emptyGuideAction: "boş"
    },
    es: {
        steamFileInputNotFound: "No se encontró el campo de archivo de Steam",
        steamSaveButtonNotFound: "No se encontró el botón de guardar de Steam",
        steamGuideButtonNotFound: "No se encontró el botón de guía de Steam",
steamCloudQuotaExceeded: "Se ha superado la cuota de Steam Cloud. Elimina algunos archivos de Steam Cloud y vuelve a intentarlo.",
        guideButtonTimeout: "No se encontró a tiempo el botón de guía de Steam",
        elementNotFound: "{selector} no se encontró después de {timeout} ms",
        pageFunctionUnavailable: "{name} no está disponible en esta página de Steam",
        unknownGuideAction: "Acción de guía desconocida: {action}",
        emptyGuideAction: "vacía"
    },
    fr: {
        steamFileInputNotFound: "Champ de fichier Steam introuvable",
        steamSaveButtonNotFound: "Bouton d'enregistrement Steam introuvable",
        steamGuideButtonNotFound: "Bouton de guide Steam introuvable",
steamCloudQuotaExceeded: "Quota Steam Cloud dépassé. Supprimez quelques fichiers de Steam Cloud et réessayez.",
        guideButtonTimeout: "Le bouton de guide Steam n'a pas été trouvé à temps",
        elementNotFound: "{selector} introuvable après {timeout} ms",
        pageFunctionUnavailable: "{name} n'est pas disponible sur cette page Steam",
        unknownGuideAction: "Action de guide inconnue : {action}",
        emptyGuideAction: "vide"
    },
    pl: {
        steamFileInputNotFound: "Nie znaleziono pola wyboru pliku Steam",
        steamSaveButtonNotFound: "Nie znaleziono przycisku zapisu Steam",
        steamGuideButtonNotFound: "Nie znaleziono przycisku poradnika Steam",
        steamCloudQuotaExceeded: "Przekroczono limit Steam Cloud. Usuń część plików ze Steam Cloud i spróbuj ponownie.",
        guideButtonTimeout: "Przycisk poradnika Steam nie pojawił się na czas",
        elementNotFound: "Nie znaleziono {selector} po {timeout} ms",
        pageFunctionUnavailable: "Funkcja {name} jest niedostępna na tej stronie Steam",
        unknownGuideAction: "Nieznane działanie poradnika: {action}",
        emptyGuideAction: "puste"
    },
    pt_BR: {
        steamFileInputNotFound: "Campo de arquivo do Steam não encontrado",
        steamSaveButtonNotFound: "Botão de salvar do Steam não encontrado",
        steamGuideButtonNotFound: "Botão de guia do Steam não encontrado",
steamCloudQuotaExceeded: "A cota do Steam Cloud foi excedida. Remova alguns arquivos do Steam Cloud e tente novamente.",
        guideButtonTimeout: "O botão de guia do Steam não foi encontrado a tempo",
        elementNotFound: "{selector} não encontrado após {timeout} ms",
        pageFunctionUnavailable: "{name} não está disponível nesta página do Steam",
        unknownGuideAction: "Ação de guia desconhecida: {action}",
        emptyGuideAction: "vazia"
    }
};

let currentContentLang = normalizeContentLang(chrome?.i18n?.getUILanguage?.() || navigator.language);

function contentLang() {
    return currentContentLang;
}

function cmsg(key, values = {}) {
    const lang = contentLang();
    const template = contentMessages[lang]?.[key] || contentMessages.en[key] || key;
    return template.replace(/\{(\w+)\}/g, (_, name) => values[name]);
}

function normalizeContentLang(lang) {
    const normalizedLang = String(lang || "").toLowerCase().replace("_", "-");
    if (normalizedLang === "pt" || normalizedLang === "pt-br") return "pt_BR";
    const shortLang = normalizedLang.split("-")[0];
    return contentMessages[shortLang] ? shortLang : "en";
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
    if (msg.type === "cancelGuideUpload") {
        clearGuideAutoFlow();
        sendResponse({ ok: true });
        return true;
    }

    if (msg.type === "uploadGif" && msg.fileBase64) {
        currentContentLang = normalizeContentLang(msg.lang || currentContentLang);
        if (msg.selectedType === "guide") {
            guideUploadInProgress = true;
            sguStore.set('guideUploadInProgress', 'true');
            sguStore.set(GUIDE_AUTO_UPLOAD_KEY, msg.autoUploadEnabled === false ? 'false' : 'true');
            sguStore.set(GUIDE_AUTO_STEP_KEY, 'form');
        }
        const fileMeta = {
            fileName: msg.fileName || "",
            fileSize: msg.fileSize || 0,
            base64Length: msg.base64Length || 0,
            base64Hash: msg.base64Hash || ""
        };

        main(msg.index, msg.fileBase64, msg.selectedType, msg.autoUploadEnabled ?? true, msg.fileType, msg.useVisibleTitles !== false, fileMeta)
            .then(() => sendResponse({
                ok: true,
                debug: msg.selectedType === "workshop" ? {
                    href: location.href,
                    title: document.title,
                    snapshot: collectWorkshopSnapshot()
                } : undefined
            }))
            .catch(error => {
                sendResponse({ ok: false, error: error?.message || String(error) });
            });
        return true;
    }
});

async function main(index, fileBase64, selectedType, autoUploadEnabled, fileType = "gif", useVisibleTitles = true, fileMeta = {}) {
    steamCloudQuotaObservedType = selectedType || "";
    startSteamCloudQuotaMonitor();
    sendUploadStage(selectedType, "preparing_form", 18, "uploading");

    const file = base64ToFile(fileBase64, fileMeta.fileName || `upload_${index + 1}.${fileType}`, fileType, selectedType);
    const input = document.querySelector("#file_1") || document.querySelector("#file");
    if (!input) {
        stopSteamCloudQuotaMonitor();
        throw new Error(cmsg("steamFileInputNotFound"));
    }
    sendUploadStage(selectedType, "file_input_found", 24, "uploading");

    // Workshop fields must be set before Steam's file onchange runs.
    // Old manual/legacy flow sets #ConsumerAppID, file_type and visibility before saving;
    // doing it before file attach prevents Steam from processing it as normal Artwork first.
    if (selectedType === "workshop") {
        await applyWorkshopFieldsStrict("before_file_attach");
    }

    const dataTransfer = new DataTransfer();
    dataTransfer.items.add(file);
    input.files = dataTransfer.files;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
    sendUploadStage(selectedType, "file_attached", 36, "uploading");

    const titleInput = document.querySelector("#title");
    if (titleInput) titleInput.value = selectedType === "workshop" ? WORKSHOP_STEAM_TITLE : "\u3164";
    sendUploadStage(selectedType, "title_inserted", 48, "uploading");

    const agreeCheckbox = document.querySelector("#agree_terms");
    if (agreeCheckbox) agreeCheckbox.checked = true;
    sendUploadStage(selectedType, "terms_checked", 58, "uploading");
    if (titleInput) titleInput.value = getUploadTitle(selectedType, index, useVisibleTitles);
    if (selectedType === "workshop") {
        await applyWorkshopFieldsStrict("after_basic_fields");
    }

    if (selectedType === "guide") {
        await handleGuideShowcase();
        startGuideFlowMonitoring();
        if (autoUploadEnabled) {
            sendUploadStage(selectedType, "guide_save_continue", 72, "saving");
            await waitForGuideButtonAndClick("guide_save_continue", [
                'a[href="javascript:SubmitGuide();"]',
                'a.btn_blue_white_innerfade:contains("Save and Continue")',
                'a.btn_blue_white_innerfade:contains("Save")',
                'a.btn_blue_white_innerfade'
            ], "save_submitted");
        } else {
            sendUploadStage(selectedType, "manual_save_ready", 72, "uploading");
        }
        stopSteamCloudQuotaMonitor();
        return;
    }

    // Оптимальная версия для фото с небольшими задержками
    if (fileType === "gif") {
        disableSaveButton();
        sendUploadStage(selectedType, "waiting_preview", 66, "uploading");
        await waitForElement("#PreviewImage, #previewImage, .js-pagedpreview", 12000)
            .catch(error => {
                if (selectedType === "workshop") {
                    return;
                }
                stopSteamCloudQuotaMonitor();
                throw error;
            });
        sendUploadStage(selectedType, "preview_ready", 76, "uploading");
        await applySizeRepeatedly(selectedType);
        sendUploadStage(selectedType, "settings_applied", 86, "uploading");
        enableSaveButton();
    } else {
        // Для PNG/JPEG - оптимальные задержки для стабильности
        disableSaveButton();
        
        // Время ожидания превью
        sendUploadStage(selectedType, "waiting_preview", 66, "uploading");
        await waitForElement("#PreviewImage, #previewImage, .js-pagedpreview", 15000);
        sendUploadStage(selectedType, "preview_ready", 76, "uploading");
        
        // Задержка после превью
        await new Promise(resolve => setTimeout(resolve, 1500));
        
        await applySizeRepeatedly(selectedType);
        await new Promise(resolve => setTimeout(resolve, 1200));
        sendUploadStage(selectedType, "settings_applied", 86, "uploading");
        enableSaveButton();
    }

    if (autoUploadEnabled) {
        // Задержка перед авто-сохранением для фото
        if (fileType !== "gif") {
            await new Promise(resolve => setTimeout(resolve, 2500));
        }
        if (selectedType === "workshop") {
            await applyWorkshopFieldsStrict("before_autosave");
        }
        sendUploadStage(selectedType, "submitting", 94, "saving");
        if (!autoSave()) {
            stopSteamCloudQuotaMonitor();
            throw new Error(cmsg("steamSaveButtonNotFound"));
        }
    } else {
        sendUploadStage(selectedType, "manual_save_ready", 94, "uploading");
        stopSteamCloudQuotaMonitor();
    }
}

function sendUploadStage(selectedType, stage, progress, status = "uploading") {
    if (typeof chrome === "undefined" || !chrome.runtime?.sendMessage) return;

    chrome.runtime.sendMessage({
        action: "uploadStage",
        stage,
        progress,
        status
    });
}

function getUploadTitle(selectedType, index, useVisibleTitles) {
    if (selectedType === "workshop") {
        return index === 0 ? WORKSHOP_STEAM_TITLE : `${WORKSHOP_STEAM_TITLE} ${index + 1}`;
    }

    return "\u3164";
}

async function handleGuideShowcase() {
    const ownershipCheckbox = document.querySelector("#ownership_check");
    if (ownershipCheckbox) {
        ownershipCheckbox.checked = true;
        ownershipCheckbox.dispatchEvent(new Event("change", { bubbles: true }));
    }

    const titleField = document.querySelector(".titleField");
    if (titleField) {
        titleField.value = "\u3164";
        titleField.dispatchEvent(new Event("input", { bubbles: true }));
    }
}

function startGuideFlowMonitoring() {
    if (guideUploadInProgress) {
        addPulseStyles();
        checkCurrentPage();
        setInterval(() => {
            if (guideUploadInProgress) {
                checkCurrentPage();
            }
        }, 500);
    }
}

function checkCurrentPage() {
    if (!guideUploadInProgress) return;
    
    const url = window.location.href;
    removeAllPulseEffects();
    const autoUploadGuide = sguStore.get(GUIDE_AUTO_UPLOAD_KEY) === 'true';
    
    if (url.includes('/sharedfiles/editguide/')) {
        const saveButton = findButtonByPatterns([
            'a[href="javascript:SubmitGuide();"]',
            'a.btn_blue_white_innerfade:contains("Save and Continue")',
            'a.btn_blue_white_innerfade:contains("Save")',
            'a.btn_blue_white_innerfade:contains("Сохранить")',
            'a.btn_blue_white_innerfade'
        ]);
        if (saveButton) addPulseEffect(saveButton, 'blue');
    }
    else if (url.includes('/sharedfiles/manageguide/')) {
        const hasEditButtons = document.querySelector('a[href*="editguidesubsection"]');
        
        if (hasEditButtons) {
            const previewBtn = findButtonByPatterns([
                'a[href*="preview=true"]',
                'a.btn_blue_white_innerfade:contains("Preview Guide")',
                'a.btn_blue_white_innerfade:contains("Просмотреть руководство")'
            ]);
            if (previewBtn) addPulseEffect(previewBtn, 'blue');
            if (autoUploadGuide && getGuideAutoStep() !== "preview_opened" && getGuideAutoStep() !== "publish_requested") {
                clickGuideButtonOnce(previewBtn, "guide_preview", 88, "preview_opened");
            }
        } else {
            const addSectionBtn = findButtonByPatterns([
                'a[href="javascript:AddNewSubSection()"]',
                'a.btn_blue_white_innerfade:contains("Add a section")',
                'a.btn_blue_white_innerfade:contains("Добавить раздел")'
            ]);
            if (addSectionBtn) addPulseEffect(addSectionBtn, 'blue');
            if (autoUploadGuide && getGuideAutoStep() !== "section_requested" && getGuideAutoStep() !== "preview_opened" && getGuideAutoStep() !== "publish_requested") {
                clickGuideButtonOnce(addSectionBtn, "guide_add_section", 80, "section_requested");
            }
        }
    }
    else if (url.includes('/sharedfiles/filedetails/') && url.includes('preview=true')) {
        const publishBtn = findButtonByPatterns([
            'a[href="javascript:PublishGuide();"]',
            'a.btn_green_white_innerfade:contains("Publish Guide")',
            'a.btn_green_white_innerfade:contains("Опубликовать руководство")',
            'a.btn_green_white_innerfade'
        ]);
        if (publishBtn) addPulseEffect(publishBtn, 'green');
        if (autoUploadGuide && getGuideAutoStep() !== "publish_requested") {
            clickGuideButtonOnce(publishBtn, "guide_publish", 96, "publish_requested");
        }
    }
    else if (url.includes('/sharedfiles/filedetails/')) {
        clearGuideAutoFlow();
    }
}

function getGuideAutoStep() {
    return sguStore.get(GUIDE_AUTO_STEP_KEY) || "";
}

function setGuideAutoStep(step) {
    sguStore.set(GUIDE_AUTO_STEP_KEY, step);
}

function clearGuideAutoFlow() {
    guideUploadInProgress = false;
    sguStore.remove('guideUploadInProgress');
    sguStore.remove(GUIDE_AUTO_UPLOAD_KEY);
    sguStore.remove(GUIDE_AUTO_STEP_KEY);
}

function clickGuideButtonOnce(button, stage, progress, nextStep) {
    if (!button || !isClickableElement(button)) return false;

    setGuideAutoStep(nextStep);
    sendUploadStage("guide", stage, progress, "saving");
    runGuidePageAction(stage, button);
    return true;
}

function runGuidePageAction(stage, button) {
    const action = getGuidePageAction(stage);
    if (!action) return;

    ensureSteamPageActionsInjected();
    setTimeout(() => {
        window.postMessage({
            source: "steam-gif-uploader",
            type: "guidePageAction",
            id: `${Date.now()}-${Math.random()}`,
            action,
            href: button?.href || "",
            errorMessages: {
                pageFunctionUnavailable: cmsg("pageFunctionUnavailable", { name: "{name}" }),
                unknownGuideAction: cmsg("unknownGuideAction", { action: "{action}" }),
                emptyGuideAction: cmsg("emptyGuideAction")
            }
        }, window.location.origin);
    }, 350);
}

function getGuidePageAction(stage) {
    if (stage === "guide_save_continue") return "submitGuide";
    if (stage === "guide_add_section") return "addSection";
    if (stage === "guide_preview") return "openPreview";
    if (stage === "guide_publish") return "publishGuide";
    return "";
}

function ensureSteamPageActionsInjected() {
    if (document.getElementById("steam-gif-uploader-page-actions")) return;

    const script = document.createElement("script");
    script.id = "steam-gif-uploader-page-actions";
    script.src = chrome.runtime.getURL("steam-page-actions.js");
    script.onload = () => script.remove();
    (document.head || document.documentElement).appendChild(script);
}



function applyWorkshopFieldsDirect(reason = "") {
    const getForm = () => document.querySelector("#SubmitItemForm")
        || document.querySelector("form[name='SubmitItemForm']")
        || document.querySelector("form[action*='sharedfiles']")
        || document.querySelector("form");

    const ensureAndSet = (selector, name, value) => {
        let elements = Array.from(document.querySelectorAll(selector));
        let created = false;
        if (!elements.length) {
            const form = getForm();
            if (form) {
                const input = document.createElement("input");
                input.type = "hidden";
                input.name = name;
                input.id = name;
                form.appendChild(input);
                elements = [input];
                created = true;
            }
        }

        elements.forEach(element => {
            try {
                element.value = String(value);
                element.setAttribute("value", String(value));
                dispatchInputEvent(element);
                element.dispatchEvent(new Event("change", { bubbles: true }));
            } catch (_) {}
        });
        return { count: elements.length, created, value: elements[0]?.value || "" };
    };

    const counts = {
        consumerAppId: ensureAndSet('[name=consumer_app_id], #consumer_app_id, [name=ConsumerAppID], #ConsumerAppID', 'consumer_app_id', 480),
        fileType: ensureAndSet('[name=file_type], #file_type', 'file_type', 0),
        visibility: ensureAndSet('[name=visibility], #visibility', 'visibility', 0)
    };

    return counts;
}

function runWorkshopPageAction(action, payload = {}, timeout = 1200) {
    return new Promise(resolve => {
        ensureSteamPageActionsInjected();
        const id = `${Date.now()}-${Math.random()}`;
        let settled = false;
        const cleanup = () => window.removeEventListener("message", onMessage);
        const finish = result => {
            if (settled) return;
            settled = true;
            cleanup();
            resolve(result);
        };
        const onMessage = event => {
            if (event.source !== window) return;
            const data = event.data || {};
            if (data.source !== "steam-gif-uploader-page" || data.type !== "workshopPageActionResult" || data.id !== id) return;
            finish(data);
        };
        window.addEventListener("message", onMessage);
        setTimeout(() => finish({ ok: false, timeout: true, action }), timeout);
        setTimeout(() => {
            try {
                window.postMessage({
                    source: "steam-gif-uploader",
                    type: "workshopPageAction",
                    id,
                    action,
                    payload
                }, window.location.origin);
            } catch (error) {
                finish({ ok: false, error: error?.message || String(error), action });
            }
        }, 50);
    });
}

async function applyWorkshopFieldsStrict(reason = "") {
    applyWorkshopFieldsDirect(reason);
    const pageResult = await runWorkshopPageAction("applyWorkshopFields", { reason });
    applyWorkshopFieldsDirect(`${reason}:after_page`);
}

function waitForGuideButtonAndClick(stage, selectors, nextStep, timeout = 12000) {
    return new Promise((resolve, reject) => {
        const interval = 250;
        let waited = 0;

        const check = () => {
            const button = findButtonByPatterns(selectors);
            if (clickGuideButtonOnce(button, stage, 74, nextStep)) {
                resolve();
                return;
            }

            waited += interval;
            if (waited >= timeout) {
                reject(new Error(cmsg("steamGuideButtonNotFound")));
                return;
            }

            setTimeout(check, interval);
        };

        check();
    });
}

function isClickableElement(element) {
    if (!element) return false;

    const style = window.getComputedStyle(element);
    return style.display !== "none"
        && style.visibility !== "hidden"
        && style.pointerEvents !== "none"
        && !element.disabled;
}

function findButtonByPatterns(selectors) {
    for (const selector of selectors) {
        if (selector.includes(':contains(')) {
            const textMatch = selector.match(/:contains\("([^"]+)"\)/);
            if (textMatch) {
                const text = textMatch[1];
                const buttons = document.querySelectorAll(selector.split(':contains')[0]);
                for (const btn of buttons) {
                    if (btn.textContent.includes(text)) return btn;
                }
            }
        } else {
            const element = document.querySelector(selector);
            if (element) return element;
        }
    }
    return null;
}

function addPulseEffect(element, color = 'blue') {
    if (!element) return;
    element.classList.add('steam-guide-pulse', `pulse-${color}`);
    element.style.position = 'relative';
    element.style.zIndex = '10000';
}

function removeAllPulseEffects() {
    const pulsedElements = document.querySelectorAll('.steam-guide-pulse');
    pulsedElements.forEach(element => {
        element.classList.remove('steam-guide-pulse', 'pulse-blue', 'pulse-green');
        element.style.position = '';
        element.style.zIndex = '';
    });
}

function addPulseStyles() {
    if (document.getElementById('steam-guide-pulse-styles')) return;
    
    const styles = `
        .steam-guide-pulse.pulse-blue { animation: pulse-blue-strong 0.7s infinite !important; }
        .steam-guide-pulse.pulse-green { animation: pulse-green-strong 0.7s infinite !important; }
        
        @keyframes pulse-blue-strong {
            0% { box-shadow: 0 0 0 0 rgba(0, 198, 255, 0.7); }
            70% { box-shadow: 0 0 0 10px rgba(0, 198, 255, 0); }
            100% { box-shadow: 0 0 0 0 rgba(0, 198, 255, 0); }
        }
        
        @keyframes pulse-green-strong {
            0% { box-shadow: 0 0 0 0 rgba(76, 175, 80, 0.7); }
            70% { box-shadow: 0 0 0 10px rgba(76, 175, 80, 0); }
            100% { box-shadow: 0 0 0 0 rgba(76, 175, 80, 0); }
        }
        
        .steam-guide-pulse { z-index: 10001 !important; position: relative !important; }
    `;
    
    const styleSheet = document.createElement('style');
    styleSheet.id = 'steam-guide-pulse-styles';
    styleSheet.textContent = styles;
    document.head.appendChild(styleSheet);
}

async function applySizeRepeatedly(type, retries = 6) {
    return new Promise(resolve => {
        let attempt = 0;
        const interval = setInterval(() => {
            attempt++;

            if (type === "one" || type === "two") {
                const width = document.querySelector('[name=image_width]');
                const height = document.querySelector('[name=image_height]');
                if (width && height) {
                    width.value = "1000";
                    height.value = "1";
                    width.id = "";
                    height.id = "";
                    width.dispatchEvent(new Event("input", { bubbles: true }));
                    height.dispatchEvent(new Event("input", { bubbles: true }));
                }
            } else if (type === "screenshots") {
                const width = document.querySelector('[name=image_width]');
                const height = document.querySelector('[name=image_height]');
                const fileTypeInput = document.querySelector('[name="file_type"]');
                if (width && height) {
                    width.value = "1000";
                    height.value = "1";
                    width.id = "";
                    height.id = "";
                    width.dispatchEvent(new Event("input", { bubbles: true }));
                    height.dispatchEvent(new Event("input", { bubbles: true }));
                }
                if (fileTypeInput) {
                    fileTypeInput.value = "5";
                    fileTypeInput.dispatchEvent(new Event("input", { bubbles: true }));
                }
            } else if (type === "workshop") {
                const counts = applyWorkshopFieldsDirect(`repeated_${attempt}`);
                if (attempt === 1 || attempt === retries) {
                }
            }

            if (attempt >= retries) {
                clearInterval(interval);
                resolve();
            }
        }, 400);
    });
}

function base64ToFile(base64, filename, fileType = "gif", selectedType = "") {
    const byteCharacters = atob(base64.split(",")[1]);
    const byteArray = new Uint8Array([...byteCharacters].map(c => c.charCodeAt(0)));
    const shouldPatchGifTrailer = fileType === "gif" && selectedType !== "workshop";
    const fileBytes = shouldPatchGifTrailer ? patchGifTrailer(byteArray) : byteArray;
    
    let mimeType;
    switch (fileType) {
        case "png":
            mimeType = "image/png";
            break;
        case "jpg":
        case "jpeg":
            mimeType = "image/jpeg";
            break;
        default:
            mimeType = "image/gif";
    }
    
    return new File([fileBytes], filename, { type: mimeType });
}

function patchGifTrailer(byteArray) {
    if (byteArray.length === 0) return byteArray;

    const patchedBytes = new Uint8Array(byteArray);
    const lastIndex = patchedBytes.length - 1;

    if (patchedBytes[lastIndex] === 0x3B) {
        patchedBytes[lastIndex] = 0x21;
    }

    return patchedBytes;
}

function autoSave() {
    const btn = findSubmitButton();

    if (!btn) {
        return false;
    }
    btn.click();
    return true;
}

function findSubmitButton() {
    const selectorMatch = document.querySelector("a[href='#'][onclick*='SubmitItem']") ||
        document.querySelector("button[onclick*='SubmitItem']") ||
        document.querySelector("input[onclick*='SubmitItem']");
    if (selectorMatch) return selectorMatch;

    const submitCandidates = document.querySelectorAll("[onclick]");
    for (const candidate of submitCandidates) {
        const handler = candidate.getAttribute("onclick") || "";
        if (/SubmitItem\s*\(/.test(handler)) {
            return candidate;
        }
    }
    return null;
}

function dispatchInputEvent(element) {
    if (!element) return;
    element.dispatchEvent(new Event("input", { bubbles: true }));
    element.dispatchEvent(new Event("change", { bubbles: true }));
}

function enableSaveButton() {
    const btn = findSubmitButton();
    if (btn) {
        btn.style.visibility = "visible";
        btn.style.pointerEvents = "auto";
    }
}

function disableSaveButton() {
    const btn = findSubmitButton();
    if (btn) {
        btn.style.visibility = "hidden";
        btn.style.pointerEvents = "none";
    }
}

function waitForElement(selector, timeout = 10000) {
    return new Promise((resolve, reject) => {
        const interval = 200;
        let waited = 0;
        const check = () => {
            const el = document.querySelector(selector);
            if (el) return resolve(el);
            waited += interval;
            if (waited >= timeout) {
                return reject(new Error(cmsg("elementNotFound", { selector, timeout })));
            }
            setTimeout(check, interval);
        };
        check();
    });
}

function startSteamCloudQuotaMonitor() {
    steamCloudQuotaObservedType = steamCloudQuotaObservedType || "workshop";
    stopSteamCloudQuotaMonitor();
    const detectQuotaError = () => {
        const message = getSteamCloudQuotaErrorMessage();
        if (!message || steamCloudQuotaNotified) return;
        steamCloudQuotaNotified = true;
        chrome.runtime.sendMessage({
            action: "uploadError",
            errorType: "steamCloudQuotaExceeded",
            message: cmsg("steamCloudQuotaExceeded"),
            rawMessage: message
        });
        sendUploadStage(steamCloudQuotaObservedType, "error", 98, "error");
        stopSteamCloudQuotaMonitor();
    };

    steamCloudQuotaMonitorId = setInterval(detectQuotaError, 200);
    const root = document.documentElement || document.body;
    if (root && typeof MutationObserver !== "undefined") {
        steamCloudQuotaObserver = new MutationObserver(() => {
            detectQuotaError();
        });
        steamCloudQuotaObserver.observe(root, {
            childList: true,
            subtree: true,
            characterData: true
        });
    }
    detectQuotaError();
}

function stopSteamCloudQuotaMonitor() {
    if (steamCloudQuotaMonitorId !== null) {
        clearInterval(steamCloudQuotaMonitorId);
    }
    steamCloudQuotaMonitorId = null;
    if (steamCloudQuotaObserver) {
        steamCloudQuotaObserver.disconnect();
    }
    steamCloudQuotaObserver = null;
    steamCloudQuotaNotified = false;
}

function getSteamCloudQuotaErrorMessage() {
    const text = [
        document.body?.innerText,
        document.title,
        document.documentElement?.outerHTML
    ].join(" ").toLowerCase();
    for (const item of STEAM_CLOUD_QUOTA_ERROR_TEXTS) {
        if (text.includes(item.toLowerCase())) {
            return item;
        }
    }
    if (text.includes("steam cloud") && text.includes("quota")) {
        return "You have exceeded your Steam Cloud quota";
    }
    return "";
}

window.addEventListener('beforeunload', function() {
    if (guideUploadInProgress) {
        if (!window.location.href.includes('/sharedfiles/filedetails/')) {
            sguStore.set('guideUploadInProgress', 'true');
        } else {
            guideUploadInProgress = false;
            sguStore.remove('guideUploadInProgress');
        }
    }
});

if (window.location.href.includes('steamcommunity.com/sharedfiles/') && 
    (window.location.href.includes('editguide') || 
     window.location.href.includes('manageguide') ||
     window.location.href.includes('filedetails'))) {
    setTimeout(() => {
        if (guideUploadInProgress) {
            startGuideFlowMonitoring();
        }
    }, 1000);
}
