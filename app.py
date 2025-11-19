import os
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage

from openai import OpenAI

# ====== AI 設定 ======
AI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/openai/"
AI_API_KEY = "AIzaSyAN0wiUTAQvLOvWJrMeSiL2_u4OPMpPIic"   # <--- 你自己的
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

⚠️ 特殊規則：
- 如果學生說「我不會」或「告訴我算法」，請直接給出完整解法步驟。
- 不只給答案，要說明每一步的原因。
- 用中文清楚描述計算過程，必要時使用符號或公式。
- 對難題要拆解成多步驟，逐步引導學生。
"""

# ====== Line Bot 設定 ======
LINE_CHANNEL_ACCESS_TOKEN = "dHbDhiZsczG2UUBVspRZMAHhM7u6YLSWzC3DCBevLUMb2wYfi98hUxFNr2fereZ8aFkIvV+8p42uXEgMm9EItaTf2tHMjVkgqbqpTLeQVvryzhmHm5+aa0NbJaP/8ccg4W4JnjeRMk5UCUxPlejkswdB04t89/1O/w1cDnyilFU="
LINE_CHANNEL_SECRET = "ece4c21d677e3df16dd4d08c16870c00"

line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)

# ====== Flask App ======
app = Flask(__name__)


# ====== Webhook 路徑 ======
@app.route("/callback", methods=["POST"])
def callback():
    # 接收 header
    signature = request.headers["X-Line-Signature"]
    body = request.get_data(as_text=True)

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return "OK"


# ====== 處理文字訊息 ======
@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):

    user_input = event.message.text

    try:
        # 呼叫你的 Gemini AI（相當於 interactive 版的精簡版本
        response = client.chat.completions.create(
            model=AI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_input}
            ],
            temperature=0.7,
            max_tokens=300
        )

        ai_text = response.choices[0].message.content.strip()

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
