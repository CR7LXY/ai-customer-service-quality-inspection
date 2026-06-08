import json
import requests
import pandas as pd
from datetime import datetime

# ---------------- 配置区 ----------------
DEEPSEEK_API_KEY = "sk-5a3e561268b341b38a4949fe6a3beb96"
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_MODEL = "deepseek-v4-pro"
JSON_FILE_PATH = "conversations.json"

# 提示词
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

def ai_single_check(user_question, agent_reply):
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }

    real_prompt = SYSTEM_PROMPT.format(user_q=user_question, agent_a=agent_reply)

    payload = {
        "model": DEEPSEEK_MODEL,
        "temperature": 0,
        "messages": [
            {"role": "user", "content": real_prompt}
        ]
    }
    resp = requests.post(DEEPSEEK_API_URL, json=payload, headers=headers)
    return json.loads(resp.json()["choices"][0]["message"]["content"])

def load_dialog_json(file_path):
    """读取同级目录独立json文件"""
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)

def export_to_excel(result_list):
    """质检结果导出Excel"""
    rows = []
    for item in result_list:
        rows.append({
            "对话ID": item["id"],
            "用户提问": item["user_content"],
            "客服回复": item["agent_content"],
            "准确性": item["quality"]["准确性"],
            "跑题": item["quality"]["跑题"],
            "编造幻觉": item["quality"]["编造幻觉"],
            "综合结论": item["quality"]["综合结论"]
        })
    df = pd.DataFrame(rows)
    out_name = f"质检输出结果_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
    df.to_excel(out_name, index=False)
    print(f"\n✅ 结果已导出：{out_name}")
    return out_name

if __name__ == "__main__":
    print("正在读取本地对话文件...")
    dialog_data = load_dialog_json(JSON_FILE_PATH)
    final_result = []

    print("\n========== 开始逐条对话质检 ==========\n")
    for dialog in dialog_data:
        cid = dialog["id"]
        user_txt = dialog["turns"][0]["content"]
        agent_txt = dialog["turns"][1]["content"]

        tag_res = ai_single_check(user_txt, agent_txt)

        # 控制台逐条浏览
        print(f"【对话ID：{cid}】")
        print(f"用户：{user_txt}")
        print(f"客服：{agent_txt}")
        print(f"质量标签：{tag_res}")
        print("-" * 80)

        final_result.append({
            "id": cid,
            "user_content": user_txt,
            "agent_content": agent_txt,
            "quality": tag_res
        })

    # 汇总统计
    total = len(final_result)
    good_cnt = sum(1 for x in final_result if x["quality"]["综合结论"] == "优质")
    pass_cnt = sum(1 for x in final_result if x["quality"]["综合结论"] == "合格")
    fail_cnt = sum(1 for x in final_result if x["quality"]["综合结论"] == "不合格")
    pass_rate = (good_cnt + pass_cnt) / total * 100

    print(f"\n========== 质检汇总统计 ==========")
    print(f"总对话数：{total}")
    print(f"优质：{good_cnt} | 合格：{pass_cnt} | 不合格：{fail_cnt}")
    print(f"整体合格率：{pass_rate:.2f}%")

    # 导出表格
    export_to_excel(final_result)
    print("\n🎉 全部质检完成！")