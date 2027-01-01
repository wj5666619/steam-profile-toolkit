const labels = {
  ru: {
    title: "Загрузка в Steam",
    preparing: "Готовим очередь файлов. Сейчас откроется одна фоновая вкладка Steam.",
    running: "Загрузка идет последовательно. Фоновая вкладка Steam используется для всех файлов.",
    completed: "Готово. Все файлы загружены.",
    completed_with_errors: "Готово, но часть файлов не загрузилась.",
    cancelled: "Загрузка отменена.",
    missing: "Активной очереди нет.",
    uploaded: "Загружено",
    profile: "Перейти в профиль",
    showcases: "Редактировать витрины профиля",
    cancel: "Отменить",
    open: "Открыть загруженный элемент",
    failedNotice: "Ошибок",
    partnerLabel: "От создателей",
    gameTitle: "Upload Runner",
    gameScore: "Очки",
    gameCombo: "Комбо",
    gameReset: "Сброс",
    gamePause: "Пауза",
    gameResume: "Играть",
    gameOverTitle: "ИГРА ОКОНЧЕНА",
    gameOverHint: "Нажмите по полю или Сброс",
    gameStartTitle: "Нажмите, чтобы играть",
    gameStartHint: "Игра не запустится, пока не кликнете по полю",
    gameHint: "Двигайте мышью или стрелками. Ловите фрагменты и бонусы, избегайте красных сбоев.",
    gameNote: "Золото дает рывок очков, зеленый щит защищает, фиолетовый расширяет платформу.",
    currentFile: "Текущий файл",
    waiting: "Ожидаем начало загрузки",
    waitingDetail: "Steam откроется в фоне, а файлы будут загружены по очереди.",
    statuses: {
      pending: "Ожидает",
      opening: "Открываем",
      uploading: "Заполняем",
      saving: "Сохраняем",
      done: "Готово",
      error: "Ошибка",
      cancelled: "Отменено"
    },
    stages: {
      pending: "Ожидает своей очереди",
      opening_page: "Открываем страницу загрузки Steam",
      page_ready: "Страница загрузки открыта",
      preparing_form: "Подготавливаем форму",
      file_input_found: "Нашли поле выбора файла",
      file_attached: "Вставляем файл в форму",
      title_inserted: "Вставляем название",
      terms_checked: "Подтверждаем галочку условий",
      waiting_preview: "Ждем превью от Steam",
      preview_ready: "Превью готово",
      settings_applied: "Применяем параметры витрины",
      submitting: "Нажимаем сохранение",
      waiting_steam: "Ждем ответ Steam",
      manual_save_ready: "Файл готов к ручному сохранению",
      done: "Файл загружен",
      error: "Не удалось загрузить файл",
      cancelled: "Загрузка отменена"
    },
    stageDetails: {
      opening_page: "Открываем одну служебную вкладку Steam. Она останется в фоне.",
      page_ready: "Страница готова, передаем файл в форму.",
      preparing_form: "Проверяем элементы формы перед заполнением.",
      file_input_found: "Поле файла найдено, можно вставлять изображение.",
      file_attached: "Файл прикреплен. Steam начинает строить превью.",
      title_inserted: "Ставим безопасное скрытое название для витрины.",
      terms_checked: "Подтверждаем обязательную галочку Steam.",
      waiting_preview: "Steam обрабатывает файл. Это может занять несколько секунд.",
      preview_ready: "Превью появилось, можно применять размеры и тип.",
      settings_applied: "Размеры, тип файла и параметры витрины выставлены.",
      submitting: "Отправляем форму. Ждем ссылку на готовую работу.",
      waiting_steam: "Steam сохраняет файл и перенаправляет на страницу результата.",
      done: "Ссылка на загруженный элемент добавлена ниже.",
      error: "Очередь перейдет к следующему файлу.",
      cancelled: "Оставшиеся файлы не будут загружены."
    },
    types: {
      two: "Витрина иллюстраций",
      one: "Витрина избранных иллюстраций",
      workshop: "Витрина моей мастерской",
      screenshots: "Витрина скриншотов",
      guide: "Любимое руководство"
    }
  },
  en: {
    title: "Uploading to Steam",
    preparing: "Preparing the upload queue. One background Steam tab will open.",
    running: "Upload is running sequentially. One Steam tab is reused for every file.",
    completed: "Done. All files uploaded.",
    completed_with_errors: "Done, but some files failed.",
    cancelled: "Upload cancelled.",
    missing: "No active queue.",
    uploaded: "Uploaded",
    profile: "Go to profile",
    showcases: "Edit profile showcases",
    cancel: "Cancel",
    open: "Open uploaded item",
    failedNotice: "Failed",
    partnerLabel: "Made by",
    gameTitle: "Upload Runner",
    gameScore: "Score",
    gameCombo: "Combo",
    gameReset: "Reset",
    gamePause: "Pause",
    gameResume: "Play",
    gameOverTitle: "GAME OVER",
    gameOverHint: "Click the field or press Reset",
    gameStartTitle: "Click to play",
    gameStartHint: "The game stays idle until you click the field",
    gameHint: "Move mouse or use arrows. Catch fragments and boosts, dodge red glitches.",
    gameNote: "Gold boosts score, green shields you, purple widens the platform.",
    currentFile: "Current file",
    waiting: "Waiting to start upload",
    waitingDetail: "Steam will open in the background and files will upload one by one.",
    statuses: {
      pending: "Pending",
      opening: "Opening",
      uploading: "Filling",
      saving: "Saving",
      done: "Done",
      error: "Error",
      cancelled: "Cancelled"
    },
    stages: {
      pending: "Waiting in queue",
      opening_page: "Opening Steam upload page",
      page_ready: "Upload page is ready",
      preparing_form: "Preparing the form",
      file_input_found: "Found the file field",
      file_attached: "Attaching file",
      title_inserted: "Inserting title",
      terms_checked: "Confirming Steam checkbox",
      waiting_preview: "Waiting for Steam preview",
      preview_ready: "Preview is ready",
      settings_applied: "Applying showcase settings",
      submitting: "Submitting upload",
      guide_save_continue: "Saving guide draft",
      guide_add_section: "Adding guide section",
      guide_preview: "Opening guide preview",
      guide_publish: "Publishing guide",
      waiting_steam: "Waiting for Steam",
      manual_save_ready: "Ready for manual save",
      done: "File uploaded",
      error: "File failed",
      cancelled: "Upload cancelled"
    },
    stageDetails: {
      opening_page: "Opening one helper Steam tab. It will stay in the background.",
      page_ready: "Page is ready, sending the file into the form.",
      preparing_form: "Checking form fields before filling.",
      file_input_found: "The file field is ready.",
      file_attached: "File is attached. Steam starts generating the preview.",
      title_inserted: "Setting the safe hidden showcase title.",
      terms_checked: "Confirming the required Steam checkbox.",
      waiting_preview: "Steam is processing the file. This may take a few seconds.",
      preview_ready: "Preview appeared, settings can be applied.",
      settings_applied: "Size, type, and showcase settings are applied.",
      submitting: "Submitting the form and waiting for the result link.",
      guide_save_continue: "Clicking Save and Continue on the guide form.",
      guide_add_section: "Creating the required guide section.",
      guide_preview: "Opening the Steam guide preview page.",
      guide_publish: "Publishing the guide from the preview page.",
      waiting_steam: "Steam is saving the file and redirecting to the result page.",
      done: "The uploaded item link was added below.",
      error: "The queue will continue with the next file.",
      cancelled: "Remaining files will not be uploaded."
    },
    types: {
      two: "Artwork Showcase",
      one: "Featured Artwork Showcase",
      workshop: "My Workshop Showcase",
      screenshots: "Screenshot Showcase",
      guide: "Favorite Guide"
    }
  }
};

