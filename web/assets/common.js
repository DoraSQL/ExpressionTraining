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
    aiMode = !!ai;
    el.classList.toggle("ai", ai);
    el.textContent = ai ? "AI 批改中" : "示範模式：給參考講法，不打分數";
  }

  /**
   * 每次收到批改結果就呼叫：頁尾標籤要跟「這一次」的結果一致。
   * 頁面載入時只知道伺服器有沒有金鑰，AI 臨時失敗、退回示範內容時，標籤也要跟著變。
   */
  function reportMode(result) {
    var el = document.querySelector("[data-mode]");
    if (!el || !result) return;
    if (result.mode === "ai") {
      showMode({ mode: "ai" });
    } else if (result.ai_failed) {
      el.classList.remove("ai");
      el.textContent = "示範模式：AI 暫時休息中，不打分數";
    }
  }

  function showNotice(el, message) {
    if (!el) return;
    el.classList.remove("wait");
    delete el.dataset.wait;
    el.textContent = message || "";
    el.hidden = !message;
  }

  /** AI 沒有回應時顯示的說明（四個練習頁共用，改文案只要改這裡）。 */
  var AI_DOWN_TITLE = "AI 教練今天講評太多，不小心「燒聲」了 🗣️";
  var AI_DOWN_TEXT = "讓它先去喝杯澎大海休息一下！系統已自動切換為「示範模式」，先看看標準解析也能練功喔。";

  /** 示範模式說明：AI 失敗時顯示上面那段；一般示範模式顯示各頁自己的說明。 */
  function setDemoNote(el, aiFailed, demoText) {
    if (!el) return;
    el.textContent = "";
    if (aiFailed) {
      var title = document.createElement("strong");
      title.textContent = AI_DOWN_TITLE;
      el.appendChild(title);
      el.appendChild(document.createTextNode(AI_DOWN_TEXT));
    } else {
      el.textContent = demoText;
    }
  }

  var aiMode = false;
  var waitTimer = null;

  var waitSaved = [];

  /**
   * 送出後開始等待：按鈕改字；AI 模式再顯示「已等待幾秒」，免得網路慢時以為網站當掉。
   * button 可以是一個按鈕或一串按鈕；verb 是動作名稱（預設「批改」，換題用「出題」）。
   */
  function startWait(button, notice, demoLabel, verb) {
    stopWait(notice);
    verb = verb || "批改";
    waitSaved = [].concat(button).map(function (b) { return { el: b, label: b.textContent }; });
    waitSaved.forEach(function (item) { item.el.textContent = aiMode ? "AI " + verb + "中⋯⋯" : demoLabel; });
    if (!aiMode || !notice) return;
    var started = Date.now();
    function tick() {
      var seconds = Math.floor((Date.now() - started) / 1000);
      notice.classList.add("wait");
      notice.dataset.wait = "1";
      notice.textContent = "AI " + verb + "中，通常需要 10～30 秒，請耐心等候（已等待 " + seconds + " 秒）⋯⋯";
      notice.hidden = false;
    }
    tick();
    waitTimer = setInterval(tick, 1000);
  }

  /** 結束等待：停掉計時，並收起等待訊息（不會蓋掉錯誤訊息）。 */
  function stopWait(notice) {
    if (waitTimer) { clearInterval(waitTimer); waitTimer = null; }
    waitSaved.forEach(function (item) { item.el.textContent = item.label; });
    waitSaved = [];
    if (notice && notice.dataset.wait === "1") showNotice(notice, "");
  }

  window.ET = { esc: esc, countChars: countChars, api: api, meta: meta, records: records, showMode: showMode, reportMode: reportMode, showNotice: showNotice, setDemoNote: setDemoNote, startWait: startWait, stopWait: stopWait };
})();
