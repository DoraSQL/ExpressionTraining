"""
app.py - 《表達能力特訓 Agent》互動主程式
由 mia貓 專為 美女貓貓 打造 🐾✨
"""

import os
import json
import streamlit as st
from dotenv import load_dotenv

# 引入自訂題庫與提示詞
from prompts import (
    LEVELS,
    EQ_EVAL_PROMPT,
    EQ_MULTI_ROUND_PROMPT,
    SUMMARY_GEN_PROMPT,
    SUMMARY_EVAL_PROMPT,
    OFFLINE_STORIES
)

# 載入環境變數（若有 .env 檔）
load_dotenv()

# ==============================================================================
# 🛡️ 前端 React 18 DOM Reconciliation 守護補丁（防止翻譯外掛引發 removeChild 崩潰）
# ==============================================================================
def ensure_frontend_dom_patch():
    """
    🛡️ 自動檢測並為 Streamlit static/index.html 注入 React 18 DOM 猴子補丁與繁體中文 notranslate 標記
    徹底阻斷瀏覽器外掛（如 Google Translate / Edge 翻譯）篡改 DOM 引發的 removeChild / insertBefore 崩潰。
    """
    try:
        import streamlit, os
        static_dir = os.path.join(os.path.dirname(streamlit.__file__), 'static')
        index_path = os.path.join(static_dir, 'index.html')
        if os.path.exists(index_path) and os.access(index_path, os.W_OK):
            with open(index_path, 'r', encoding='utf-8') as f:
                content = f.read()
            if 'Monkey-patch Node.prototype.removeChild' not in content:
                patch_script = """
    <meta name="google" content="notranslate" />
    <script>
      window.prerenderReady = false;
      // 🛡️ Monkey-patch Node.prototype.removeChild and insertBefore to protect React 18 against DOM manipulation crashes (Google Translate / extensions)
      (function() {
        const origRemoveChild = Node.prototype.removeChild;
        Node.prototype.removeChild = function(child) {
          if (child.parentNode !== this) {
            if (child.parentNode) {
              try { return child.parentNode.removeChild(child); } catch(e) {}
            }
            return child;
          }
          return origRemoveChild.apply(this, arguments);
        };
        const origInsertBefore = Node.prototype.insertBefore;
        Node.prototype.insertBefore = function(newNode, refNode) {
          if (refNode && refNode.parentNode !== this) {
            if (refNode.parentNode) {
              try { return refNode.parentNode.insertBefore(newNode, refNode); } catch(e) {}
            }
            return newNode;
          }
          return origInsertBefore.apply(this, arguments);
        };
      })();
    </script>
"""
                content = content.replace('<html lang="en">', '<html lang="zh-Hant" translate="no" class="notranslate">')
                content = content.replace('window.prerenderReady = false', '')
                content = content.replace('<title>Streamlit</title>', '<title>Streamlit</title>\n' + patch_script)
                with open(index_path, 'w', encoding='utf-8') as f:
                    f.write(content)
    except Exception:
        pass

ensure_frontend_dom_patch()

# ==============================================================================
# 🎨 頁面外觀設定與可愛清新風格 CSS
# ==============================================================================
st.set_page_config(
    page_title="表達能力特訓 Agent 🐾",
    page_icon="🐾",
    layout="wide",
    initial_sidebar_state="auto"
)