Object.assign(labels, {
  de: {
    ...labels.en,
    title: "Upload zu Steam",
    preparing: "Upload-Warteschlange wird vorbereitet. Ein Steam-Tab öffnet im Hintergrund.",
    running: "Upload läuft nacheinander. Ein Steam-Tab wird für alle Dateien verwendet.",
    completed: "Fertig. Alle Dateien wurden hochgeladen.",
    completed_with_errors: "Fertig, aber einige Dateien sind fehlgeschlagen.",
    cancelled: "Upload abgebrochen.",
    uploaded: "Hochgeladen",
    profile: "Zum Profil",
    showcases: "Profilschaukasten bearbeiten",
    cancel: "Abbrechen",
    open: "Hochgeladenes Element öffnen",
    currentFile: "Aktuelle Datei",
    partnerLabel: "Entwickelt von",
    gameTitle: "Pixeljagd",
    gameScore: "Punkte",
    gameCombo: "Combo",
    gameReset: "Reset",
    gamePause: "Pause",
    gameResume: "Start",
    gameOverTitle: "SPIEL VORBEI",
    gameOverHint: "Feld anklicken oder Reset drücken",
    gameStartTitle: "Zum Start klicken",
    gameStartHint: "Das Spiel startet erst nach einem Klick auf das Feld",
    gameHint: "Maus bewegen oder Pfeiltasten nutzen. Fragmente und Boni fangen, rote Fehler meiden.",
    gameNote: "Gold gibt Punkte, Grün schützt, Violett verbreitert die Plattform.",
    statuses: { ...labels.en.statuses, pending: "Wartet", opening: "Öffnet", uploading: "Füllt aus", saving: "Speichert", done: "Fertig", error: "Fehler", cancelled: "Abgebrochen" },
    types: { ...labels.en.types, two: "Artworks", one: "Ausgestelltes Artwork", workshop: "Mein Workshop", screenshots: "Screenshots", guide: "Lieblingsguide" }
  },
  tr: {
    ...labels.en,
    title: "Steam'e yükleniyor",
    preparing: "Yükleme kuyruğu hazırlanıyor. Arka planda bir Steam sekmesi açılacak.",
    running: "Yükleme sırayla çalışıyor. Tüm dosyalar için tek Steam sekmesi kullanılır.",
    completed: "Bitti. Tüm dosyalar yüklendi.",
    completed_with_errors: "Bitti, ancak bazı dosyalar yüklenemedi.",
    cancelled: "Yükleme iptal edildi.",
    uploaded: "Yüklendi",
    profile: "Profile git",
    showcases: "Profil vitrinlerini düzenle",
    cancel: "İptal",
    open: "Yüklenen öğeyi aç",
    currentFile: "Geçerli dosya",
    partnerLabel: "Geliştiren",
    gameTitle: "Piksel Yakala",
    gameScore: "Puan",
    gameCombo: "Kombo",
    gameReset: "Sıfırla",
    gamePause: "Duraklat",
    gameResume: "Oyna",
    gameOverTitle: "OYUN BİTTİ",
    gameOverHint: "Alana tıkla ya da Sıfırla",
    gameStartTitle: "Oynamak için tıkla",
    gameStartHint: "Oyun, alana tıklayana kadar başlamaz",
    gameHint: "Fareyi hareket ettir veya ok tuşlarını kullan. Parçaları ve bonusları yakala, kırmızılardan kaç.",
    gameNote: "Altın puanı artırır, yeşil korur, mor platformu genişletir.",
    statuses: { ...labels.en.statuses, pending: "Bekliyor", opening: "Açılıyor", uploading: "Dolduruluyor", saving: "Kaydediliyor", done: "Bitti", error: "Hata", cancelled: "İptal" },
    types: { ...labels.en.types, two: "Çizim Vitrini", one: "Öne Çıkan Çizimler Vitrini", workshop: "Atölye Vitrinim", screenshots: "Ekran Görüntüsü Vitrini", guide: "Favori Rehber" }
  },
  es: {
    ...labels.en,
    title: "Subiendo a Steam",
    preparing: "Preparando la cola. Se abrirá una pestaña de Steam en segundo plano.",
    running: "La subida va en secuencia. Una pestaña de Steam se reutiliza para todos los archivos.",
    completed: "Listo. Todos los archivos se subieron.",
    completed_with_errors: "Listo, pero algunos archivos fallaron.",
    cancelled: "Subida cancelada.",
    uploaded: "Subido",
    profile: "Ir al perfil",
    showcases: "Editar expositores del perfil",
    cancel: "Cancelar",
    open: "Abrir elemento subido",
    currentFile: "Archivo actual",
    partnerLabel: "Creado por",
    gameTitle: "Atrapa píxeles",
    gameScore: "Puntos",
    gameCombo: "Combo",
    gameReset: "Reiniciar",
    gamePause: "Pausa",
    gameResume: "Jugar",
    gameOverTitle: "FIN DEL JUEGO",
    gameOverHint: "Haz clic en el campo o pulsa Reiniciar",
    gameStartTitle: "Haz clic para jugar",
    gameStartHint: "El juego no empezará hasta que hagas clic en el campo",
    gameHint: "Mueve el ratón o usa flechas. Atrapa fragmentos y bonus, evita los errores rojos.",
    gameNote: "El oro da más puntos, el verde protege y el morado ensancha la plataforma.",
    statuses: { ...labels.en.statuses, pending: "En espera", opening: "Abriendo", uploading: "Rellenando", saving: "Guardando", done: "Listo", error: "Error", cancelled: "Cancelado" },
    types: { ...labels.en.types, two: "Expositor de material gráfico", one: "Expositor de material gráfico destacado", workshop: "Mi expositor de Workshop", screenshots: "Expositor de capturas", guide: "Guía favorita" }
  },
  fr: {
    ...labels.en,
    title: "Téléversement vers Steam",
    preparing: "Préparation de la file. Un onglet Steam s'ouvrira en arrière-plan.",
    running: "Le téléversement avance un fichier après l'autre. Un seul onglet Steam est réutilisé.",
    completed: "Terminé. Tous les fichiers sont téléversés.",
    completed_with_errors: "Terminé, mais certains fichiers ont échoué.",
    cancelled: "Téléversement annulé.",
    uploaded: "Téléversé",
    profile: "Aller au profil",
    showcases: "Modifier les vitrines du profil",
    cancel: "Annuler",
    open: "Ouvrir l'élément téléversé",
    currentFile: "Fichier actuel",
    partnerLabel: "Créé par",
    gameTitle: "Chasse Pixel",
    gameScore: "Score",
    gameCombo: "Combo",
    gameReset: "Reset",
    gamePause: "Pause",
    gameResume: "Jouer",
    gameOverTitle: "PARTIE TERMINÉE",
    gameOverHint: "Clique sur la zone ou sur Reset",
    gameStartTitle: "Clique pour jouer",
    gameStartHint: "Le jeu n'a pas démarré tant que tu n'as pas cliqué sur la zone",
    gameHint: "Bouge la souris ou utilise les flèches. Attrape fragments et bonus, évite les erreurs rouges.",
    gameNote: "L'or augmente le score, le vert protège, le violet élargit la plateforme.",
    statuses: { ...labels.en.statuses, pending: "En attente", opening: "Ouverture", uploading: "Remplissage", saving: "Sauvegarde", done: "Terminé", error: "Erreur", cancelled: "Annulé" },
    types: { ...labels.en.types, two: "Vitrine des créations", one: "Vitrine des créations à la une", workshop: "Vitrine de mon Workshop", screenshots: "Vitrine des captures d'écran", guide: "Guide favori" }
  },
  pt_BR: {
    ...labels.en,
    title: "Enviando para Steam",
    preparing: "Preparando a fila. Uma aba do Steam abrirá em segundo plano.",
    running: "O envio roda em sequência. Uma aba do Steam é reutilizada para todos os arquivos.",
    completed: "Pronto. Todos os arquivos foram enviados.",
    completed_with_errors: "Pronto, mas alguns arquivos falharam.",
    cancelled: "Envio cancelado.",
    uploaded: "Enviado",
    profile: "Ir ao perfil",
    showcases: "Editar vitrines do perfil",
    cancel: "Cancelar",
    open: "Abrir item enviado",
    currentFile: "Arquivo atual",
    partnerLabel: "Criado por",
    gameTitle: "Caça Pixel",
    gameScore: "Pontos",
    gameCombo: "Combo",
    gameReset: "Reset",
    gamePause: "Pausa",
    gameResume: "Jogar",
    gameOverTitle: "FIM DE JOGO",
    gameOverHint: "Clique no campo ou em Reset",
    gameStartTitle: "Clique para jogar",
    gameStartHint: "O jogo só começa quando você clicar no campo",
    gameHint: "Mova o mouse ou use as setas. Pegue fragmentos e bônus, evite falhas vermelhas.",
    gameNote: "Ouro aumenta a pontuação, verde protege, roxo alarga a plataforma.",
    statuses: { ...labels.en.statuses, pending: "Aguardando", opening: "Abrindo", uploading: "Preenchendo", saving: "Salvando", done: "Pronto", error: "Erro", cancelled: "Cancelado" },
    types: { ...labels.en.types, two: "Destaque de artes", one: "Destaque de arte única", workshop: "Minha Oficina", screenshots: "Capturas de tela favoritas", guide: "Guia favorito" }
  },
  pl: {
    ...labels.en,
    title: "Przesyłanie do Steam",
    preparing: "Przygotowywanie kolejki. W tle otworzy się jedna karta Steam.",
    running: "Pliki są przesyłane kolejno. Jedna karta Steam jest używana dla wszystkich plików.",
    completed: "Gotowe. Wszystkie pliki zostały przesłane.",
    completed_with_errors: "Gotowe, ale niektórych plików nie udało się przesłać.",
    cancelled: "Przesyłanie anulowane.",
    uploaded: "Przesłano",
    profile: "Przejdź do profilu",
    showcases: "Edytuj gabloty profilu",
    cancel: "Anuluj",
    open: "Otwórz przesłany element",
    currentFile: "Bieżący plik",
    partnerLabel: "Stworzone przez",
    gameTitle: "Łowca pikseli",
    gameScore: "Wynik",
    gameCombo: "Seria",
    gameReset: "Resetuj",
    gamePause: "Pauza",
    gameResume: "Graj",
    gameOverTitle: "KONIEC GRY",
    gameOverHint: "Kliknij pole lub przycisk Resetuj",
    gameStartTitle: "Kliknij, aby zagrać",
    gameStartHint: "Gra rozpocznie się dopiero po kliknięciu pola",
    gameHint: "Poruszaj myszą lub użyj strzałek. Łap fragmenty i bonusy, unikaj czerwonych usterek.",
    gameNote: "Złoto zwiększa wynik, zielony chroni, a fioletowy poszerza platformę.",
    statuses: { ...labels.en.statuses, pending: "Oczekuje", opening: "Otwieranie", uploading: "Wypełnianie", saving: "Zapisywanie", done: "Gotowe", error: "Błąd", cancelled: "Anulowano" },
    types: { ...labels.en.types, two: "Gablota prac graficznych", one: "Gablota wyróżnionej pracy graficznej", workshop: "Gablota mojego Warsztatu", screenshots: "Gablota zrzutów ekranu", guide: "Ulubiony poradnik" }
  }
});

