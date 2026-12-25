(() => {
  if (window !== top || !new URL(location.href).searchParams.has('steamprofile_video') ||
      document.getElementById('sp-video-uploader')) return;
  // One uploader, three showcases. Steam picks the showcase from file_type.
  // Workshop and screenshots use separate Steam Cloud and publication app IDs.
  // Workshop and screenshot replace the old web-form trick, which Valve locked by signing
  // consumer_app_id and file_type into the form.
  const TARGETS = {
    video:      {app:730,     fileType:4, workshopFile:0, dims:null,     maxFiles:2},
    workshop:   {app:480,     cloudApp:767, fileType:0, workshopFile:1, dims:null,     maxFiles:5},
    screenshot: {app:480,     cloudApp:767, fileType:5, workshopFile:0, dims:[1000,1], maxFiles:2}
  };
  const MODE = (() => {
    const asked = new URL(location.href).searchParams.get('steamprofile_video');
    return Object.prototype.hasOwnProperty.call(TARGETS,asked) ? asked : 'video';
  })();
  const TARGET = TARGETS[MODE];
  const CLOUD_APP = TARGET.cloudApp ?? TARGET.app;
  const APP_INFO_URL = TARGET.app === 480
    ? 'https://partner.steamgames.com/doc/sdk/api/example'
    : 'https://store.steampowered.com/app/' + TARGET.app + '/';
  // Visible texts only. Internal error messages stay as-is: they drive recovery classification and are never shown.
  const I18N = {
    ru: {
      recBusyT:"Другая загрузка ещё идёт",recBusyX:"Дождись завершения загрузки в другой вкладке и повтори попытку. Выбранные файлы сохранены. Обновлять расширение не нужно.",
      stRetry:"Хранилище не ответило. Пробуем загрузку ещё раз…",recCloudT:"Не удалось передать файл в Steam Cloud",recCloudX:"Проверь интернет, VPN и доступ расширения к сайтам хранилищ Steam. Публикация ещё не создана. Выбранные файлы сохранены — повтори загрузку после проверки соединения.",
      recStorageT:"Steam выдал новое хранилище",recStorageX:"Этот вариант запроса хранилища пока не поддерживается расширением. Публикация не создана. Попробуй позже; если ошибка повторяется, обнови расширение или передай код ошибки в поддержку.",
      hdrCatalog:"Оформления для Steam",language:"Язык",close:"Закрыть загрузчик",eyebrow:"Видеовитрина Steam",h1:"Твоё оформление — в видеовитрине профиля",
      intro:"Выбери файлы оформления, а загрузку в Steam мы возьмём на себя.",stepFiles:"Файлы",stepUpload:"Загрузка",stepDone:"Готово",panelTitle:"Загрузить оформление",
      phSelect:"01 / ВЫБОР ФАЙЛОВ",phUpload:"02 / ЗАГРУЗКА · {i} ИЗ {n}",phDone:"03 / ГОТОВО",phStopped:"02 / ЗАГРУЗКА ОСТАНОВЛЕНА",
      accConnecting:"Подключаемся к Steam…",accReady:"Аккаунт Steam: {id}",accOffline:"Нет подключения к интернету",accLogin:"Steam Chat не подключён",
      dropTitle:"Перетащи изображения сюда",dropBrowse:"или выбери файлы",dropAgain:"Выбрать другие файлы",dropAgainNote:"· заменят текущую очередь",
      limCount:"до 2 файлов: основная + боковая",limSize:"до 5 МБ каждый",limQuality:"GIF · PNG · JPEG",needCs2:"Нужна CS2 в библиотеке Steam — бесплатно, устанавливать не обязательно",addCs2:"Открыть CS2 в Steam",inputAria:"Выберите GIF, PNG или JPEG для видеовитрины",
      queueHeading:"Очередь загрузки",recheck:"Проверить подключение",target:"Загрузка в аккаунт {name} · файлы будут опубликованы и видны всем",targetSelf:"Загрузка в твой аккаунт Steam · файлы будут опубликованы и видны всем",
      upload:"Загрузить в Steam",uploading:"Загружаем оформление…",doneTitle:"Оформление загружено",
      doneText:"Остался последний шаг: выбери эти файлы в видеовитрине своего профиля и сохрани изменения.",doneButton:"Открыть настройки витрин →",
      doneNext:"Следующее оформление? Создай его в SteamProfile →",
      notice:"Экспериментальный способ загрузки. Сейчас поддерживаются только публичные публикации; изменить их видимость позже может не получиться.",
      promoTag:"Редактор оформлений",promoTitle:"Не просто загрузить. Создать своё.",promoText:"Фон, персонаж, эффекты и анимация — собери оформление под себя в редакторе SteamProfile.",
      promoButton:"Создать оформление →",promoCatalog:"Посмотреть готовые дизайны",footerPartner:"От создателей SteamProfile.io",
      recOfflineT:"Нет интернета",recOfflineX:"Проверь подключение. Выбранные файлы останутся в очереди. Когда связь восстановится, проверь аккаунт над кнопкой и начни загрузку.",
      recLoginT:"Нужно подключиться к Steam",recLoginX:"Войди в Steam в открывшейся вкладке. Вернись сюда и нажми «Проверить подключение». Если вход уже выполнен, открой Steam Chat и дождись подключения.",recLoginL:"Войти в Steam",
      recAccountT:"Аккаунт изменился",recAccountX:"Теперь загрузка пойдёт в другой аккаунт — проверь его над кнопкой загрузки. Выбранные файлы сохранены.",
      recPendingT:"Проверь результат в Steam",recPendingX:"Steam мог уже создать публикацию. Открой раздел «Видео» и проверь файл. Повторная публикация этого файла заблокирована, чтобы не создавать дубли.",
      openPublication:"Открыть публикацию",openVideos:"Открыть мои видео",
      recConnT:"Соединение со Steam прервано",recConnX:"Очередь сохранена. Проверь интернет и вход в Steam, нажми «Проверить подключение» и повтори загрузку. Уже готовые файлы не будут опубликованы повторно.",openChat:"Открыть Steam Chat",
      recExtT:"Расширение не отвечает",recExtX:"Убедись, что Steam GIF Uploader включён на странице расширений Chrome. Затем обнови эту вкладку и выбери файлы заново.",
      recRejectT:"Steam отклонил загрузку",recRejectX:"У аккаунта нет доступа к этой операции. Проверь, что CS2 есть в его библиотеке. Этот код сам по себе не объясняет причину отказа. Если CS2 уже есть и ошибка повторяется, передай код ошибки в поддержку. Выбранные файлы сохранены.",
      recFailT:"Не удалось завершить загрузку",recFailX:"Steam не принял файл или временно недоступен. Выбранные файлы сохранены: попробуй позже. Если ошибка повторяется, обнови расширение и открой загрузчик заново.",
      recBridgeT:"Расширение не подключилось",recBridgeX:"Убедись, что Steam GIF Uploader включён на странице расширений Chrome. Затем нажми «Проверить подключение». Если это не помогло, обнови вкладку и выбери файлы заново.",
      selLimit:"Выберите до 2 файлов GIF, PNG или JPEG размером не больше 5 МБ каждый.",notImage:"{name}: файл повреждён или не поддерживается. Выбери GIF, PNG или JPEG.",tooBig:"{name}: слишком большое изображение",
      waitTitle:"Ждём ответ Steam…",waitText:"Steam отвечает дольше обычного. Оставь вкладку открытой — загрузка продолжится автоматически.",
      mb:"МБ",ready:"Готов к загрузке",removeAria:"Убрать {name}",meterAria:"Этапы загрузки {name}",
      stCheck:"Проверяем файл…",stPrepare:"Подготавливаем загрузку…",stTransfer:"Передаём файл в Steam…",stCommit:"Подтверждаем загрузку…",stPublish:"Публикуем в разделе «Видео»…",
      lnExisting:"Уже загружено",lnUploaded:"Загружено",lnDone:"Готово",verifying:" · проверяем…",stUnverified:"Загружено · проверка не завершена",stStopped:"Загрузка остановлена"
    },
    en: {
      recBusyT:"Another upload is still running",recBusyX:"Wait for the upload in the other tab to finish, then try again. Your selected files are kept. You do not need to reload the extension.",
      stRetry:"Storage did not respond. Trying the upload once more…",recCloudT:"Couldn't send the file to Steam Cloud",recCloudX:"Check your internet, VPN and the extension's access to Steam storage sites. No publication has been created yet. Your selected files are kept — try uploading again after checking the connection.",
      recStorageT:"Steam assigned a new storage service",recStorageX:"The extension does not support this storage request format yet. No publication was created. Try again later; if this keeps happening, update the extension or send the error code to support.",
      hdrCatalog:"Steam designs",language:"Language",close:"Close uploader",eyebrow:"Steam video showcase",h1:"Your design — in your profile's video showcase",
      intro:"Choose your design files and we'll handle the Steam upload.",stepFiles:"Files",stepUpload:"Upload",stepDone:"Done",panelTitle:"Upload design",
      phSelect:"01 / CHOOSE FILES",phUpload:"02 / UPLOADING · {i} OF {n}",phDone:"03 / DONE",phStopped:"02 / UPLOAD STOPPED",
      accConnecting:"Connecting to Steam…",accReady:"Steam account: {id}",accOffline:"No internet connection",accLogin:"Steam Chat is not connected",
      dropTitle:"Drop images here",dropBrowse:"or choose files",dropAgain:"Choose other files",dropAgainNote:"· replaces the current queue",
      limCount:"up to 2 files: main + side",limSize:"up to 5 MB each",limQuality:"GIF · PNG · JPEG",needCs2:"Requires CS2 in your Steam library — it's free, no need to install it",addCs2:"Open CS2 on Steam",inputAria:"Choose GIF, PNG or JPEG files for the video showcase",
      queueHeading:"Upload queue",recheck:"Check connection",target:"Uploading to {name} · files will be public and visible to everyone",targetSelf:"Uploading to your Steam account · files will be public and visible to everyone",
      upload:"Upload to Steam",uploading:"Uploading design…",doneTitle:"Design uploaded",
      doneText:"One last step: select these files in your profile's video showcase and save.",doneButton:"Open showcase settings →",
      doneNext:"Next design? Create it in SteamProfile →",
      notice:"Experimental upload method. Only public publications are supported for now; changing their visibility later may not be possible.",
      promoTag:"Design editor",promoTitle:"Don't just upload. Create your own.",promoText:"Background, character, effects and animation — build a design that's all yours in the SteamProfile editor.",
      promoButton:"Create a design →",promoCatalog:"Browse ready-made designs",footerPartner:"Made by SteamProfile.io",
      recOfflineT:"No internet",recOfflineX:"Check your connection. Your selected files stay in the queue. Once you're back online, check the account above the button and start the upload.",
      recLoginT:"Connect to Steam",recLoginX:"Sign in to Steam in the new tab. Then come back and click “Check connection”. If you're already signed in, open Steam Chat and wait for it to connect.",recLoginL:"Sign in to Steam",
      recAccountT:"Account changed",recAccountX:"Uploads will now go to a different account — check it above the upload button. Your selected files are kept.",
      recPendingT:"Check the result in Steam",recPendingX:"Steam may have already created the publication. Open your Videos section and check the file. Publishing this file again is blocked to avoid duplicates.",
      openPublication:"Open publication",openVideos:"Open my videos",
      recConnT:"Connection to Steam lost",recConnX:"The queue is saved. Check your internet and Steam sign-in, click “Check connection” and try again. Files that are already done won't be published twice.",openChat:"Open Steam Chat",
      recExtT:"The extension isn't responding",recExtX:"Make sure Steam GIF Uploader is enabled on Chrome's extensions page. Then reload this tab and choose the files again.",
      recRejectT:"Steam rejected the upload",recRejectX:"This account cannot access this operation. Check that CS2 is in its library. This code alone does not explain the refusal. If CS2 is already there and the error repeats, send the error code to support. Your selected files are kept.",
      recFailT:"Couldn't finish the upload",recFailX:"Steam didn't accept the file or is temporarily unavailable. Your selected files are kept — try again later. If the error repeats, update the extension and reopen the uploader.",
      recBridgeT:"The extension didn't connect",recBridgeX:"Make sure Steam GIF Uploader is enabled on Chrome's extensions page. Then click “Check connection”. If that doesn't help, reload the tab and choose the files again.",
      selLimit:"Choose up to 2 GIF, PNG or JPEG files, 5 MB max each.",notImage:"{name}: damaged or unsupported file. Choose GIF, PNG or JPEG.",tooBig:"{name}: image is too large",
      waitTitle:"Waiting for Steam…",waitText:"Steam is taking longer to respond. Keep this tab open — the upload will continue automatically.",
      mb:"MB",ready:"Ready to upload",removeAria:"Remove {name}",meterAria:"Upload progress for {name}",
      stCheck:"Checking file…",stPrepare:"Preparing upload…",stTransfer:"Sending file to Steam…",stCommit:"Confirming upload…",stPublish:"Publishing to Videos…",
      lnExisting:"Already uploaded",lnUploaded:"Uploaded",lnDone:"Done",verifying:" · verifying…",stUnverified:"Uploaded · check not finished",stStopped:"Upload stopped"
    },
    de: {
      recBusyT:"Ein anderer Upload läuft noch",recBusyX:"Warte, bis der Upload im anderen Tab abgeschlossen ist, und versuche es erneut. Deine Dateien bleiben ausgewählt. Du musst die Erweiterung nicht neu laden.",
      stRetry:"Der Speicher hat nicht geantwortet. Ein weiterer Upload-Versuch…",recCloudT:"Datei konnte nicht an Steam Cloud gesendet werden",recCloudX:"Prüfe Internet, VPN und den Zugriff der Erweiterung auf die Steam-Speicherseiten. Es wurde noch nichts veröffentlicht. Deine ausgewählten Dateien bleiben erhalten – versuche es nach der Verbindungsprüfung erneut.",
      recStorageT:"Steam hat einen neuen Speicher zugewiesen",recStorageX:"Dieses Format der Speicheranfrage wird noch nicht unterstützt. Es wurde nichts veröffentlicht. Versuche es später erneut. Bleibt der Fehler bestehen, aktualisiere die Erweiterung oder sende den Fehlercode an den Support.",
      hdrCatalog:"Designs für Steam",language:"Sprache",close:"Uploader schließen",eyebrow:"Steam-Video-Präsentation",h1:"Dein Design – in der Video-Präsentation deines Profils",
      intro:"Wähle deine Design-Dateien aus – den Upload zu Steam übernehmen wir.",stepFiles:"Dateien",stepUpload:"Upload",stepDone:"Fertig",panelTitle:"Design hochladen",
      phSelect:"01 / DATEIEN WÄHLEN",phUpload:"02 / UPLOAD · {i} VON {n}",phDone:"03 / FERTIG",phStopped:"02 / UPLOAD GESTOPPT",
      accConnecting:"Verbindung zu Steam wird hergestellt…",accReady:"Steam-Konto: {id}",accOffline:"Keine Internetverbindung",accLogin:"Steam-Chat ist nicht verbunden",
      dropTitle:"Bilder hierher ziehen",dropBrowse:"oder Dateien auswählen",dropAgain:"Andere Dateien wählen",dropAgainNote:"· ersetzt die aktuelle Warteschlange",
      limCount:"bis zu 2 Dateien: Haupt- + Seitenteil",limSize:"max. 5 MB pro Datei",limQuality:"GIF · PNG · JPEG",needCs2:"CS2 muss in deiner Steam-Bibliothek sein – kostenlos, Installation nicht nötig",addCs2:"CS2 auf Steam öffnen",inputAria:"GIF-, PNG- oder JPEG-Dateien für die Video-Präsentation auswählen",
      queueHeading:"Upload-Warteschlange",recheck:"Verbindung prüfen",target:"Upload in das Konto {name} · die Dateien werden öffentlich und für alle sichtbar",targetSelf:"Upload in dein Steam-Konto · die Dateien werden öffentlich und für alle sichtbar",
      upload:"Zu Steam hochladen",uploading:"Design wird hochgeladen…",doneTitle:"Design hochgeladen",
      doneText:"Letzter Schritt: Wähle diese Dateien in der Video-Präsentation deines Profils aus und speichere.",doneButton:"Präsentationen bearbeiten →",
      doneNext:"Nächstes Design? Erstelle es mit SteamProfile →",
      notice:"Experimentelle Upload-Methode. Derzeit werden nur öffentliche Veröffentlichungen unterstützt; die Sichtbarkeit lässt sich später möglicherweise nicht ändern.",
      promoTag:"Design-Editor",promoTitle:"Nicht nur hochladen. Selbst gestalten.",promoText:"Hintergrund, Charakter, Effekte und Animation – stelle im SteamProfile-Editor dein eigenes Design zusammen.",
      promoButton:"Design erstellen →",promoCatalog:"Fertige Designs ansehen",footerPartner:"Entwickelt von SteamProfile.io",
      recOfflineT:"Kein Internet",recOfflineX:"Prüfe deine Verbindung. Die ausgewählten Dateien bleiben in der Warteschlange. Sobald du wieder online bist, prüfe das Konto über der Schaltfläche und starte den Upload.",
      recLoginT:"Mit Steam verbinden",recLoginX:"Melde dich im neuen Tab bei Steam an. Komm dann zurück und klicke auf „Verbindung prüfen“. Wenn du schon angemeldet bist, öffne den Steam-Chat und warte, bis er verbunden ist.",recLoginL:"Bei Steam anmelden",
      recAccountT:"Konto geändert",recAccountX:"Der Upload geht jetzt in ein anderes Konto – prüfe es über der Upload-Schaltfläche. Die ausgewählten Dateien bleiben erhalten.",
      recPendingT:"Ergebnis in Steam prüfen",recPendingX:"Steam hat die Veröffentlichung möglicherweise schon erstellt. Öffne den Bereich „Videos“ und prüfe die Datei. Eine erneute Veröffentlichung dieser Datei ist gesperrt, um Duplikate zu vermeiden.",
      openPublication:"Veröffentlichung öffnen",openVideos:"Meine Videos öffnen",
      recConnT:"Verbindung zu Steam unterbrochen",recConnX:"Die Warteschlange ist gespeichert. Prüfe Internet und Steam-Anmeldung, klicke auf „Verbindung prüfen“ und versuche es erneut. Bereits fertige Dateien werden nicht doppelt veröffentlicht.",openChat:"Steam-Chat öffnen",
      recExtT:"Die Erweiterung antwortet nicht",recExtX:"Stelle sicher, dass Steam GIF Uploader auf der Erweiterungsseite von Chrome aktiviert ist. Lade dann diesen Tab neu und wähle die Dateien erneut aus.",
      recRejectT:"Steam hat den Upload abgelehnt",recRejectX:"Dieses Konto hat keinen Zugriff auf diesen Vorgang. Prüfe, ob CS2 in seiner Bibliothek ist. Der Code allein erklärt den Grund nicht. Ist CS2 bereits vorhanden und tritt der Fehler erneut auf, sende den Fehlercode an den Support. Die ausgewählten Dateien bleiben erhalten.",
      recFailT:"Upload konnte nicht abgeschlossen werden",recFailX:"Steam hat die Datei nicht angenommen oder ist vorübergehend nicht erreichbar. Die ausgewählten Dateien bleiben erhalten – versuche es später erneut. Wenn der Fehler bleibt, aktualisiere die Erweiterung und öffne den Uploader neu.",
      recBridgeT:"Die Erweiterung hat sich nicht verbunden",recBridgeX:"Stelle sicher, dass Steam GIF Uploader auf der Erweiterungsseite von Chrome aktiviert ist. Klicke dann auf „Verbindung prüfen“. Hilft das nicht, lade den Tab neu und wähle die Dateien erneut aus.",
      selLimit:"Wähle bis zu 2 GIF-, PNG- oder JPEG-Dateien mit je max. 5 MB.",notImage:"{name}: beschädigte oder nicht unterstützte Datei. Wähle GIF, PNG oder JPEG.",tooBig:"{name}: Bild ist zu groß",
      waitTitle:"Warten auf Steam…",waitText:"Steam braucht etwas länger für die Antwort. Lass diesen Tab geöffnet — der Upload wird automatisch fortgesetzt.",
      mb:"MB",ready:"Bereit zum Hochladen",removeAria:"{name} entfernen",meterAria:"Upload-Fortschritt für {name}",
      stCheck:"Datei wird geprüft…",stPrepare:"Upload wird vorbereitet…",stTransfer:"Datei wird an Steam gesendet…",stCommit:"Upload wird bestätigt…",stPublish:"Wird unter „Videos“ veröffentlicht…",
      lnExisting:"Bereits hochgeladen",lnUploaded:"Hochgeladen",lnDone:"Fertig",verifying:" · wird geprüft…",stUnverified:"Hochgeladen · Prüfung nicht abgeschlossen",stStopped:"Upload gestoppt"
    },
    tr: {
      recBusyT:"Başka bir yükleme devam ediyor",recBusyX:"Diğer sekmedeki yüklemenin bitmesini bekleyip tekrar deneyin. Seçtiğiniz dosyalar korunur. Eklentiyi yeniden yüklemeniz gerekmez.",
      stRetry:"Depolama yanıt vermedi. Yükleme bir kez daha deneniyor…",recCloudT:"Dosya Steam Cloud'a gönderilemedi",recCloudX:"İnternetini, VPN'ini ve uzantının Steam depolama sitelerine erişimini kontrol et. Henüz bir yayın oluşturulmadı. Seçtiğin dosyalar korunuyor; bağlantıyı kontrol ettikten sonra yeniden yüklemeyi dene.",
      recStorageT:"Steam yeni bir depolama hizmeti atadı",recStorageX:"Uzantı bu depolama isteği biçimini henüz desteklemiyor. Bir yayın oluşturulmadı. Daha sonra tekrar deneyin; sorun sürerse uzantıyı güncelleyin veya hata kodunu desteğe iletin.",
      hdrCatalog:"Steam tasarımları",language:"Dil",close:"Yükleyiciyi kapat",eyebrow:"Steam video vitrini",h1:"Tasarımın — profilinin video vitrininde",
      intro:"Tasarım dosyalarını seç, Steam'e yüklemeyi biz halledelim.",stepFiles:"Dosyalar",stepUpload:"Yükleme",stepDone:"Bitti",panelTitle:"Tasarım yükle",
      phSelect:"01 / DOSYA SEÇİMİ",phUpload:"02 / YÜKLENİYOR · {i} / {n}",phDone:"03 / TAMAMLANDI",phStopped:"02 / YÜKLEME DURDU",
      accConnecting:"Steam'e bağlanılıyor…",accReady:"Steam hesabı: {id}",accOffline:"İnternet bağlantısı yok",accLogin:"Steam Sohbet bağlı değil",
      dropTitle:"Görselleri buraya sürükle",dropBrowse:"veya dosya seç",dropAgain:"Başka dosyalar seç",dropAgainNote:"· mevcut sıranın yerini alır",
      limCount:"en fazla 2 dosya: ana + yan parça",limSize:"her biri en fazla 5 MB",limQuality:"GIF · PNG · JPEG",needCs2:"Steam kütüphanende CS2 olmalı — ücretsiz, yüklemen gerekmez",addCs2:"CS2'yi Steam'de aç",inputAria:"Video vitrini için GIF, PNG veya JPEG dosyaları seç",
      queueHeading:"Yükleme sırası",recheck:"Bağlantıyı kontrol et",target:"{name} hesabına yükleniyor · dosyalar herkese açık olacak",targetSelf:"Steam hesabına yükleniyor · dosyalar herkese açık olacak",
      upload:"Steam'e yükle",uploading:"Tasarım yükleniyor…",doneTitle:"Tasarım yüklendi",
      doneText:"Son adım: Bu dosyaları profilindeki video vitrininde seç ve kaydet.",doneButton:"Vitrin ayarlarını aç →",
      doneNext:"Sıradaki tasarım? SteamProfile'da oluştur →",
      notice:"Deneysel yükleme yöntemi. Şu anda yalnızca herkese açık gönderiler destekleniyor; görünürlüklerini sonradan değiştirmek mümkün olmayabilir.",
      promoTag:"Tasarım editörü",promoTitle:"Yüklemekle kalma. Kendi tasarımını oluştur.",promoText:"Arka plan, karakter, efektler ve animasyon — SteamProfile editöründe sana özel bir tasarım oluştur.",
      promoButton:"Tasarım oluştur →",promoCatalog:"Hazır tasarımlara göz at",footerPartner:"Geliştiren: SteamProfile.io",
      recOfflineT:"İnternet yok",recOfflineX:"Bağlantını kontrol et. Seçtiğin dosyalar sırada kalacak. Bağlantı geri geldiğinde düğmenin üstündeki hesabı kontrol et ve yüklemeyi başlat.",
      recLoginT:"Steam'e bağlanman gerekiyor",recLoginX:"Açılan sekmede Steam'e giriş yap. Sonra buraya dönüp “Bağlantıyı kontrol et”e tıkla. Zaten giriş yaptıysan Steam Sohbet'i aç ve bağlanmasını bekle.",recLoginL:"Steam'e giriş yap",
      recAccountT:"Hesap değişti",recAccountX:"Yükleme artık başka bir hesaba yapılacak — yükleme düğmesinin üstünden kontrol et. Seçtiğin dosyalar korunuyor.",
      recPendingT:"Sonucu Steam'de kontrol et",recPendingX:"Steam gönderiyi zaten oluşturmuş olabilir. “Videolar” bölümünü açıp dosyayı kontrol et. Kopya oluşmaması için bu dosyanın yeniden yayınlanması engellendi.",
      openPublication:"Gönderiyi aç",openVideos:"Videolarımı aç",
      recConnT:"Steam bağlantısı kesildi",recConnX:"Sıra kaydedildi. İnternetini ve Steam girişini kontrol et, “Bağlantıyı kontrol et”e tıkla ve tekrar dene. Tamamlanan dosyalar ikinci kez yayınlanmaz.",openChat:"Steam Sohbet'i aç",
      recExtT:"Eklenti yanıt vermiyor",recExtX:"Steam GIF Uploader'ın Chrome eklentiler sayfasında etkin olduğundan emin ol. Ardından bu sekmeyi yenile ve dosyaları yeniden seç.",
      recRejectT:"Steam yüklemeyi reddetti",recRejectX:"Bu hesabın bu işleme erişimi yok. Kütüphanesinde CS2 bulunduğunu kontrol et. Bu kod tek başına nedeni açıklamaz. CS2 zaten varsa ve hata tekrarlanırsa hata kodunu desteğe gönder. Seçtiğin dosyalar korunuyor.",
      recFailT:"Yükleme tamamlanamadı",recFailX:"Steam dosyayı kabul etmedi veya geçici olarak kullanılamıyor. Seçtiğin dosyalar korunuyor, daha sonra tekrar dene. Hata tekrarlanırsa eklentiyi güncelle ve yükleyiciyi yeniden aç.",
      recBridgeT:"Eklenti bağlanamadı",recBridgeX:"Steam GIF Uploader'ın Chrome eklentiler sayfasında etkin olduğundan emin ol. Ardından “Bağlantıyı kontrol et”e tıkla. İşe yaramazsa sekmeyi yenile ve dosyaları yeniden seç.",
      selLimit:"Her biri en fazla 5 MB olan en fazla 2 GIF, PNG veya JPEG dosyası seç.",notImage:"{name}: dosya bozuk veya desteklenmiyor. GIF, PNG veya JPEG seç.",tooBig:"{name}: görsel çok büyük",
      waitTitle:"Steam'in yanıtı bekleniyor…",waitText:"Steam'in yanıt vermesi biraz uzun sürüyor. Bu sekmeyi açık tut — yükleme otomatik olarak devam edecek.",
      mb:"MB",ready:"Yüklemeye hazır",removeAria:"{name} dosyasını kaldır",meterAria:"{name} yükleme ilerlemesi",
      stCheck:"Dosya kontrol ediliyor…",stPrepare:"Yükleme hazırlanıyor…",stTransfer:"Dosya Steam'e gönderiliyor…",stCommit:"Yükleme onaylanıyor…",stPublish:"“Videolar” bölümünde yayınlanıyor…",
      lnExisting:"Zaten yüklendi",lnUploaded:"Yüklendi",lnDone:"Hazır",verifying:" · kontrol ediliyor…",stUnverified:"Yüklendi · kontrol tamamlanmadı",stStopped:"Yükleme durduruldu"
    },
    es: {
      recBusyT:"Otra subida sigue en curso",recBusyX:"Espera a que termine la subida de la otra pestaña e inténtalo de nuevo. Los archivos seleccionados se conservan. No necesitas recargar la extensión.",
      stRetry:"El almacenamiento no respondió. Reintentando la subida una vez más…",recCloudT:"No se pudo enviar el archivo a Steam Cloud",recCloudX:"Comprueba tu conexión, VPN y el acceso de la extensión a los sitios de almacenamiento de Steam. Aún no se ha creado ninguna publicación. Los archivos seleccionados se conservan; vuelve a intentarlo tras comprobar la conexión.",
      recStorageT:"Steam asignó un nuevo almacenamiento",recStorageX:"La extensión aún no admite este formato de solicitud de almacenamiento. No se creó ninguna publicación. Inténtalo más tarde; si el error se repite, actualiza la extensión o envía el código al soporte.",
      hdrCatalog:"Diseños para Steam",language:"Idioma",close:"Cerrar el cargador",eyebrow:"Expositor de vídeos de Steam",h1:"Tu diseño — en el expositor de vídeos de tu perfil",
      intro:"Elige los archivos de tu diseño y nosotros nos encargamos de subirlos a Steam.",stepFiles:"Archivos",stepUpload:"Subida",stepDone:"Listo",panelTitle:"Subir diseño",
      phSelect:"01 / ELEGIR ARCHIVOS",phUpload:"02 / SUBIENDO · {i} DE {n}",phDone:"03 / LISTO",phStopped:"02 / SUBIDA DETENIDA",
      accConnecting:"Conectando con Steam…",accReady:"Cuenta de Steam: {id}",accOffline:"Sin conexión a internet",accLogin:"El chat de Steam no está conectado",
      dropTitle:"Arrastra imágenes aquí",dropBrowse:"o elige archivos",dropAgain:"Elegir otros archivos",dropAgainNote:"· reemplazarán la cola actual",
      limCount:"hasta 2 archivos: principal + lateral",limSize:"hasta 5 MB cada uno",limQuality:"GIF · PNG · JPEG",needCs2:"Necesitas CS2 en tu biblioteca de Steam: es gratis y no hace falta instalarlo",addCs2:"Abrir CS2 en Steam",inputAria:"Elige archivos GIF, PNG o JPEG para el expositor de vídeos",
      queueHeading:"Cola de subida",recheck:"Comprobar conexión",target:"Subida a la cuenta {name} · los archivos serán públicos y visibles para todos",targetSelf:"Subida a tu cuenta de Steam · los archivos serán públicos y visibles para todos",
      upload:"Subir a Steam",uploading:"Subiendo diseño…",doneTitle:"Diseño subido",
      doneText:"Último paso: elige estos archivos en el expositor de vídeos de tu perfil y guarda los cambios.",doneButton:"Abrir ajustes de expositores →",
      doneNext:"¿Siguiente diseño? Créalo en SteamProfile →",
      notice:"Método de subida experimental. Por ahora solo se admiten publicaciones públicas; puede que no sea posible cambiar su visibilidad más tarde.",
      promoTag:"Editor de diseños",promoTitle:"No solo subir. Crear el tuyo.",promoText:"Fondo, personaje, efectos y animación: crea un diseño a tu medida en el editor de SteamProfile.",
      promoButton:"Crear diseño →",promoCatalog:"Ver diseños listos",footerPartner:"Creado por SteamProfile.io",
      recOfflineT:"Sin internet",recOfflineX:"Comprueba tu conexión. Los archivos elegidos seguirán en la cola. Cuando vuelva la conexión, revisa la cuenta encima del botón e inicia la subida.",
      recLoginT:"Conéctate a Steam",recLoginX:"Inicia sesión en Steam en la pestaña que se abrió. Luego vuelve aquí y pulsa «Comprobar conexión». Si ya iniciaste sesión, abre el chat de Steam y espera a que se conecte.",recLoginL:"Iniciar sesión en Steam",
      recAccountT:"La cuenta ha cambiado",recAccountX:"Ahora la subida irá a otra cuenta: revísala encima del botón de subida. Los archivos elegidos se conservan.",
      recPendingT:"Comprueba el resultado en Steam",recPendingX:"Puede que Steam ya haya creado la publicación. Abre la sección «Vídeos» y comprueba el archivo. Volver a publicar este archivo está bloqueado para evitar duplicados.",
      openPublication:"Abrir publicación",openVideos:"Abrir mis vídeos",
      recConnT:"Se perdió la conexión con Steam",recConnX:"La cola está guardada. Comprueba internet y tu sesión de Steam, pulsa «Comprobar conexión» y vuelve a intentarlo. Los archivos ya completados no se publicarán dos veces.",openChat:"Abrir el chat de Steam",
      recExtT:"La extensión no responde",recExtX:"Asegúrate de que Steam GIF Uploader está activada en la página de extensiones de Chrome. Después recarga esta pestaña y vuelve a elegir los archivos.",
      recRejectT:"Steam rechazó la subida",recRejectX:"Esta cuenta no tiene acceso a esta operación. Comprueba que CS2 esté en su biblioteca. El código por sí solo no explica el motivo. Si CS2 ya está y el error se repite, envía el código al soporte. Los archivos elegidos se conservan.",
      recFailT:"No se pudo completar la subida",recFailX:"Steam no aceptó el archivo o no está disponible temporalmente. Los archivos elegidos se conservan: inténtalo más tarde. Si el error se repite, actualiza la extensión y vuelve a abrir el cargador.",
      recBridgeT:"La extensión no se conectó",recBridgeX:"Asegúrate de que Steam GIF Uploader está activada en la página de extensiones de Chrome. Después pulsa «Comprobar conexión». Si no funciona, recarga la pestaña y vuelve a elegir los archivos.",
      selLimit:"Elige hasta 2 archivos GIF, PNG o JPEG de 5 MB como máximo cada uno.",notImage:"{name}: archivo dañado o no compatible. Elige GIF, PNG o JPEG.",tooBig:"{name}: la imagen es demasiado grande",
      waitTitle:"Esperando a Steam…",waitText:"Steam está tardando en responder. Deja esta pestaña abierta — la subida continuará automáticamente.",
      mb:"MB",ready:"Listo para subir",removeAria:"Quitar {name}",meterAria:"Progreso de subida de {name}",
      stCheck:"Comprobando archivo…",stPrepare:"Preparando la subida…",stTransfer:"Enviando archivo a Steam…",stCommit:"Confirmando la subida…",stPublish:"Publicando en «Vídeos»…",
      lnExisting:"Ya subido",lnUploaded:"Subido",lnDone:"Listo",verifying:" · comprobando…",stUnverified:"Subido · comprobación sin terminar",stStopped:"Subida detenida"
    },
    fr: {
      recBusyT:"Un autre envoi est en cours",recBusyX:"Attends la fin de l’envoi dans l’autre onglet, puis réessaie. Les fichiers sélectionnés sont conservés. Inutile de recharger l’extension.",
      stRetry:"Le stockage n'a pas répondu. Nouvelle tentative d'envoi…",recCloudT:"Impossible d'envoyer le fichier vers Steam Cloud",recCloudX:"Vérifie ta connexion, ton VPN et l'accès de l'extension aux sites de stockage Steam. Aucune publication n'a encore été créée. Les fichiers sélectionnés sont conservés ; réessaie après avoir vérifié la connexion.",
      recStorageT:"Steam a attribué un nouveau stockage",recStorageX:"L'extension ne prend pas encore en charge ce format de requête de stockage. Aucune publication n'a été créée. Réessaie plus tard ; si l'erreur persiste, mets à jour l'extension ou transmets le code au support.",
      hdrCatalog:"Designs pour Steam",language:"Langue",close:"Fermer l'outil d'envoi",eyebrow:"Vitrine vidéo Steam",h1:"Ton design — dans la vitrine vidéo de ton profil",
      intro:"Choisis les fichiers de ton design, on s'occupe de l'envoi vers Steam.",stepFiles:"Fichiers",stepUpload:"Envoi",stepDone:"Terminé",panelTitle:"Téléverser un design",
      phSelect:"01 / CHOIX DES FICHIERS",phUpload:"02 / ENVOI · {i} SUR {n}",phDone:"03 / TERMINÉ",phStopped:"02 / ENVOI INTERROMPU",
      accConnecting:"Connexion à Steam…",accReady:"Compte Steam : {id}",accOffline:"Pas de connexion Internet",accLogin:"Le chat Steam n'est pas connecté",
      dropTitle:"Dépose tes images ici",dropBrowse:"ou choisis des fichiers",dropAgain:"Choisir d’autres fichiers",dropAgainNote:"· remplacent la file actuelle",
      limCount:"jusqu’à 2 fichiers : principal + latéral",limSize:"5 Mo max. chacun",limQuality:"GIF · PNG · JPEG",needCs2:"CS2 doit être dans ta bibliothèque Steam — gratuit, pas besoin de l'installer",addCs2:"Ouvrir CS2 sur Steam",inputAria:"Choisis des fichiers GIF, PNG ou JPEG pour la vitrine vidéo",
      queueHeading:"File d'envoi",recheck:"Vérifier la connexion",target:"Envoi sur le compte {name} · les fichiers seront publics et visibles par tous",targetSelf:"Envoi sur ton compte Steam · les fichiers seront publics et visibles par tous",
      upload:"Téléverser sur Steam",uploading:"Envoi du design…",doneTitle:"Design téléversé",
      doneText:"Dernière étape : sélectionne ces fichiers dans la vitrine vidéo de ton profil et enregistre.",doneButton:"Ouvrir les réglages des vitrines →",
      doneNext:"Prochain design ? Crée-le sur SteamProfile →",
      notice:"Méthode d'envoi expérimentale. Seules les publications publiques sont prises en charge pour l'instant ; il ne sera peut-être pas possible de modifier leur visibilité ensuite.",
      promoTag:"Éditeur de designs",promoTitle:"Pas seulement téléverser. Créer le tien.",promoText:"Fond, personnage, effets et animation : compose un design qui te ressemble dans l'éditeur SteamProfile.",
      promoButton:"Créer un design →",promoCatalog:"Voir les designs prêts à l'emploi",footerPartner:"Créé par SteamProfile.io",
      recOfflineT:"Pas d'Internet",recOfflineX:"Vérifie ta connexion. Les fichiers choisis restent dans la file. Une fois la connexion rétablie, vérifie le compte au-dessus du bouton et lance l'envoi.",
      recLoginT:"Connecte-toi à Steam",recLoginX:"Connecte-toi à Steam dans l'onglet ouvert. Reviens ensuite ici et clique sur « Vérifier la connexion ». Si tu es déjà connecté, ouvre le chat Steam et attends qu'il se connecte.",recLoginL:"Se connecter à Steam",
      recAccountT:"Le compte a changé",recAccountX:"L'envoi se fera désormais sur un autre compte : vérifie-le au-dessus du bouton d'envoi. Les fichiers choisis sont conservés.",
      recPendingT:"Vérifie le résultat sur Steam",recPendingX:"Steam a peut-être déjà créé la publication. Ouvre la section « Vidéos » et vérifie le fichier. La republication de ce fichier est bloquée pour éviter les doublons.",
      openPublication:"Ouvrir la publication",openVideos:"Ouvrir mes vidéos",
      recConnT:"Connexion à Steam interrompue",recConnX:"La file est enregistrée. Vérifie Internet et ta connexion à Steam, clique sur « Vérifier la connexion » et réessaie. Les fichiers déjà terminés ne seront pas publiés deux fois.",openChat:"Ouvrir le chat Steam",
      recExtT:"L'extension ne répond pas",recExtX:"Vérifie que Steam GIF Uploader est activée sur la page des extensions de Chrome. Recharge ensuite cet onglet et choisis de nouveau les fichiers.",
      recRejectT:"Steam a refusé l'envoi",recRejectX:"Ce compte n'a pas accès à cette opération. Vérifie que CS2 est dans sa bibliothèque. Ce code seul n'explique pas le refus. Si CS2 est déjà présent et que l'erreur persiste, transmets le code au support. Les fichiers choisis sont conservés.",
      recFailT:"Impossible de terminer l'envoi",recFailX:"Steam n'a pas accepté le fichier ou est temporairement indisponible. Les fichiers choisis sont conservés : réessaie plus tard. Si l'erreur persiste, mets à jour l'extension et rouvre l'outil d'envoi.",
      recBridgeT:"L'extension ne s'est pas connectée",recBridgeX:"Vérifie que Steam GIF Uploader est activée sur la page des extensions de Chrome. Clique ensuite sur « Vérifier la connexion ». Si ça ne suffit pas, recharge l'onglet et choisis de nouveau les fichiers.",
      selLimit:"Choisis jusqu’à 2 fichiers GIF, PNG ou JPEG, 5 Mo max. chacun.",notImage:"{name} : fichier endommagé ou non pris en charge. Choisis GIF, PNG ou JPEG.",tooBig:"{name} : image trop grande",
      waitTitle:"En attente de Steam…",waitText:"Steam met un peu plus de temps à répondre. Garde cet onglet ouvert — l'envoi reprendra automatiquement.",
      mb:"Mo",ready:"Prêt à téléverser",removeAria:"Retirer {name}",meterAria:"Progression de l'envoi de {name}",
      stCheck:"Vérification du fichier…",stPrepare:"Préparation de l'envoi…",stTransfer:"Envoi du fichier vers Steam…",stCommit:"Confirmation de l'envoi…",stPublish:"Publication dans « Vidéos »…",
      lnExisting:"Déjà téléversé",lnUploaded:"Téléversé",lnDone:"Terminé",verifying:" · vérification…",stUnverified:"Téléversé · vérification inachevée",stStopped:"Envoi interrompu"
    },
    pl: {
      recBusyT:"Inne przesyłanie nadal trwa",recBusyX:"Poczekaj na zakończenie przesyłania w drugiej karcie i spróbuj ponownie. Wybrane pliki pozostają w kolejce. Nie musisz przeładowywać rozszerzenia.",
      stRetry:"Magazyn nie odpowiedział. Ponawiamy przesyłanie jeszcze raz…",recCloudT:"Nie udało się wysłać pliku do Steam Cloud",recCloudX:"Sprawdź internet, VPN i dostęp rozszerzenia do stron magazynów Steam. Publikacja nie została jeszcze utworzona. Wybrane pliki są zachowane — spróbuj ponownie po sprawdzeniu połączenia.",
      recStorageT:"Steam przydzielił nowy magazyn",recStorageX:"Rozszerzenie nie obsługuje jeszcze tego formatu żądania magazynu. Publikacja nie została utworzona. Spróbuj później; jeśli błąd się powtarza, zaktualizuj rozszerzenie lub przekaż kod pomocy technicznej.",
      hdrCatalog:"Projekty dla Steam",language:"Język",close:"Zamknij przesyłanie",eyebrow:"Gablota filmów Steam",h1:"Twój projekt — w gablocie wideo profilu",
      intro:"Wybierz pliki projektu, a przesłaniem do Steam zajmiemy się my.",stepFiles:"Pliki",stepUpload:"Przesyłanie",stepDone:"Gotowe",panelTitle:"Prześlij projekt",
      phSelect:"01 / WYBÓR PLIKÓW",phUpload:"02 / PRZESYŁANIE · {i} Z {n}",phDone:"03 / GOTOWE",phStopped:"02 / PRZESYŁANIE PRZERWANE",
      accConnecting:"Łączenie ze Steam…",accReady:"Konto Steam: {id}",accOffline:"Brak połączenia z internetem",accLogin:"Czat Steam nie jest połączony",
      dropTitle:"Przeciągnij obrazy tutaj",dropBrowse:"lub wybierz pliki",dropAgain:"Wybierz inne pliki",dropAgainNote:"· zastąpią obecną kolejkę",
      limCount:"do 2 plików: główny + boczny",limSize:"do 5 MB każdy",limQuality:"GIF · PNG · JPEG",needCs2:"Wymagany CS2 w bibliotece Steam — za darmo, instalacja nie jest potrzebna",addCs2:"Otwórz CS2 w Steam",inputAria:"Wybierz pliki GIF, PNG lub JPEG do gabloty wideo",
      queueHeading:"Kolejka przesyłania",recheck:"Sprawdź połączenie",target:"Przesyłanie na konto {name} · pliki będą publiczne i widoczne dla wszystkich",targetSelf:"Przesyłanie na Twoje konto Steam · pliki będą publiczne i widoczne dla wszystkich",
      upload:"Prześlij do Steam",uploading:"Przesyłanie projektu…",doneTitle:"Projekt przesłany",
      doneText:"Ostatni krok: wybierz te pliki w gablocie filmów na swoim profilu i zapisz zmiany.",doneButton:"Otwórz ustawienia gablot →",
      doneNext:"Następny projekt? Stwórz go w SteamProfile →",
      notice:"Eksperymentalna metoda przesyłania. Na razie obsługiwane są tylko publikacje publiczne; późniejsza zmiana ich widoczności może być niemożliwa.",
      promoTag:"Edytor projektów",promoTitle:"Nie tylko prześlij. Stwórz własny.",promoText:"Tło, postać, efekty i animacja — złóż własny projekt w edytorze SteamProfile.",
      promoButton:"Stwórz projekt →",promoCatalog:"Zobacz gotowe projekty",footerPartner:"Stworzone przez SteamProfile.io",
      recOfflineT:"Brak internetu",recOfflineX:"Sprawdź połączenie. Wybrane pliki zostaną w kolejce. Po przywróceniu połączenia sprawdź konto nad przyciskiem i rozpocznij przesyłanie.",
      recLoginT:"Połącz się ze Steam",recLoginX:"Zaloguj się do Steam w otwartej karcie. Potem wróć tutaj i kliknij „Sprawdź połączenie”. Jeśli już jesteś zalogowany, otwórz czat Steam i poczekaj na połączenie.",recLoginL:"Zaloguj się do Steam",
      recAccountT:"Konto się zmieniło",recAccountX:"Przesyłanie trafi teraz na inne konto — sprawdź je nad przyciskiem przesyłania. Wybrane pliki zostały zachowane.",
      recPendingT:"Sprawdź wynik w Steam",recPendingX:"Steam mógł już utworzyć publikację. Otwórz sekcję „Filmy” i sprawdź plik. Ponowna publikacja tego pliku jest zablokowana, aby uniknąć duplikatów.",
      openPublication:"Otwórz publikację",openVideos:"Otwórz moje filmy",
      recConnT:"Połączenie ze Steam zostało przerwane",recConnX:"Kolejka jest zapisana. Sprawdź internet i logowanie do Steam, kliknij „Sprawdź połączenie” i spróbuj ponownie. Gotowe pliki nie zostaną opublikowane drugi raz.",openChat:"Otwórz czat Steam",
      recExtT:"Rozszerzenie nie odpowiada",recExtX:"Upewnij się, że Steam GIF Uploader jest włączony na stronie rozszerzeń Chrome. Następnie odśwież tę kartę i ponownie wybierz pliki.",
      recRejectT:"Steam odrzucił przesyłanie",recRejectX:"To konto nie ma dostępu do tej operacji. Sprawdź, czy ma CS2 w bibliotece. Sam kod nie wyjaśnia przyczyny odmowy. Jeśli CS2 już jest, a błąd się powtarza, przekaż kod pomocy technicznej. Wybrane pliki zostały zachowane.",
      recFailT:"Nie udało się dokończyć przesyłania",recFailX:"Steam nie przyjął pliku lub jest chwilowo niedostępny. Wybrane pliki zostały zachowane — spróbuj później. Jeśli błąd się powtarza, zaktualizuj rozszerzenie i otwórz przesyłanie ponownie.",
      recBridgeT:"Rozszerzenie się nie połączyło",recBridgeX:"Upewnij się, że Steam GIF Uploader jest włączony na stronie rozszerzeń Chrome. Następnie kliknij „Sprawdź połączenie”. Jeśli to nie pomoże, odśwież kartę i ponownie wybierz pliki.",
      selLimit:"Wybierz do 2 plików GIF, PNG lub JPEG, każdy do 5 MB.",notImage:"{name}: plik jest uszkodzony lub nieobsługiwany. Wybierz GIF, PNG lub JPEG.",tooBig:"{name}: obraz jest za duży",
      waitTitle:"Czekamy na odpowiedź Steam…",waitText:"Steam odpowiada dłużej niż zwykle. Zostaw tę kartę otwartą — przesyłanie będzie kontynuowane automatycznie.",
      mb:"MB",ready:"Gotowy do przesłania",removeAria:"Usuń {name}",meterAria:"Postęp przesyłania {name}",
      stCheck:"Sprawdzanie pliku…",stPrepare:"Przygotowywanie przesyłania…",stTransfer:"Wysyłanie pliku do Steam…",stCommit:"Potwierdzanie przesyłania…",stPublish:"Publikowanie w sekcji „Filmy”…",
      lnExisting:"Już przesłano",lnUploaded:"Przesłano",lnDone:"Gotowe",verifying:" · sprawdzanie…",stUnverified:"Przesłano · sprawdzanie nieukończone",stStopped:"Przesyłanie przerwane"
    },
    pt_BR: {
      recBusyT:"Outro envio ainda está em andamento",recBusyX:"Aguarde o envio na outra aba terminar e tente novamente. Os arquivos selecionados são mantidos. Não é necessário recarregar a extensão.",
      stRetry:"O armazenamento não respondeu. Tentando enviar mais uma vez…",recCloudT:"Não foi possível enviar o arquivo ao Steam Cloud",recCloudX:"Verifique a internet, a VPN e o acesso da extensão aos sites de armazenamento do Steam. Nenhuma publicação foi criada ainda. Os arquivos selecionados foram mantidos; tente enviar novamente após verificar a conexão.",
      recStorageT:"A Steam atribuiu um novo armazenamento",recStorageX:"A extensão ainda não aceita este formato de solicitação de armazenamento. Nenhuma publicação foi criada. Tente mais tarde; se o erro persistir, atualize a extensão ou envie o código ao suporte.",
      hdrCatalog:"Designs para Steam",language:"Idioma",close:"Fechar o enviador",eyebrow:"Destaque de vídeos da Steam",h1:"Seu design — na vitrine de vídeos do perfil",
      intro:"Escolha os arquivos do seu design e a gente cuida do envio para a Steam.",stepFiles:"Arquivos",stepUpload:"Envio",stepDone:"Pronto",panelTitle:"Enviar design",
      phSelect:"01 / ESCOLHA DOS ARQUIVOS",phUpload:"02 / ENVIANDO · {i} DE {n}",phDone:"03 / CONCLUÍDO",phStopped:"02 / ENVIO INTERROMPIDO",
      accConnecting:"Conectando à Steam…",accReady:"Conta Steam: {id}",accOffline:"Sem conexão com a internet",accLogin:"O chat da Steam não está conectado",
      dropTitle:"Arraste imagens aqui",dropBrowse:"ou escolha os arquivos",dropAgain:"Escolher outros arquivos",dropAgainNote:"· substituem a fila atual",
      limCount:"até 2 arquivos: principal + lateral",limSize:"até 5 MB cada",limQuality:"GIF · PNG · JPEG",needCs2:"É preciso ter o CS2 na biblioteca da Steam — é grátis e não precisa instalar",addCs2:"Abrir o CS2 na Steam",inputAria:"Escolha arquivos GIF, PNG ou JPEG para a vitrine de vídeos",
      queueHeading:"Fila de envio",recheck:"Verificar conexão",target:"Envio para a conta {name} · os arquivos serão públicos e visíveis para todos",targetSelf:"Envio para a sua conta Steam · os arquivos serão públicos e visíveis para todos",
      upload:"Enviar para a Steam",uploading:"Enviando design…",doneTitle:"Design enviado",
      doneText:"Último passo: selecione esses arquivos no destaque de vídeos do seu perfil e salve.",doneButton:"Abrir configurações de destaques →",
      doneNext:"Próximo design? Crie no SteamProfile →",
      notice:"Método de envio experimental. Por enquanto, só publicações públicas são suportadas; talvez não seja possível mudar a visibilidade depois.",
      promoTag:"Editor de designs",promoTitle:"Não só enviar. Criar o seu.",promoText:"Fundo, personagem, efeitos e animação — monte um design do seu jeito no editor do SteamProfile.",
      promoButton:"Criar design →",promoCatalog:"Ver designs prontos",footerPartner:"Criado por SteamProfile.io",
      recOfflineT:"Sem internet",recOfflineX:"Verifique sua conexão. Os arquivos escolhidos continuam na fila. Quando a conexão voltar, confira a conta acima do botão e inicie o envio.",
      recLoginT:"Conecte-se à Steam",recLoginX:"Entre na Steam na aba que abriu. Depois volte aqui e clique em “Verificar conexão”. Se você já entrou, abra o chat da Steam e espere conectar.",recLoginL:"Entrar na Steam",
      recAccountT:"A conta mudou",recAccountX:"Agora o envio vai para outra conta — confira acima do botão de envio. Os arquivos escolhidos foram mantidos.",
      recPendingT:"Confira o resultado na Steam",recPendingX:"A Steam pode já ter criado a publicação. Abra a seção “Vídeos” e confira o arquivo. Publicar este arquivo de novo está bloqueado para evitar duplicatas.",
      openPublication:"Abrir publicação",openVideos:"Abrir meus vídeos",
      recConnT:"A conexão com a Steam caiu",recConnX:"A fila foi salva. Verifique a internet e o login na Steam, clique em “Verificar conexão” e tente de novo. Arquivos já concluídos não serão publicados duas vezes.",openChat:"Abrir o chat da Steam",
      recExtT:"A extensão não está respondendo",recExtX:"Verifique se o Steam GIF Uploader está ativado na página de extensões do Chrome. Depois recarregue esta aba e escolha os arquivos de novo.",
      recRejectT:"A Steam recusou o envio",recRejectX:"Esta conta não tem acesso a esta operação. Confira se o CS2 está na biblioteca dela. O código sozinho não explica a recusa. Se o CS2 já estiver lá e o erro se repetir, envie o código ao suporte. Os arquivos escolhidos foram mantidos.",
      recFailT:"Não foi possível concluir o envio",recFailX:"A Steam não aceitou o arquivo ou está temporariamente indisponível. Os arquivos escolhidos foram mantidos: tente mais tarde. Se o erro se repetir, atualize a extensão e abra o enviador de novo.",
      recBridgeT:"A extensão não se conectou",recBridgeX:"Verifique se o Steam GIF Uploader está ativado na página de extensões do Chrome. Depois clique em “Verificar conexão”. Se não resolver, recarregue a aba e escolha os arquivos de novo.",
      selLimit:"Escolha até 2 arquivos GIF, PNG ou JPEG, com no máximo 5 MB cada.",notImage:"{name}: arquivo danificado ou não compatível. Escolha GIF, PNG ou JPEG.",tooBig:"{name}: imagem grande demais",
      waitTitle:"Aguardando a Steam…",waitText:"A Steam está demorando para responder. Mantenha esta aba aberta — o envio continuará automaticamente.",
      mb:"MB",ready:"Pronto para enviar",removeAria:"Remover {name}",meterAria:"Progresso do envio de {name}",
      stCheck:"Verificando arquivo…",stPrepare:"Preparando envio…",stTransfer:"Enviando arquivo para a Steam…",stCommit:"Confirmando envio…",stPublish:"Publicando em “Vídeos”…",
      lnExisting:"Já enviado",lnUploaded:"Enviado",lnDone:"Pronto",verifying:" · verificando…",stUnverified:"Enviado · verificação não concluída",stStopped:"Envio interrompido"
    }
  };
  const normLang = value => {
    const v = String(value || '').toLowerCase().replace('_','-');
    if (v === 'pt' || v.startsWith('pt-')) return 'pt_BR';
    const short = v.split('-')[0];
    return I18N[short] ? short : '';
  };
  let lang = normLang(navigator.language) || 'en';
  // Wording that differs per showcase, in all 8 languages; anything missing falls back to I18N.
  const MODE_TEXT = {
    workshop: {ru:{eyebrow:"Витрина мастерской Steam",h1:"Твоё оформление — в витрине мастерской",
      limCount:"до 5 файлов",inputAria:"Выберите GIF, PNG или JPEG для витрины мастерской",
      doneText:"Остался последний шаг: выбери эти файлы в витрине мастерской своего профиля и сохрани изменения.",
      stPublish:"Публикуем в мастерской…",openVideos:"Открыть мои работы",
      recPendingX:"Steam мог уже создать публикацию. Открой свои работы в мастерской и проверь файл. Повторная публикация этого файла заблокирована, чтобы не создавать дубли.",
      selLimit:"Выберите до 5 файлов GIF, PNG или JPEG размером не больше 5 МБ каждый.",
      needCs2:"SpaceWar (AppID 480)",addCs2:"О SpaceWar"},
      en:{eyebrow:"Steam Workshop showcase",h1:"Your design — in your Workshop showcase",limCount:"up to 5 files",inputAria:"Choose GIF, PNG or JPEG files for the Workshop showcase",doneText:"One last step: select these files in “My Workshop Showcase” on your profile and save.",stPublish:"Publishing to the Workshop…",openVideos:"Open my Workshop items",recPendingX:"Steam may have already created the publication. Open your Workshop items and check the file. Publishing this file again is blocked to avoid duplicates.",selLimit:"Choose up to 5 GIF, PNG or JPEG files, 5 MB max each.",needCs2:"SpaceWar (AppID 480)",addCs2:"About SpaceWar"},
      de:{eyebrow:"Steam-Workshop-Präsentation",h1:"Dein Design – in deiner Workshop-Präsentation",limCount:"bis zu 5 Dateien",inputAria:"GIF-, PNG- oder JPEG-Dateien für die Workshop-Präsentation auswählen",doneText:"Letzter Schritt: Wähle diese Dateien in „Mein Workshop“ auf deinem Profil aus und speichere.",stPublish:"Wird im Workshop veröffentlicht…",openVideos:"Meine Workshop-Inhalte öffnen",recPendingX:"Steam hat die Veröffentlichung möglicherweise schon erstellt. Öffne deine Workshop-Inhalte und prüfe die Datei. Eine erneute Veröffentlichung dieser Datei ist gesperrt, um Duplikate zu vermeiden.",selLimit:"Wähle bis zu 5 GIF-, PNG- oder JPEG-Dateien mit je max. 5 MB.",needCs2:"SpaceWar (AppID 480)",addCs2:"Über SpaceWar"},
      tr:{eyebrow:"Steam Atölye vitrini",h1:"Tasarımın — Atölye vitrininde",limCount:"en fazla 5 dosya",inputAria:"Atölye vitrini için GIF, PNG veya JPEG dosyaları seç",doneText:"Son adım: Bu dosyaları profilindeki “Atölye Vitrinim” bölümünde seç ve kaydet.",stPublish:"Atölye'de yayınlanıyor…",openVideos:"Atölye içeriklerimi aç",recPendingX:"Steam gönderiyi zaten oluşturmuş olabilir. Atölye içeriklerini açıp dosyayı kontrol et. Kopya oluşmaması için bu dosyanın yeniden yayınlanması engellendi.",selLimit:"Her biri en fazla 5 MB olan en fazla 5 GIF, PNG veya JPEG dosyası seç.",needCs2:"SpaceWar (AppID 480)",addCs2:"SpaceWar hakkında"},
      es:{eyebrow:"Expositor de Workshop de Steam",h1:"Tu diseño — en tu expositor de Workshop",limCount:"hasta 5 archivos",inputAria:"Elige archivos GIF, PNG o JPEG para el expositor de Workshop",doneText:"Último paso: elige estos archivos en «Mi expositor de Workshop» de tu perfil y guarda los cambios.",stPublish:"Publicando en Workshop…",openVideos:"Abrir mis artículos de Workshop",recPendingX:"Puede que Steam ya haya creado la publicación. Abre tus artículos de Workshop y comprueba el archivo. Volver a publicar este archivo está bloqueado para evitar duplicados.",selLimit:"Elige hasta 5 archivos GIF, PNG o JPEG de 5 MB como máximo cada uno.",needCs2:"SpaceWar (AppID 480)",addCs2:"Acerca de SpaceWar"},
      fr:{eyebrow:"Vitrine Workshop Steam",h1:"Ton design — dans ta vitrine du Workshop",limCount:"jusqu’à 5 fichiers",inputAria:"Choisis des fichiers GIF, PNG ou JPEG pour la vitrine du Workshop",doneText:"Dernière étape : sélectionne ces fichiers dans « Vitrine de mon Workshop » sur ton profil et enregistre.",stPublish:"Publication dans le Workshop…",openVideos:"Ouvrir mes créations du Workshop",recPendingX:"Steam a peut-être déjà créé la publication. Ouvre tes créations du Workshop et vérifie le fichier. La republication de ce fichier est bloquée pour éviter les doublons.",selLimit:"Choisis jusqu’à 5 fichiers GIF, PNG ou JPEG, 5 Mo max. chacun.",needCs2:"SpaceWar (AppID 480)",addCs2:"À propos de SpaceWar"},
      pl:{eyebrow:"Gablota warsztatu Steam",h1:"Twój projekt — w gablocie warsztatu",limCount:"do 5 plików",inputAria:"Wybierz pliki GIF, PNG lub JPEG do gabloty warsztatu",doneText:"Ostatni krok: wybierz te pliki w „Mojej gablocie przedmiotów z warsztatu” na profilu i zapisz zmiany.",stPublish:"Publikowanie w warsztacie…",openVideos:"Otwórz moje przedmioty z warsztatu",recPendingX:"Steam mógł już utworzyć publikację. Otwórz swoje przedmioty z warsztatu i sprawdź plik. Ponowna publikacja tego pliku jest zablokowana, aby uniknąć duplikatów.",selLimit:"Wybierz do 5 plików GIF, PNG lub JPEG, każdy do 5 MB.",needCs2:"SpaceWar (AppID 480)",addCs2:"O SpaceWar"},
      pt_BR:{eyebrow:"Oficina da Steam",h1:"Seu design — no destaque da sua Oficina",limCount:"até 5 arquivos",inputAria:"Escolha arquivos GIF, PNG ou JPEG para o destaque da Oficina",doneText:"Último passo: selecione esses arquivos em “Minha Oficina” no seu perfil e salve.",stPublish:"Publicando na Oficina…",openVideos:"Abrir meus itens da Oficina",recPendingX:"A Steam pode já ter criado a publicação. Abra seus itens da Oficina e confira o arquivo. Publicar este arquivo de novo está bloqueado para evitar duplicatas.",selLimit:"Escolha até 5 arquivos GIF, PNG ou JPEG, com no máximo 5 MB cada.",needCs2:"SpaceWar (AppID 480)",addCs2:"Sobre SpaceWar"}},
    screenshot: {ru:{eyebrow:"Витрина скриншотов Steam",h1:"Твоё оформление — в витрине скриншотов",
      limCount:"до 2 файлов",inputAria:"Выберите GIF, PNG или JPEG для витрины скриншотов",
      doneText:"Остался последний шаг: выбери эти файлы в витрине скриншотов своего профиля и сохрани изменения.",
      stPublish:"Публикуем скриншот…",openVideos:"Открыть мои скриншоты",
      recPendingX:"Steam мог уже создать публикацию. Открой свои скриншоты и проверь файл. Повторная публикация этого файла заблокирована, чтобы не создавать дубли.",
      selLimit:"Выберите до 2 файлов GIF, PNG или JPEG размером не больше 5 МБ каждый.",
      needCs2:"SpaceWar (AppID 480)",addCs2:"О SpaceWar"},
      en:{eyebrow:"Steam screenshot showcase",h1:"Your design — in your Screenshot Showcase",limCount:"up to 2 files",inputAria:"Choose GIF, PNG or JPEG files for the Screenshot Showcase",doneText:"One last step: select these files in the “Screenshot Showcase” on your profile and save.",stPublish:"Publishing the screenshot…",openVideos:"Open my screenshots",recPendingX:"Steam may have already created the publication. Open your screenshots and check the file. Publishing this file again is blocked to avoid duplicates.",selLimit:"Choose up to 2 GIF, PNG or JPEG files, 5 MB max each.",needCs2:"SpaceWar (AppID 480)",addCs2:"About SpaceWar"},
      de:{eyebrow:"Steam-Screenshot-Präsentation",h1:"Dein Design – in deiner Screenshot-Präsentation",limCount:"bis zu 2 Dateien",inputAria:"GIF-, PNG- oder JPEG-Dateien für die Screenshot-Präsentation auswählen",doneText:"Letzter Schritt: Wähle diese Dateien in „Screenshots“ auf deinem Profil aus und speichere.",stPublish:"Screenshot wird veröffentlicht…",openVideos:"Meine Screenshots öffnen",recPendingX:"Steam hat die Veröffentlichung möglicherweise schon erstellt. Öffne deine Screenshots und prüfe die Datei. Eine erneute Veröffentlichung dieser Datei ist gesperrt, um Duplikate zu vermeiden.",selLimit:"Wähle bis zu 2 GIF-, PNG- oder JPEG-Dateien mit je max. 5 MB.",needCs2:"SpaceWar (AppID 480)",addCs2:"Über SpaceWar"},
      tr:{eyebrow:"Steam ekran görüntüsü vitrini",h1:"Tasarımın — ekran görüntüsü vitrininde",limCount:"en fazla 2 dosya",inputAria:"Ekran görüntüsü vitrini için GIF, PNG veya JPEG dosyaları seç",doneText:"Son adım: Bu dosyaları profilindeki “Ekran Görüntüsü Vitrini” bölümünde seç ve kaydet.",stPublish:"Ekran görüntüsü yayınlanıyor…",openVideos:"Ekran görüntülerimi aç",recPendingX:"Steam gönderiyi zaten oluşturmuş olabilir. Ekran görüntülerini açıp dosyayı kontrol et. Kopya oluşmaması için bu dosyanın yeniden yayınlanması engellendi.",selLimit:"Her biri en fazla 5 MB olan en fazla 2 GIF, PNG veya JPEG dosyası seç.",needCs2:"SpaceWar (AppID 480)",addCs2:"SpaceWar hakkında"},
      es:{eyebrow:"Expositor de capturas de Steam",h1:"Tu diseño — en tu expositor de capturas",limCount:"hasta 2 archivos",inputAria:"Elige archivos GIF, PNG o JPEG para el expositor de capturas",doneText:"Último paso: elige estos archivos en el «Expositor de capturas» de tu perfil y guarda los cambios.",stPublish:"Publicando la captura…",openVideos:"Abrir mis capturas",recPendingX:"Puede que Steam ya haya creado la publicación. Abre tus capturas y comprueba el archivo. Volver a publicar este archivo está bloqueado para evitar duplicados.",selLimit:"Elige hasta 2 archivos GIF, PNG o JPEG de 5 MB como máximo cada uno.",needCs2:"SpaceWar (AppID 480)",addCs2:"Acerca de SpaceWar"},
      fr:{eyebrow:"Vitrine des captures Steam",h1:"Ton design — dans ta vitrine des captures d’écran",limCount:"jusqu’à 2 fichiers",inputAria:"Choisis des fichiers GIF, PNG ou JPEG pour la vitrine des captures d’écran",doneText:"Dernière étape : sélectionne ces fichiers dans « Vitrine des captures d’écran » sur ton profil et enregistre.",stPublish:"Publication de la capture…",openVideos:"Ouvrir mes captures d’écran",recPendingX:"Steam a peut-être déjà créé la publication. Ouvre tes captures d’écran et vérifie le fichier. La republication de ce fichier est bloquée pour éviter les doublons.",selLimit:"Choisis jusqu’à 2 fichiers GIF, PNG ou JPEG, 5 Mo max. chacun.",needCs2:"SpaceWar (AppID 480)",addCs2:"À propos de SpaceWar"},
      pl:{eyebrow:"Gablota zrzutów ekranu Steam",h1:"Twój projekt — w gablocie zrzutów ekranu",limCount:"do 2 plików",inputAria:"Wybierz pliki GIF, PNG lub JPEG do gabloty zrzutów ekranu",doneText:"Ostatni krok: wybierz te pliki w „Gablocie zrzutów ekranu” na profilu i zapisz zmiany.",stPublish:"Publikowanie zrzutu ekranu…",openVideos:"Otwórz moje zrzuty ekranu",recPendingX:"Steam mógł już utworzyć publikację. Otwórz swoje zrzuty ekranu i sprawdź plik. Ponowna publikacja tego pliku jest zablokowana, aby uniknąć duplikatów.",selLimit:"Wybierz do 2 plików GIF, PNG lub JPEG, każdy do 5 MB.",needCs2:"SpaceWar (AppID 480)",addCs2:"O SpaceWar"},
      pt_BR:{eyebrow:"Capturas de tela da Steam",h1:"Seu design — no destaque de capturas de tela",limCount:"até 2 arquivos",inputAria:"Escolha arquivos GIF, PNG ou JPEG para o destaque de capturas de tela",doneText:"Último passo: selecione esses arquivos em “Capturas de tela favoritas” no seu perfil e salve.",stPublish:"Publicando a captura de tela…",openVideos:"Abrir minhas capturas de tela",recPendingX:"A Steam pode já ter criado a publicação. Abra suas capturas de tela e confira o arquivo. Publicar este arquivo de novo está bloqueado para evitar duplicatas.",selLimit:"Escolha até 2 arquivos GIF, PNG ou JPEG, com no máximo 5 MB cada.",needCs2:"SpaceWar (AppID 480)",addCs2:"Sobre SpaceWar"}}
  };
  const t = (key, vars = {}) => ((MODE_TEXT[MODE]?.[lang] ?? {})[key] ?? I18N[lang][key] ?? I18N.en[key])
    .replace(/\{(\w+)\}/g,(_,k) => vars[k]);
  const LANG_NAMES = {"ru":"Русский","en":"English","de":"Deutsch","tr":"Türkçe","es":"Español","fr":"Français","pl":"Polski","pt_BR":"Português"};
  const root = document.createElement('section');
  root.id = 'sp-video-uploader';
  root.style.cssText = 'position:fixed;inset:0;z-index:2147483646;background:#09090b;overflow:auto;color-scheme:dark';
  const shadow = root.attachShadow({mode:'open'});
  shadow.innerHTML = `<style>
    :host{--bg:#09090b;--panel:#111114;--raise:#17171b;--line:#ffffff14;--line-2:#ffffff24;--text:#f4f4f6;--muted:#a1a1aa;--dim:#71717a;--ok:#86d9a9;--warn:#e8c37d;--err:#f0988b;color:var(--text);font:14px/1.55 'Segoe UI Variable Text','Segoe UI',Inter,system-ui,sans-serif;-webkit-font-smoothing:antialiased}
    *{box-sizing:border-box}a{color:inherit;text-decoration:none}button,input{font:inherit;color:inherit}button,a,input,label{touch-action:manipulation}[hidden]{display:none!important}
    button:focus-visible,a:focus-visible,input:focus-visible{outline:2px solid #fff;outline-offset:3px}
    .page{position:relative;isolation:isolate;min-height:100%;background:radial-gradient(1100px 520px at 50% -180px,#ffffff0d,transparent 70%),var(--bg)}
    .page::before{content:'';position:fixed;inset:-25%;z-index:-1;pointer-events:none;background:radial-gradient(38% 30% at 22% 28%,#ffffff0f,transparent 70%),radial-gradient(34% 28% at 78% 70%,#ffffff0a,transparent 70%),radial-gradient(26% 22% at 60% 18%,#ffffff07,transparent 70%);animation:drift 40s ease-in-out infinite alternate;will-change:transform}
    @keyframes drift{0%{transform:translate3d(-3%,-2%,0) scale(1)}50%{transform:translate3d(3%,2%,0) scale(1.06)}100%{transform:translate3d(-1%,4%,0) scale(1.02)}}
    .wrap{max-width:1160px;margin:0 auto;padding:0 32px}
    .top{height:76px;display:flex;align-items:center;justify-content:space-between;gap:20px;border-bottom:1px solid var(--line)}
    .brand{display:flex;gap:11px;align-items:center;font-size:17px;font-weight:650;letter-spacing:-.3px;min-width:0}.brand img{width:28px;height:29px;flex:none}.brand .tld{color:var(--dim)}
    .badge{font-size:11px;font-weight:500;color:var(--muted);border:1px solid var(--line-2);border-radius:999px;padding:2px 9px;letter-spacing:0;white-space:nowrap}
    .top-actions{display:flex;align-items:center;gap:18px}.text-link{font-size:13px;color:var(--muted);transition:color .15s}.text-link:hover{color:#fff}
    .close{width:36px;height:36px;display:grid;place-items:center;padding:0;background:transparent;color:var(--muted);border:1px solid var(--line-2);border-radius:10px;cursor:pointer;transition:.15s}.close:hover{color:#fff;background:#ffffff0a}.close:disabled{opacity:.35;cursor:default}.close svg{width:14px;height:14px}
    .intro{padding:30px 0 24px}
    h1{font-size:30px;line-height:1.15;letter-spacing:-.9px;font-weight:650;margin:0 0 6px;text-wrap:balance}p{color:var(--muted);margin:0}.intro p{font-size:14.5px}
    .layout{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:24px;align-items:start}
    .panel{border:1px solid var(--line);background:linear-gradient(180deg,#ffffff06,#ffffff02 40%),var(--panel);border-radius:18px;overflow:hidden}
    .panel-head{padding:16px 24px;border-bottom:1px solid var(--line);display:flex;align-items:center}
    .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
    .steps{display:flex;align-items:center;gap:10px;margin:0;padding:0;list-style:none;counter-reset:st;font-size:13px;font-weight:600;color:var(--dim)}
    .steps li{counter-increment:st;display:flex;align-items:center;gap:8px;white-space:nowrap}.steps li:not(:last-child)::after{content:'';width:28px;height:1px;background:var(--line-2);margin-left:2px}
    .steps li::before{content:counter(st);width:21px;height:21px;border-radius:50%;display:grid;place-items:center;font-size:11px;border:1px solid var(--line-2);color:var(--dim);transition:.2s}
    .steps:is([data-phase=phSelect]) li:nth-child(1),.steps:is([data-phase=phUpload],[data-phase=phStopped]) li:nth-child(2),.steps[data-phase=phDone] li:nth-child(3){color:#fff}
    .steps:is([data-phase=phSelect]) li:nth-child(1)::before,.steps[data-phase=phUpload] li:nth-child(2)::before{background:#fff;border-color:#fff;color:#0b0b0d}
    .steps:is([data-phase=phUpload],[data-phase=phStopped]) li:nth-child(1),.steps[data-phase=phDone] li:nth-child(-n+2){color:var(--muted)}
    .steps:is([data-phase=phUpload],[data-phase=phStopped]) li:nth-child(1)::before,.steps[data-phase=phDone] li:nth-child(-n+2)::before{content:'✓';color:var(--ok);border-color:#86d9a955}
    .steps[data-phase=phDone] li:nth-child(3)::before{content:'✓';background:var(--ok);border-color:var(--ok);color:#0b0b0d}
    .steps[data-phase=phStopped] li:nth-child(2)::before{content:'!';background:var(--err);border-color:var(--err);color:#0b0b0d}
    .content{padding:22px 24px 24px;display:flex;flex-direction:column}
    .account{display:flex;align-items:flex-start;gap:9px;margin:20px 0 0;font-size:12.5px;line-height:1.5;color:var(--muted);font-variant-numeric:tabular-nums}.account .dot{margin-top:6px}
    .dot{width:7px;height:7px;flex:none;background:var(--dim);border-radius:50%}.account[data-state=connecting] .dot{animation:pulse 1.2s ease-in-out infinite}
    .account[data-connected=true]{color:#d4d4d8}.account[data-connected=true] .dot{background:var(--ok);box-shadow:0 0 0 3px #86d9a922}
    .account[data-state=offline] .dot,.account[data-state=login] .dot{background:var(--err);box-shadow:0 0 0 3px #f0988b22}
    @keyframes pulse{50%{opacity:.25}}
    .pick{position:relative;display:flex;min-height:184px;align-items:center;justify-content:center;flex-direction:column;gap:6px;border:1px dashed #ffffff30;border-radius:14px;background:#ffffff03;text-align:center;cursor:pointer;padding:28px 20px;transition:border-color .15s,background .15s}
    .pick:hover,.pick.drag{border-color:#ffffff80;background:#ffffff08}.pick.drag{border-style:solid}
    .pick strong{font-size:16px;font-weight:600}.pick input{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:pointer}
    .pick:focus-within{outline:2px solid #fff;outline-offset:3px}.pick.disabled{opacity:.4;pointer-events:none}
    .file-icon{width:44px;height:44px;display:grid;place-items:center;border-radius:12px;border:1px solid var(--line-2);background:#ffffff08;margin-bottom:8px}.file-icon svg{width:20px;height:20px}
    .browse{color:#fff;text-decoration:underline;text-decoration-color:#ffffff55;text-underline-offset:4px;font-size:13px}
    .limits{display:flex;flex-wrap:wrap;justify-content:center;margin-top:10px;font-size:12px;color:var(--dim)}.limits span{white-space:nowrap}.limits span:not(:last-child)::after{content:'·';margin:0 7px}
    .req{margin:10px 4px 0;font-size:12.5px;line-height:1.5;color:var(--muted);text-align:center}.req a{color:#fff;font-weight:600;text-decoration:underline;text-decoration-color:#ffffff55;text-underline-offset:3px;white-space:nowrap}.req a:hover{text-decoration-color:#fff}.req span::after{content:"."}.req a::after{content:" →"}.pick.compact+.req{display:none}
    .pick .when-compact{display:none}
    .pick.compact{min-height:0;flex-direction:row;justify-content:flex-start;text-align:left;gap:12px;padding:12px 14px}
    .pick.compact .file-icon{width:34px;height:34px;margin:0;border-radius:10px}.pick.compact .file-icon svg{width:16px;height:16px}
    .pick.compact .when-empty{display:none}.pick.compact .when-compact{display:block;font-size:13px}.pick.compact .when-compact b{font-weight:600}.pick.compact .when-compact span{color:var(--dim)}
    .pick.compact .limits{display:none}
    .list-heading{display:flex;justify-content:space-between;align-items:center;margin:22px 0 10px;font-size:12px;font-weight:600;color:var(--muted)}#fileCount{font-variant-numeric:tabular-nums;color:var(--dim)}
    .list{display:grid;gap:8px}
    .file{position:relative;display:flex;align-items:center;min-width:0;border:1px solid var(--line);border-radius:12px;background:var(--raise);overflow:hidden;transition:border-color .2s}
    .file img{display:block;width:64px;height:84px;flex:none;object-fit:contain;padding:5px;border-right:1px solid var(--line);background:#0b0b0d repeating-conic-gradient(#ffffff05 0 25%,transparent 0 50%) 0 0/12px 12px}
    .file>div{flex:1;padding:10px 52px 10px 14px;min-width:0}.file .stage{margin-top:4px;min-height:0}
    .name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px;font-weight:500}.meta{font-size:11.5px;color:var(--dim);margin-top:1px;font-variant-numeric:tabular-nums}
    .stage{font-size:12px;color:var(--muted);margin-top:8px;min-height:19px;overflow-wrap:anywhere;line-height:1.45}.stage a{color:#fff;text-decoration:underline;text-decoration-color:#ffffff50;text-underline-offset:3px}.stage a:hover{text-decoration-color:#fff}
    .steam-wait{display:flex;gap:9px;margin-top:9px;padding:10px 11px;border:1px solid #ffffff12;border-radius:9px;background:#ffffff04;overflow-wrap:anywhere}
    .steam-wait::before{content:'';flex:none;width:12px;height:12px;margin-top:2px;border:1.5px solid #ffffff24;border-top-color:#d4d4d8;border-radius:50%;animation:wait-spin 1s linear infinite}
    .steam-wait strong{display:block;font-size:12px;font-weight:500;line-height:1.4;color:#d4d4d8}.steam-wait span{display:block;margin-top:3px;font-size:11.5px;line-height:1.5;color:var(--muted)}
    @keyframes wait-spin{to{transform:rotate(360deg)}}
    .remove{position:absolute;top:50%;right:12px;margin-top:-14px;width:28px;height:28px;display:grid;place-items:center;padding:0;border-radius:50%;background:#000000b3;backdrop-filter:blur(6px);border:1px solid var(--line-2);color:#e4e4e7;cursor:pointer;font-size:17px;line-height:1;transition:.15s}.remove:hover{background:#000;color:#fff;border-color:#ffffff60}.remove:disabled{display:none}
    progress{appearance:none;border:0;width:100%;height:4px;display:block;margin-top:9px;border-radius:9px;background:#ffffff12;overflow:hidden}
    progress::-webkit-progress-bar{background:#ffffff12;border-radius:9px}progress::-webkit-progress-value{background:#fff;border-radius:9px;transition:width .3s}
    .file[data-state=active]{border-color:#ffffff40}.file[data-state=active] .stage{color:#fff}
    .file[data-state=active] progress::-webkit-progress-value{background:linear-gradient(90deg,#ffffff80,#fff,#ffffff80) 0 0/200% 100%;animation:flow 1.4s linear infinite}
    @keyframes flow{to{background-position:-200% 0}}
    .file[data-state=done]{border-color:#86d9a940}.file[data-state=done] progress::-webkit-progress-value{background:var(--ok)}.file[data-state=done] .stage a{color:var(--ok);text-decoration-color:#86d9a960}
    .file[data-state=done] .stage::before{content:'✓ ';color:var(--ok);font-weight:700}
    .file[data-state=error]{border-color:#f0988b55}.file[data-state=error] .stage{color:var(--err)}.file[data-state=error] progress::-webkit-progress-value{background:var(--err)}

    .lang{position:relative}
    .lang-btn{display:flex;align-items:center;gap:7px;height:36px;padding:0 10px 0 11px;border:1px solid var(--line-2);border-radius:10px;background:transparent;color:#e4e4e7;font-size:13px;font-weight:600;cursor:pointer}
    .lang-btn:hover,.lang-btn[aria-expanded=true]{background:#ffffff0a;border-color:#ffffff40}.lang-btn:disabled{opacity:.4;cursor:default}.lang-btn svg{width:15px;height:15px;flex:none;color:var(--muted)}.lang-btn .chev{width:10px;height:10px}
    .lang-list{position:absolute;right:0;top:calc(100% + 6px);z-index:5;min-width:176px;margin:0;padding:5px;list-style:none;background:#151518;border:1px solid var(--line-2);border-radius:12px;box-shadow:0 16px 40px #000000b3}
    .lang-list button{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;padding:8px 10px;border:0;border-radius:8px;background:transparent;color:#d4d4d8;font-size:13px;text-align:left;cursor:pointer}
    .lang-list button:hover,.lang-list button:focus-visible{background:#ffffff0f;color:#fff;outline:0}.lang-list button[aria-selected=true]{color:#fff;font-weight:600}.lang-list button[aria-selected=true]::after{content:'✓';color:var(--ok)}
    .primary,.secondary{display:flex;align-items:center;justify-content:center;gap:10px;min-height:46px;padding:0 18px;border-radius:11px;font-size:14px;font-weight:600;cursor:pointer;transition:background .15s,border-color .15s,opacity .15s;text-align:center}
    .primary{background:#f4f4f6;color:#0b0b0d;border:0;width:100%;margin-top:14px}.primary:hover{background:#fff}.primary:disabled{background:#ffffff14;color:#ffffff59;cursor:default}
    .secondary{border:1px solid var(--line-2);color:#e4e4e7;background:#ffffff05;width:100%}.secondary:hover{background:#ffffff0d;border-color:#ffffff40}.secondary:disabled{opacity:.4;cursor:default}
    #status{font-size:12.5px;white-space:pre-wrap;margin-top:14px;color:var(--muted)}#status:empty{display:none}
    #status.error{color:var(--err);padding:11px 14px;border:1px solid #f0988b33;background:#f0988b0d;border-radius:11px}
    .alert,.done-box{position:relative;margin-top:16px;padding:16px 16px 16px 52px;border-radius:14px}
    .alert{background:#e8c37d0b;border:1px solid #e8c37d33}.alert strong{font-size:14.5px;font-weight:600;color:#f4dcaa}
    .alert::before,.done-box::before{position:absolute;left:16px;top:15px;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;font-size:13px;font-weight:700}
    .alert::before{content:'!';background:#e8c37d22;color:var(--warn)}
    .alert p,.done-box p{font-size:13px;margin-top:4px;color:#b4b4bc}.alert .secondary{display:inline-flex;width:auto;margin:12px 8px 0 0!important;min-height:38px;font-size:13px}.alert #recoveryLink{background:#f4f4f6;color:#0b0b0d;border-color:transparent}.alert #recoveryLink:hover{background:#fff}
    .done-box{background:linear-gradient(180deg,#86d9a912,#86d9a906);border:1px solid #86d9a940;padding:20px 20px 20px 60px}.done-box::before{content:'✓';left:20px;top:19px;width:28px;height:28px;font-size:15px;background:var(--ok);color:#0b0b0d}
    .done-box strong{font-size:17px;font-weight:650;color:#fff}.done-box .primary{margin-top:16px}.done-box .text-link{display:inline-block;margin-top:12px;font-size:12.5px}
    .content:has(#success:not([hidden])) :is(.account,#upload){display:none}
    .notice{font-size:12px;color:var(--dim);padding:14px 4px 0;display:flex;gap:8px}.notice::before{content:'i';flex:none;width:16px;height:16px;margin-top:1px;border-radius:50%;border:1px solid #ffffff30;display:grid;place-items:center;font-size:10px;font-weight:700;font-style:italic;font-family:Georgia,serif}
    aside{position:sticky;top:24px}
    .promo{background:var(--panel)}.promo-media{position:relative;display:block;overflow:hidden;border-bottom:1px solid var(--line)}
    .poster{display:block;width:100%;aspect-ratio:1;object-fit:cover;transition:transform .5s}.promo-media:hover .poster{transform:scale(1.03)}
    .promo-copy{padding:18px 20px 20px}
    .promo-brand{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;color:#e4e4e7}.promo-brand img{width:20px;height:21px}.promo-brand .tag{margin-left:auto;color:var(--dim);font-size:11px;font-weight:500}
    .promo-copy h2{font-size:20px;line-height:1.25;letter-spacing:-.5px;font-weight:650;margin:14px 0 8px}.promo-copy p{font-size:13px;line-height:1.6}
    .promo-copy .secondary{margin-top:16px;min-height:42px;font-size:13px}.promo-copy .text-link{display:block;text-align:center;margin-top:12px;font-size:12.5px}
    .foot{border-top:1px solid var(--line);margin-top:40px;padding:20px 0 28px;color:var(--dim);font-size:12px;display:flex;justify-content:space-between;gap:20px}.foot a{color:var(--muted)}.foot a:hover{color:#fff}
    @media(max-width:960px){.pick.compact .limits{display:none}.layout{grid-template-columns:minmax(0,1fr) 300px}.wrap{padding:0 24px}h1{font-size:28px}.content{padding:20px}}
    @media(max-width:780px){.layout{grid-template-columns:1fr}aside{position:static}
      .promo{display:grid;grid-template-columns:200px minmax(0,1fr);align-items:center}.promo-media{border-bottom:0;border-right:1px solid var(--line)}
      .promo-copy{padding:16px 18px}.promo-copy h2{font-size:17px;margin:10px 0 6px}.promo-copy .secondary{margin-top:12px;min-height:38px;width:auto;display:inline-flex}.promo-copy .text-link{display:inline-block;margin:10px 0 0 14px}}
    @media(max-width:600px){.wrap{padding:0 16px}.top{height:64px}.top-actions .text-link,.badge{display:none}.top-actions{gap:8px}.lang-btn{padding:0 9px}.lang-btn .globe{display:none}.brand{font-size:16px}
      .intro{padding:22px 0 18px}h1{font-size:24px;letter-spacing:-.6px}.intro p{font-size:13.5px}
      .panel{border-radius:16px}.panel-head{padding:14px 16px}.content{padding:16px}.steps{gap:7px;font-size:12px}.steps li:not(:last-child)::after{width:12px}
      .pick{min-height:168px}.pick.compact .limits{display:none}
      .file img{width:56px;height:76px}.file>div{padding:9px 46px 9px 12px}.remove{right:10px}
      .alert{padding:14px 14px 14px 46px}.alert .secondary{display:flex;width:100%;margin:10px 0 0!important}.alert::before{left:13px;top:13px}.done-box{padding:18px 16px 18px 54px}.done-box::before{left:16px}
      .promo{grid-template-columns:1fr}.promo-media{border-right:0;border-bottom:1px solid var(--line)}
      .promo-copy .secondary{width:100%;display:flex}.promo-copy .text-link{display:block;margin:10px 0 0}
      .foot{flex-direction:column;gap:6px;margin-top:28px}}
    @media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
    /* Site skin. Surfaces, hairlines and radii are taken from steamprofile.io so the panel
       reads as part of the site: near-square corners, flat black, wide-tracked micro labels.
       The main action is the one round shape on the screen. Kept as one block on purpose —
       it overrides the rules above and can be dropped to get the previous look back. */
    :host{--bg:#040404;--panel:#0b0b0e;--raise:#101014;--line:#ffffff0f;--line-2:#ffffff26;--text:#fff;--muted:#ffffffa6;--dim:#ffffff47}
    .page{background:#040404}.page::before{display:none}
    .panel{border-radius:6px}.file{border-radius:4px}.pick{border-radius:4px}.secondary{border-radius:3px}
    .primary{background:#fff;color:#000;font-weight:600;letter-spacing:.01em;border-radius:999px}
    .badge{border-radius:3px;text-transform:uppercase;letter-spacing:.08em;font-size:9px;font-weight:700}
    .list-heading{text-transform:uppercase;letter-spacing:.22em;font-size:9.5px;font-weight:700;color:var(--dim)}
    .steps{font-size:11px;letter-spacing:.06em;text-transform:uppercase}
    h1{letter-spacing:-.02em}.name{font-size:12.5px}.meta{font-size:11px;color:var(--dim)}
  </style><div class="page"><div class="wrap">
    <header class="top"><a class="brand" data-promo="header" href="https://steamprofile.io" target="_blank" rel="noopener noreferrer"><img data-asset="logo" alt=""><span>SteamProfile<span class="tld">.io</span></span><span class="badge">GIF Uploader</span></a><div class="top-actions"><div class="lang" id="langBox"><button type="button" class="lang-btn" id="langButton" aria-haspopup="listbox" aria-expanded="false" data-i18n-aria="language"><svg class="globe" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><circle cx="8" cy="8" r="6.3"/><path d="M1.8 8h12.4M8 1.7c1.7 1.8 2.6 3.9 2.6 6.3S9.7 12.5 8 14.3M8 1.7C6.3 3.5 5.4 5.6 5.4 8s.9 4.5 2.6 6.3"/></svg><span id="langCurrent"></span><svg class="chev" viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M2 3.5l3 3 3-3"/></svg></button><ul class="lang-list" id="langList" role="listbox" hidden><li><button type="button" role="option" data-lang="ru">Русский</button></li><li><button type="button" role="option" data-lang="en">English</button></li><li><button type="button" role="option" data-lang="de">Deutsch</button></li><li><button type="button" role="option" data-lang="tr">Türkçe</button></li><li><button type="button" role="option" data-lang="es">Español</button></li><li><button type="button" role="option" data-lang="fr">Français</button></li><li><button type="button" role="option" data-lang="pl">Polski</button></li><li><button type="button" role="option" data-lang="pt_BR">Português</button></li></ul></div><button class="close" id="close" data-i18n-aria="close" data-i18n-title="close"><svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M2 2l10 10M12 2 2 12"/></svg></button></div></header>
    <div class="intro"><h1 data-i18n="h1"></h1><p data-i18n="intro"></p></div>
    <main class="layout"><div><section class="panel"><div class="panel-head"><ol class="steps" id="steps" data-phase="phSelect"><li data-i18n="stepFiles"></li><li data-i18n="stepUpload"></li><li data-i18n="stepDone"></li></ol><span class="sr" id="queueLabel" aria-live="polite"></span></div><div class="content">
      <label class="pick" id="dropzone"><span class="file-icon" aria-hidden="true"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13V3M6 7l4-4 4 4M3 13v2.5A1.5 1.5 0 0 0 4.5 17h11a1.5 1.5 0 0 0 1.5-1.5V13"/></svg></span><strong class="when-empty" data-i18n="dropTitle"></strong><span class="browse when-empty" data-i18n="dropBrowse"></span><span class="when-compact"><b data-i18n="dropAgain"></b> <span data-i18n="dropAgainNote"></span></span><span class="limits"><span data-i18n="limCount"></span><span data-i18n="limSize"></span><span data-i18n="limQuality"></span></span><input id="files" data-i18n-aria="inputAria" type="file" accept="image/gif,image/png,image/jpeg,.gif,.png,.jpg,.jpeg" multiple></label><p class="req"><span data-i18n="needCs2"></span> <a href="${APP_INFO_URL}" target="_blank" rel="noopener noreferrer" data-i18n="addCs2"></a></p>
      <div class="list-heading" id="listHeading" hidden><span data-i18n="queueHeading"></span><span id="fileCount"></span></div><div class="list" id="list"></div>
      <div id="status" role="status" aria-live="polite"></div>
      <div class="alert" id="recovery" role="status" aria-live="polite" hidden><strong id="recoveryTitle"></strong><p id="recoveryText"></p><a id="recoveryLink" class="secondary" target="_blank" rel="noopener noreferrer" hidden></a><button id="recheck" class="secondary" style="margin-top:8px" type="button" data-i18n="recheck"></button></div>
      <p class="account" id="connection"><span class="dot"></span><span id="account"></span></p>
      <button class="primary" id="upload" disabled></button>
      <div class="done-box" id="success" hidden><strong data-i18n="doneTitle"></strong><p data-i18n="doneText"></p><a id="showcases" class="primary" target="_blank" rel="noopener noreferrer" data-i18n="doneButton"></a><a class="text-link" data-promo="success" data-route="/builder" href="https://steamprofile.io/builder" target="_blank" rel="noopener noreferrer" data-i18n="doneNext"></a></div>
    </div></section><div class="notice" data-i18n="notice"></div></div>
    <aside><section class="panel promo"><a class="promo-media" data-promo="sidebar_logo" href="https://steamprofile.io" target="_blank" rel="noopener noreferrer" tabindex="-1" aria-hidden="true"><img class="poster" id="poster" alt=""></a><div class="promo-copy"><div class="promo-brand"><img data-asset="logo" alt="">SteamProfile.io<span class="tag" data-i18n="promoTag"></span></div><h2 data-i18n="promoTitle"></h2><p data-i18n="promoText"></p><a class="secondary" data-promo="sidebar_builder" data-route="/builder" href="https://steamprofile.io/builder" target="_blank" rel="noopener noreferrer" data-i18n="promoButton"></a><a class="text-link" data-promo="sidebar_catalog" data-route="/designs" href="https://steamprofile.io/designs" target="_blank" rel="noopener noreferrer" data-i18n="promoCatalog"></a></div></section></aside></main>
    <footer class="foot"><span>Steam GIF Uploader</span><a data-promo="footer" href="https://steamprofile.io" target="_blank" rel="noopener noreferrer" data-i18n="footerPartner"></a></footer>
  </div></div>`;
  document.body.append(root);
  const $ = id => shadow.getElementById(id);
  let selected = [], account = '', busy = false, selecting = false, objectUrls = [], selectionVersion = 0;
  const fileOrder = new Intl.Collator(undefined,{numeric:true,sensitivity:'base'});
  let bridgeReady = false, connectionState = '', connectingSince = Date.now(), closed = false, uploadRecovery = false;
  let phase = ['phSelect'];
  const setPhase = (key, vars) => { phase = [key, vars]; $('queueLabel').textContent = t(key, vars); $('steps').dataset.phase = key; };
  function applyLang() {
    root.lang = lang.replace('_','-');
    for (const el of shadow.querySelectorAll('[data-i18n]')) el.textContent = t(el.dataset.i18n);
    for (const el of shadow.querySelectorAll('[data-i18n-aria]')) el.setAttribute('aria-label',t(el.dataset.i18nAria));
    for (const el of shadow.querySelectorAll('[data-i18n-title]')) el.title = t(el.dataset.i18nTitle);
    $('queueLabel').textContent = t(...phase); $('upload').textContent = t(busy ? 'uploading' : 'upload'); $('langCurrent').textContent = LANG_NAMES[lang];
    for (const b of shadow.querySelectorAll('[data-lang]')) b.setAttribute('aria-selected',String(b.dataset.lang === lang));
    for (const item of selected) {
      item.meta.textContent = `${item.width} × ${item.height} · ${(item.file.size / 1048576).toFixed(2)} ${t('mb')}`;
      item.remove.setAttribute('aria-label',t('removeAria',{name:item.file.name})); item.meter.setAttribute('aria-label',t('meterAria',{name:item.file.name}));
      item.waitTitle.textContent = t('waitTitle'); item.waitText.textContent = t('waitText');
      if (!item.row.dataset.state) item.stage.textContent = t('ready');
    }
  }
  applyLang();
  const promoURL = (route, placement) => 'https://steamprofile.io' + route + '?utm_source=steam_gif_uploader&utm_medium=extension&utm_campaign=video_showcase&utm_content=' + placement;
  for (const a of shadow.querySelectorAll('[data-promo]')) a.href = promoURL(a.dataset.route || '/',a.dataset.promo);
  const requests = new Map();
  const text = bytes => new TextDecoder().decode(bytes || new Uint8Array());
  const clientAccount = () => {
    const c = window.g_FriendsUIApp?.m_CMInterface;
    try { return c?.BIsConnected() && c.m_bLoggedOn ? c.m_steamid.ConvertTo64BitString() : ''; }
    catch { return ''; }
  };
  const clientName = () => {
    try {
      const self = window.g_FriendsUIApp?.FriendStore?.self;
      const name = self?.persona?.m_strPlayerName ?? self?.display_name ?? self?.m_strPlayerName;
      return typeof name === 'string' ? name.trim().slice(0,64) : '';
    } catch { return ''; }
  };
  const update = () => {
    $('upload').disabled = busy || selecting || !account || !bridgeReady || !navigator.onLine || !selected.length;
    $('langButton').disabled = busy; if (busy) closeLang();
    $('listHeading').hidden = !selected.length;
    $('fileCount').textContent = selected.length + ' / 2';
    for (const button of shadow.querySelectorAll('.remove')) button.disabled = busy;
    $('dropzone').classList.toggle('disabled',busy); $('dropzone').classList.toggle('compact',selected.length > 0);
  };
  function recover(title, message, href, label, recheck = true) {
    $('recovery').hidden = false; $('recoveryTitle').textContent = title; $('recoveryText').textContent = message;
    $('recoveryLink').hidden = !href;
    if (href) { $('recoveryLink').href = href; $('recoveryLink').textContent = label; }
    $('recheck').hidden = !recheck;
  }
  // Each showcase has its own list of published items on the profile.
  function videosURL() {
    const tab = {video:'videos',workshop:'myworkshopfiles',screenshot:'screenshots'}[MODE];
    return (account ? 'https://steamcommunity.com/profiles/' + account + '/' : 'https://steamcommunity.com/my/') + tab + '/';
  }
  function checkConnection() {
    const current = clientAccount();
    const changedAccount = !!account && !!current && current !== account;
    if (current !== account) { account = current; $('success').hidden = true; }
    const state = !navigator.onLine ? 'offline' : current ? 'ready' : Date.now() - connectingSince < 20000 ? 'connecting' : 'login';
    $('connection').dataset.connected = String(state === 'ready' && bridgeReady); $('connection').dataset.state = state;
    $('account').textContent = t(state === 'ready' ? (clientName() ? 'target' : 'targetSelf') : state === 'offline' ? 'accOffline' : state === 'connecting' ? 'accConnecting' : 'accLogin',{name:clientName()}); $('account').title = current ? 'SteamID ' + current : '';
    if (state !== connectionState && !busy && !uploadRecovery) {
      if (state === 'offline') recover(t('recOfflineT'),t('recOfflineX'));
      else if (state === 'login') recover(t('recLoginT'),t('recLoginX'), 'https://steamcommunity.com/login/home/?goto=chat%2F',t('recLoginL'));
      else if (state === 'ready' && bridgeReady) $('recovery').hidden = true;
      connectionState = state;
    }
    if (changedAccount && !busy && !uploadRecovery) recover(t('recAccountT'),t('recAccountX'));
    update();
  }
  const accountTimer = setInterval(checkConnection,1000);
  const reply = event => {
    const m = event.data;
    if (event.source !== window || event.origin !== location.origin) return;
    if (m?.channel === 'sp-video-lang') { const next = normLang(m.lang); if (next && next !== lang) { lang = next; applyLang(); checkConnection(); } return; }
    if (m?.channel !== 'sp-video-response') return;
    const p = requests.get(m.id);
    if (!p) return;
    clearTimeout(p.timer); requests.delete(m.id);
    m.ok ? p.resolve(m) : p.reject(Object.assign(new Error(m.error || 'Расширение не ответило'),{code:m.code}));
  };
  window.addEventListener('message',reply);
  function rpc(op, data, timeout = 30000) {
    return new Promise((resolve,reject) => {
      const id = crypto.randomUUID();
      const timer = setTimeout(() => {requests.delete(id);reject(Object.assign(new Error('Нет ответа расширения'),{code:'EXTENSION_TIMEOUT'}));},timeout);
      requests.set(id,{resolve,reject,timer});
      window.postMessage({channel:'sp-video-request',id,op,...data},location.origin);
    });
  }
  function cleanup() {
    closed = true; selectionVersion++;
    clearInterval(accountTimer); window.removeEventListener('message',reply);
    for (const p of requests.values()) { clearTimeout(p.timer); p.reject(new Error('Загрузчик закрыт')); }
    requests.clear(); objectUrls.forEach(URL.revokeObjectURL); root.remove();
  }
  $('close').onclick = event => { if (event.isTrusted && !busy) cleanup(); };
  function closeLang(focus) { $('langList').hidden = true; $('langButton').setAttribute('aria-expanded','false'); if (focus) $('langButton').focus?.(); }
  function chooseLang(code) {
    closeLang(true);
    const next = normLang(code); if (!next || next === lang) return;
    lang = next; applyLang(); checkConnection();
    rpc('setLang',{lang},5000).catch(() => {});
  }
  $('langButton').onclick = () => {
    const open = $('langList').hidden;
    $('langList').hidden = !open; $('langButton').setAttribute('aria-expanded',String(open));
    if (open) shadow.querySelector?.('[data-lang="' + lang + '"]')?.focus();
  };
  $('langList').onclick = event => { const b = event.target.closest?.('[data-lang]'); if (b) chooseLang(b.dataset.lang); };
  $('langList').onkeydown = event => {
    const list = [...shadow.querySelectorAll('[data-lang]')], i = list.indexOf(shadow.activeElement);
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') { event.preventDefault(); list[(i + (event.key === 'ArrowDown' ? 1 : list.length - 1)) % list.length]?.focus(); }
    else if (event.key === 'Escape') closeLang(true);
  };
  $('langButton').onkeydown = event => { if (event.key === 'Escape') closeLang(); };
  shadow.addEventListener?.('pointerdown', event => { if (!$('langList').hidden && !event.composedPath().includes($('langBox'))) closeLang(); });
  $('langBox').addEventListener?.('focusout', event => { if (!$('langBox').contains(event.relatedTarget)) closeLang(); });
  $('recheck').onclick = () => {
    uploadRecovery = false;
    connectingSince = Date.now(); connectionState = '';
    checkConnection(); if (!bridgeReady) loadAssets();
  };
  async function selectFiles(files) {
    if (busy) return;
    const version = ++selectionVersion; selecting = false;
    uploadRecovery = false;
    selected = []; update(); $('status').textContent = ''; $('list').replaceChildren();
    $('status').classList.remove('error'); $('success').hidden = true; setPhase('phSelect');
    objectUrls.forEach(URL.revokeObjectURL); objectUrls = [];
    if (!files.length) return;
    if (files.length > TARGET.maxFiles || files.some(f => !f.size || f.size > 5242880)) {
      $('status').textContent = t('selLimit'); return;
    }
    // Order decides which file goes first and which numbers the rest get, and a picker
    // hands files over in whatever order it likes. The names carry the intent, so sort by
    // them with digits compared as numbers: 2.gif lands before 10.gif.
    files = [...files].sort((a,b) => fileOrder.compare(a.name,b.name));
    selecting = true; update();
    try {
      for (const file of files) {
        const bytes = new Uint8Array(await file.slice(0,file.size).arrayBuffer());
        if (version !== selectionVersion) return;
        const format = spVideoImageInfo(bytes);
        if (!format) throw new Error(t('notImage',{name:file.name}));
        const {width,height,extension,mime} = format;
        if (!width || !height || width > 16384 || height > 16384 || width * height > 30000000) throw new Error(t('tooBig',{name:file.name}));
        const prepared = spVideoPrepareImageBytes(bytes);
        if (prepared.length > 5242880) throw new Error(t('selLimit'));
        let decodeBytes = extension === 'png' ? prepared : bytes;
        if (extension === 'gif' && bytes[bytes.length - 1] === 0x21) {
          decodeBytes = bytes.slice(); decodeBytes[decodeBytes.length - 1] = 0x3b;
        }
        // Bitmap decoding needs the normal JPEG EOI; restore it only in the validation copy.
        if (extension === 'jpg' && bytes[bytes.length - 2] === 0xff && [0x21,0].includes(bytes[bytes.length - 1])) {
          decodeBytes = bytes.slice(); decodeBytes[decodeBytes.length - 1] = 0xd9;
        } else if (extension === 'jpg' && format.progressive && bytes[bytes.length - 5] === 0xff &&
                   bytes[bytes.length - 4] === 0xfe && bytes[bytes.length - 3] === 0 &&
                   bytes[bytes.length - 2] === 2 && bytes[bytes.length - 1] === 0x21) {
          decodeBytes = bytes.slice(0,-3); decodeBytes.set([0xff,0xd9],decodeBytes.length - 2);
        }
        try { const decoded = await createImageBitmap(new Blob([decodeBytes],{type:mime})); decoded.close(); }
        catch { throw new Error(t('notImage',{name:file.name})); }
        if (version !== selectionVersion) return;
        const row = document.createElement('div'); row.className = 'file';
        const image = document.createElement('img'); image.alt = ''; image.src = URL.createObjectURL(new Blob([prepared],{type:mime})); objectUrls.push(image.src);
        const info = document.createElement('div'), name = document.createElement('div'), stage = document.createElement('div');
        const meta = document.createElement('div'), meter = document.createElement('progress'), remove = document.createElement('button');
        const wait = document.createElement('div'), waitCopy = document.createElement('div'), waitTitle = document.createElement('strong'), waitText = document.createElement('span');
        wait.className = 'steam-wait'; wait.hidden = true; wait.setAttribute('role','status'); wait.setAttribute('aria-atomic','true');
        waitTitle.textContent = t('waitTitle'); waitText.textContent = t('waitText'); waitCopy.append(waitTitle,waitText); wait.append(waitCopy);
        name.className = 'name'; name.textContent = file.name; name.title = file.name;
        meta.className = 'meta'; meta.textContent = `${width} × ${height} · ${(file.size / 1048576).toFixed(2)} ${t('mb')}`;
        stage.className = 'stage'; stage.textContent = t('ready');
        meter.max = 6; meter.value = 0; meter.setAttribute('aria-label',t('meterAria',{name:file.name}));
        remove.className = 'remove'; remove.textContent = '×'; remove.setAttribute('aria-label',t('removeAria',{name:file.name}));
        remove.onclick = () => { if (!busy) selectFiles(selected.filter(item => item.file !== file).map(item => item.file)); };
        info.append(name,meta,stage,wait,meter); row.append(image,info,remove); $('list').append(row);
        selected.push({file,width,height,extension,stage,meter,row,meta,remove,wait,waitTitle,waitText});
      }
    } catch (error) {
      if (version !== selectionVersion) return;
      selected = []; $('list').replaceChildren(); objectUrls.forEach(URL.revokeObjectURL); objectUrls = [];
      $('status').textContent = error.message; $('status').classList.add('error');
    } finally {
      if (version === selectionVersion) { selecting = false; update(); }
    }
  }
  $('files').onchange = () => {
    const files = [...$('files').files]; $('files').value = '';
    selectFiles(files);
  };
  $('dropzone').ondragover = event => {event.preventDefault(); if (!busy) $('dropzone').classList.add('drag');};
  $('dropzone').ondragleave = () => $('dropzone').classList.remove('drag');
  $('dropzone').ondrop = event => {event.preventDefault(); $('dropzone').classList.remove('drag'); if (!busy) selectFiles([...event.dataTransfer.files]);};
  function setStage(item, message, step) {
    item.stage.textContent = message; item.meter.value = step; item.row.dataset.state = 'active';
  }
  async function waitForSteam(item, request) {
    const timer = setTimeout(() => { if (!closed && busy) item.wait.hidden = false; },5000);
    try { return await request(); }
    finally { clearTimeout(timer); item.wait.hidden = true; }
  }
  const requireSuccess = (r,label) => {
    if (r.result !== 1) throw new Error(label + ': Steam вернул код ' + r.result);
    return r.fields;
  };
  function link(stage, id, label) {
    const a = document.createElement('a'); a.href = 'https://steamcommunity.com/sharedfiles/filedetails/?id=' + id;
    a.target = '_blank'; a.rel = 'noopener noreferrer'; a.textContent = t(label) + ' · ' + id;
    stage.replaceChildren(a);
    if (label === 'lnDone' || label === 'lnExisting') {
      const item = selected.find(item => item.stage === stage);
      item.meter.value = 6; item.row.dataset.state = 'done';
    }
  }
  async function verifyPublicShowcaseFile(id, expected, size) {
    try {
      const response = await fetch('https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/', {
        method:'POST',
        body:new URLSearchParams({itemcount:'1','publishedfileids[0]':id}),
        credentials:'omit',
        redirect:'error',
        signal:AbortSignal.timeout(8000)
      });
      if (!response.ok) return false;
      const data = await response.json();
      const entry = data?.response?.publishedfiledetails?.[0];
      if (entry?.result !== 1 || entry.publishedfileid !== id || entry.creator !== expected ||
          entry.creator_app_id !== CLOUD_APP || entry.consumer_app_id !== TARGET.app) return false;
      const expectedSize = String(size);
      const hasMatchingFile = String(entry.file_size) === expectedSize &&
        typeof entry.file_url === 'string' && entry.file_url.startsWith('https://');
      const hasMatchingPreview = MODE === 'screenshot' && String(entry.preview_file_size) === expectedSize &&
        typeof entry.preview_url === 'string' && entry.preview_url.startsWith('https://');
      return hasMatchingFile || hasMatchingPreview;
    } catch { return false; }
  }
  async function verifyPublication(cm,item,expected,size,id,label) {
    item.publishedId = id; item.publicationPending = true;
    link(item.stage,id,'lnUploaded');
    item.stage.append(t('verifying')); item.meter.value = 5;
    const details = requireSuccess(await waitForSteam(item,() => cm.call('PublishedFile.GetDetails#1',[[1,1,id]])),'Проверка публикации');
    const record = cm.decode(details[1]?.[0] || new Uint8Array());
    if (record[1]?.[0] === 9n)
      throw Object.assign(new Error('Steam не нашёл публикацию.'),{code:'VERIFY_NOT_FOUND'});
    const accountMatches = clientAccount() === expected;
    const ownerMatches = record[3]?.[0]?.toString() === expected;
    const result = record[1]?.[0];
    const fileSize = record[8]?.[0];
    const previewSize = record[9]?.[0];
    const actualSize = MODE === 'workshop' ? fileSize : previewSize;
    const canCheckPublic = MODE !== 'video' && accountMatches && ownerMatches && result === 1n &&
      (actualSize == null || actualSize === 0n);
    const sizeMatches = actualSize === BigInt(size) ||
      (canCheckPublic && await verifyPublicShowcaseFile(id, expected, size));
    if (clientAccount() !== expected || result !== 1n || !ownerMatches || !sizeMatches) {
      throw Object.assign(new Error('Steam не подтвердил публикацию. Проверьте по ссылке; повторная загрузка не нужна.'), {
        code:'VERIFY_METADATA_MISMATCH',
        verification:[
          'result:' + (typeof result === 'bigint' ? result : '?'),
          'account:' + (clientAccount() === expected ? 'ok' : 'mismatch'),
          'owner:' + (ownerMatches ? 'ok' : record[3]?.[0] == null ? 'missing' : 'mismatch'),
          'fileBytes:' + (typeof fileSize === 'bigint' ? fileSize : '?'),
          'previewBytes:' + (typeof previewSize === 'bigint' ? previewSize : '?'),
          'expectedBytes:' + size
        ].join(' · ')
      });
    }
    item.publicationPending = false;
    link(item.stage,id,label);
  }
  async function uploadOne(cm, item, expected) {
    const {file,stage} = item;
    const assertAccount = () => { if (clientAccount() !== expected) throw new Error('Аккаунт Steam изменился. Загрузка остановлена.'); };
    item.publicationPending = false; item.publishedId = ''; item.storageHost = '';
    assertAccount(); setStage(item,t('stCheck'),0);
    const bytes = spVideoPrepareImageBytes(new Uint8Array(await file.arrayBuffer()));
    const sha = [...new Uint8Array(await crypto.subtle.digest('SHA-1',bytes))].map(v => v.toString(16).padStart(2,'0')).join('');
    // The journal keys publications by file content, so the same picture used in two
    // showcases needs two keys; video keeps the bare digest to match existing records.
    const key = MODE === 'video' ? sha
      : [...new Uint8Array(await crypto.subtle.digest('SHA-1',new TextEncoder().encode(MODE + ':' + CLOUD_APP + ':' + TARGET.app + ':' + sha)))]
        .map(v => v.toString(16).padStart(2,'0')).join('');
    const journal = {account:expected,sha:key};
    const previous = (await rpc('journalGet',journal)).record;
    if (previous?.id) {
      // Workshop and screenshot entries can only be rechecked. Video can replace
      // old completed entries with two explicit FileNotFound replies.
      for (let check = 0; check < 2; check++) {
        try { await verifyPublication(cm,item,expected,bytes.length,previous.id,'lnExisting'); return; }
        catch (error) {
          if (MODE !== 'video' || error.code !== 'VERIFY_NOT_FOUND' || previous.state !== 'done' ||
              !Number.isFinite(previous.at) || Date.now() - previous.at < 60000) throw error;
        }
      }
      assertAccount();
      await rpc('journalForgetMissing',{...journal,publishedId:previous.id});
      item.publicationPending = false; item.publishedId = '';
    } else if (previous) { item.publicationPending = true; throw new Error('Результат предыдущей публикации неизвестен.'); }
    setStage(item,t('stPrepare'),1);
    let binary = '';
    for (let i = 0; i < bytes.length; i += 16384) binary += String.fromCharCode(...bytes.subarray(i,i+16384));
    const base64 = btoa(binary);
    let filename;
    for (let attempt = 0; attempt < 2; attempt++) {
      assertAccount();
      const allocation = await waitForSteam(item,() => cm.preparePreview(bytes.length,sha,item.extension,CLOUD_APP));
      filename = allocation.filename;
      item.storageHost = spVideoCloudSafeHost(allocation.host);
      try {
        const path = text(allocation.fields[4]?.[0]);
        if (!path.startsWith('/') || path.startsWith('//')) throw new Error('Некорректный путь Steam Cloud');
        const headers = (allocation.fields[6] || []).map(b => cm.decode(b)).map(h => [text(h[1]?.[0]),text(h[2]?.[0])])
          .filter(([name]) => !['content-length','host'].includes(name.toLowerCase()));
        setStage(item,t(attempt ? 'stRetry' : 'stTransfer'),2);
        assertAccount();
        await waitForSteam(item,() => rpc('put',{url:'https://' + allocation.host + path,headers,base64},205000));
        break;
      } catch (error) {
        await waitForSteam(item,() => cm.cancelPreview(filename,sha,CLOUD_APP));
        const retryable = ['CLOUD_NETWORK','CLOUD_TIMEOUT'].includes(error.code) || /^CLOUD_HTTP_(403|408|429|5\d\d)$/.test(error.code || '');
        if (attempt || !retryable || !navigator.onLine || clientAccount() !== expected) throw error;
      }
    }
    assertAccount(); setStage(item,t('stCommit'),3);
    const commit = requireSuccess(await waitForSteam(item,() => cm.call('Cloud.CommitHTTPUpload#1',[
      [1,0,1],[2,0,CLOUD_APP],[3,2,sha],[4,2,filename]
    ])),'Подтверждение файла');
    if (commit[1]?.[0] !== 1n) throw new Error('Steam не подтвердил файл');
    const attempt = {...journal,claimId:crypto.randomUUID()};
    const claim = await rpc('journalClaim',attempt);
    if (!claim.claimed) {
      if (claim.record?.id) { await verifyPublication(cm,item,expected,bytes.length,claim.record.id,'lnExisting'); return; }
      item.publicationPending = true;
      throw new Error('Этот файл уже публикуется. Проверьте раздел «Видео».');
    }
    item.publicationPending = true;
    const releaseClaim = async () => { await rpc('journalRelease',attempt); item.publicationPending = false; };
    try { assertAccount(); } catch (error) { await releaseClaim(); throw error; }
    setStage(item,t('stPublish'),4);
    // Steam shows the title under a showcase, so the first file keeps the invisible
    // character and stays captionless. The rest are numbered: with five identical empty
    // titles there is no way to tell the strips apart when filling the showcase slots.
    const position = selected.indexOf(item) + 1;
    const title = position > 1 ? String(position) : '\u3164';
    let published;
    // Do not retry publication automatically: a timeout can still create a real record.
    try { published = await waitForSteam(item,() => cm.send(7311,[
      [1,0,CLOUD_APP],[2,2,MODE === 'video' ? '' : filename],[3,2,filename],[4,0,TARGET.app],
      [5,2,title],
      [6,2,''],[9,0,TARGET.workshopFile],[10,0,0],
      [11,0,TARGET.fileType],[12,2,''],[13,0,0],[14,2,''],[15,2,'']
    ])); } catch (error) {
      if (error.notSent === true) await releaseClaim();
      throw error;
    }
    const result = Number(published.fields[1]?.[0] || 0n);
    const id = published.fields[2]?.[0]?.toString();
    // Only explicit rejection with no ID can unlock a manual retry; timeout/failure stays uncertain.
    if (published.message === 7312 && [8,10,12,15,24,25,40,84].includes(result) && (!id || id === '0')) await releaseClaim();
    if (published.message !== 7312 || result !== 1 || !/^[1-9]\d{4,19}$/.test(id || '')) throw new Error('Публикация: код Steam ' + result + '.');
    item.publishedId = id;
    await rpc('journalComplete',{...attempt,publishedId:id});
    // A showcase sizes the picture from the item's stored dimensions, and the publish
    // message carries none. Overriding them afterwards is what keeps a screenshot full
    // width instead of centred with empty margins; cosmetic, so a failure is not fatal.
    if (TARGET.dims) {
      try { await cm.call('PublishedFile.Update#1',[[1,0,TARGET.app],[2,1,id],[15,0,TARGET.dims[0]],[16,0,TARGET.dims[1]]]); }
      catch { /* The item is published; only its fit is off. */ }
    }
    await verifyPublication(cm,item,expected,bytes.length,id,'lnDone');
  }
  $('upload').onclick = async event => {
    if (!event.isTrusted || busy || selecting) return;
    checkConnection();
    if (!account || !bridgeReady || !navigator.onLine || !selected.length) return;
    busy = true; update(); $('files').disabled = true; $('close').disabled = true;
    $('recovery').hidden = true; $('recheck').disabled = true;
    $('success').hidden = true; $('status').textContent = ''; $('status').classList.remove('error'); $('upload').textContent = t('uploading');
    const expected = account, startedAt = Date.now(); let cm, currentItem;
    try {
      cm = window.SteamProfileConnectVideo(expected);
      for (let i = 0; i < selected.length; i++) {
        currentItem = selected[i]; setPhase('phUpload',{i:i + 1,n:selected.length});
        await uploadOne(cm,currentItem,expected);
      }
      setPhase('phDone'); $('success').hidden = false;
      $('showcases').href = 'https://steamcommunity.com/profiles/' + expected + '/edit/showcases';
    } catch (error) {
      uploadRecovery = true;
      setPhase('phStopped');
      // Only fixed codes/timings and validated hostnames; never signed URLs or credentials.
      const knownCodes = ['CM_TIMEOUT','CM_DISCONNECTED','CM_SOCKET_CHANGED','CM_RESPONSE_INVALID','CM_STORAGE_UNSUPPORTED','CLOUD_NETWORK','CLOUD_TIMEOUT','CLOUD_PERMISSION','CLOUD_REQUEST_UNSUPPORTED','EXTENSION_TIMEOUT','EXTENSION_UNAVAILABLE','BRIDGE_BUSY','VERIFY_NOT_FOUND','VERIFY_METADATA_MISMATCH'];
      const http = /Steam Cloud: HTTP (\d{3})\b/.exec(error.message || '');
      const result = /код (?:Steam )?(\d+)\b/.exec(error.message || '') || /Steam вернул код (\d+)\b/.exec(error.message || '');
      const code = knownCodes.includes(error.code) ? error.code : http ? 'CLOUD_HTTP_' + http[1] : result ? 'STEAM_' + result[1] : /Steam Cloud/.test(error.message || '') ? 'CLOUD_TRANSFER_FAILED' : 'UPLOAD_FAILED';
      const phase = ['CHECK','PREPARE','TRANSFER','COMMIT','PUBLISH','VERIFY','DONE'][currentItem?.meter.value ?? 0] || 'CHECK';
      $('status').textContent = `5.3.5 · ${MODE} · ${Math.max(0,selected.indexOf(currentItem) + 1)}/${selected.length} · ${phase} · ${code} · ${Date.now() - startedAt}ms · parse:${Number(cm?.parseErrors) || 0}`;
      const storageHost = spVideoCloudSafeHost(error.storageHost || currentItem?.storageHost);
      const storageReason = ['URL','DESTINATION','HEADERS','SIGNATURE','HTTPS'].includes(error.storageReason) ? error.storageReason : '';
      if (storageHost) $('status').textContent += ' · ' + storageHost;
      if (storageReason) $('status').textContent += ' · ' + storageReason;
      if (code === 'VERIFY_METADATA_MISMATCH') $('status').textContent += ' · ' + error.verification;
      if (currentItem) { currentItem.row.dataset.state = 'error'; currentItem.stage.textContent = currentItem.publishedId ? t('stUnverified') : t('stStopped'); }
      if (currentItem?.publicationPending) recover(t('recPendingT'), t('recPendingX'), currentItem.publishedId ? 'https://steamcommunity.com/sharedfiles/filedetails/?id=' + currentItem.publishedId : videosURL(), currentItem.publishedId ? t('openPublication') : t('openVideos'), false);
      else if (error.code === 'BRIDGE_BUSY') recover(t('recBusyT'),t('recBusyX'));
      else if (error.code === 'CM_STORAGE_UNSUPPORTED') recover(t('recStorageT'),t('recStorageX'));
      else if (['CLOUD_NETWORK','CLOUD_TIMEOUT','CLOUD_PERMISSION'].includes(error.code) || http) recover(t('recCloudT'),t('recCloudX'));
      else if (!navigator.onLine || !clientAccount() || clientAccount() !== expected || /connection|account|Аккаунт|timeout/i.test(error.message)) recover(t('recConnT'),t('recConnX'),'https://steamcommunity.com/chat/',t('openChat'));
      else if (/расширени/i.test(error.message)) recover(t('recExtT'),t('recExtX'));
      else if (/код (Steam )?(15|24)\b/.test(error.message)) recover(t('recRejectT'),t(MODE === 'video' ? 'recRejectX' : 'recFailX'),APP_INFO_URL,t('addCs2'));
      else recover(t('recFailT'),t('recFailX'));
    }
    finally { cm?.dispose(); busy = false; $('files').disabled = false; $('recheck').disabled = false; $('close').disabled = false; $('upload').textContent = t('upload'); update(); }
  };
  async function loadAssets() {
    try {
      const assets = await rpc('assets',{},8000);
      if (closed) return;
      for (const img of shadow.querySelectorAll('[data-asset=logo]')) img.src = assets.logo;
      $('poster').src = assets.poster; $('poster').hidden = false; bridgeReady = true;
      const next = normLang(assets.lang); if (next && next !== lang) { lang = next; applyLang(); }
      connectionState = ''; checkConnection();
    } catch {
      if (closed) return;
      bridgeReady = false; $('poster').hidden = true; update();
      recover(t('recBridgeT'),t('recBridgeX'));
    }
  }
  checkConnection(); loadAssets();
})();