st.markdown("""
<style>
    /* ========================================================================= */
    /* 🧸 Clay.com 溫暖手作黏土設計系統（Claymorphism Design System） */
    /* 核心哲學：奶油米白畫布、24px 糖果大圓角卡片、44px 曜石炭黑按鈕、精準對比 */
    /* ========================================================================= */
    :root {
        --app-bg: #fffaf0;        /* 奶油暖紙畫布 {colors.canvas} */
        --surface-soft: #faf5e8; /* 淺奶油底襯 {colors.surface-soft} */
        --surface-card: #f5f0e0; /* 奶油卡片底色 {colors.surface-card} */
        --surface-strong: #ebe6d6;
        --ink: #0a0a0a;          /* 曜石深黑文字 {colors.ink} */
        --body: #3a3a3a;         /* 內文深灰 {colors.body} */
        --muted: #6a6a6a;        /* 次要文字 {colors.muted} */
        --hairline: #e5e5e5;     /* 1px 邊框 {colors.hairline} */

        /* 🍬 飽和單色糖果卡片（Clay 標誌性 6 色） */
        --brand-peach: #ffb084;   /* 蜜桃暖橘 -> NPC 出招卡 */
        --brand-ochre: #e8b94a;   /* 芥末赭黃 -> 通關錦囊 & 保命三大心法 */
        --brand-teal: #1a3a3a;    /* 品牌深墨綠 -> 裁判評鑑成績單（配白字） */
        --brand-pink: #ff4d8b;    /* 熱粉紅 -> 魔法變身示範 & 神總結 */
        --brand-lavender: #b8a4ed;/* 薰衣草紫 -> 美女貓貓對話卡 */
        --brand-mint: #a4d4c5;    /* 薄荷綠 -> 通關與徽章卡 */

        /* 🔘 44px 頂級黑色主操作按鈕 */
        --btn-primary-bg: #0a0a0a;
        --btn-primary-hover: #1f1f1f;
        --btn-primary-text: #ffffff;
        --btn-secondary-bg: #fffaf0;
        --btn-secondary-border: #e5e5e5;
        --btn-secondary-text: #0a0a0a;

        /* 圓角規模 */
        --radius-md: 12px;
        --radius-lg: 16px;
        --radius-xl: 24px;
        --radius-pill: 9999px;
    }

    /* 頁面畫布背景與全域字型 */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: var(--app-bg) !important;
        color: var(--ink) !important;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif !important;
    }

    /* 側邊欄背景 */
    [data-testid="stSidebar"] {
        background-color: var(--surface-soft) !important;
        border-right: 1.5px solid var(--surface-strong) !important;
    }

    /* 標題系統 */
    .main-title {
        font-size: 2.25rem;
        font-weight: 800;
        color: var(--ink);
        letter-spacing: -1px;
        margin-bottom: 0.35rem;
        line-height: 1.15;
    }
    .sub-title {
        font-size: 0.96rem;
        font-weight: 600;
        color: var(--ink);
        background: var(--surface-soft);
        border: 1.5px solid var(--surface-strong);
        border-left: 5px solid var(--brand-peach);
        padding: 8px 18px;
        border-radius: var(--radius-pill);
        margin-bottom: 1.3rem;
        display: inline-block;
        line-height: 1.5;
    }

    /* 🍬 Clay 飽和糖果大圓角卡片系統（24px 圓角 + 觸感溫暖陰影） */
    .stCard {
        background-color: #ffffff;
        color: var(--ink);
        border-radius: var(--radius-xl);
        padding: 1.4rem 1.6rem;
        border: 1.5px solid var(--surface-strong);
        box-shadow: 0 4px 16px rgba(10, 10, 10, 0.03);
        margin-bottom: 1.1rem;
        word-break: break-word;
    }

    /* 🍑 蜜桃暖橘卡片：NPC 出招 */
    .npc-box {
        background-color: var(--brand-peach);
        color: var(--ink);
        border-radius: var(--radius-xl);
        padding: 1.3rem 1.5rem;
        margin: 0.9rem 0;
        border: none;
        box-shadow: 0 6px 20px rgba(255, 176, 132, 0.35);
        word-break: break-word;
    }
    .npc-box b, .npc-box div {
        color: var(--ink) !important;
    }

    /* 🪻 薰衣草紫卡片：美女貓貓對話氣泡 */
    .user-box {
        background-color: var(--brand-lavender);
        color: var(--ink);
        border-radius: 20px;
        padding: 1.1rem 1.4rem;
        margin: 0.8rem 0;
        border: none;
        box-shadow: 0 4px 14px rgba(184, 164, 237, 0.3);
        word-break: break-word;
    }
    .user-box b, .user-box div {
        color: var(--ink) !important;
    }

    /* 🌾 芥末赭黃卡片：通關錦囊與三大心法（邊寫邊看！） */
    .tip-card {
        background-color: var(--brand-ochre);
        color: var(--ink);
        border-radius: var(--radius-xl);
        padding: 1.3rem 1.5rem;
        margin: 0.9rem 0;
        border: none;
        box-shadow: 0 6px 20px rgba(232, 185, 74, 0.35);
        word-break: break-word;
    }
    .tip-card b, .tip-card p, .tip-card div {
        color: var(--ink) !important;
    }

    /* 🌲 品牌深墨綠卡片：mia 貓裁決成績單（白字高對比） */
    .mia-feedback {
        background-color: var(--brand-teal);
        color: #ffffff !important;
        border-radius: var(--radius-xl);
        padding: 1.3rem 1.5rem;
        margin: 0.9rem 0;
        border: none;
        box-shadow: 0 6px 20px rgba(26, 58, 58, 0.25);
        word-break: break-word;
    }
    .mia-feedback b, .mia-feedback span, .mia-feedback div {
        color: #ffffff !important;
    }

    /* 💖 熱粉紅卡片：魔法變身金句示範（白字搶眼） */
    .magic-box {
        background-color: var(--brand-pink);
        color: #ffffff !important;
        border-radius: var(--radius-xl);
        padding: 1.3rem 1.5rem;
        margin: 0.9rem 0;
        border: none;
        box-shadow: 0 6px 22px rgba(255, 77, 139, 0.35);
        word-break: break-word;
    }
    .magic-box b, .magic-box span, .magic-box div, .magic-box small {
        color: #ffffff !important;
    }

    /* 🏆 榮耀通關卡片 */
    .victory-card {
        background-color: #ffffff;
        border: 2.5px solid var(--brand-mint);
        border-radius: var(--radius-xl);
        padding: 1.6rem;
        text-align: center;
        margin: 1.2rem 0;
        box-shadow: 0 8px 24px rgba(164, 212, 197, 0.35);
        color: var(--ink);
    }

    /* 🏷️ 膠囊徽章 */
    .counter-badge {
        font-weight: 700;
        padding: 6px 14px;
        border-radius: var(--radius-pill);
        font-size: 0.88rem;
        display: inline-block;
        line-height: 1.4;
        word-break: break-word;
    }

    /* 📊 指標卡片美化 */
    [data-testid="stMetric"] {
        background-color: #ffffff !important;
        border: 1.5px solid var(--surface-strong) !important;
        border-radius: var(--radius-md) !important;
        padding: 10px 14px !important;
        box-shadow: 0 2px 8px rgba(10, 10, 10, 0.02) !important;
    }
    [data-testid="stMetricValue"] {
        color: var(--ink) !important;
        font-weight: 800 !important;
    }

    /* 🔘 Clay.com 44px 頂級俐落黑按鈕系統 */
    .stButton > button {
        border-radius: var(--radius-md) !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
        height: 44px !important;
        min-height: 44px !important;
        padding: 0 1.3rem !important;
        transition: transform 0.15s ease, background-color 0.15s ease, box-shadow 0.15s ease !important;
    }
    .stButton > button[kind="primary"] {
        background: var(--btn-primary-bg) !important;
        border: none !important;
        color: #ffffff !important;
        box-shadow: 0 3px 10px rgba(10, 10, 10, 0.2) !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: var(--btn-primary-hover) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 16px rgba(10, 10, 10, 0.3) !important;
        color: #ffffff !important;
    }
    .stButton > button[kind="secondary"] {
        background: var(--app-bg) !important;
        border: 1.5px solid var(--hairline) !important;
        color: var(--ink) !important;
    }
    .stButton > button[kind="secondary"]:hover {
        border-color: var(--ink) !important;
        color: var(--ink) !important;
        transform: translateY(-2px) !important;
    }

    /* ✍️ 輸入框 Clay 質感美化：完美整合外框與密碼眼圖示，徹底根除雙重邊框重疊 Bug */
    div[data-baseweb="input"],
    div[data-baseweb="textarea"] {
        background-color: #ffffff !important;
        border: 1.5px solid var(--surface-strong) !important;
        border-radius: var(--radius-md) !important;
        transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
        box-shadow: none !important;
    }

    div[data-baseweb="base-input"] {
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }

    div[data-baseweb="input"]:hover,
    div[data-baseweb="textarea"]:hover {
        border-color: var(--ink) !important;
    }

    div[data-baseweb="input"]:focus-within,
    div[data-baseweb="textarea"]:focus-within {
        border-color: var(--ink) !important;
        box-shadow: 0 0 0 3px rgba(10, 10, 10, 0.1) !important;
    }

    .stTextInput input,
    .stTextArea textarea {
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
        background: transparent !important;
        color: var(--ink) !important;
        font-size: 0.95rem !important;
        padding: 6px 10px !important;
    }

    .stTextInput input:focus,
    .stTextArea textarea:focus {
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
    }

    div[data-baseweb="input"] button {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: var(--muted) !important;
    }
    div[data-baseweb="input"] button:hover {
        color: var(--ink) !important;
    }

    /* 🐾 側邊欄 VIP 銘牌（手作卡片感） */
    .vip-card {
        background: #ffffff;
        border: 1.5px solid var(--surface-strong);
        border-radius: var(--radius-lg);
        padding: 14px 16px;
        margin: 12px 0 16px 0;
        box-shadow: 0 3px 12px rgba(10, 10, 10, 0.04);
    }

    /* 📱 手機螢幕 RWD 響應式優化（單欄自動流動，保持 44px 觸控） */
    @media (max-width: 768px) {
        .main-title {
            font-size: 1.75rem;
            letter-spacing: -0.5px;
        }
        .sub-title {
            font-size: 0.92rem;
            padding: 8px 14px;
            margin-bottom: 1rem;
        }
        .stCard, .npc-box, .user-box, .mia-feedback, .magic-box, .tip-card {
            border-radius: 18px;
            padding: 1rem 1.1rem;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.35rem !important;
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.82rem !important;
        }
    }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 🧠 AI 呼叫封裝（支援 Google Gemini 與離線體驗模式）
# ==============================================================================

import re

def get_gemini_client(api_key: str):
    """初始化 Gemini Client"""
    if not api_key:
        return None
    try:
        from google import genai
        client = genai.Client(api_key=api_key.strip())
        return client
    except Exception as e:
        st.error(f"⚠️ 連線 Gemini 時遇到小狀況：{e}")
        return None

def get_available_models(client) -> list:
    """呼叫 Google ListModels，取得該 API Key 支援的所有真實可用文字生成模型"""
    if not client:
        return []
    try:
        available = []
        for m in client.models.list():
            actions = getattr(m, 'supported_actions', []) or []
            if not actions or 'generateContent' in actions:
                name = m.name
                if name.startswith('models/'):
                    name = name[len('models/'):]
                available.append(name)
        # 優先順序：含 flash 的模型排前
        available.sort(key=lambda x: (0 if 'flash' in x.lower() else 1, x))
        return available
    except Exception:
        return []

def call_gemini(client, prompt: str) -> str:
    """呼叫 Gemini 生成文字，具備動態模型探測與平滑降級機制"""
    if not client:
        return ""

    # 1. 動態探測當前 API Key 支援的可用模型清單
    if "available_models" not in st.session_state or not st.session_state.available_models:
        st.session_state.available_models = get_available_models(client)

    candidate_models = []
    preferred = st.session_state.get("active_gemini_model")
    if preferred:
        candidate_models.append(preferred)

    for m in st.session_state.get("available_models", []):
        if m not in candidate_models:
            candidate_models.append(m)

    fallback_defaults = [
        'gemini-2.0-flash',
        'gemini-2.0-flash-exp',
        'gemini-2.5-flash',
        'gemini-1.5-flash',
        'gemini-1.5-flash-latest',
        'gemini-1.5-flash-002',
        'gemini-1.5-flash-001',
        'gemini-1.5-pro',
        'gemini-1.5-pro-latest',
        'gemini-pro'
    ]
    for m in fallback_defaults:
        if m not in candidate_models:
            candidate_models.append(m)

    last_err = None
    for model_name in candidate_models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            if response and response.text:
                st.session_state.active_gemini_model = model_name
                return response.text
        except Exception as e:
            last_err = e
            continue

    st.warning(f"⚠️ mia 貓在嘗試連線時遇到小阻礙（嘗試過的模型皆不可用）：\n{last_err}")
    return ""

def clean_json_response(raw_text: str) -> dict:
    """清洗並解析 AI 回傳的 JSON 字串，具備強韌的容錯抽取能力"""
    if not raw_text:
        raise ValueError("回傳內容為空")
    text = raw_text.strip()
    # 1. 嘗試直接解析
    try:
        return json.loads(text)
    except Exception:
        pass
    
    # 2. 嘗試提取 ```json ... ``` 區塊
    code_block = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if code_block:
        try:
            return json.loads(code_block.group(1).strip())
        except Exception:
            pass

    # 3. 嘗試提取最外層的大括號 { ... }
    brace_block = re.search(r"(\{[\s\S]*\})", text)
    if brace_block:
        try:
            return json.loads(brace_block.group(1).strip())
        except Exception:
            pass

    raise ValueError(f"無法解析 JSON 格式：\n{raw_text}")

def get_round_hint(level: dict, round_num: int, chat_history: list) -> str:
    """獲取指定回合的 mia 貓拆招錦囊提示（支援 AI 動態生成與離線題庫雙重備援）"""
    # 1. 若 round_num > 1，優先檢查上一回合 AI 或 mock 評測給出的 next_round_hint
    if round_num > 1 and chat_history:
        prev_eval = chat_history[-1].get("eval_data", {})
        ai_hint = prev_eval.get("next_round_hint", "").strip()
        if ai_hint:
            return ai_hint
    
    # 2. 查找 offline_rounds 中對應 round 的 hint
    offline_rounds = level.get("offline_rounds", [])
    for r_data in offline_rounds:
        if r_data.get("round") == round_num:
            r_hint = r_data.get("hint", "").strip()
            if r_hint:
                return r_hint
                
    # 3. 若為第 1 回合，使用 level['hint']
    if round_num == 1 and level.get("hint"):
        return level.get("hint")
        
    return "保持真誠與同理心，先肯定對方的感受，再溫柔且堅定地表達自己的想法喔！🐾"

# ==============================================================================
# 🐾 側邊欄設定（身分與模式選單）
# ==============================================================================

with st.sidebar:
    avatar_path = os.path.join(os.path.dirname(__file__), "static", "clay_cat_avatar.jpg")
    if os.path.exists(avatar_path):
        st.image(avatar_path, caption="專屬教練：mia貓 🐾", use_container_width=True)

    st.markdown("""
    <div class="vip-card">
        <div style="font-size: 1.12rem; font-weight: 800; color: #0a0a0a; margin-bottom: 6px; display: flex; align-items: center; gap: 6px;">
            <span>🐾</span> 特訓基地控制台
        </div>
        <div style="font-size: 0.95rem; margin-top: 4px; color: #3a3a3a;">👑 <b>學員</b>：<span style="color: #ff4d8b; font-weight: 700;">美女貓貓</span></div>
        <div style="font-size: 0.95rem; margin-top: 2px; color: #3a3a3a;">🐱 <b>教練</b>：<span style="color: #1a3a3a; font-weight: 700;">mia貓 🐾</span></div>
    </div>
    """, unsafe_allow_html=True)

    # API Key 安全讀取（若雲端 Secrets 已配置，直接後台讀取，絕不傳送到前端輸入框！）
    cloud_key = ""
    try:
        if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
            cloud_key = str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    if not cloud_key:
        cloud_key = os.getenv("GEMINI_API_KEY", "").strip()

    if cloud_key:
        # 雲端已配置金鑰：後台直接使用，絕不將明文或密碼框的值傳給前端！保護隱私！
        user_api_key = cloud_key
        st.success("🔒 **雲端安全金鑰：已加載隱藏**\n\n（金鑰已安全保密，訪客免填即可直接體驗真 AI！）")
    else:
        # 本地或未配置雲端金鑰：才開放手動輸入
        user_api_key = st.text_input(
            "🔑 Gemini API Key（選填）：",
            value="",
            type="password",
            help="輸入你的 Gemini API Key；若沒有，系統會啟動【免 Key 智慧模擬演練模式】，依然能正常練習喔！"
        )

    client = get_gemini_client(user_api_key)
    if client:
        if "available_models" not in st.session_state or not st.session_state.available_models:
            st.session_state.available_models = get_available_models(client)
        detected = st.session_state.get("available_models", [])
        if detected:
            active_m = st.session_state.get("active_gemini_model", detected[0])
            st.success(f"🟢 AI 大腦在線中！已匹配：`{active_m}`")
        else:
            st.success("🟢 AI 大腦在線中！（具備自動容錯降級）")
    else:
        st.info("🟡 模式：【免 Key 智慧模擬體驗】（不需 API Key 也能玩）")

    st.divider()

    default_mode_idx = 0
    if hasattr(st, "query_params") and st.query_params.get("mode") in ["2", "summary"]:
        default_mode_idx = 1

    mode = st.radio(
        "🎯 選擇今日特訓項目：",
        ["🎮 模式一：高情商闖關大冒險", "📝 模式二：150字長話短說練功房"],
        index=default_mode_idx
    )

    st.divider()
    st.markdown("💡 **小撇步**：每次練習後，仔細看 mia 貓的「魔法變身示範」，模仿大師的句型是進步最快的方法喔！")

# ==============================================================================
# 🎮 模式一：高情商闖關大冒險
# ==============================================================================

if mode == "🎮 模式一：高情商闖關大冒險":
    st.markdown('<div class="main-title">🎮 高情商闖關大冒險</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">像打 RPG 遊戲一樣升級打怪！學習接招拆招、優雅拒絕、化解尷尬～</div>', unsafe_allow_html=True)

    # 頂部整合控制列
    level_names = [f"第 {lvl['id']} 關：{lvl['name'].split('：')[-1]}" for lvl in LEVELS]
    selected_idx = st.selectbox("🚩 選擇你要挑戰的關卡：", range(len(LEVELS)), format_func=lambda i: level_names[i])
    current_level = LEVELS[selected_idx]

    level_id = current_level['id']
    total_rounds = current_level.get("total_rounds", 2)

    # 初始化本關多回合歷程
    if "rpg_chat_history" not in st.session_state:
        st.session_state.rpg_chat_history = {}
    if level_id not in st.session_state.rpg_chat_history:
        st.session_state.rpg_chat_history[level_id] = []

    chat_history = st.session_state.rpg_chat_history[level_id]
    completed_rounds = len(chat_history)
    current_round = completed_rounds + 1
    is_game_finished = (completed_rounds >= total_rounds) or (completed_rounds > 0 and chat_history[-1].get("is_completed", False))

    # 🌟 左右雙欄現代工作台佈局（RWD 自適應：電腦雙欄並排、手機自動縱向堆疊）
    col_workspace, col_dashboard = st.columns([1.6, 1.4], gap="large")

    with col_workspace:
        if not is_game_finished:
            if completed_rounds == 0:
                current_npc_speech = current_level['scenario']
            else:
                current_npc_speech = chat_history[-1].get("next_npc_speech", "（等待接招...）")

            st.markdown(f"""
            <div class="npc-box notranslate" translate="no">
                <div style="font-size: 0.95rem; font-weight: 800; color: #0a0a0a; margin-bottom: 6px;">
                    {current_level['npc_avatar']} {current_level['npc_name']}（第 {current_round} 回合出招）：
                </div>
                <div style="font-size: 1.12rem; font-weight: 500; line-height: 1.6; color: #0a0a0a;">
                    {current_npc_speech}
                </div>
            </div>
            """, unsafe_allow_html=True)

            # 穩定輸入框 key（避免每回合 unmount/remount 導致 React DOM reconciliation 崩潰）
            input_key = f"input_text_{level_id}"
            if st.session_state.get(f"clear_input_{level_id}", False):
                st.session_state[input_key] = ""
                st.session_state[f"clear_input_{level_id}"] = False

            user_reply = st.text_area(
                f"💬 美女貓貓請接招（輸入你想對 {current_level['npc_name']} 說的話）：",
                height=110,
                placeholder="例如：哈哈，被你發現了！最近心情好胃口也跟著好...",
                key=input_key
            )

            col_act1, col_act2 = st.columns([2.2, 1])
            with col_act1:
                btn_text = "🚀 送出回覆，繼續接招！" if current_round < total_rounds else "🏆 送出最後一擊，挑戰完勝！"
                submit_reply = st.button(btn_text, type="primary", use_container_width=True, key=f"btn_sub_{level_id}")
            with col_act2:
                if st.button("🧹 徹底重置本關", use_container_width=True, key=f"btn_reset_{level_id}"):
                    st.session_state.rpg_chat_history[level_id] = []
                    st.session_state[input_key] = ""
                    st.session_state[f"balloons_shown_{level_id}"] = False
                    st.rerun()

            if submit_reply:
                if not user_reply.strip():
                    st.warning("喵～美女貓貓還沒輸入任何話呢！請先說一句話再來接招喔！🐾")
                else:
                    with st.spinner("🐾 mia 貓正在拿放大鏡為妳的回答做 X 光全身透視..."):
                        hist_lines = []
                        for h in chat_history:
                            hist_lines.append(f"第 {h['round']} 回合 NPC: {h['npc_speech']}\n美女貓貓: {h['user_reply']}")
                        hist_text = "\n\n".join(hist_lines) if hist_lines else "（這是第一回合開場）"

                        if client:
                            prompt = EQ_MULTI_ROUND_PROMPT.format(
                                level_name=current_level['name'],
                                npc_name=current_level['npc_name'],
                                scenario=current_level['scenario'],
                                round_num=current_round,
                                total_rounds=total_rounds,
                                chat_history=hist_text,
                                current_npc_speech=current_npc_speech,
                                user_response=user_reply
                            )
                            raw_res = call_gemini(client, prompt)
                            try:
                                eval_data = clean_json_response(raw_res)
                                eval_data["source"] = "real_ai"
                                eval_data["model_used"] = st.session_state.get("active_gemini_model", "Gemini")
                            except Exception:
                                offline_rounds = current_level.get("offline_rounds", [])
                                idx = min(current_round - 1, len(offline_rounds) - 1)
                                eval_data = offline_rounds[idx].get("mock_result", {}).copy()
                                eval_data["source"] = "mock_fallback"
                        else:
                            offline_rounds = current_level.get("offline_rounds", [])
                            idx = min(current_round - 1, len(offline_rounds) - 1)
                            eval_data = offline_rounds[idx].get("mock_result", {}).copy()
                            eval_data["source"] = "mock"

                        is_done = eval_data.get("is_completed", current_round >= total_rounds)
                        next_speech = eval_data.get("next_npc_speech", "（對話圓滿結束）")

                        current_hint = get_round_hint(current_level, current_round, chat_history)
                        chat_history.append({
                            "round": current_round,
                            "npc_speech": current_npc_speech,
                            "user_reply": user_reply,
                            "round_hint": current_hint,
                            "eval_data": eval_data,
                            "next_npc_speech": next_speech,
                            "is_completed": is_done
                        })
                        st.session_state.rpg_chat_history[level_id] = chat_history
                        st.session_state[f"clear_input_{level_id}"] = True
                        st.rerun()
        else:
            st.markdown(f"""
            <div class="stCard notranslate" translate="no" style="text-align: center; padding: 2.2rem 1.4rem; margin-bottom: 1.2rem;">
                <div style="font-size: 2.5rem; margin-bottom: 8px;">👑</div>
                <div style="font-size: 1.35rem; font-weight: 800; color: #0a0a0a;">本關交鋒圓滿完勝！</div>
                <div style="font-size: 0.95rem; color: #555555; margin-top: 8px; line-height: 1.65;">
                    美女貓貓太棒了！已順利化解 {current_level['npc_name']} 的所有攻防考驗！<br>
                    可在下方回顧雙向對話歷程，並在右側查看 mia 貓教練為妳打出的總分與榮譽徽章！🐾
                </div>
            </div>
            """, unsafe_allow_html=True)

            if st.button("🧹 重新再挑戰一次本關", type="primary", use_container_width=True, key=f"btn_restart_left_{level_id}"):
                st.session_state.rpg_chat_history[level_id] = []
                st.session_state[f"clear_input_{level_id}"] = True
                st.session_state[f"balloons_shown_{level_id}"] = False
                st.rerun()

        # 📜 交鋒對話串流（最新在下，像 LINE 聊天室一樣乾淨流暢）
        if chat_history:
            st.markdown("---")
            st.markdown("#### 📜 對戰交鋒歷程")
            for item in chat_history:
                r_num = item["round"]
                st.markdown(f"""
                <div class="npc-box notranslate" translate="no" style="margin: 8px 0; padding: 10px 14px; font-size: 0.95rem;">
                    <b>{current_level['npc_avatar']} {current_level['npc_name']} (第 {r_num} 回合):</b><br>{item['npc_speech']}
                </div>
                <div class="user-box notranslate" translate="no" style="margin: 8px 0; padding: 10px 14px; font-size: 0.95rem;">
                    <b>👑 美女貓貓 (第 {r_num} 回合):</b><br>{item['user_reply']}
                </div>
                """, unsafe_allow_html=True)

    with col_dashboard:
        # 1. 關卡概況與進度卡
        st.markdown(f"""
        <div class="stCard notranslate" translate="no">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 6px;">
                <div>
                    <h4 style="margin: 0; font-size: 1.05rem;">{current_level['name']}</h4>
                    <div style="font-size: 0.88rem; color: var(--text-muted); margin-top: 4px;">{current_level['description']}</div>
                </div>
                <span class="counter-badge" style="background: var(--badge-default-bg); color: var(--badge-default-text);">
                    🏆 {current_level['badge']}
                </span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 回合戰況狀態卡（使用穩定的自訂 Clay 標籤，不使用 st.info/st.success 避免 React 18 DOM reconciliation 錯誤）
        if is_game_finished:
            status_box_html = f"""
            <div class="notranslate" translate="no" style="background: rgba(16, 185, 129, 0.12); border: 1.5px solid #10B981; border-radius: 12px; padding: 10px 16px; margin: 10px 0; color: #065F46; font-weight: 700; font-size: 0.95rem; display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.2rem;">🎉</span>
                <span><b>【已完勝通關！】</b> 全部 {total_rounds} 回合攻防圓滿達成！</span>
            </div>
            """
        else:
            status_box_html = f"""
            <div class="notranslate" translate="no" style="background: rgba(59, 130, 246, 0.1); border: 1.5px solid #3B82F6; border-radius: 12px; padding: 10px 16px; margin: 10px 0; color: #1E40AF; font-weight: 700; font-size: 0.95rem; display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.2rem;">⚔️</span>
                <span><b>戰況進度</b>：第 <b>{current_round} / {total_rounds}</b> 回合</span>
            </div>
            """
        st.markdown(status_box_html, unsafe_allow_html=True)
        pass_ratio = min(1.0, completed_rounds / total_rounds)
        st.progress(pass_ratio)

        # 2. 通關錦囊常駐卡（無論是否通關皆常駐，永不 unmount 節點，徹底杜絕 NotFoundError）
        if not is_game_finished:
            current_hint = get_round_hint(current_level, current_round, chat_history)
            tip_title = f"💡 第 {current_round} 回合通關錦囊（邊寫邊看）："
            tip_body = current_hint
        else:
            tip_title = "🏆 本關完勝通關秘笈總結："
            tip_body = f"恭喜美女貓貓！妳已掌握『{current_level['name']}』的所有高情商拆招智慧。化被動為主動，有理、有利、有節！🐾"

        st.markdown(f"""
        <div class="tip-card notranslate" translate="no" style="margin-top: 10px;">
            <div style="font-weight: 800; color: #0a0a0a; margin-bottom: 4px; font-size: 0.98rem;">
                {tip_title}
            </div>
            <div style="font-size: 0.95rem; line-height: 1.6; color: #0a0a0a;">
                {tip_body}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 3. 最新評鑑成績單（若已產生過評鑑）
        if chat_history:
            latest_item = chat_history[-1]
            eval_data = latest_item.get("eval_data", {})
            r_num = latest_item["round"]

            st.markdown(f"""
            <div class="stCard notranslate" translate="no" style="margin-top: 12px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <h4 style="margin: 0; font-size: 1.1rem; color: #0a0a0a;">📊 第 {r_num} 回合評鑑成績單</h4>
                    <span style="font-size: 1.35rem; font-weight: 800; color: #0a0a0a;">{eval_data.get('overall_score', 85)} 分</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("💖 同理心", f"{eval_data.get('empathy_score', 80)}")
            m2.metric("🎯 清晰度", f"{eval_data.get('clarity_score', 80)}")
            m3.metric("✨ 得體度", f"{eval_data.get('tact_score', 80)}")
            m4.metric("🏆 綜合分", f"{eval_data.get('overall_score', 80)}")

            st.markdown(f"""
            <div class="mia-feedback notranslate" translate="no">
                <b>🐾 mia 貓點評：</b> {eval_data.get('encouragement', '')}<br><br>
                <b>💬 {current_level['npc_name']} 心理反應：</b> {eval_data.get('npc_reaction', '')}
            </div>
            """, unsafe_allow_html=True)

            makeover = eval_data.get("magic_makeover", {})
            if makeover:
                st.markdown(f"""
                <div class="magic-box notranslate" translate="no">
                    <div style="font-weight: 700; color: #ffffff; margin-bottom: 4px;">🪄 mia 貓「魔法變身」神回覆：</div>
                    <div style="font-weight: 600; font-size: 1.05rem; color: #ffffff; margin-bottom: 6px;">『{makeover.get('golden_version', '')}』</div>
                    <small style="color: rgba(255, 255, 255, 0.9);">💡 為什麼更好：{makeover.get('why_better', '')}</small>
                </div>
                """, unsafe_allow_html=True)

        # 4. 完結畫面與氣球特效（使用 session_state 保護防重複觸發）
        if is_game_finished:
            if not st.session_state.get(f"balloons_shown_{level_id}", False):
                st.session_state[f"balloons_shown_{level_id}"] = True
                st.balloons()

            avg_score = int(sum(h["eval_data"].get("overall_score", 85) for h in chat_history) / len(chat_history))
            st.markdown(f"""
            <div class="victory-card notranslate" translate="no">
                <h3 style="margin: 0 0 6px 0; color: #0a0a0a;">🎉 恭喜美女貓貓完勝通關！</h3>
                <div style="font-size: 0.95rem; margin-top: 4px;">🏆 解鎖榮譽徽章：<b>{current_level['badge']}</b></div>
                <div style="font-size: 1.1rem; margin-top: 8px;">
                    平均實力得分：<b style="color: #ff4d8b; font-size: 1.6rem;">{avg_score}</b> 分！
                </div>
                <p style="margin-top: 8px; font-size: 0.92rem;"><b>{current_level['npc_name']}：</b>『{chat_history[-1].get('next_npc_speech', '跟妳聊天真的很愉快！')}』</p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("🧹 重新再挑戰一次本關", type="primary", use_container_width=True, key=f"btn_restart_{level_id}"):
                st.session_state.rpg_chat_history[level_id] = []
                st.session_state[f"clear_input_{level_id}"] = True
                st.session_state[f"balloons_shown_{level_id}"] = False
                st.rerun()

# ==============================================================================
# 📝 模式二：150字長話短說練功房
# ==============================================================================

else:
    st.markdown('<div class="main-title">📝 150 字「長話短說」練功房</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">長話短說是職場最頂級的保命力！把 500 字的混亂局勢，在 150 字內直切要害！</div>', unsafe_allow_html=True)

    # 初始化 session_state
    if "current_story" not in st.session_state:
        st.session_state.current_story = OFFLINE_STORIES[0]["content"]
        st.session_state.current_title = OFFLINE_STORIES[0]["title"]
    if "summary_user_input" not in st.session_state:
        st.session_state.summary_user_input = ""
    if "summary_eval_res" not in st.session_state:
        st.session_state.summary_eval_res = None
    if "need_random_story" not in st.session_state:
        st.session_state.need_random_story = False

    def on_click_random_story():
        st.session_state.need_random_story = True
        st.session_state.summary_user_input = ""
        st.session_state.summary_eval_res = None

    def on_click_clear_summary():
        st.session_state.summary_user_input = ""
        st.session_state.summary_eval_res = None

    # 處理切換題目
    if st.session_state.need_random_story:
        st.session_state.need_random_story = False
        with st.spinner("🐾 mia 貓正在為美女貓貓編寫棘手的職場狀況題..."):
            if client:
                new_story = call_gemini(client, SUMMARY_GEN_PROMPT)
                if new_story.strip():
                    st.session_state.current_story = new_story.strip()
                    st.session_state.current_title = "真實職場緊急狀況模擬"
            else:
                import random
                candidates = [s for s in OFFLINE_STORIES if s["content"] != st.session_state.get("current_story")]
                picked = random.choice(candidates if candidates else OFFLINE_STORIES)
                st.session_state.current_story = picked["content"]
                st.session_state.current_title = picked["title"]

    story_text = st.session_state.current_story
    story_len = len(story_text)

    # 🌟 左右雙欄現代工作台佈局（RWD 自適應：電腦雙欄、手機單欄）
    col_story, col_eval = st.columns([1.5, 1.5], gap="large")

    with col_story:
        # 出題按鈕與操作區
        c_btn1, c_btn2 = st.columns([1.5, 1])
        with c_btn1:
            st.button("🎲 隨機產生全新題目", type="secondary", use_container_width=True, on_click=on_click_random_story)
        with c_btn2:
            st.button("🧹 清空重寫", type="secondary", use_container_width=True, on_click=on_click_clear_summary)

        # 題目卡片
        st.markdown(f"""
        <div class="stCard">
            <div style="font-weight: 700; font-size: 1.05rem; margin-bottom: 4px;">
                📋 題目情境：{st.session_state.get('current_title', '職場狀況題')}
            </div>
            <div style="color: var(--text-muted); font-size: 0.85rem; margin-bottom: 8px;">原文篇幅：約 {story_len} 字（請在 150 字內抓出核心與對策）</div>
            <div style="font-size: 0.98rem; line-height: 1.65; color: var(--text-secondary);">
                {story_text}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 作答區與即時字數計
        user_summary = st.text_area(
            "✍️ 美女貓貓的精華總結作答區（建議 150 字以內）：",
            height=120,
            placeholder="請抓住重點：發生了什麼事？根本原因是什麼？眼下最迫切的第一步對策？",
            key="summary_user_input"
        )

        current_chars = len(user_summary)
        is_overflow = current_chars > 150

        # 字數警示膠囊
        if current_chars == 0:
            badge_style = "background-color: var(--badge-default-bg); color: var(--badge-default-text);"
            badge_text = "尚未輸入字數 (0 / 150 字)"
        elif is_overflow:
            badge_style = "background-color: #EF4444; color: white;"
            badge_text = f"⚠️ 目前已輸入 {current_chars} / 150 字（超出 {current_chars - 150} 字，但仍可送出評鑑喔！🐾）"
        else:
            badge_style = "background-color: #10B981; color: white;"
            badge_text = f"✅ 字數標準！目前已輸入 {current_chars} / 150 字（還能寫 {150 - current_chars} 字）"

        st.markdown(f'<span class="counter-badge" style="{badge_style}">{badge_text}</span>', unsafe_allow_html=True)

        submit_summary = st.button("🚀 提交總結，進行長話短說評鑑！", type="primary", use_container_width=True)

        if submit_summary:
            if not user_summary.strip():
                st.warning("喵～請先寫下妳的精華總結再送出喔！🐾")
            else:
                with st.spinner("🐾 mia 貓裁判正在逐字檢查重點捕捉率與精煉度..."):
                    if client:
                        prompt = SUMMARY_EVAL_PROMPT.format(
                            original_story=story_text,
                            original_length=story_len,
                            user_summary=user_summary,
                            summary_length=current_chars
                        )
                        raw_res = call_gemini(client, prompt)
                        try:
                            eval_res = clean_json_response(raw_res)
                            eval_res["source"] = "real_ai"
                            eval_res["model_used"] = st.session_state.get("active_gemini_model", "Gemini")
                        except Exception:
                            is_ok = current_chars <= 150
                            eval_res = {
                                "source": "mock_fallback",
                                "actual_char_count": current_chars,
                                "is_under_150": is_ok,
                                "core_focus_score": 90 if is_ok else 82,
                                "conciseness_score": 88 if is_ok else 75,
                                "overall_score": 89 if is_ok else 78,
                                "evaluation_feedback": f"美女貓貓的總結非常有條理！清楚點出了核心起因與危機。{'字數完全合規，很棒！' if is_ok else f'雖然目前寫了 {current_chars} 字（超出 150 字），但核心重點抓得很好！不用擔心，只要參考下方 mia 貓幫妳挑出的贅字並修剪掉，就能輕鬆壓縮進 150 字囉！'}",
                                "wordy_phrases_found": ["例如『基本上來說』可以刪掉", "『大家都覺得很著急』可精簡為『情況急迫』", "冗長的情緒與背景可簡化為一句話"],
                                "perfect_150_demo": "雙十一暖身慶因雲端網路中斷導致結帳當機，每分鐘損失數十萬，總經理限期一小時修復。當前瓶頸為備援伺服器切換需休假架構師授權，各部門各執一詞。首要對策應立即取得緊急授權切換系統止血，並統一對外公關口徑，會後再行究責。（122字）",
                                "secret_tip": "長話短說金字塔心法：① 先講火燒眉毛的結果 ② 再講卡關的單一原因 ③ 最後講眼下最該做的第一步！"
                            }
                    else:
                        is_ok = current_chars <= 150
                        eval_res = {
                            "source": "mock",
                            "actual_char_count": current_chars,
                            "is_under_150": is_ok,
                            "core_focus_score": 92 if is_ok else 82,
                            "conciseness_score": 88 if is_ok else 75,
                            "overall_score": 90 if is_ok else 78,
                            "evaluation_feedback": f"美女貓貓的總結非常有條理！清楚點出了核心起因與目前的危機。{'字數完全合規，太厲害了！' if is_ok else f'雖然目前寫了 {current_chars} 字（稍超出 150 字標準），但核心重點抓得很好！不用擔心，只要參考下方 mia 貓幫妳挑出的贅字並修剪掉，就能輕鬆壓縮進 150 字囉！'}",
                            "wordy_phrases_found": ["例如『基本上來說』可以刪掉", "『大家都覺得很著急』可精簡為『情況急迫』", "冗長的角色情緒描寫可以大幅濃縮"],
                            "perfect_150_demo": "雙十一暖身慶因雲端網路中斷導致結帳當機，每分鐘損失數十萬，總經理限期一小時修復。當前瓶頸為備援伺服器切換需休假架構師授權，各部門各執一詞。首要對策應立即取得緊急授權切換系統止血，並統一對外公關口徑，會後再行究責。（122字）",
                            "secret_tip": "長話短說金字塔心法：① 先講火燒眉毛的結果 ② 再講卡關的單一原因 ③ 最後講眼下最該做的第一步！"
                        }
                    st.session_state.summary_eval_res = eval_res
                    st.rerun()

    with col_eval:
        # 右欄頂部：保命三大心法常駐卡（邊寫邊看！）
        st.markdown("""
        <div class="tip-card notranslate" translate="no" style="margin-top: 0;">
            <div style="font-weight: 800; color: #0a0a0a; margin-bottom: 6px; font-size: 0.98rem;">
                💡 mia 貓長話短說「保命三大心法」（邊寫邊看）：
            </div>
            <div style="font-size: 0.92rem; line-height: 1.65; color: #0a0a0a;">
                <p style="margin: 3px 0;"><b>1️⃣ 結論先行</b>：直奔危機（例如：系統中斷，每分鐘損失數十萬）。不從盤古開天開場！</p>
                <p style="margin: 3px 0;"><b>2️⃣ 直擊死結</b>：點出最核心瓶頸（例如：切換需休假架構師授權）。不扯無關八卦抱怨！</p>
                <p style="margin: 3px 0;"><b>3️⃣ 迫切行動</b>：說出眼下最需裁決的第一步（例如：先取得緊急授權切換止血）。</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

        eval_res = st.session_state.get("summary_eval_res")
        if eval_res:
            st.markdown("""
            <div class="notranslate" translate="no" style="background: rgba(16, 185, 129, 0.12); border: 1.5px solid #10B981; border-radius: 12px; padding: 10px 16px; margin-bottom: 12px; color: #065F46; font-weight: 700; font-size: 0.98rem; text-align: center;">
                🎉 評鑑出爐！mia 貓裁判已完成深度剖析！
            </div>
            """, unsafe_allow_html=True)

            s1, s2, s3, s4 = st.columns(4)
            is_under = eval_res.get("is_under_150", False)
            s1.metric("📏 150字", "合格 ✅" if is_under else "超標 ⚠️", f"{eval_res.get('actual_char_count', current_chars)}字")
            s2.metric("🎯 重點率", f"{eval_res.get('core_focus_score', 85)}")
            s3.metric("✂️ 精煉度", f"{eval_res.get('conciseness_score', 85)}")
            s4.metric("🏆 實力分", f"{eval_res.get('overall_score', 85)}")

            st.markdown(f"""
            <div class="mia-feedback notranslate" translate="no">
                <b>🐾 mia 貓總評：</b><br>
                <div style="margin-top: 4px; font-size: 0.95rem;">{eval_res.get('evaluation_feedback', '')}</div>
            </div>
            """, unsafe_allow_html=True)

            wordy = eval_res.get("wordy_phrases_found", [])
            if wordy:
                with st.expander("✂️ 可精簡的小贅字：", expanded=True if is_overflow else False):
                    for item in wordy:
                        st.write(f"- {item}")

            st.markdown(f"""
            <div class="magic-box notranslate" translate="no">
                <div style="font-weight: 700; color: #ffffff; margin-bottom: 4px;">🌟 滿分 150 字神總結示範：</div>
                <div style="font-size: 1.05rem; line-height: 1.6; color: #ffffff; font-weight: 600;">
                    『{eval_res.get('perfect_150_demo', '')}』
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="stCard notranslate" translate="no" style="margin-top: 10px; text-align: center; color: var(--text-muted); padding: 2.2rem 1rem;">
                <div style="font-size: 2rem; margin-bottom: 6px;">🎯</div>
                <div style="font-size: 0.95rem;">在左側寫下總結並送出，mia 貓的裁判評鑑成績單就會即時出現在這裡喔！</div>
            </div>
            """, unsafe_allow_html=True)