const uploadPageLocaleAdditions = {
  ru: {
    stages: {
      guide_save_continue: "Сохраняем черновик руководства",
      guide_add_section: "Добавляем раздел руководства",
      guide_preview: "Открываем предпросмотр руководства",
      guide_publish: "Публикуем руководство"
    },
    stageDetails: {
      guide_save_continue: "Нажимаем Save and Continue в форме руководства.",
      guide_add_section: "Создаем обязательный раздел руководства.",
      guide_preview: "Открываем страницу предпросмотра руководства Steam.",
      guide_publish: "Публикуем руководство со страницы предпросмотра."
    }
  },
  de: {
    missing: "Keine aktive Warteschlange.",
    failedNotice: "Fehlgeschlagen",
    waiting: "Warten auf Upload-Start",
    waitingDetail: "Steam öffnet sich im Hintergrund und lädt die Dateien nacheinander hoch.",
    stages: {
      pending: "Wartet in der Warteschlange",
      opening_page: "Steam-Uploadseite wird geöffnet",
      page_ready: "Uploadseite ist bereit",
      preparing_form: "Formular wird vorbereitet",
      file_input_found: "Dateifeld gefunden",
      file_attached: "Datei wird angehängt",
      title_inserted: "Titel wird eingefügt",
      terms_checked: "Steam-Kontrollkästchen wird bestätigt",
      waiting_preview: "Warten auf Steam-Vorschau",
      preview_ready: "Vorschau ist bereit",
      settings_applied: "Schaukasten-Einstellungen werden angewendet",
      submitting: "Upload wird gesendet",
      guide_save_continue: "Guide-Entwurf wird gespeichert",
      guide_add_section: "Guide-Abschnitt wird hinzugefügt",
      guide_preview: "Guide-Vorschau wird geöffnet",
      guide_publish: "Guide wird veröffentlicht",
      waiting_steam: "Warten auf Steam",
      manual_save_ready: "Bereit zum manuellen Speichern",
      done: "Datei hochgeladen",
      error: "Datei fehlgeschlagen",
      cancelled: "Upload abgebrochen"
    },
    stageDetails: {
      opening_page: "Eine Steam-Hilfsregisterkarte wird geöffnet. Sie bleibt im Hintergrund.",
      page_ready: "Die Seite ist bereit, die Datei wird in das Formular übertragen.",
      preparing_form: "Formularfelder werden vor dem Ausfüllen geprüft.",
      file_input_found: "Das Dateifeld ist bereit.",
      file_attached: "Datei angehängt. Steam erstellt die Vorschau.",
      title_inserted: "Ein sicherer versteckter Schaukasten-Titel wird gesetzt.",
      terms_checked: "Das erforderliche Steam-Kontrollkästchen wird bestätigt.",
      waiting_preview: "Steam verarbeitet die Datei. Das kann einige Sekunden dauern.",
      preview_ready: "Die Vorschau ist erschienen, Einstellungen können angewendet werden.",
      settings_applied: "Größe, Typ und Schaukasten-Einstellungen wurden angewendet.",
      submitting: "Formular wird gesendet, Ergebnislink wird abgewartet.",
      guide_save_continue: "Save and Continue wird im Guide-Formular geklickt.",
      guide_add_section: "Der erforderliche Guide-Abschnitt wird erstellt.",
      guide_preview: "Die Steam-Guide-Vorschauseite wird geöffnet.",
      guide_publish: "Der Guide wird von der Vorschauseite veröffentlicht.",
      waiting_steam: "Steam speichert die Datei und leitet zur Ergebnisseite weiter.",
      done: "Der Link zum hochgeladenen Element wurde unten hinzugefügt.",
      error: "Die Warteschlange fährt mit der nächsten Datei fort.",
      cancelled: "Verbleibende Dateien werden nicht hochgeladen."
    }
  },
  tr: {
    missing: "Aktif kuyruk yok.",
    failedNotice: "Başarısız",
    waiting: "Yüklemenin başlaması bekleniyor",
    waitingDetail: "Steam arka planda açılacak ve dosyalar sırayla yüklenecek.",
    stages: {
      pending: "Kuyrukta bekliyor",
      opening_page: "Steam yükleme sayfası açılıyor",
      page_ready: "Yükleme sayfası hazır",
      preparing_form: "Form hazırlanıyor",
      file_input_found: "Dosya alanı bulundu",
      file_attached: "Dosya ekleniyor",
      title_inserted: "Başlık ekleniyor",
      terms_checked: "Steam onay kutusu işaretleniyor",
      waiting_preview: "Steam önizlemesi bekleniyor",
      preview_ready: "Önizleme hazır",
      settings_applied: "Vitrin ayarları uygulanıyor",
      submitting: "Yükleme gönderiliyor",
      guide_save_continue: "Rehber taslağı kaydediliyor",
      guide_add_section: "Rehber bölümü ekleniyor",
      guide_preview: "Rehber önizlemesi açılıyor",
      guide_publish: "Rehber yayınlanıyor",
      waiting_steam: "Steam bekleniyor",
      manual_save_ready: "Elle kaydetmeye hazır",
      done: "Dosya yüklendi",
      error: "Dosya yüklenemedi",
      cancelled: "Yükleme iptal edildi"
    },
    stageDetails: {
      opening_page: "Bir yardımcı Steam sekmesi açılıyor. Arka planda kalacak.",
      page_ready: "Sayfa hazır, dosya forma gönderiliyor.",
      preparing_form: "Doldurmadan önce form alanları kontrol ediliyor.",
      file_input_found: "Dosya alanı hazır.",
      file_attached: "Dosya eklendi. Steam önizlemeyi oluşturmaya başladı.",
      title_inserted: "Güvenli gizli vitrin başlığı ayarlanıyor.",
      terms_checked: "Gerekli Steam onay kutusu işaretleniyor.",
      waiting_preview: "Steam dosyayı işliyor. Bu birkaç saniye sürebilir.",
      preview_ready: "Önizleme göründü, ayarlar uygulanabilir.",
      settings_applied: "Boyut, tür ve vitrin ayarları uygulandı.",
      submitting: "Form gönderiliyor ve sonuç bağlantısı bekleniyor.",
      guide_save_continue: "Rehber formunda Save and Continue tıklanıyor.",
      guide_add_section: "Gerekli rehber bölümü oluşturuluyor.",
      guide_preview: "Steam rehber önizleme sayfası açılıyor.",
      guide_publish: "Rehber önizleme sayfasından yayınlanıyor.",
      waiting_steam: "Steam dosyayı kaydediyor ve sonuç sayfasına yönlendiriyor.",
      done: "Yüklenen öğenin bağlantısı aşağıya eklendi.",
      error: "Kuyruk bir sonraki dosyayla devam edecek.",
      cancelled: "Kalan dosyalar yüklenmeyecek."
    }
  },
  es: {
    missing: "No hay cola activa.",
    failedNotice: "Fallidos",
    waiting: "Esperando para iniciar la subida",
    waitingDetail: "Steam se abrirá en segundo plano y los archivos se subirán uno por uno.",
    stages: {
      pending: "Esperando en la cola",
      opening_page: "Abriendo la página de subida de Steam",
      page_ready: "La página de subida está lista",
      preparing_form: "Preparando el formulario",
      file_input_found: "Campo de archivo encontrado",
      file_attached: "Adjuntando archivo",
      title_inserted: "Insertando título",
      terms_checked: "Confirmando la casilla de Steam",
      waiting_preview: "Esperando la vista previa de Steam",
      preview_ready: "La vista previa está lista",
      settings_applied: "Aplicando ajustes del expositor",
      submitting: "Enviando subida",
      guide_save_continue: "Guardando borrador de guía",
      guide_add_section: "Añadiendo sección de guía",
      guide_preview: "Abriendo vista previa de la guía",
      guide_publish: "Publicando guía",
      waiting_steam: "Esperando a Steam",
      manual_save_ready: "Listo para guardar manualmente",
      done: "Archivo subido",
      error: "El archivo falló",
      cancelled: "Subida cancelada"
    },
    stageDetails: {
      opening_page: "Se abre una pestaña auxiliar de Steam. Permanecerá en segundo plano.",
      page_ready: "La página está lista, enviando el archivo al formulario.",
      preparing_form: "Comprobando los campos del formulario antes de rellenarlo.",
      file_input_found: "El campo de archivo está listo.",
      file_attached: "Archivo adjuntado. Steam empieza a generar la vista previa.",
      title_inserted: "Estableciendo un título oculto seguro para el expositor.",
      terms_checked: "Confirmando la casilla obligatoria de Steam.",
      waiting_preview: "Steam está procesando el archivo. Puede tardar unos segundos.",
      preview_ready: "La vista previa apareció, se pueden aplicar los ajustes.",
      settings_applied: "Tamaño, tipo y ajustes del expositor aplicados.",
      submitting: "Enviando el formulario y esperando el enlace del resultado.",
      guide_save_continue: "Pulsando Save and Continue en el formulario de guía.",
      guide_add_section: "Creando la sección de guía necesaria.",
      guide_preview: "Abriendo la página de vista previa de la guía de Steam.",
      guide_publish: "Publicando la guía desde la página de vista previa.",
      waiting_steam: "Steam guarda el archivo y redirige a la página de resultado.",
      done: "El enlace del elemento subido se añadió abajo.",
      error: "La cola continuará con el siguiente archivo.",
      cancelled: "Los archivos restantes no se subirán."
    }
  },
  fr: {
    missing: "Aucune file active.",
    failedNotice: "Échecs",
    waiting: "En attente du démarrage du téléversement",
    waitingDetail: "Steam s'ouvrira en arrière-plan et les fichiers seront téléversés un par un.",
    stages: {
      pending: "En attente dans la file",
      opening_page: "Ouverture de la page de téléversement Steam",
      page_ready: "La page de téléversement est prête",
      preparing_form: "Préparation du formulaire",
      file_input_found: "Champ de fichier trouvé",
      file_attached: "Ajout du fichier",
      title_inserted: "Insertion du titre",
      terms_checked: "Confirmation de la case Steam",
      waiting_preview: "Attente de l'aperçu Steam",
      preview_ready: "L'aperçu est prêt",
      settings_applied: "Application des paramètres de vitrine",
      submitting: "Envoi du téléversement",
      guide_save_continue: "Enregistrement du brouillon de guide",
      guide_add_section: "Ajout d'une section de guide",
      guide_preview: "Ouverture de l'aperçu du guide",
      guide_publish: "Publication du guide",
      waiting_steam: "Attente de Steam",
      manual_save_ready: "Prêt pour l'enregistrement manuel",
      done: "Fichier téléversé",
      error: "Échec du fichier",
      cancelled: "Téléversement annulé"
    },
    stageDetails: {
      opening_page: "Un onglet Steam auxiliaire s'ouvre. Il restera en arrière-plan.",
      page_ready: "La page est prête, envoi du fichier dans le formulaire.",
      preparing_form: "Vérification des champs du formulaire avant remplissage.",
      file_input_found: "Le champ de fichier est prêt.",
      file_attached: "Fichier ajouté. Steam commence à générer l'aperçu.",
      title_inserted: "Définition d'un titre de vitrine masqué sûr.",
      terms_checked: "Confirmation de la case Steam obligatoire.",
      waiting_preview: "Steam traite le fichier. Cela peut prendre quelques secondes.",
      preview_ready: "L'aperçu est apparu, les paramètres peuvent être appliqués.",
      settings_applied: "Taille, type et paramètres de vitrine appliqués.",
      submitting: "Envoi du formulaire et attente du lien de résultat.",
      guide_save_continue: "Clic sur Save and Continue dans le formulaire du guide.",
      guide_add_section: "Création de la section de guide requise.",
      guide_preview: "Ouverture de la page d'aperçu du guide Steam.",
      guide_publish: "Publication du guide depuis la page d'aperçu.",
      waiting_steam: "Steam enregistre le fichier et redirige vers la page de résultat.",
      done: "Le lien de l'élément téléversé a été ajouté ci-dessous.",
      error: "La file continuera avec le fichier suivant.",
      cancelled: "Les fichiers restants ne seront pas téléversés."
    }
  },
  pt_BR: {
    missing: "Nenhuma fila ativa.",
    failedNotice: "Falhas",
    waiting: "Aguardando início do envio",
    waitingDetail: "O Steam abrirá em segundo plano e os arquivos serão enviados um por um.",
    stages: {
      pending: "Aguardando na fila",
      opening_page: "Abrindo página de envio do Steam",
      page_ready: "A página de envio está pronta",
      preparing_form: "Preparando o formulário",
      file_input_found: "Campo de arquivo encontrado",
      file_attached: "Anexando arquivo",
      title_inserted: "Inserindo título",
      terms_checked: "Confirmando a caixa do Steam",
      waiting_preview: "Aguardando prévia do Steam",
      preview_ready: "Prévia pronta",
      settings_applied: "Aplicando ajustes da vitrine",
      submitting: "Enviando upload",
      guide_save_continue: "Salvando rascunho do guia",
      guide_add_section: "Adicionando seção do guia",
      guide_preview: "Abrindo prévia do guia",
      guide_publish: "Publicando guia",
      waiting_steam: "Aguardando o Steam",
      manual_save_ready: "Pronto para salvar manualmente",
      done: "Arquivo enviado",
      error: "Falha no arquivo",
      cancelled: "Envio cancelado"
    },
    stageDetails: {
      opening_page: "Uma aba auxiliar do Steam está sendo aberta. Ela ficará em segundo plano.",
      page_ready: "A página está pronta, enviando o arquivo para o formulário.",
      preparing_form: "Verificando campos do formulário antes de preencher.",
      file_input_found: "O campo de arquivo está pronto.",
      file_attached: "Arquivo anexado. O Steam começa a gerar a prévia.",
      title_inserted: "Definindo um título oculto seguro para a vitrine.",
      terms_checked: "Confirmando a caixa obrigatória do Steam.",
      waiting_preview: "O Steam está processando o arquivo. Isso pode levar alguns segundos.",
      preview_ready: "A prévia apareceu, os ajustes podem ser aplicados.",
      settings_applied: "Tamanho, tipo e ajustes da vitrine aplicados.",
      submitting: "Enviando o formulário e aguardando o link do resultado.",
      guide_save_continue: "Clicando em Save and Continue no formulário do guia.",
      guide_add_section: "Criando a seção de guia necessária.",
      guide_preview: "Abrindo a página de prévia do guia do Steam.",
      guide_publish: "Publicando o guia pela página de prévia.",
      waiting_steam: "O Steam salva o arquivo e redireciona para a página de resultado.",
      done: "O link do item enviado foi adicionado abaixo.",
      error: "A fila continuará com o próximo arquivo.",
      cancelled: "Os arquivos restantes não serão enviados."
    }
  },
  pl: {
    missing: "Brak aktywnej kolejki.",
    failedNotice: "Niepowodzenia",
    waiting: "Oczekiwanie na rozpoczęcie przesyłania",
    waitingDetail: "Steam otworzy się w tle, a pliki zostaną przesłane jeden po drugim.",
    stages: {
      pending: "Oczekuje w kolejce",
      opening_page: "Otwieranie strony przesyłania Steam",
      page_ready: "Strona przesyłania jest gotowa",
      preparing_form: "Przygotowywanie formularza",
      file_input_found: "Znaleziono pole pliku",
      file_attached: "Dołączanie pliku",
      title_inserted: "Wstawianie tytułu",
      terms_checked: "Zaznaczanie pola wyboru Steam",
      waiting_preview: "Oczekiwanie na podgląd Steam",
      preview_ready: "Podgląd jest gotowy",
      settings_applied: "Stosowanie ustawień gabloty",
      submitting: "Wysyłanie formularza",
      guide_save_continue: "Zapisywanie wersji roboczej poradnika",
      guide_add_section: "Dodawanie sekcji poradnika",
      guide_preview: "Otwieranie podglądu poradnika",
      guide_publish: "Publikowanie poradnika",
      waiting_steam: "Oczekiwanie na Steam",
      manual_save_ready: "Gotowe do ręcznego zapisania",
      done: "Plik przesłany",
      error: "Nie udało się przesłać pliku",
      cancelled: "Przesyłanie anulowane"
    },
    stageDetails: {
      opening_page: "Otwieranie pomocniczej karty Steam. Pozostanie ona w tle.",
      page_ready: "Strona jest gotowa, plik jest przekazywany do formularza.",
      preparing_form: "Sprawdzanie pól formularza przed wypełnieniem.",
      file_input_found: "Pole pliku jest gotowe.",
      file_attached: "Plik został dołączony. Steam rozpoczyna generowanie podglądu.",
      title_inserted: "Ustawianie bezpiecznego ukrytego tytułu gabloty.",
      terms_checked: "Zaznaczanie wymaganego pola wyboru Steam.",
      waiting_preview: "Steam przetwarza plik. Może to potrwać kilka sekund.",
      preview_ready: "Podgląd jest gotowy, można zastosować ustawienia.",
      settings_applied: "Zastosowano rozmiar, typ i ustawienia gabloty.",
      submitting: "Wysyłanie formularza i oczekiwanie na link do wyniku.",
      guide_save_continue: "Klikanie Save and Continue w formularzu poradnika.",
      guide_add_section: "Tworzenie wymaganej sekcji poradnika.",
      guide_preview: "Otwieranie strony podglądu poradnika Steam.",
      guide_publish: "Publikowanie poradnika ze strony podglądu.",
      waiting_steam: "Steam zapisuje plik i przekierowuje na stronę wyniku.",
      done: "Link do przesłanego elementu został dodany poniżej.",
      error: "Kolejka przejdzie do następnego pliku.",
      cancelled: "Pozostałe pliki nie zostaną przesłane."
    }
  }
};

