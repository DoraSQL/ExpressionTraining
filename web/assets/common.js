/* 全站共用的小工具：消毒文字、呼叫 API、讀寫練習紀錄、標示目前模式。 */
(function () {
  "use strict";

  var RECORD_KEY = "et.records.v1";
  var MAX_RECORDS = 200;
  var metaPromise = null;

  /** 把使用者或 AI 給的文字變成安全的 HTML（< > & " ' 都換掉）。 */
  function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  /** 字數：空白和換行不算，標點算（跟後端 count_chars 一樣）。 */
  function countChars(text) {
    return Array.from(String(text || "").replace(/\s/g, "")).length;
  }

  async function api(path, body) {
    var options = body === undefined ? {} : {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    };
    var response;
    try {
      response = await fetch(path, options);
    } catch (e) {
      throw new Error("連不上伺服器，請確認網路後再試一次。");
    }
    var data = null;
    try { data = await response.json(); } catch (e) { /* 不是 JSON 就當沒有內容 */ }
    if (!response.ok) {
      var detail = data && data.detail;
      if (Array.isArray(detail)) detail = "輸入的內容不符合格式，請檢查後再送出。";
      throw new Error(detail || "伺服器暫時出了點問題，請稍後再試。");
    }
    return data;
  }

  function meta() {
    if (!metaPromise) metaPromise = api("/api/meta");
    return metaPromise;
  }

  /* 練習紀錄只存在這台電腦的瀏覽器裡；讀寫失敗（例如無痕模式）時安靜略過。 */
  var records = {
    all: function () {
      try {
        var list = JSON.parse(localStorage.getItem(RECORD_KEY) || "[]");
        return Array.isArray(list) ? list : [];
      } catch (e) { return []; }
    },
    add: function (entry) {
      var list = records.all();
      entry.at = new Date().toISOString();
      list.unshift(entry);
      try { localStorage.setItem(RECORD_KEY, JSON.stringify(list.slice(0, MAX_RECORDS))); } catch (e) { /* 存不了就算了 */ }
      return entry;
    },
    clear: function () {
      try { localStorage.removeItem(RECORD_KEY); } catch (e) { /* 忽略 */ }
    },
    best: function (type, id) {
      var best = null;
      records.all().forEach(function (r) {
        if (r.type === type && r.id === id && typeof r.score === "number" && (best === null || r.score > best)) best = r.score;
      });
      return best;
    }
  };

  /** 在頁尾寫出目前是 AI 批改還是示範模式。 */
  function showMode(info) {
    var el = document.querySelector("[data-mode]");
    if (!el) return;
    var ai = info && info.mode === "ai";
    el.classList.toggle("ai", ai);
    el.textContent = ai ? "AI 批改中" : "示範模式：給參考講法，不打分數";
  }

  function showNotice(el, message) {
    if (!el) return;
    el.textContent = message || "";
    el.hidden = !message;
  }

  window.ET = { esc: esc, countChars: countChars, api: api, meta: meta, records: records, showMode: showMode, showNotice: showNotice };
})();
