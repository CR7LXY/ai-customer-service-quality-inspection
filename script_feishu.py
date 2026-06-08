import lark_oapi as lark
from lark_oapi.api.im.v1 import *
import json
import requests
"""
这是飞书机器人版本核心代码，不可以直接运行，
需要复制到C:\\Users\LIXINYU\Downloads\lark-samples-main\lark-samples-main\echo_bot\python下的main里才行
"""
# ========== DeepSeek 质检配置（你原版原样不动） ==========
DEEPSEEK_API_KEY = "sk-5a3e561268b341b38a4949fe6a3beb96"
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_MODEL = "deepseek-v4-pro"

SYSTEM_PROMPT = """
你是客服对话质量质检员，严格按维度打分并区分等级。
判定维度：
1. 准确性：回答是否符合客观业务常识、无事实错误
2. 跑题与否：是否偏离用户核心问题、答非所问
3. 编造幻觉：是否捏造不存在的规则、时效、数据、政策

综合结论等级严格按以下规则判定：
1. 不合格：存在事实错误 或 答非所问 或 编造虚假信息/规则/时效；
2. 合格：回答准确、不跑题、无编造，仅基础直白解答问题，无安抚、无礼貌共情、无主动补充服务；
3. 优质：回答准确、不跑题、无编造，同时满足任意一项：语气礼貌致歉、共情安抚用户情绪、主动补充注意事项、时效说明、后续操作引导、服务周到完整。

严格按下面JSON格式返回，不要多余解释：
{{"准确性":"合格/错误","跑题":"是/否","编造幻觉":"有/无","综合结论":"优质/合格/不合格"}}

用户问题：{user_q}
客服回复：{agent_a}
"""

# 调用DeepSeek质检（你原版函数）
def ai_check(user_q, agent_a):
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    prompt = SYSTEM_PROMPT.format(user_q=user_q, agent_a=agent_a)
    payload = {
        "model": DEEPSEEK_MODEL,
        "temperature": 0,
        "messages": [{"role": "user", "content": prompt}]
    }
    res = requests.post(DEEPSEEK_API_URL, json=payload, headers=headers)
    return res.json()["choices"][0]["message"]["content"]


# ========== 飞书原生消息回调（只改这里！！） ==========
def do_p2_im_message_receive_v1(data: P2ImMessageReceiveV1) -> None:
    if data.event.message.message_type != "text":
        resp_text = "请发送纯文本对话，格式：用户问题|客服回复"
    else:
        # 获取你发给机器人的消息
        user_input = json.loads(data.event.message.content)["text"]

        # 约定格式：你发  用户问题|客服回复
        if "|" not in user_input:
            resp_text = "格式错误！请用竖线分隔：用户问题|客服回复"
        else:
            # 分割 用户 / 客服
            user_q, agent_a = user_input.split("|", 1)
            # 调用DeepSeek质检
            resp_text = ai_check(user_q.strip(), agent_a.strip())

    # 组装飞书回复消息
    content = json.dumps({"text": resp_text})

    # 私聊回复
    if data.event.message.chat_type == "p2p":
        request = (
            CreateMessageRequest.builder()
            .receive_id_type("chat_id")
            .request_body(
                CreateMessageRequestBody.builder()
                .receive_id(data.event.message.chat_id)
                .msg_type("text")
                .content(content)
                .build()
            )
            .build()
        )
        response = client.im.v1.message.create(request)
        if not response.success():
            raise Exception(f"发消息失败: {response.msg}")
    else:
        # 群聊回复
        request = (
            ReplyMessageRequest.builder()
            .message_id(data.event.message.message_id)
            .request_body(
                ReplyMessageRequestBody.builder()
                .content(content)
                .msg_type("text")
                .build()
            )
            .build()
        )
        response = client.im.v1.message.reply(request)
        if not response.success():
            raise Exception(f"回复失败: {response.msg}")


# ========== 下面全部是你原始原生飞书代码 一动没动 ==========
event_handler = (
    lark.EventDispatcherHandler.builder("", "")
    .register_p2_im_message_receive_v1(do_p2_im_message_receive_v1)
    .build()
)

client = lark.Client.builder().app_id(lark.APP_ID).app_secret(lark.APP_SECRET).build()
wsClient = lark.ws.Client(
    lark.APP_ID,
    lark.APP_SECRET,
    event_handler=event_handler,
    log_level=lark.LogLevel.DEBUG,
)

def main():
    wsClient.start()

if __name__ == "__main__":
    main()