Object.entries(uploadPageLocaleAdditions).forEach(([lang, additions]) => {
  labels[lang] = {
    ...labels[lang],
    ...additions,
    stages: { ...(labels[lang]?.stages || {}), ...(additions.stages || {}) },
    stageDetails: { ...(labels[lang]?.stageDetails || {}), ...(additions.stageDetails || {}) }
  };
});

const gameFloaterLabels = {
  en: {
    miss: "MISS",
    streak: "STREAK",
    near: "NEAR",
    hit: "HIT",
    hp: "HP",
    failed: "FAILED",
    core: "CORE",
    clear: "CLEAR",
    shield: "SHIELD",
    wide: "WIDE",
    magnet: "MAGNET",
    block: "BLOCK",
    overdrive: "OD",
    fever: "FEVER",
    paused: "PAUSED"
  },
  ru: {
    miss: "\u041f\u0420\u041e\u041c\u0410\u0425",
    streak: "\u0421\u0415\u0420\u0418\u042f",
    near: "\u0420\u042f\u0414\u041e\u041c",
    hit: "\u0423\u0414\u0410\u0420",
    hp: "\u041e\u0417",
    failed: "\u0421\u0411\u041e\u0419",
    core: "\u042f\u0414\u0420\u041e",
    clear: "\u0427\u0418\u0421\u0422\u041e",
    shield: "\u0429\u0418\u0422",
    wide: "\u0428\u0418\u0420\u0415",
    magnet: "\u041c\u0410\u0413\u041d\u0418\u0422",
    block: "\u0411\u041b\u041e\u041a",
    overdrive: "\u0420\u042b\u0412",
    fever: "\u0416\u0410\u0420",
    paused: "\u041f\u0410\u0423\u0417\u0410"
  },
  de: {
    miss: "DANEBEN",
    streak: "SERIE",
    near: "NAH",
    hit: "TREFFER",
    hp: "LP",
    failed: "FEHLER",
    core: "KERN",
    clear: "FREI",
    shield: "SCHILD",
    wide: "BREIT",
    magnet: "MAGNET",
    block: "BLOCK",
    overdrive: "OD",
    fever: "FIEBER",
    paused: "PAUSE"
  },
  tr: {
    miss: "ISKA",
    streak: "SERI",
    near: "YAKIN",
    hit: "VURUS",
    hp: "CAN",
    failed: "BASARISIZ",
    core: "CEKIRDEK",
    clear: "TEMIZ",
    shield: "KALKAN",
    wide: "GENIS",
    magnet: "MIKNATIS",
    block: "BLOK",
    overdrive: "OD",
    fever: "ATES",
    paused: "DURAKLAT"
  },
  es: {
    miss: "FALLO",
    streak: "RACHA",
    near: "CERCA",
    hit: "GOLPE",
    hp: "PV",
    failed: "FALLIDO",
    core: "NUCLEO",
    clear: "LIMPIO",
    shield: "ESCUDO",
    wide: "ANCHO",
    magnet: "IMAN",
    block: "BLOQ",
    overdrive: "OD",
    fever: "FIEBRE",
    paused: "PAUSA"
  },
  fr: {
    miss: "RATE",
    streak: "SERIE",
    near: "PROCHE",
    hit: "TOUCHE",
    hp: "PV",
    failed: "ECHEC",
    core: "NOYAU",
    clear: "NET",
    shield: "BOUCLIER",
    wide: "LARGE",
    magnet: "AIMANT",
    block: "BLOC",
    overdrive: "OD",
    fever: "FIEVRE",
    paused: "PAUSE"
  },
  pt_BR: {
    miss: "ERROU",
    streak: "SERIE",
    near: "PERTO",
    hit: "GOLPE",
    hp: "PV",
    failed: "FALHOU",
    core: "NUCLEO",
    clear: "LIMPO",
    shield: "ESCUDO",
    wide: "LARGO",
    magnet: "IMA",
    block: "BLOQUEIO",
    overdrive: "OD",
    fever: "FEBRE",
    paused: "PAUSA"
  },
  pl: {
    miss: "PUDŁO",
    streak: "SERIA",
    near: "BLISKO",
    hit: "TRAFIENIE",
    hp: "PŻ",
    failed: "BŁĄD",
    core: "RDZEŃ",
    clear: "CZYSTO",
    shield: "TARCZA",
    wide: "SZEROKO",
    magnet: "MAGNES",
    block: "BLOK",
    overdrive: "OD",
    fever: "GORĄCZKA",
    paused: "PAUZA"
  }
};

Object.entries(gameFloaterLabels).forEach(([lang, gameFloaters]) => {
  labels[lang] = {
    ...(labels[lang] || labels.en),
    gameFloaters
  };
});

let currentProgress = null;
let selectedLang = "auto";
let currentGameText = null;
let gameState = null;
let keepAlivePort = null;
let keepAliveTimer = null;

const languageOptions = [
  { code: "auto", label: "Auto" },
  { code: "ru", label: "RU" },
  { code: "en", label: "EN" },
  { code: "de", label: "DE" },
  { code: "tr", label: "TR" },
  { code: "es", label: "ES" },
  { code: "fr", label: "FR" },
  { code: "pl", label: "PL" },
  { code: "pt_BR", label: "BR" }
];

document.addEventListener("DOMContentLoaded", () => {
  connectQueueKeepAlive();
  initLanguageSelect();
  initGame();

  const cancelButton = document.getElementById("cancelBtn");
  cancelButton.addEventListener("click", () => {
    cancelButton.disabled = true;
    chrome.runtime.sendMessage({ action: "cancelUploadQueue" }, () => {
      refreshProgress();
    });
  });

  document.getElementById("profileBtn").addEventListener("click", () => {
    window.location.href = currentProgress?.profileUrl || "https://steamcommunity.com/my/";
  });

  document.getElementById("showcasesBtn").addEventListener("click", () => {
    window.location.href = "https://steamcommunity.com/my/edit/showcases";
  });

  chrome.storage.local.get(["lang", "uploadPageLang"], data => {
    selectedLang = normalizeUploadLang(data.uploadPageLang || data.lang || "auto");
    document.getElementById("languageSelect").value = selectedLang;
    chrome.runtime.sendMessage({ action: "getUploadProgress" }, progress => {
      render(progress);
    });
  });

  chrome.storage.onChanged.addListener((changes, area) => {
    if (area === "local" && changes.uploadProgress) {
      render(changes.uploadProgress.newValue);
    }

    if (area === "local" && (changes.lang || changes.uploadPageLang)) {
      const nextLang = normalizeUploadLang(changes.lang?.newValue || changes.uploadPageLang?.newValue || "auto");
      selectedLang = nextLang;
      const select = document.getElementById("languageSelect");
      if (select && select.value !== nextLang) {
        select.value = nextLang;
      }
      render(currentProgress);
    }
  });

  setInterval(refreshProgress, 1000);
});

function connectQueueKeepAlive() {
  if (!chrome.runtime?.connect) return;

  keepAlivePort = chrome.runtime.connect({ name: "upload-progress" });
  keepAlivePort.onDisconnect.addListener(() => {
    keepAlivePort = null;
    if (keepAliveTimer) {
      clearInterval(keepAliveTimer);
      keepAliveTimer = null;
    }
  });

  keepAliveTimer = setInterval(() => {
    try {
      keepAlivePort?.postMessage({ action: "keepAlive" });
    } catch {
      if (keepAliveTimer) {
        clearInterval(keepAliveTimer);
        keepAliveTimer = null;
      }
      keepAlivePort = null;
    }
  }, 20000);
}

function refreshProgress() {
  if (currentProgress && ["completed", "completed_with_errors", "cancelled"].includes(currentProgress.status)) return;

  chrome.runtime.sendMessage({ action: "getUploadProgress" }, progress => {
    if (chrome.runtime.lastError) return;
    if (!progress || progress.id === currentProgress?.id || !currentProgress) {
      render(progress);
    }
  });
}

function render(progress) {
  currentProgress = progress || null;
  const lang = getLang(progress);
  const t = getLabels(lang);

  document.documentElement.lang = lang;
  document.getElementById("title").textContent = t.title;
  document.getElementById("cancelBtn").textContent = t.cancel;
  document.getElementById("profileBtn").textContent = t.profile;
  document.getElementById("showcasesBtn").textContent = t.showcases;
  renderGameText(t);
  document.getElementById("footerPartnerLabel").textContent = t.partnerLabel || "";
  updateStatusIcon(progress);

  if (!progress) {
    setEmptyState(t);
    return;
  }

  const total = progress.total || 0;
  const completed = progress.completed || 0;
  const failed = progress.failed || 0;
  const percent = getOverallPercent(progress);
  const isFinished = ["completed", "completed_with_errors", "cancelled"].includes(progress.status);

  document.getElementById("statusText").textContent = getStatusText(progress, t);
  document.getElementById("counter").textContent = `${t.uploaded} ${completed}/${total}`;
  document.getElementById("typeLabel").textContent = t.types[progress.selectedType] || "Steam GIF Uploader";
  document.getElementById("barFill").style.width = `${percent}%`;
  document.getElementById("percentText").textContent = `${percent}%`;
  document.getElementById("profileBtn").disabled = completed === 0 && !isFinished;
  document.getElementById("showcasesBtn").disabled = completed === 0 && !isFinished;
  document.getElementById("cancelBtn").disabled = isFinished;

  renderCurrentStage(progress, t);
  renderItems(progress.items || [], progress.currentIndex, t);
  renderBlockedNotice(progress.items || []);
  applyAnimatedPreviews();

  if (failed > 0 && !isFinished) {
    document.getElementById("statusText").textContent = `${getStatusText(progress, t)} ${t.failedNotice}: ${failed}.`;
  }
}

