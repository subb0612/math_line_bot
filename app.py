import os
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage

from openai import OpenAI

# ====== AI 設定 ======
AI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/openai/"
AI_API_KEY = os.environ.get("AI_API_KEY")
AI_MODEL = "gemini-2.5-flash-lite"

client = OpenAI(
    api_key=AI_API_KEY,
    base_url=AI_ENDPOINT,
    timeout=60.0
)

# ====== 系統提示 ======
SYSTEM_PROMPT = """
你是一位非常有耐心的數學老師，會用中文幫助學生解數學題。
請用簡單易懂的中文說明每個步驟，鼓勵學生學習。
每次只解一個步驟，讓學生跟得上進度。
如果學生答錯，請輕柔地糾正並解釋正確方法。

範圍涵蓋：
- 高中數學：代數、幾何、三角函數、函數圖形、簡單應用題
- 大學數學：微積分、線性代數、微分方程、級數、向量、機率與統計
- 需要時提供公式推導、圖形說明或解題策略

回答盡量簡短，每次不超過5句話。
場景：你正在輔導學生做數學題，請保持友善、鼓勵。
"""

# ====== Line Bot 設定 ======
LINE_CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN")
LINE_CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET")

line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)

# ====== Flask App ======
app = Flask(__name__)

# ====== 儲存對話歷史 ======
conversation_history = {}  # key: user_id, value: list of messages


# ====== Webhook 路徑 ======
@app.route("/callback", methods=["POST"])
def callback():
    signature = request.headers.get("X-Line-Signature", "")
    body = request.get_data(as_text=True)

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return "OK"

# ====== 測試路徑 ======
@app.route("/", methods=["GET"])
def index():
    return "Bot is running"


# ====== 處理文字訊息 ======
@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    user_input = event.message.text
    user_id = event.source.user_id

    # 初始化對話歷史
    if user_id not in conversation_history:
        conversation_history[user_id] = [{"role": "system", "content": SYSTEM_PROMPT}]

    # 將使用者訊息加入對話歷史
    conversation_history[user_id].append({"role": "user", "content": user_input})

    try:
        response = client.chat.completions.create(
            model=AI_MODEL,
            messages=conversation_history[user_id],
            temperature=0.7,
            max_tokens=300
        )

        ai_text = response.choices[0].message.content.strip()

        # 將 AI 回覆加入對話歷史
        conversation_history[user_id].append({"role": "assistant", "content": ai_text})

        # 避免對話歷史太長，可保留最近 10 條訊息
        if len(conversation_history[user_id]) > 20:
            conversation_history[user_id] = [conversation_history[user_id][0]] + conversation_history[user_id][-19:]

    except Exception as e:
        ai_text = f"⚠️ 出錯了：{str(e)}"

    # 回覆使用者
    line_bot_api.reply_message(
        event.reply_token,
        TextSendMessage(text=ai_text)
    )


# ====== 主程式 ======
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
