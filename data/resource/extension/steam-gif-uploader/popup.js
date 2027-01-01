document.addEventListener("DOMContentLoaded", () => {
  // Steam signs consumer_app_id and file_type into the artwork form, so the old page
  // trick now yields an artwork item instead of a workshop or screenshot one. Those two
  // showcases go through the chat uploader; the method switch puts them back on the page
  // flow for anyone who wants it, and for everyone once Valve unlocks the form.
  let legacy = false;
  const SP_CHAT_MODE = { workshop: 'workshop', screenshots: 'screenshot' };
  const methodRow = document.getElementById('methodRow');
  const methodName = document.getElementById('methodName');
  const methodToggle = document.getElementById('methodToggle');
  const spChatUploader = mode => {
    chrome.tabs.create({url:'https://steamcommunity.com/chat/?steamprofile_video=' + mode});
    window.close();
  };
  document.getElementById('btnVideo').addEventListener('click', () => spChatUploader('1'));
  const languageOrder = ["ru", "en", "de", "tr", "es", "fr", "pl", "pt_BR"];
  const i18n = {
    en: {
      title: "Steam GIF Uploader",
      upload_button: "Upload",
      auto_upload_label: "Auto upload",
      method_new: "New upload method",
      method_old: "Old method · via the Steam page",
      method_new_help: "Workshop and screenshots upload through our uploader in Steam Chat.",
      method_old_help: "Everything uploads on the Steam page. Steam no longer accepts workshop and screenshot items this way.",
      chat_hint: "You'll choose the files in the uploader — it opens in a new tab.",
      chat_button: "Open uploader",
      partner_label: "Made by",
      video_title: "GIFs to video showcase",
      video_sub: "Automatic upload · by SteamProfile.io",
      video_badge: "NEW",
      auto_upload_disabled: "Auto upload (disabled for guides)",
      auto_upload_disabled_workshop: "Auto upload",
      illustration_two: "Artwork Showcase",
      illustration_one: "Featured Artwork Showcase",
      workshop: "My Workshop Showcase",
      screenshots: "Screenshot Showcase",
      guide: "Favorite Guide",
      hint_two: "Upload 2 files: left and right artwork showcase.",
      hint_one: "Upload a file for the featured artwork showcase.",
      hint_workshop: "Upload up to 5 files for the Workshop showcase.",
      hint_screenshots: "Upload 2 files for the screenshot showcase.",
      hint_guide: "Upload a file for the guide showcase.",
      select_gif: "Select file",
      part_label: "Part",
      guide_auto_upload_warning: "Auto upload is not available for Guide Showcase",
      auto_upload_help: "Automatically clicks Steam's save button after the file is prepared.",
      guide_auto_upload_help: "Automatically clicks Save and Continue, Add a section, Preview Guide, and Publish Guide.",
      wrong_file_count: "You selected {selected} files, but {expected} are required.",
      no_files: "Please select at least one file.",
      file_too_large: "File is 5 MB or larger",
      large_files_blocked: "Remove files that are 5 MB or larger before uploading.",
      ready_to_upload: "Ready to upload.",
      upload_in_progress: "Upload is already running.",
      upload_locked_hint: "Wait for the current upload to finish."
    },
    ru: {
      title: "Steam GIF Uploader",
      upload_button: "Загрузить",
      auto_upload_label: "Автозагрузка",
      method_new: "Новый способ загрузки",
      method_old: "Старый способ · через страницу Steam",
      method_new_help: "Мастерская и скриншоты загружаются через наш загрузчик в Steam Chat.",
      method_old_help: "Всё загружается на странице Steam. Сейчас Steam не принимает так мастерскую и скриншоты.",
      chat_hint: "Файлы выберешь в загрузчике — он откроется в новой вкладке.",
      chat_button: "Открыть загрузчик",
      partner_label: "От создателей",
      video_title: "GIF в видеовитрину",
      video_sub: "Автоматическая загрузка · by SteamProfile.io",
      video_badge: "НОВОЕ",
      auto_upload_disabled: "Автозагрузка (отключена для руководств)",
      auto_upload_disabled_workshop: "Автозагрузка",
      illustration_two: "Витрина иллюстраций",
      illustration_one: "Витрина избранных иллюстраций",
      workshop: "Витрина моей мастерской",
      screenshots: "Витрина скриншотов",
      guide: "Любимое руководство",
      hint_two: "Загрузите 2 файла: для левой и правой части витрины.",
      hint_one: "Загрузите файл для витрины избранных иллюстраций.",
      hint_workshop: "Загрузите до 5 файлов для витрины мастерской.",
      hint_screenshots: "Загрузите 2 файла для витрины скриншотов.",
      hint_guide: "Загрузите файл для витрины руководств.",
      select_gif: "Выберите файл",
      part_label: "Часть",
      guide_auto_upload_warning: "Автозагрузка недоступна для витрины руководств",
      auto_upload_help: "Автоматически нажимает кнопку сохранения Steam после подготовки файла.",
      guide_auto_upload_help: "Автоматически нажимает Save and Continue, Add a section, Preview Guide и Publish Guide.",
      wrong_file_count: "Вы выбрали {selected} файлов, но нужно {expected}.",
      no_files: "Выберите хотя бы один файл.",
      file_too_large: "Файл 5 МБ или больше",
      large_files_blocked: "Уберите файлы 5 МБ или больше перед загрузкой.",
      ready_to_upload: "Готово к загрузке.",
      upload_in_progress: "Загрузка уже идет.",
      upload_locked_hint: "Подождите завершения текущей очереди."
    },
    de: {
      title: "Steam GIF Uploader",
      upload_button: "Hochladen",
      auto_upload_label: "Auto-Upload",
      method_new: "Neue Upload-Methode",
      method_old: "Alte Methode · über die Steam-Seite",
      method_new_help: "Workshop und Screenshots laufen über unseren Uploader im Steam-Chat.",
      method_old_help: "Alles läuft über die Steam-Seite. Workshop und Screenshots nimmt Steam so derzeit nicht an.",
      chat_hint: "Die Dateien wählst du im Uploader – er öffnet sich in einem neuen Tab.",
      chat_button: "Uploader öffnen",
      partner_label: "Entwickelt von",
      video_title: "GIFs in die Video-Präsentation",
      video_sub: "Automatischer Upload · by SteamProfile.io",
      video_badge: "NEU",
      auto_upload_disabled: "Auto-Upload (für Guides deaktiviert)",
      auto_upload_disabled_workshop: "Auto-Upload",
      illustration_two: "Artworks",
      illustration_one: "Ausgestelltes Artwork",
      workshop: "Mein Workshop",
      screenshots: "Screenshots",
      guide: "Lieblingsguide",
      hint_two: "Lade 2 Dateien für die linke und rechte Artwork-Seite hoch.",
      hint_one: "Lade eine Datei für den ausgewählten Artwork-Schaukasten hoch.",
      hint_workshop: "Lade bis zu 5 Dateien für den Workshop-Schaukasten hoch.",
      hint_screenshots: "Lade 2 Dateien für den Screenshot-Schaukasten hoch.",
      hint_guide: "Lade eine Datei für den Guide-Schaukasten hoch.",
      select_gif: "Datei auswählen",
      part_label: "Teil",
      guide_auto_upload_warning: "Auto-Upload ist für den Guide-Schaukasten nicht verfügbar",
      auto_upload_help: "Klickt automatisch auf Speichern, sobald die Datei vorbereitet ist.",
      guide_auto_upload_help: "Klickt automatisch auf Save and Continue, Add a section, Preview Guide und Publish Guide.",
      wrong_file_count: "Du hast {selected} Dateien ausgewählt, benötigt werden {expected}.",
      no_files: "Bitte wähle mindestens eine Datei aus.",
      file_too_large: "Datei ist 5 MB oder größer",
      large_files_blocked: "Entferne Dateien ab 5 MB vor dem Hochladen.",
      ready_to_upload: "Bereit zum Hochladen.",
      upload_in_progress: "Ein Upload läuft bereits.",
      upload_locked_hint: "Warte, bis die aktuelle Warteschlange abgeschlossen ist."
    },
    tr: {
      title: "Steam GIF Uploader",
      upload_button: "Yükle",
      auto_upload_label: "Otomatik yükleme",
      method_new: "Yeni yükleme yöntemi",
      method_old: "Eski yöntem · Steam sayfası üzerinden",
      method_new_help: "Atölye ve ekran görüntüleri Steam Sohbet’teki yükleyicimizden geçer.",
      method_old_help: "Her şey Steam sayfasından yüklenir. Steam şu anda atölye ve ekran görüntülerini böyle kabul etmiyor.",
      chat_hint: "Dosyaları yükleyicide seçeceksin — yeni sekmede açılır.",
      chat_button: "Yükleyiciyi aç",
      partner_label: "Geliştiren",
      video_title: "GIF'leri video vitrinine",
      video_sub: "Otomatik yükleme · by SteamProfile.io",
      video_badge: "YENİ",
      auto_upload_disabled: "Otomatik yükleme (rehberler için kapalı)",
      auto_upload_disabled_workshop: "Otomatik yükleme",
      illustration_two: "Çizim Vitrini",
      illustration_one: "Öne Çıkan Çizimler Vitrini",
      workshop: "Atölye Vitrinim",
      screenshots: "Ekran Görüntüsü Vitrini",
      guide: "Favori Rehber",
      hint_two: "Sol ve sağ çizim vitrini için 2 dosya yükle.",
      hint_one: "Öne çıkan çizim vitrini için bir dosya yükle.",
      hint_workshop: "Atölye vitrini için en fazla 5 dosya yükle.",
      hint_screenshots: "Ekran görüntüsü vitrini için 2 dosya yükle.",
      hint_guide: "Rehber vitrini için bir dosya yükle.",
      select_gif: "Dosya seç",
      part_label: "Parça",
      guide_auto_upload_warning: "Otomatik yükleme Rehber Vitrini için kullanılamaz",
      auto_upload_help: "Dosya hazırlandıktan sonra Steam kaydetme düğmesine otomatik tıklar.",
      guide_auto_upload_help: "Save and Continue, Add a section, Preview Guide ve Publish Guide düğmelerine otomatik tıklar.",
      wrong_file_count: "{selected} dosya seçtin, ancak {expected} gerekli.",
      no_files: "Lütfen en az bir dosya seç.",
      file_too_large: "Dosya 5 MB veya daha büyük",
      large_files_blocked: "Yüklemeden önce 5 MB veya daha büyük dosyaları kaldırın.",
      ready_to_upload: "Yüklemeye hazır.",
      upload_in_progress: "Yükleme zaten çalışıyor.",
      upload_locked_hint: "Geçerli sıranın bitmesini bekleyin."
    },
    es: {
      title: "Steam GIF Uploader",
      upload_button: "Subir",
      auto_upload_label: "Subida automática",
      method_new: "Nuevo método de subida",
      method_old: "Método antiguo · desde la página de Steam",
      method_new_help: "El Workshop y las capturas se suben con nuestro cargador en el chat de Steam.",
      method_old_help: "Todo se sube desde la página de Steam. Ahora Steam no acepta así el Workshop ni las capturas.",
      chat_hint: "Elegirás los archivos en el cargador: se abre en una pestaña nueva.",
      chat_button: "Abrir el cargador",
      partner_label: "Creado por",
      video_title: "GIF al expositor de vídeos",
      video_sub: "Subida automática · by SteamProfile.io",
      video_badge: "NUEVO",
      auto_upload_disabled: "Subida automática (desactivada para guías)",
      auto_upload_disabled_workshop: "Subida automática",
      illustration_two: "Expositor de material gráfico",
      illustration_one: "Expositor de material gráfico destacado",
      workshop: "Mi expositor de Workshop",
      screenshots: "Expositor de capturas",
      guide: "Guía favorita",
      hint_two: "Sube 2 archivos: la parte izquierda y la derecha.",
      hint_one: "Sube un archivo para el expositor de material gráfico destacado.",
      hint_workshop: "Sube hasta 5 archivos para el expositor de Workshop.",
      hint_screenshots: "Sube 2 archivos para el expositor de capturas.",
      hint_guide: "Sube un archivo para el expositor de guías.",
      select_gif: "Seleccionar archivo",
      part_label: "Parte",
      guide_auto_upload_warning: "La subida automática no está disponible para guías",
      auto_upload_help: "Pulsa automáticamente Guardar en Steam cuando el archivo está preparado.",
      guide_auto_upload_help: "Pulsa automáticamente Save and Continue, Add a section, Preview Guide y Publish Guide.",
      wrong_file_count: "Seleccionaste {selected} archivos, pero se necesitan {expected}.",
      no_files: "Selecciona al menos un archivo.",
      file_too_large: "El archivo tiene 5 MB o más",
      large_files_blocked: "Quita los archivos de 5 MB o más antes de subir.",
      ready_to_upload: "Listo para subir.",
      upload_in_progress: "Ya hay una subida en curso.",
      upload_locked_hint: "Espera a que termine la cola actual."
    },
    fr: {
      title: "Steam GIF Uploader",
      upload_button: "Téléverser",
      auto_upload_label: "Téléversement auto",
      method_new: "Nouvelle méthode d’envoi",
      method_old: "Ancienne méthode · via la page Steam",
      method_new_help: "Le Workshop et les captures passent par notre outil dans le chat Steam.",
      method_old_help: "Tout passe par la page Steam. Steam n’accepte plus le Workshop ni les captures de cette façon.",
      chat_hint: "Tu choisiras les fichiers dans l’outil d’envoi — il s’ouvre dans un nouvel onglet.",
      chat_button: "Ouvrir l’outil",
      partner_label: "Créé par",
      video_title: "GIF vers la vitrine vidéo",
      video_sub: "Envoi automatique · by SteamProfile.io",
      video_badge: "NOUVEAU",
      auto_upload_disabled: "Téléversement auto (désactivé pour les guides)",
      auto_upload_disabled_workshop: "Téléversement auto",
      illustration_two: "Vitrine des créations",
      illustration_one: "Vitrine des créations à la une",
      workshop: "Vitrine de mon Workshop",
      screenshots: "Vitrine des captures d'écran",
      guide: "Guide favori",
      hint_two: "Envoie 2 fichiers : partie gauche et partie droite.",
      hint_one: "Envoie un fichier pour la vitrine des créations à la une.",
      hint_workshop: "Envoie jusqu’à 5 fichiers pour la vitrine Workshop.",
      hint_screenshots: "Envoie 2 fichiers pour la vitrine des captures d’écran.",
      hint_guide: "Envoie un fichier pour la vitrine des guides.",
      select_gif: "Choisir un fichier",
      part_label: "Partie",
      guide_auto_upload_warning: "Le téléversement auto n'est pas disponible pour les guides",
      auto_upload_help: "Clique automatiquement sur Enregistrer dans Steam une fois le fichier prêt.",
      guide_auto_upload_help: "Clique automatiquement sur Save and Continue, Add a section, Preview Guide et Publish Guide.",
      wrong_file_count: "Tu as sélectionné {selected} fichiers, mais {expected} sont requis.",
      no_files: "Choisis au moins un fichier.",
      file_too_large: "Le fichier fait 5 Mo ou plus",
      large_files_blocked: "Retire les fichiers de 5 Mo ou plus avant le téléversement.",
      ready_to_upload: "Prêt à téléverser.",
      upload_in_progress: "Un téléversement est déjà en cours.",
      upload_locked_hint: "Attends la fin de la file actuelle."
    },
    pt_BR: {
      title: "Steam GIF Uploader",
      upload_button: "Enviar",
      auto_upload_label: "Envio automático",
      method_new: "Novo método de envio",
      method_old: "Método antigo · pela página da Steam",
      method_new_help: "Oficina e capturas passam pelo nosso uploader no chat da Steam.",
      method_old_help: "Tudo é enviado pela página da Steam. A Steam não aceita mais Oficina e capturas assim.",
      chat_hint: "Você escolhe os arquivos no uploader — ele abre em uma nova aba.",
      chat_button: "Abrir o uploader",
      partner_label: "Criado por",
      video_title: "GIFs no destaque de vídeos",
      video_sub: "Envio automático · by SteamProfile.io",
      video_badge: "NOVO",
      auto_upload_disabled: "Envio automático (desativado para guias)",
      auto_upload_disabled_workshop: "Envio automático",
      illustration_two: "Destaque de artes",
      illustration_one: "Destaque de arte única",
      workshop: "Minha Oficina",
      screenshots: "Capturas de tela favoritas",
      guide: "Guia favorito",
      hint_two: "Envie 2 arquivos: lado esquerdo e direito.",
      hint_one: "Envie um arquivo para o destaque de arte única.",
      hint_workshop: "Envie até 5 arquivos para o destaque da Oficina.",
      hint_screenshots: "Envie 2 arquivos para as capturas em destaque.",
      hint_guide: "Envie um arquivo para o guia favorito.",
      select_gif: "Selecionar arquivo",
      part_label: "Parte",
      guide_auto_upload_warning: "Envio automático indisponível para Guia favorito",
      auto_upload_help: "Clica automaticamente em salvar no Steam quando o arquivo estiver pronto.",
      guide_auto_upload_help: "Clica automaticamente em Save and Continue, Add a section, Preview Guide e Publish Guide.",
      wrong_file_count: "Você selecionou {selected} arquivos, mas {expected} são necessários.",
      no_files: "Selecione pelo menos um arquivo.",
      file_too_large: "O arquivo tem 5 MB ou mais",
      large_files_blocked: "Remova arquivos de 5 MB ou mais antes de enviar.",
      ready_to_upload: "Pronto para enviar.",
      upload_in_progress: "Já existe um envio em andamento.",
      upload_locked_hint: "Aguarde a fila atual terminar."
    },
    pl: {
      title: "Steam GIF Uploader",
      upload_button: "Prześlij",
      auto_upload_label: "Automatyczne przesyłanie",
      method_new: "Nowy sposób przesyłania",
      method_old: "Stary sposób · przez stronę Steam",
      method_new_help: "Warsztat i zrzuty ekranu idą przez nasz uploader na czacie Steam.",
      method_old_help: "Wszystko idzie przez stronę Steam. Warsztatu i zrzutów Steam już tak nie przyjmuje.",
      chat_hint: "Pliki wybierzesz w uploaderze — otworzy się w nowej karcie.",
      chat_button: "Otwórz uploader",
      partner_label: "Stworzone przez",
      video_title: "GIF-y do gabloty filmów",
      video_sub: "Automatyczne przesyłanie · by SteamProfile.io",
      video_badge: "NOWOŚĆ",
      auto_upload_disabled: "Automatyczne przesyłanie (wyłączone dla poradników)",
      auto_upload_disabled_workshop: "Automatyczne przesyłanie",
      illustration_two: "Gablota prac graficznych",
      illustration_one: "Gablota wyróżnionej pracy graficznej",
      workshop: "Gablota mojego Warsztatu",
      screenshots: "Gablota zrzutów ekranu",
      guide: "Ulubiony poradnik",
      hint_two: "Prześlij 2 pliki: lewą i prawą część gabloty.",
      hint_one: "Prześlij plik do gabloty wyróżnionej pracy graficznej.",
      hint_workshop: "Prześlij do 5 plików do gabloty Warsztatu.",
      hint_screenshots: "Prześlij 2 pliki do gabloty zrzutów ekranu.",
      hint_guide: "Prześlij plik do gabloty poradników.",
      select_gif: "Wybierz plik",
      part_label: "Część",
      guide_auto_upload_warning: "Automatyczne przesyłanie jest niedostępne dla gabloty poradnika",
      auto_upload_help: "Automatycznie klika przycisk zapisu Steam po przygotowaniu pliku.",
      guide_auto_upload_help: "Automatycznie klika Save and Continue, Add a section, Preview Guide oraz Publish Guide.",
      wrong_file_count: "Wybrano {selected} plików, ale wymaganych jest {expected}.",
      no_files: "Wybierz co najmniej jeden plik.",
      file_too_large: "Plik ma co najmniej 5 MB",
      large_files_blocked: "Przed przesłaniem usuń pliki o rozmiarze co najmniej 5 MB.",
      ready_to_upload: "Gotowe do przesłania.",
      upload_in_progress: "Przesyłanie już trwa.",
      upload_locked_hint: "Poczekaj na zakończenie bieżącej kolejki."
    }
  };

  let currentLang = "ru";
  let selectedType = "two";
  let uploadLocked = false;
  let activeUploadProgress = null;

  const typeConfig = {
    two: 2,
    one: 1,
    workshop: 5,
    screenshots: 2,
    guide: 1
  };
  const maxFileSizeBytes = 5 * 1024 * 1024;
  const invalidFileSlots = new Set();
  const selectedSlotFiles = new Map();

  const hint = document.getElementById("hint");
  const navButtons = document.querySelectorAll(".nav-buttons button");
  const fileInputsContainer = document.getElementById("fileInputsContainer");
  const fileSorter = new Intl.Collator(undefined, {
    numeric: true,
    sensitivity: "base"
  });

  chrome.storage.local.get(["lang"], data => {
    currentLang = normalizeLanguage(data.lang) || getBrowserLanguage();
    chrome.storage.local.set({ lang: currentLang, uploadPageLang: currentLang }, renderUI);
  });

  refreshUploadProgressState();
  setInterval(refreshUploadProgressState, 1000);

  document.getElementById("language-selector").addEventListener("click", () => {
    const nextIndex = (languageOrder.indexOf(currentLang) + 1) % languageOrder.length;
    currentLang = languageOrder[nextIndex];
    chrome.storage.local.set({ lang: currentLang, uploadPageLang: currentLang }, renderUI);
  });

  navButtons.forEach(button => {
    button.addEventListener("click", () => {
      const type = button.dataset.type;
      updateUIByType(type);
      chrome.storage.local.set({ selectedType: type });
    });
  });

  document.getElementById("uploadBtn").addEventListener("click", async () => {
    const t = i18n[currentLang];

    const chatMode = SP_CHAT_MODE[selectedType];
    if (chatMode && !legacy) { spChatUploader(chatMode); return; }

    if (uploadLocked) {
      alert(getUploadLockedMessage());
      return;
    }

    const count = typeConfig[selectedType];
    const fileDataList = [];

    if (invalidFileSlots.size > 0) {
      alert(getLargeFilesBlockedMessage());
      return;
    }

    // Previews belong to the queue we are about to start, not the previous one.
    await sguClearPreviews();

    for (let i = 1; i <= count; i++) {
      const input = document.getElementById(`gifInput${i}`);
      const file = selectedSlotFiles.get(i) || input?.files?.[0] || null;
      if (file) {
        const uploadFile = await normalizeStillImageForSteam(file);
        const base64 = await fileToBase64(uploadFile);
        const fileType = getFileType(uploadFile.name);
        fileDataList.push({
          base64,
          fileType,
          fileName: uploadFile.name,
          fileSize: uploadFile.size,
          base64Length: base64.length,
          base64Hash: simpleHash(base64),
          thumb: await makeThumbnail(uploadFile),
          index: i - 1
        });
        // Full file for the animated preview on the progress page.
        await sguSavePreview(i - 1, uploadFile);
      }
    }

    if (fileDataList.length === 0) {
      alert(t.no_files);
      return;
    }

    const useVisibleTitles = true;

    setUploadLock(true, t);

    chrome.runtime.sendMessage({
      action: "startUploadQueue",
      selectedType,
      lang: currentLang,
      useVisibleTitles,
      items: fileDataList.map(item => ({
        index: item.index,
        fileBase64: item.base64,
        fileType: item.fileType,
        fileName: item.fileName,
        fileSize: item.fileSize,
        base64Length: item.base64Length,
        base64Hash: item.base64Hash,
        thumb: item.thumb
      }))
    });
  });

  chrome.storage.local.get(["selectedType", "legacyShowcaseUpload"], data => {
    if (data.selectedType) selectedType = data.selectedType;
    legacy = data.legacyShowcaseUpload === true;
    methodToggle.checked = !legacy;
    updateUIByType(selectedType);
    renderMethodRow();
  });

  methodToggle.addEventListener("change", () => {
    legacy = !methodToggle.checked;
    chrome.storage.local.set({ legacyShowcaseUpload: legacy });
    renderMethodRow();
    updateUIByType(selectedType);
  });

  function renderUI() {
    const t = i18n[currentLang];
    document.getElementById("titleText").textContent = t.title;
    document.getElementById("mainHeading").textContent = t.title;
    document.getElementById("langLabel").textContent = getLanguageButtonLabel(currentLang);
    document.getElementById("partnerLabel").textContent = t.partner_label || "";
    document.getElementById("videoTitle").textContent = t.video_title;
    document.getElementById("videoSub").textContent = t.video_sub;
    document.documentElement.lang = currentLang;

    renderMethodRow();
    document.getElementById("labelTwo").textContent = t.illustration_two;
    document.getElementById("labelOne").textContent = t.illustration_one;
    document.getElementById("labelWorkshop").textContent = t.workshop;
    document.getElementById("labelScreenshots").textContent = t.screenshots;
    document.getElementById("labelGuide").textContent = t.guide;
    document.getElementById("uploadBtn").textContent = t.upload_button;
    updateUIByType(selectedType);
    applyUploadLockText();
  }

  // In chat mode the button leaves for the uploader instead of starting an upload here.
  function renderUploadButton() {
    const t = {...i18n.en, ...i18n[currentLang]};
    const chat = SP_CHAT_MODE[selectedType] && !legacy;
    document.getElementById("uploadBtn").textContent = chat ? t.chat_button : t.upload_button;
  }

  function renderMethodRow() {
    const t = {...i18n.en, ...i18n[currentLang]};
    methodName.textContent = legacy ? t.method_old : t.method_new;
    methodRow.title = legacy ? t.method_old_help : t.method_new_help;
  }

  function updateUIByType(type) {
    selectedType = type;

    navButtons.forEach(btn => btn.classList.remove("active"));
    document.querySelector(`button[data-type="${type}"]`).classList.add("active");

    renderUploadButton();
    renderModeHint();

    fileInputsContainer.innerHTML = "";
    invalidFileSlots.clear();
    selectedSlotFiles.clear();
    renderMethodRow();

    updateUploadButtonState();

    // In chat mode the files are chosen in the uploader, so there is nothing to fill here.
    const slots = SP_CHAT_MODE[type] && !legacy ? 0 : typeConfig[type];
    for (let i = 1; i <= slots; i++) {
      const label = document.createElement("label");
      label.className = "file-select";
      label.id = `fileLabel${i}`;
      const allowMultiple = i === 1 && typeConfig[type] > 1 && type !== "guide";
      label.innerHTML = `
        <i class="fa-solid fa-upload"></i>
        <span class="file-warning" id="fileWarning${i}" title="${getFileTooLargeMessage()}">!</span>
        <span id="fileText${i}" class="file-name">${getDefaultFileText(i)}</span>
        <input type="file" id="gifInput${i}" accept="image/gif,image/png,image/jpeg,image/jpg" ${allowMultiple ? "multiple" : ""} />
      `;

      const input = label.querySelector("input");
      input.addEventListener("change", event => {
        const files = event.target.files;
        const expectedCount = typeConfig[selectedType];

        if (selectedType === "workshop" && i === 1 && files.length > 0) {
          if (files.length > expectedCount) {
            alert(formatMessage(t.wrong_file_count, {
              selected: files.length,
              expected: `1-${expectedCount}`
            }));
            input.value = "";
            document.getElementById(`fileText${i}`).textContent = getDefaultFileText(i);
            validateSlotFileSize(i, null);
            return;
          }

          const assignments = getWorkshopFileAssignments(Array.from(files), expectedCount);
          for (let j = 0; j < expectedCount; j++) {
            setSlotFile(j + 1, assignments[j]);
          }
          return;
        }

        if (i === 1 && files.length > 1 && selectedType !== "guide") {
          if (files.length !== expectedCount) {
            alert(formatMessage(t.wrong_file_count, {
              selected: files.length,
              expected: expectedCount
            }));
            input.value = "";
            document.getElementById(`fileText${i}`).textContent = getDefaultFileText(i);
            validateSlotFileSize(i, null);
            return;
          }

          const orderedFiles = Array.from(files);
          for (let j = 0; j < expectedCount; j++) {
            setSlotFile(j + 1, orderedFiles[j]);
          }
        } else {
          setSlotFile(i, files[0] || null);
        }
      });

      fileInputsContainer.appendChild(label);
    }

    applyUploadLockState();
  }


  function getWorkshopAutoUploadLabel() {
    const t = i18n[currentLang];
    return t.auto_upload_disabled_workshop
      || (currentLang === "ru" ? "Автозагрузка (отключена для мастерской)" : "Auto upload (disabled for workshop)");
  }

  function setSlotFile(slot, file) {
    const t = i18n[currentLang];
    const input = document.getElementById(`gifInput${slot}`);
    const fileText = document.getElementById(`fileText${slot}`);
    const dataTransfer = new DataTransfer();

    if (file) {
      dataTransfer.items.add(file);
      selectedSlotFiles.set(slot, file);
    } else {
      selectedSlotFiles.delete(slot);
    }

    input.files = dataTransfer.files;
    fileText.textContent = file
      ? getSelectedFileText(slot, file)
      : getDefaultFileText(slot);
    validateSlotFileSize(slot, file);
  }

  function validateSlotFileSize(slot, file) {
    const label = document.getElementById(`fileLabel${slot}`);
    const warning = document.getElementById(`fileWarning${slot}`);
    const isTooLarge = file && file.size >= maxFileSizeBytes;

    if (isTooLarge) {
      invalidFileSlots.add(slot);
      label?.classList.add("invalid");
      if (warning) warning.title = `${getFileTooLargeMessage()} (${formatFileSize(file.size)})`;
    } else {
      invalidFileSlots.delete(slot);
      label?.classList.remove("invalid");
      if (warning) warning.title = getFileTooLargeMessage();
    }

    updateUploadButtonState();
  }

  function updateUploadButtonState() {
    const uploadBtn = document.getElementById("uploadBtn");

    const hasFiles = selectedSlotFiles.size > 0;

    // Chat mode has no slots here, so the button stays usable: it only opens the uploader.
    if (SP_CHAT_MODE[selectedType] && !legacy) {
      uploadBtn.disabled = false;
      uploadBtn.title = "";
      renderModeHint();
      return;
    }

    if (uploadLocked) {
      uploadBtn.disabled = true;
      uploadBtn.title = getUploadLockedMessage();
      hint.textContent = getUploadLockedHintMessage();
      return;
    }

    uploadBtn.disabled = !hasFiles || invalidFileSlots.size > 0;
    uploadBtn.title = invalidFileSlots.size > 0 ? getLargeFilesBlockedMessage() : "";

    if (hasFiles && invalidFileSlots.size === 0) {
      hint.textContent = getReadyToUploadMessage();
    } else if (!hasFiles) {
      renderModeHint();
    }
  }

  function getFileTooLargeMessage() {
    const t = i18n[currentLang];
    return t.file_too_large || "File is 5 MB or larger";
  }

  function getLargeFilesBlockedMessage() {
    const t = i18n[currentLang];
    return t.large_files_blocked || "Remove files that are 5 MB or larger before uploading.";
  }

  function getReadyToUploadMessage() {
    const t = i18n[currentLang];
    return t.ready_to_upload || "Ready to upload.";
  }

  function getUploadLockedMessage() {
    const t = i18n[currentLang];
    return t.upload_in_progress || "Upload is already running.";
  }

  function getUploadLockedHintMessage() {
    const t = i18n[currentLang];
    return t.upload_locked_hint || "Wait for the current upload to finish.";
  }

  function isUploadActive(progress) {
    return Boolean(progress && ["starting", "running"].includes(progress.status));
  }

  function refreshUploadProgressState() {
    chrome.runtime.sendMessage({ action: "getUploadProgress" }, progress => {
      if (chrome.runtime.lastError) return;
      activeUploadProgress = progress || null;
      setUploadLock(isUploadActive(activeUploadProgress), i18n[currentLang]);
    });
  }

  function setUploadLock(locked, t = i18n[currentLang]) {
    uploadLocked = Boolean(locked);
    applyUploadLockState();
    applyUploadLockText(t);
  }

  function applyUploadLockState() {
    const disabled = uploadLocked;
    navButtons.forEach(button => {
      button.disabled = disabled;
      button.classList.toggle("locked", disabled);
    });

    const uploadBtn = document.getElementById("uploadBtn");
    if (disabled) {
      uploadBtn.disabled = true;
    } else {
      updateUploadButtonState();
    }

    document.querySelectorAll("#fileInputsContainer input[type='file']").forEach(input => {
      input.disabled = disabled;
    });

    document.querySelectorAll("#fileInputsContainer .file-select").forEach(label => {
      label.classList.toggle("locked", disabled);
    });

    methodToggle.disabled = disabled;
    document.getElementById("language-selector").disabled = false;
  }

  function applyUploadLockText(t = i18n[currentLang]) {
    if (!uploadLocked) return;
    hint.textContent = getUploadLockedHintMessage();
    document.getElementById("uploadBtn").title = getUploadLockedMessage();
    document.querySelectorAll("#fileInputsContainer .file-select").forEach(label => {
      label.title = getUploadLockedMessage();
    });
  }

  function renderModeHint() {
    const t = {...i18n.en, ...i18n[currentLang]};

    if (SP_CHAT_MODE[selectedType] && !legacy) {
      hint.textContent = t.chat_hint;
    } else if (selectedType === "guide") {
      hint.innerHTML = `
        <div style="text-align: center;">
          <div style="margin-bottom: 5px;">${t.hint_guide}</div>
        </div>
      `;
    } else {
      hint.textContent = t[`hint_${selectedType}`];
    }
  }

  function getAutoUploadHelpMessage() {
    const t = i18n[currentLang];
    if (selectedType === "guide") {
      return t.guide_auto_upload_help || t.auto_upload_help || "";
    }
    return t.auto_upload_help || "";
  }


  function formatFileSize(bytes) {
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  function getDefaultFileText(slot) {
    const t = i18n[currentLang];
    return typeConfig[selectedType] === 1 ? t.select_gif : `${t.select_gif} ${slot}`;
  }

  function getSelectedFileText(slot, file) {
    const t = i18n[currentLang];
    const fileInfo = `${file.name} · ${formatFileSize(file.size)}`;
    return typeConfig[selectedType] === 1 ? fileInfo : `${t.part_label} ${slot}: ${fileInfo}`;
  }

  function getWorkshopFileAssignments(files, count) {
    const assignments = Array(count).fill(null);
    const leftovers = files
      .sort((a, b) => fileSorter.compare(a.name, b.name))
      .filter(file => {
        const slot = getWorkshopSlotFromName(file.name, count);
        if (!slot || assignments[slot - 1]) return true;
        assignments[slot - 1] = file;
        return false;
      });

    leftovers.forEach(file => {
      const emptySlot = assignments.findIndex(slotFile => !slotFile);
      if (emptySlot !== -1) assignments[emptySlot] = file;
    });

    return assignments;
  }

  function getWorkshopSlotFromName(fileName, count) {
    const nameWithoutExtension = fileName.replace(/\.[^.]+$/, "");
    const match = nameWithoutExtension.match(/(?:^|[^0-9])0?([1-5])(?:[^0-9]|$)/);
    if (!match) return null;

    const slot = Number(match[1]);
    return slot >= 1 && slot <= count ? slot : null;
  }

  function getBrowserLanguage() {
    return normalizeLanguage(chrome.i18n.getUILanguage()) || "en";
  }

  function getLanguageButtonLabel(lang) {
    return lang === "pt_BR" ? "BR" : lang.toUpperCase();
  }

  function normalizeLanguage(lang) {
    if (!lang) return null;
    const normalizedLang = lang.toLowerCase().replace("_", "-");
    if (normalizedLang === "pt" || normalizedLang === "pt-br") return "pt_BR";
    const shortLang = normalizedLang.split("-")[0];
    return languageOrder.includes(shortLang) ? shortLang : null;
  }

  function formatMessage(template, values) {
    return template.replace(/\{(\w+)\}/g, (_, key) => values[key]);
  }
});

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = event => resolve(event.target.result);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

async function normalizeStillImageForSteam(file) {
  const fileType = getFileType(file.name);
  if (fileType === "gif") return file;

  try {
    const bitmap = await createImageBitmap(file);
    const canvas = document.createElement("canvas");
    canvas.width = bitmap.width;
    canvas.height = bitmap.height;
    const context = canvas.getContext("2d", { alpha: fileType === "png" });
    if (!context) return file;

    if (fileType !== "png") {
      context.fillStyle = "#000";
      context.fillRect(0, 0, canvas.width, canvas.height);
    }
    context.drawImage(bitmap, 0, 0);
    bitmap.close?.();

    const mimeType = fileType === "png" ? "image/png" : "image/jpeg";
    const extension = fileType === "png" ? "png" : "jpg";
    const blob = await canvasToBlob(canvas, mimeType, 0.95);
    if (!blob) return file;

    const normalizedName = file.name.replace(/\.[^.]+$/, "") + `_steam.${extension}`;
    return new File([blob], normalizedName, {
      type: mimeType,
      lastModified: Date.now()
    });
  } catch (error) {
    return file;
  }
}

// Small still preview (first frame for GIFs) carried alongside the queue so the
// progress page can show what is being uploaded. Kept tiny on purpose: the
// queue already holds the full base64 of every file, so this must stay noise.
const THUMB_SIZE = 96;

async function makeThumbnail(file) {
  try {
    const bitmap = await createImageBitmap(file);
    const scale = Math.min(THUMB_SIZE / bitmap.width, THUMB_SIZE / bitmap.height, 1);
    const width = Math.max(1, Math.round(bitmap.width * scale));
    const height = Math.max(1, Math.round(bitmap.height * scale));

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;

    const context = canvas.getContext("2d");
    if (!context) {
      bitmap.close?.();
      return "";
    }

    context.drawImage(bitmap, 0, 0, width, height);
    bitmap.close?.();

    return canvas.toDataURL("image/jpeg", 0.7);
  } catch (_) {
    return "";
  }
}

function canvasToBlob(canvas, mimeType, quality) {
  return new Promise(resolve => {
    canvas.toBlob(resolve, mimeType, quality);
  });
}

function getFileType(filename) {
  if (filename.toLowerCase().endsWith(".png")) return "png";
  if (filename.toLowerCase().endsWith(".jpg") || filename.toLowerCase().endsWith(".jpeg")) return "jpg";
  return "gif";
}

function simpleHash(value) {
  const step = Math.max(1, Math.floor(value.length / 4096));
  let hash = 0;

  for (let i = 0; i < value.length; i += step) {
    hash = ((hash << 5) - hash + value.charCodeAt(i)) | 0;
  }

  return (hash >>> 0).toString(16);
}