function setEmptyState(t) {
  document.getElementById("statusText").textContent = t.missing;
  document.getElementById("counter").textContent = `${t.uploaded} 0/0`;
  document.getElementById("barFill").style.width = "0%";
  document.getElementById("percentText").textContent = "0%";
  document.getElementById("currentStage").textContent = t.waiting;
  document.getElementById("currentDetail").textContent = t.waitingDetail;
  document.getElementById("items").innerHTML = "";
  itemRows.clear();
  document.getElementById("blockedNotice").hidden = true;
  document.getElementById("profileBtn").disabled = true;
  document.getElementById("showcasesBtn").disabled = true;
  document.getElementById("cancelBtn").disabled = true;
}

// Stroke icons instead of the pseudo-element shapes the header used to draw:
// those rendered as loose rectangles at this size and read as glitches.
const STATUS_ICONS = {
  idle:      '<path d="M12 16V4"/><path d="m6 10 6-6 6 6"/><path d="M4 20h16"/>',
  running:   '<path d="M12 16V4"/><path d="m6 10 6-6 6 6"/><path d="M4 20h16"/>',
  done:      '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
  warning:   '<path d="M10.3 4.3 2.6 17.4A1.9 1.9 0 0 0 4.3 20.3h15.4a1.9 1.9 0 0 0 1.7-2.9L13.7 4.3a1.9 1.9 0 0 0-3.4 0Z"/><path d="M12 9.5v4"/><path d="M12 17.2h.01"/>',
  cancelled: '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6"/><path d="m15 9-6 6"/>'
};

function updateStatusIcon(progress) {
  const icon = document.getElementById("statusIcon");
  if (!icon) return;

  const state = !progress
    ? "idle"
    : progress.status === "completed"
      ? "done"
      : progress.status === "completed_with_errors"
        ? "warning"
        : progress.status === "cancelled"
          ? "cancelled"
          : "running";

  if (icon.dataset.state !== state || !icon.firstChild) {
    icon.innerHTML = `<svg viewBox="0 0 24 24">${STATUS_ICONS[state] || STATUS_ICONS.idle}</svg>`;
  }
  icon.dataset.state = state;
}

function renderCurrentStage(progress, t) {
  const item = progress.items?.[progress.currentIndex];

  if (!item) {
    const statusStage = progress.status === "completed"
      ? "done"
      : progress.status === "completed_with_errors"
        ? "error"
        : progress.status;
    document.getElementById("currentStage").textContent = t.stages[statusStage] || t.waiting;
    document.getElementById("currentDetail").textContent = t.stageDetails[statusStage] || t.waitingDetail;
    return;
  }

  const stage = item.stage || item.status || "pending";
  document.getElementById("currentStage").textContent = t.stages[stage] || t.statuses[item.status] || stage;
  document.getElementById("currentDetail").textContent =
    `${t.currentFile}: ${item.fileName}. ${t.stageDetails[stage] || ""}`.trim();
}

// The static first frame from the queue is only a placeholder; the real file
// lives in IndexedDB, so previews can actually animate. Object URLs are cached
// per index and created once for the lifetime of the page.
const previewUrls = new Map();
const previewMisses = new Set();
const previewPending = new Set();

function applyAnimatedPreviews() {
  document.querySelectorAll("img[data-preview]").forEach(img => {
    const index = img.dataset.preview;

    if (previewUrls.has(index)) {
      const url = previewUrls.get(index);
      if (img.src !== url) img.src = url;
      return;
    }

    if (previewMisses.has(index)) {
      markPreviewMissing(img);
      return;
    }

    if (previewPending.has(index)) return;
    previewPending.add(index);

    sguLoadPreview(index).then(blob => {
      previewPending.delete(index);
      if (!blob) {
        previewMisses.add(index);
        markPreviewMissing(img);
        return;
      }
      const url = URL.createObjectURL(blob);
      previewUrls.set(index, url);
      document.querySelectorAll(`img[data-preview="${index}"]`).forEach(node => {
        node.src = url;
      });
    });
  });
}

// No stored file and no static frame: show a neutral tile instead of the
// browser's broken-image glyph.
function markPreviewMissing(img) {
  if (img.getAttribute("src")) return;
  img.classList.add("thumb-empty");
}

// Rows are updated in place rather than re-rendered. The list refreshes every
// second, and rebuilding it would hand the browser a fresh <img> each time,
// restarting every GIF preview from frame one.
const itemRows = new Map();

function renderItems(items, currentIndex, t) {
  const container = document.getElementById("items");

  if (container.childElementCount !== items.length) {
    container.innerHTML = "";
    itemRows.clear();
  }

  items.forEach((item, index) => {
    let refs = itemRows.get(index);

    if (!refs) {
      const row = document.createElement("div");
      row.innerHTML = `
        <img class="item-thumb" data-preview="${item.index}" alt="" />
        <div>
          <div class="item-name"><a class="item-name-link" target="_blank" rel="noreferrer"></a></div>
          <div class="item-status"></div>
          <div class="item-progress" aria-hidden="true">
            <div class="item-progress-fill"></div>
          </div>
        </div>
        <a class="badge" target="_blank" rel="noreferrer"></a>
      `;
      container.appendChild(row);

      refs = {
        row,
        thumb: row.querySelector(".item-thumb"),
        nameWrap: row.querySelector(".item-name"),
        name: row.querySelector(".item-name-link"),
        status: row.querySelector(".item-status"),
        fill: row.querySelector(".item-progress-fill"),
        badge: row.querySelector(".badge")
      };
      itemRows.set(index, refs);

      // Static first frame as a placeholder; applyAnimatedPreviews swaps in the
      // real file once IndexedDB answers.
      if (item.thumb) refs.thumb.src = item.thumb;
    }

    const stage = item.stage || item.status || "pending";
    const statusText = item.error || t.stages[stage] || t.statuses[item.status] || item.status;
    const badgeText = t.statuses[item.status] || item.status;

    refs.row.className = `item${index === currentIndex ? " active-item" : ""}`;

    refs.nameWrap.title = item.fileName;
    refs.name.textContent = item.fileName;
    refs.name.title = item.fileName;
    if (item.url) {
      refs.name.href = item.url;
    } else {
      refs.name.removeAttribute("href");
    }

    refs.status.textContent = statusText;
    refs.fill.style.width = `${normalizePercent(item.progress)}%`;

    refs.badge.textContent = badgeText;
    refs.badge.className = `badge ${getBadgeClass(item.status)}`;
    if (item.url && item.status === "done") {
      refs.badge.href = item.url;
      refs.badge.classList.add("badge-link");
    } else {
      refs.badge.removeAttribute("href");
    }
  });
}

// A browser-level block kills every item in the queue and is fixable by the
// user, so it gets its own notice instead of being buried in a per-file status.
function renderBlockedNotice(items) {
  const notice = document.getElementById("blockedNotice");
  if (!notice) return;

  const blocked = items.find(item => item.errorKind === "blocked");
  notice.hidden = !blocked;
  if (blocked) notice.textContent = blocked.error || "";
}

function getOverallPercent(progress) {
  const items = progress.items || [];
  if (items.length === 0) return 0;

  const totalProgress = items.reduce((sum, item) => {
    if (item.status === "done" || item.status === "error" || item.status === "cancelled") return sum + 100;
    return sum + normalizePercent(item.progress);
  }, 0);

  return normalizePercent(totalProgress / items.length);
}

function normalizePercent(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return 0;
  return Math.max(0, Math.min(100, Math.round(number)));
}

function getStatusText(progress, t) {
  if (progress.status === "starting") return t.preparing;
  if (progress.status === "running") return t.running;
  return t[progress.status] || t.running;
}

function getBadgeClass(status) {
  if (status === "done") return "done";
  if (status === "opening") return "opening";
  if (status === "uploading" || status === "saving") return "active";
  if (status === "error" || status === "cancelled") return "error";
  return "";
}

function initLanguageSelect() {
  const select = document.getElementById("languageSelect");
  select.innerHTML = "";

  languageOptions.forEach(option => {
    const element = document.createElement("option");
    element.value = option.code;
    element.textContent = option.label;
    select.appendChild(element);
  });

  select.addEventListener("change", () => {
    selectedLang = select.value;
    chrome.storage.local.set({ lang: selectedLang, uploadPageLang: selectedLang });
    render(currentProgress);
  });
}

function initGame() {
  const canvas = document.getElementById("gameCanvas");
  const resetButton = document.getElementById("gameResetBtn");
  const pauseButton = document.getElementById("gamePauseBtn");

  gameState = {
    canvas,
    ctx: canvas.getContext("2d"),
    width: 300,
    height: 330,
    playerX: 150,
    targetX: 150,
    basePlayerWidth: 58,
    playerWidth: 58,
    packets: [],
    particles: [],
    floaters: [],
    score: 0,
    integrity: 100,
    gameOver: false,
    combo: 1,
    comboCap: 30,
    comboCharge: 0,
    overdrive: 0,
    overdriveCharge: 0,
    streak: 0,
    bestCombo: 1,
    elapsedTime: 0,
    debuffTimer: 0,
    wideTimer: 0,
    magnetTimer: 0,
    feverTimer: 0,
    feverCooldown: 0,
    shieldCharges: 0,
    waveMode: "normal",
    waveTimer: 8,
    waveIndex: 0,
    patternCooldown: 0,
    boss: null,
    bossCooldown: 34,
    spawnTimer: 0,
    started: false,
    lastTime: performance.now(),
    paused: false,
    keys: new Set(),
    animationId: null
  };

  resizeGameCanvas();
  window.addEventListener("resize", resizeGameCanvas);

  resetButton.addEventListener("click", () => {
    resetGame();
  });

  pauseButton.addEventListener("click", () => {
    gameState.paused = !gameState.paused;
    renderGameText(getLabels(getLang(currentProgress)));
  });

  canvas.addEventListener("pointermove", event => {
    const rect = canvas.getBoundingClientRect();
    gameState.targetX = clamp(event.clientX - rect.left, 20, gameState.width - 20);
  });

  canvas.addEventListener("pointerdown", event => {
    if (!gameState.started) {
      gameState.started = true;
      canvas.parentElement?.classList.remove("game-start");
      renderGameStats();
      return;
    }
    if (gameState.gameOver) {
      resetGame();
      return;
    }
    const rect = canvas.getBoundingClientRect();
    gameState.targetX = clamp(event.clientX - rect.left, 20, gameState.width - 20);
  });

  window.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      gameState.keys.add(event.key);
    }
  });

  window.addEventListener("keyup", event => {
    gameState.keys.delete(event.key);
  });

  renderGameStats();
  canvas.parentElement?.classList.add("game-start");
  gameLoop(performance.now());
}

function renderGameText(t) {
  currentGameText = t;
  document.getElementById("gameTitle").textContent = t.gameTitle || "Pixel Catch";
  document.getElementById("gameScoreLabel").textContent = t.gameScore || "Score";
  document.getElementById("gameComboLabel").textContent = t.gameCombo || "Combo";
  document.getElementById("gameResetBtn").textContent = t.gameReset || "Reset";
  document.getElementById("gamePauseBtn").textContent = gameState?.paused ? (t.gameResume || "Play") : (t.gamePause || "Pause");
  document.getElementById("gameHint").textContent = t.gameHint || "Move mouse or use arrows. Catch fragments and boosts, dodge red glitches.";
  document.getElementById("gameNote").textContent = t.gameNote || "Gold boosts score, green shields you, purple widens the platform.";
}

