(function () {
  if (window.__steamGifUploaderPageActions) return;
  window.__steamGifUploaderPageActions = true;

  function formatMessage(template, values) {
    return String(template || "").replace(/\{(\w+)\}/g, (_, key) => values[key] ?? "");
  }

  function getErrorMessage(messages, key, fallback, values = {}) {
    return formatMessage(messages?.[key] || fallback, values);
  }

  function callPageFunction(name, messages) {
    if (typeof window[name] !== "function") {
      throw new Error(getErrorMessage(
        messages,
        "pageFunctionUnavailable",
        "{name} is not available on this Steam page",
        { name }
      ));
    }

    window[name]();
  }



  function setElementValue(selector, value, name) {
    let elements = Array.from(document.querySelectorAll(selector));
    let created = false;
    if (!elements.length && name) {
      const form = document.querySelector("#SubmitItemForm")
        || document.querySelector("form[name='SubmitItemForm']")
        || document.querySelector("form[action*='sharedfiles']")
        || document.querySelector("form");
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
    for (const el of elements) {
      try {
        el.value = String(value);
        el.setAttribute("value", String(value));
        el.dispatchEvent(new Event("input", { bubbles: true }));
        el.dispatchEvent(new Event("change", { bubbles: true }));
      } catch (_) {}
    }
    return { count: elements.length, created, value: elements[0]?.value || "" };
  }

  function applyWorkshopFields() {
    const jq = window.$J || window.jQuery || null;
    let jqOk = false;
    try {
      if (jq) {
        jq('[name=consumer_app_id]').val(480);
        jq('[name=file_type]').val(0);
        jq('[name=visibility]').val(0);
        jqOk = true;
      }
    } catch (_) {}

    const counts = {
      consumerAppId: setElementValue('[name=consumer_app_id], #consumer_app_id, [name=ConsumerAppID], #ConsumerAppID', 480, 'consumer_app_id'),
      fileType: setElementValue('[name=file_type], #file_type', 0, 'file_type'),
      visibility: setElementValue('[name=visibility], #visibility', 0, 'visibility')
    };

    return {
      jqOk,
      counts,
      values: {
        consumer_app_id: (document.querySelector('[name=consumer_app_id], #consumer_app_id, [name=ConsumerAppID], #ConsumerAppID, [name=appid], #appid') || {}).value || "",
        file_type: (document.querySelector('[name=file_type], #file_type') || {}).value || "",
        visibility: (document.querySelector('[name=visibility], #visibility') || {}).value || ""
      }
    };
  }

  window.addEventListener("message", event => {
    if (event.source !== window) return;

    const data = event.data || {};
    if (data.source !== "steam-gif-uploader") return;

    if (data.type === "workshopPageAction") {
      try {
        const result = data.action === "applyWorkshopFields" ? applyWorkshopFields() : { skipped: true, action: data.action || "" };
        window.postMessage({
          source: "steam-gif-uploader-page",
          type: "workshopPageActionResult",
          id: data.id,
          ok: true,
          result
        }, window.location.origin);
      } catch (error) {
        window.postMessage({
          source: "steam-gif-uploader-page",
          type: "workshopPageActionResult",
          id: data.id,
          ok: false,
          error: error && error.message ? error.message : String(error)
        }, window.location.origin);
      }
      return;
    }

    if (data.type !== "guidePageAction") return;

    try {
      const messages = data.errorMessages || {};

      if (data.action === "submitGuide") {
        callPageFunction("SubmitGuide", messages);
      } else if (data.action === "addSection") {
        callPageFunction("AddNewSubSection", messages);
      } else if (data.action === "publishGuide") {
        callPageFunction("PublishGuide", messages);
      } else if (data.action === "openPreview" && data.href) {
        window.location.assign(data.href);
      } else {
        throw new Error(getErrorMessage(
          messages,
          "unknownGuideAction",
          "Unknown guide action: {action}",
          { action: data.action || messages.emptyGuideAction || "empty" }
        ));
      }

      window.postMessage({
        source: "steam-gif-uploader-page",
        type: "guidePageActionResult",
        id: data.id,
        ok: true
      }, window.location.origin);
    } catch (error) {
      window.postMessage({
        source: "steam-gif-uploader-page",
        type: "guidePageActionResult",
        id: data.id,
        ok: false,
        error: error && error.message ? error.message : String(error)
      }, window.location.origin);
    }
  });
})();