function renderGameStats() {
  document.getElementById("gameScore").textContent = String(gameState?.score || 0);
  const combo = gameState?.combo || 1;
  const overdrive = gameState?.overdrive || 0;
  document.getElementById("gameCombo").textContent = overdrive > 0 ? `x${combo} ${getGameFloaterText("overdrive")}${overdrive}` : `x${combo}`;
  document.getElementById("gameArea")?.classList.toggle("game-over", Boolean(gameState?.gameOver));
}

function resizeGameCanvas() {
  if (!gameState) return;

  const rect = gameState.canvas.getBoundingClientRect();
  const ratio = Math.max(window.devicePixelRatio || 1, 1);
  gameState.width = Math.max(Math.floor(rect.width), 260);
  gameState.height = Math.max(Math.floor(rect.height), 280);
  gameState.canvas.width = Math.floor(gameState.width * ratio);
  gameState.canvas.height = Math.floor(gameState.height * ratio);
  gameState.ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  gameState.playerX = clamp(gameState.playerX, 20, gameState.width - 20);
  gameState.targetX = clamp(gameState.targetX, 20, gameState.width - 20);
}

function resetGame() {
  Object.assign(gameState, {
    playerX: gameState.width / 2,
    targetX: gameState.width / 2,
    packets: [],
    particles: [],
    floaters: [],
    score: 0,
    integrity: 100,
    gameOver: false,
    combo: 1,
    comboCharge: 0,
    overdrive: 0,
    overdriveCharge: 0,
    streak: 0,
    bestCombo: 1,
    elapsedTime: 0,
    debuffTimer: 0,
    wideTimer: 0,
    magnetTimer: 0,
    feverTimer: 0,
    feverCooldown: 0,
    shieldCharges: 0,
    waveMode: "normal",
    waveTimer: 8,
      waveIndex: 0,
      patternCooldown: 0,
      boss: null,
      bossCooldown: 34,
      spawnTimer: 0,
      started: true,
      lastTime: performance.now(),
      paused: false
    });
    gameState.canvas?.parentElement?.classList.remove("game-start");
    renderGameStats();
    renderGameText(getLabels(getLang(currentProgress)));
  }

function gameLoop(now) {
  if (!gameState) return;

  const dt = Math.min((now - gameState.lastTime) / 1000, 0.033);
  gameState.lastTime = now;

  if (!gameState.paused) {
    updateGame(dt);
  }
  drawGame();
  gameState.animationId = requestAnimationFrame(gameLoop);
}

function updateGame(dt) {
  const state = gameState;
  if (!state.started) {
    updateGameEffects(dt);
    return;
  }
  if (state.gameOver) {
    updateGameEffects(dt);
    return;
  }

  state.elapsedTime += dt;
  updateGameEffects(dt);
  updateGameplay(dt);
}

function updateGameEffects(dt) {
  const state = gameState;
  state.particles.forEach(particle => {
    particle.x += particle.vx * dt;
    particle.y += particle.vy * dt;
    particle.life -= dt;
  });
  state.particles = state.particles.filter(particle => particle.life > 0).slice(-90);
  state.floaters.forEach(floater => {
    floater.y += floater.vy * dt;
    floater.life -= dt;
  });
  state.floaters = state.floaters.filter(floater => floater.life > 0).slice(-18);
}

function updateGameplay(dt) {
  const state = gameState;
  state.debuffTimer = Math.max(0, state.debuffTimer - dt);
  state.wideTimer = Math.max(0, state.wideTimer - dt);
  state.magnetTimer = Math.max(0, state.magnetTimer - dt);
  state.feverTimer = Math.max(0, state.feverTimer - dt);
  state.feverCooldown = Math.max(0, state.feverCooldown - dt);
  state.bossCooldown = Math.max(0, state.bossCooldown - dt);
  state.patternCooldown = Math.max(0, state.patternCooldown - dt);
  updateGameWave(dt);
  updateBoss(dt);
  const difficulty = getGameDifficulty();

  if (state.keys.has("ArrowLeft")) state.targetX -= 280 * dt;
  if (state.keys.has("ArrowRight")) state.targetX += 280 * dt;
  state.targetX = clamp(state.targetX, 20, state.width - 20);
  state.playerX += (state.targetX - state.playerX) * Math.min(1, dt * 12);
  state.playerWidth = getCurrentPlayerWidth();

  state.spawnTimer -= dt;
  if (state.spawnTimer <= 0) {
    const packetsBeforeSpawn = state.packets.length;
    const pattern = pickSpawnPattern();
    spawnPattern(pattern, difficulty);
    const spawnedCount = state.packets.length - packetsBeforeSpawn;
    if (spawnedCount < 2 && state.waveMode === "rush" && state.packets.length < 20 && Math.random() < 0.16) {
      spawnPacket(difficulty, true);
    }
    const wavePace = state.waveMode === "rush" ? 0.12 : state.waveMode === "bonus" ? 0.04 : 0;
    const feverPace = state.feverTimer > 0 ? 0.1 : 0;
    state.spawnTimer = Math.max(0.28, 0.9 - difficulty * 0.2 - wavePace - feverPace);
  }

  state.packets.forEach(packet => {
    const speedMultiplier = (state.waveMode === "rush" ? 1.08 : 1) * (state.feverTimer > 0 ? 1.04 : 1);
    packet.y += packet.speed * (1 + difficulty * 0.28) * speedMultiplier * dt;
    packet.x += (packet.vx || 0) * dt;
    if (state.magnetTimer > 0 && isMagnetTarget(packet)) {
      const dx = state.playerX - packet.x;
      const dy = state.height - 34 - packet.y;
      const distance = Math.hypot(dx, dy);
      if (distance < 118 && distance > 1) {
        packet.x += dx / distance * 108 * dt;
        packet.y += dy / distance * 42 * dt;
      }
    }
    if (packet.x < 16 || packet.x > state.width - 16) {
      packet.vx = -(packet.vx || 0) * 0.85;
      packet.x = clamp(packet.x, 16, state.width - 16);
    }
    packet.rotation += packet.spin * dt;
  });

  const playerRect = getPlayerRect();
  state.packets = state.packets.filter(packet => {
    const packetRect = getPacketRect(packet);
    if (rectsIntersect(playerRect, packetRect)) {
      collectPacket(packet);
      return false;
    }

    if (packet.y > state.height + 30) {
      if (packet.type === "good") {
        state.score = Math.max(0, state.score - Math.max(10, state.combo * 3));
        damageIntegrity(6, packet.x, state.height - 36, "miss");
        state.combo = 1;
        state.comboCharge = 0;
        state.overdrive = 0;
        state.overdriveCharge = 0;
        state.streak = 0;
        addFloater(packet.x, state.height - 36, getGameFloaterText("miss"), "#e16c5b");
        renderGameStats();
      } else if (packet.type === "bad" && Math.abs(packet.x - state.playerX) < state.playerWidth + 18) {
        state.score += 4 * state.combo;
        addBossCharge(18);
        state.streak += 1;
        advanceCombo(1);
        if (state.streak > 0 && state.streak % 12 === 0) {
          state.score += state.combo * 18;
          addFloater(state.playerX, state.height - 58, getGameFloaterText("streak"), "#ffd166");
        } else {
          addFloater(packet.x, state.height - 36, getGameFloaterText("near"), "#eef2f7");
        }
        burst(packet.x, state.height - 36, "#eef2f7", 5);
        renderGameStats();
      }
      return false;
    }

    return true;
  });

  if (state.packets.length > 24) {
    state.packets = state.packets.slice(-24);
  }
}

function getCurrentPlayerWidth() {
  const state = gameState;
  const integrityScale = state.integrity >= 70 ? 1 : state.integrity >= 35 ? 0.86 : 0.72;
  const statusWidth = state.debuffTimer > 0
    ? 44
    : state.wideTimer > 0
      ? 76
      : state.basePlayerWidth;
  return Math.max(34, statusWidth * integrityScale);
}

function damageIntegrity(amount, x = gameState.playerX, y = gameState.height - 46, label = "hit") {
  const state = gameState;
  if (state.gameOver) return;

  state.integrity = Math.max(0, state.integrity - amount);
  addFloater(x, y, getGameFloaterText(label), "#e16c5b");
  if (state.integrity <= 0) {
    triggerGameFail();
  }
}

function healIntegrity(amount, x = gameState.playerX, y = gameState.height - 46) {
  const state = gameState;
  const previous = state.integrity;
  state.integrity = Math.min(100, state.integrity + amount);
  if (state.integrity > previous) {
    addFloater(x, y, `+${Math.round(state.integrity - previous)} ${getGameFloaterText("hp")}`, "#65d99a");
  }
}

function triggerGameFail() {
  const state = gameState;
  state.gameOver = true;
  state.packets = [];
  state.combo = 1;
  state.comboCharge = 0;
  state.overdrive = 0;
  state.overdriveCharge = 0;
  state.streak = 0;
  state.feverTimer = 0;
  state.boss = null;
  addFloater(state.width / 2, state.height / 2, getGameFloaterText("failed"), "#e16c5b");
  burst(state.playerX, state.height - 40, "#e16c5b", 18);
  renderGameStats();
}

function updateGameWave(dt) {
  const state = gameState;
  state.waveTimer -= dt;
  if (state.waveTimer > 0) return;

  const modes = ["normal", "rush", "drift", "bonus"];
  state.waveIndex += 1;
  state.waveMode = modes[state.waveIndex % modes.length];
  state.waveTimer = state.waveMode === "normal" ? 10 : 8;
}

function updateBoss(dt) {
  const state = gameState;
  if (!state.boss && state.bossCooldown <= 0 && state.elapsedTime > 28) {
    state.boss = {
      x: state.width / 2,
      y: 34,
      charge: 0,
      target: Math.max(240, Math.min(900, 210 + state.combo * 18 + state.overdrive * 90)),
      timer: 12,
      dropTimer: 0.7,
      phase: Math.random() * Math.PI * 2
    };
    state.bossCooldown = 48;
    addFloater(state.width / 2, 62, getGameFloaterText("core"), "#ffd166");
  }

  const boss = state.boss;
  if (!boss) return;

  boss.timer -= dt;
  boss.phase += dt * 1.8;
  boss.x = state.width / 2 + Math.sin(boss.phase) * Math.min(74, state.width * 0.24);
  boss.dropTimer -= dt;
  if (boss.dropTimer <= 0) {
    spawnBossDrop(boss);
    boss.dropTimer = Math.max(0.5, 0.96 - getGameDifficulty() * 0.14);
  }

  if (boss.timer <= 0 || boss.charge >= boss.target) {
    if (boss.charge >= boss.target) {
      state.score += 250 * Math.max(1, state.combo);
      state.shieldCharges = 1;
      state.feverTimer = Math.max(state.feverTimer, 5);
      healIntegrity(24, boss.x, boss.y + 16);
      addFloater(boss.x, boss.y + 16, getGameFloaterText("clear"), "#65d99a");
      burst(boss.x, boss.y + 16, "#65d99a", 18);
    }
    state.boss = null;
    renderGameStats();
  }
}

function spawnBossDrop(boss) {
  const state = gameState;
  if (state.packets.length >= 24) return;

  const roll = Math.random();
  const type = roll < 0.28 ? "bossCore" : "bad";
  const size = type === "bossCore" ? 18 : getPacketSize(type, getGameDifficulty());
  state.packets.push({
    type,
    x: clamp(boss.x + (Math.random() - 0.5) * 68, 22, state.width - 22),
    y: boss.y + 18,
    size,
    speed: type === "bossCore" ? 102 : 116,
    vx: (Math.random() - 0.5) * 42,
    rotation: Math.random() * Math.PI,
    spin: (Math.random() - 0.5) * 4
  });
}

function addBossCharge(amount) {
  const boss = gameState.boss;
  if (!boss) return;

  boss.charge = clamp(boss.charge + amount, 0, boss.target);
}

function pickSpawnPattern() {
  const state = gameState;
  if (state.patternCooldown > 0 || state.packets.length > 18) return "single";
  if (state.feverTimer > 0 && Math.random() < 0.18) return "shower";
  if (state.waveMode === "drift" && Math.random() < 0.24) return "cross";
  if (state.waveMode === "bonus" && Math.random() < 0.2) return "reward";
  if (state.combo >= 18 && Math.random() < 0.12) return "risk";
  return "single";
}

function spawnPattern(pattern, difficulty) {
  if (pattern === "shower") {
    gameState.patternCooldown = 1.6;
    spawnPacket(difficulty, true, { xBias: 0.35 });
    spawnPacket(difficulty, true, { xBias: 0.65 });
    return;
  }
  if (pattern === "cross") {
    gameState.patternCooldown = 1.35;
    spawnPacket(difficulty, false, { drift: 62 });
    spawnPacket(difficulty, true, { drift: -62 });
    return;
  }
  if (pattern === "reward") {
    gameState.patternCooldown = 1.5;
    spawnPacket(difficulty, true);
    spawnPacket(difficulty, true);
    return;
  }
  if (pattern === "risk") {
    gameState.patternCooldown = 1.7;
    spawnPacket(difficulty, false, { forcedType: "bad", drift: -36 });
    spawnPacket(difficulty, true, { forcedType: "bonus", drift: 36 });
    return;
  }
  spawnPacket(difficulty);
}

function getGameDifficulty() {
  const state = gameState;
  return clamp(state.elapsedTime / 95 + Math.max(0, state.score - 500) / 9000, 0, 1);
}

function spawnPacket(difficulty = 0, forceGood = false, options = {}) {
  const state = gameState;
  if (state.packets.length >= 24) return;

  const roll = Math.random();
  const shieldChance = state.shieldCharges > 0 ? 0.01 : 0.035;
  const wideChance = state.wideTimer > 0 ? 0.01 : 0.035;
  const magnetChance = state.magnetTimer > 0 ? 0.008 : 0.03;
  const bonusChance = 0.04 + difficulty * 0.012 + (state.waveMode === "bonus" ? 0.06 : 0) + (state.feverTimer > 0 ? 0.035 : 0) + (state.overdrive > 0 ? 0.015 : 0);
  const badChance = forceGood ? 0 : 0.18 + difficulty * 0.12 + (state.waveMode === "rush" ? 0.04 : 0);
  let type = options.forcedType || "good";
  let threshold = shieldChance;
  if (options.forcedType) {
    type = options.forcedType;
  } else if (forceGood) {
    type = Math.random() < 0.18 ? "bonus" : "good";
  } else if (roll < threshold) {
    type = "shield";
  } else if (roll < (threshold += wideChance)) {
    type = "wide";
  } else if (roll < (threshold += magnetChance)) {
    type = "magnet";
  } else if (roll < (threshold += bonusChance)) {
    type = "bonus";
  } else if (roll < threshold + badChance) {
    type = "bad";
  }
  const size = getPacketSize(type, difficulty);
  const baseSpeed = type === "bad"
    ? 92 + Math.random() * 58
    : type === "bonus" || type === "shield" || type === "wide" || type === "magnet"
      ? 104 + Math.random() * 56
      : 74 + Math.random() * 52;
  const drift = Number.isFinite(options.drift)
    ? options.drift
    : state.waveMode === "drift" || Math.random() < 0.22
    ? (Math.random() - 0.5) * (34 + difficulty * 44)
    : 0;
  const x = Number.isFinite(options.xBias)
    ? clamp(options.xBias * state.width + (Math.random() - 0.5) * 24, 22, state.width - 22)
    : 22 + Math.random() * (state.width - 44);

  state.packets.push({
    type,
    x,
    y: -24,
    size,
    speed: baseSpeed,
    vx: drift,
    rotation: Math.random() * Math.PI,
    spin: (Math.random() - 0.5) * 4
  });
}

function getPacketSize(type, difficulty) {
  if (type === "bonus") return 16;
  if (type === "shield" || type === "wide" || type === "magnet") return 17;
  if (type === "good") return 18 + Math.random() * 8 - difficulty * 2;
  return 20;
}

function isMagnetTarget(packet) {
  return packet.type === "good"
    || packet.type === "bonus"
    || packet.type === "shield"
    || packet.type === "wide";
}

function collectPacket(packet) {
  const state = gameState;

  if (packet.type === "good") {
    const points = 10 * getScoreMultiplier();
    state.score += points;
    addBossCharge(8);
    state.streak += 1;
    advanceCombo(1);
    addFloater(packet.x, packet.y, `+${points}`, "#3ec7ff");
    burst(packet.x, packet.y, "#3ec7ff");
  } else if (packet.type === "bonus") {
    const points = 45 * getScoreMultiplier();
    state.score += points;
    addBossCharge(24);
    state.streak += 1;
    advanceCombo(2);
    addFloater(packet.x, packet.y, `+${points}`, "#ffd166");
    burst(packet.x, packet.y, "#ffd166", 16);
  } else if (packet.type === "shield") {
    state.shieldCharges = Math.min(1, state.shieldCharges + 1);
    healIntegrity(12, packet.x, packet.y);
    const points = 20 * getScoreMultiplier();
    state.score += points;
    addBossCharge(12);
    state.streak += 1;
    advanceCombo(1);
    addFloater(packet.x, packet.y, getGameFloaterText("shield"), "#65d99a");
    burst(packet.x, packet.y, "#65d99a", 12);
  } else if (packet.type === "wide") {
    state.wideTimer = 5;
    state.debuffTimer = 0;
    const points = 15 * getScoreMultiplier();
    state.score += points;
    addBossCharge(10);
    state.streak += 1;
    advanceCombo(1);
    addFloater(packet.x, packet.y, getGameFloaterText("wide"), "#b792ff");
    burst(packet.x, packet.y, "#b792ff", 12);
  } else if (packet.type === "magnet") {
    state.magnetTimer = 6;
    const points = 15 * getScoreMultiplier();
    state.score += points;
    addBossCharge(10);
    state.streak += 1;
    advanceCombo(1);
    addFloater(packet.x, packet.y, getGameFloaterText("magnet"), "#4fd6d6");
    burst(packet.x, packet.y, "#4fd6d6", 12);
  } else if (packet.type === "bossCore") {
    const points = 80 * getScoreMultiplier();
    state.score += points;
    state.streak += 1;
    addBossCharge(120 + state.combo * 5);
    advanceCombo(3);
    addFloater(packet.x, packet.y, getGameFloaterText("core"), "#ffd166");
    burst(packet.x, packet.y, "#ffd166", 16);
  } else {
    if (state.shieldCharges > 0) {
      state.shieldCharges -= 1;
      const points = 5 * state.combo;
      state.score += points;
      addBossCharge(16);
      state.streak += 1;
      addFloater(packet.x, packet.y, getGameFloaterText("block"), "#65d99a");
      burst(packet.x, packet.y, "#65d99a", 14);
      renderGameStats();
      return;
    }
    const penalty = Math.max(75, Math.floor(state.score * 0.08));
    state.score = Math.max(0, state.score - penalty);
    addBossCharge(-55);
    damageIntegrity(24, packet.x, packet.y, "hit");
    state.combo = 1;
    state.comboCharge = 0;
    state.overdrive = 0;
    state.overdriveCharge = 0;
    state.streak = 0;
    state.debuffTimer = 2.4;
    addFloater(packet.x, packet.y, `-${penalty}`, "#e16c5b");
    burst(packet.x, packet.y, "#e16c5b");
  }

  renderGameStats();
}

function advanceCombo(amount) {
  const state = gameState;
  const previousCombo = state.combo;
  for (let i = 0; i < amount; i++) {
    if (state.combo < 9) {
      state.combo += 1;
    } else if (state.combo < 15) {
      state.comboCharge += 1;
      if (state.comboCharge >= 2) {
        state.combo += 1;
        state.comboCharge = 0;
      }
    } else if (state.combo < state.comboCap) {
      state.comboCharge += 1;
      if (state.comboCharge >= 3) {
        state.combo += 1;
        state.comboCharge = 0;
      }
    } else {
      state.overdriveCharge += 1;
      if (state.overdriveCharge >= 5) {
        state.overdrive = Math.min(5, state.overdrive + 1);
        state.overdriveCharge = 0;
        state.score += state.overdrive * 180;
        addFloater(state.playerX, state.height - 72, `${getGameFloaterText("overdrive")} ${state.overdrive}`, "#ffd166");
        burst(state.playerX, state.height - 42, "#ffd166", 10);
      }
    }
  }
  if (state.combo >= 15 && state.feverTimer <= 0 && state.feverCooldown <= 0) {
    state.feverTimer = 8;
    state.feverCooldown = 18;
    addFloater(state.playerX, state.height - 58, getGameFloaterText("fever"), "#ffd166");
  }
  if (state.combo > previousCombo && state.combo % 5 === 0) {
    state.score += state.combo * 8;
    burst(state.playerX, state.height - 42, "#eef2f7", 8);
    addFloater(state.playerX, state.height - 58, `x${state.combo}`, "#eef2f7");
  }
  state.bestCombo = Math.max(state.bestCombo, state.combo);
}

function getScoreMultiplier() {
  return gameState.combo * (gameState.feverTimer > 0 ? 2 : 1) * (1 + gameState.overdrive * 0.18);
}

function burst(x, y, color, count = 10) {
  for (let i = 0; i < count; i++) {
    const angle = Math.random() * Math.PI * 2;
    const speed = 30 + Math.random() * 70;
    gameState.particles.push({
      x,
      y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      life: 0.28 + Math.random() * 0.28,
      color
    });
  }
}

function addFloater(x, y, text, color = "#eef2f7") {
  gameState.floaters.push({
    x,
    y,
    text,
    color,
    vy: -22,
    life: 0.72
  });
  if (gameState.floaters.length > 18) {
    gameState.floaters = gameState.floaters.slice(-18);
  }
}

function getGameFloaterText(key) {
  return currentGameText?.gameFloaters?.[key] || labels.en.gameFloaters[key] || key;
}

function getPlayerRect() {
  const state = gameState;
  const width = state.playerWidth + 14;
  const height = 26;
  return {
    left: state.playerX - width / 2,
    right: state.playerX + width / 2,
    top: state.height - 42,
    bottom: state.height - 16
  };
}

function getPacketRect(packet) {
  const size = packet.size + 4;
  return {
    left: packet.x - size / 2,
    right: packet.x + size / 2,
    top: packet.y - size / 2,
    bottom: packet.y + size / 2
  };
}

function rectsIntersect(a, b) {
  return a.left <= b.right && a.right >= b.left && a.top <= b.bottom && a.bottom >= b.top;
}

function drawGame() {
  const { ctx, width, height } = gameState;
  ctx.clearRect(0, 0, width, height);

  const gradient = ctx.createLinearGradient(0, 0, width, height);
  gradient.addColorStop(0, "rgba(23, 156, 240, 0.12)");
  gradient.addColorStop(0.52, "rgba(62, 199, 255, 0.10)");
  gradient.addColorStop(1, "rgba(110, 139, 255, 0.10)");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, width, height);

  drawScanlines(ctx, width, height);
  drawWaveMarker(ctx, width);
  drawBoss(ctx);
  gameState.packets.forEach(packet => drawPacket(ctx, packet));
  gameState.particles.forEach(particle => drawParticle(ctx, particle));
  if (gameState.gameOver) {
    ctx.fillStyle = "rgba(17, 19, 25, 0.42)";
    ctx.fillRect(0, 0, width, height);
  }
  gameState.floaters.forEach(floater => drawFloater(ctx, floater));
  drawPlayer(ctx, width, height);

  if (gameState.paused) {
    ctx.fillStyle = "rgba(17, 19, 25, 0.58)";
    ctx.fillRect(0, 0, width, height);
    ctx.fillStyle = "#eef2f7";
    ctx.font = "800 18px Inter, Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(getGameFloaterText("paused"), width / 2, height / 2);
  }
  if (gameState.gameOver) {
    ctx.fillStyle = "#eef2f7";
    ctx.font = "800 16px Inter, Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(currentGameText?.gameOverTitle || "GAME OVER", width / 2, height / 2 - 8);
    ctx.fillStyle = "rgba(238,242,247,0.72)";
    ctx.font = "700 11px Inter, Segoe UI, sans-serif";
    ctx.fillText(currentGameText?.gameOverHint || "Click the field or press Reset", width / 2, height / 2 + 12);
  }
    if (!gameState.started && !gameState.gameOver) {
      ctx.fillStyle = "rgba(17, 19, 25, 0.34)";
      ctx.fillRect(0, 0, width, height);
      ctx.fillStyle = "#eef2f7";
      ctx.font = "800 16px Inter, Segoe UI, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(currentGameText?.gameStartTitle || "Click to play", width / 2, height / 2 - 8);
    }
  }

function drawWaveMarker(ctx, width) {
  const state = gameState;
  if (state.waveMode === "normal" && state.feverTimer <= 0) return;

  const colors = {
    rush: "rgba(225,108,91,0.32)",
    drift: "rgba(183,146,255,0.32)",
    bonus: "rgba(255,209,102,0.32)",
    fever: "rgba(255,209,102,0.58)"
  };
  const mode = state.feverTimer > 0 ? "fever" : state.waveMode;
  const timer = state.feverTimer > 0 ? state.feverTimer / 8 : state.waveTimer / 8;
  ctx.fillStyle = colors[mode] || "rgba(255,255,255,0.16)";
  ctx.fillRect(0, 0, width * clamp(timer, 0, 1), 3);
}

function drawBoss(ctx) {
  const boss = gameState.boss;
  if (!boss) return;

  ctx.save();
  ctx.translate(boss.x, boss.y);
  ctx.fillStyle = "rgba(225,108,91,0.22)";
  ctx.strokeStyle = "rgba(255,255,255,0.56)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(-24, -12, 48, 24, 7);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "rgba(255,255,255,0.18)";
  ctx.fillRect(-16, -2, 32, 4);
  ctx.fillStyle = "#ffd166";
  ctx.fillRect(-16, -2, 32 * clamp(boss.charge / boss.target, 0, 1), 4);
  ctx.restore();
}

function drawScanlines(ctx, width, height) {
  ctx.strokeStyle = "rgba(255, 255, 255, 0.04)";
  ctx.lineWidth = 1;
  for (let y = 20; y < height; y += 28) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(width, y);
    ctx.stroke();
  }
}

function drawPacket(ctx, packet) {
  ctx.save();
  ctx.translate(packet.x, packet.y);
  ctx.rotate(packet.rotation);

  if (packet.type === "good") {
    ctx.fillStyle = "#3ec7ff";
    ctx.strokeStyle = "rgba(255,255,255,0.72)";
  } else if (packet.type === "bonus") {
    ctx.fillStyle = "#ffd166";
    ctx.strokeStyle = "rgba(255,255,255,0.82)";
  } else if (packet.type === "shield") {
    ctx.fillStyle = "#65d99a";
    ctx.strokeStyle = "rgba(255,255,255,0.82)";
  } else if (packet.type === "wide") {
    ctx.fillStyle = "#b792ff";
    ctx.strokeStyle = "rgba(255,255,255,0.82)";
  } else if (packet.type === "magnet") {
    ctx.fillStyle = "#4fd6d6";
    ctx.strokeStyle = "rgba(255,255,255,0.82)";
  } else if (packet.type === "bossCore") {
    ctx.fillStyle = "#ffb84d";
    ctx.strokeStyle = "rgba(255,255,255,0.88)";
  } else {
    ctx.fillStyle = "#e16c5b";
    ctx.strokeStyle = "rgba(255,255,255,0.62)";
  }

  const s = packet.size;
  ctx.beginPath();
  ctx.roundRect(-s / 2, -s / 2, s, s, 5);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "rgba(255,255,255,0.42)";
  if (packet.type === "bonus") {
    ctx.beginPath();
    ctx.moveTo(0, -s / 3);
    ctx.lineTo(s / 4, 0);
    ctx.lineTo(0, s / 3);
    ctx.lineTo(-s / 4, 0);
    ctx.closePath();
    ctx.fill();
  } else if (packet.type === "shield") {
    ctx.beginPath();
    ctx.arc(0, 0, s / 4, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(255,255,255,0.7)";
    ctx.stroke();
  } else if (packet.type === "wide") {
    ctx.fillRect(-s / 3, -2, s * 2 / 3, 4);
    ctx.fillRect(-2, -s / 3, 4, s * 2 / 3);
  } else if (packet.type === "magnet") {
    ctx.beginPath();
    ctx.arc(0, 0, s / 3, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(255,255,255,0.72)";
    ctx.stroke();
    ctx.fillRect(-1.5, -s / 3, 3, s / 3);
  } else if (packet.type === "bossCore") {
    ctx.beginPath();
    ctx.moveTo(0, -s / 3);
    ctx.lineTo(s / 3, 0);
    ctx.lineTo(0, s / 3);
    ctx.lineTo(-s / 3, 0);
    ctx.closePath();
    ctx.fill();
  } else {
    ctx.fillRect(-s / 4, -2, s / 2, 4);
  }
  ctx.restore();
}

function drawParticle(ctx, particle) {
  ctx.globalAlpha = Math.max(0, particle.life / 0.5);
  ctx.fillStyle = particle.color;
  ctx.beginPath();
  ctx.arc(particle.x, particle.y, 2.2, 0, Math.PI * 2);
  ctx.fill();
  ctx.globalAlpha = 1;
}

function drawFloater(ctx, floater) {
  ctx.globalAlpha = Math.max(0, floater.life / 0.72);
  ctx.fillStyle = floater.color;
  ctx.font = "800 10px Inter, Segoe UI, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(floater.text, floater.x, floater.y);
  ctx.globalAlpha = 1;
}

function drawPlayer(ctx, width, height) {
  const x = gameState.playerX;
  const y = height - 30;
  const w = gameState.playerWidth;

  ctx.fillStyle = "rgba(17, 19, 25, 0.8)";
  ctx.fillRect(x - w / 2 - 7, y + 10, w + 14, 8);
  ctx.fillStyle = "#6e8bff";
  ctx.beginPath();
  ctx.roundRect(x - w / 2, y - 8, w, 18, 8);
  ctx.fill();
  drawPlatformIntegrity(ctx, x, y, w);
  ctx.strokeStyle = gameState.shieldCharges > 0
    ? "rgba(101,217,154,0.95)"
    : gameState.feverTimer > 0
      ? "rgba(255,209,102,0.95)"
      : gameState.debuffTimer > 0
      ? "rgba(225,108,91,0.9)"
      : gameState.wideTimer > 0
        ? "rgba(183,146,255,0.95)"
        : "rgba(255,255,255,0.7)";
  ctx.stroke();
  drawPlayerStatusPips(ctx, x, y);
  if (gameState.magnetTimer > 0) {
    ctx.strokeStyle = "rgba(79,214,214,0.32)";
    ctx.beginPath();
    ctx.arc(x, y + 1, Math.min(92, 54 + gameState.magnetTimer * 6), 0, Math.PI * 2);
    ctx.stroke();
  }
}

function drawPlatformIntegrity(ctx, x, y, width) {
  const value = clamp(gameState.integrity / 100, 0, 1);
  const barWidth = Math.max(18, width - 12);
  const barHeight = 5;
  const left = x - barWidth / 2;
  const top = y + 1;

  ctx.save();
  ctx.beginPath();
  ctx.roundRect(left, top, barWidth, barHeight, 3);
  ctx.clip();
  ctx.fillStyle = "rgba(9, 14, 24, 0.62)";
  ctx.fillRect(left, top, barWidth, barHeight);

  const fillWidth = Math.max(0, barWidth * value);
  if (fillWidth > 0) {
    const gradient = ctx.createLinearGradient(left, top, left + barWidth, top);
    gradient.addColorStop(0, "#e16c5b");
    gradient.addColorStop(0.5, "#ffd166");
    gradient.addColorStop(1, "#65d99a");
    ctx.fillStyle = gradient;
    ctx.fillRect(left, top, fillWidth, barHeight);
    ctx.fillStyle = "rgba(255,255,255,0.22)";
    ctx.fillRect(left, top, fillWidth, 1);
  }
  ctx.restore();

  ctx.strokeStyle = "rgba(255,255,255,0.32)";
  ctx.beginPath();
  ctx.roundRect(left + 0.5, top + 0.5, barWidth - 1, barHeight - 1, 3);
  ctx.stroke();
}

function drawPlayerStatusPips(ctx, x, y) {
  const pips = [];
  if (gameState.shieldCharges > 0) pips.push("#65d99a");
  if (gameState.magnetTimer > 0) pips.push("#4fd6d6");
  if (gameState.wideTimer > 0) pips.push("#b792ff");
  if (gameState.feverTimer > 0) pips.push("#ffd166");
  if (gameState.overdrive > 0) pips.push("#ffb84d");
  if (!pips.length) return;

  const startX = x - (pips.length - 1) * 5;
  pips.forEach((color, index) => {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(startX + index * 10, y - 16, 2.5, 0, Math.PI * 2);
    ctx.fill();
  });
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function getLabels(lang) {
  const base = labels.en;
  const current = labels[lang] || base;

  return {
    ...base,
    ...current,
    statuses: { ...base.statuses, ...(current.statuses || {}) },
    stages: { ...base.stages, ...(current.stages || {}) },
    stageDetails: { ...base.stageDetails, ...(current.stageDetails || {}) },
    types: { ...base.types, ...(current.types || {}) },
    gameFloaters: { ...base.gameFloaters, ...(current.gameFloaters || {}) }
  };
}

function getLang(progress) {
  if (selectedLang !== "auto") return selectedLang;
  return normalizeUploadLang(progress?.lang || navigator.language || "ru");
}

function normalizeUploadLang(lang) {
  const normalizedLang = String(lang || "").toLowerCase().replace("_", "-");
  if (normalizedLang === "auto") return "auto";
  if (normalizedLang === "pt" || normalizedLang === "pt-br") return "pt_BR";
  const shortLang = normalizedLang.split("-")[0];
  return labels[shortLang] ? shortLang : "en";
}

