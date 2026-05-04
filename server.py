import json
import os
from typing import Any, Dict, List

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

load_dotenv()

app = Flask(__name__)
CORS(app)


def evaluate_rule_risk(data: Dict[str, Any]) -> Dict[str, Any]:
    score = 0
    factors: List[str] = []

    temperature = float(data.get("temperature", 0))
    humidity = float(data.get("humidity", 0))
    wind_speed = float(data.get("windSpeed", 0))
    altitude = float(data.get("altitude", 0))
    precipitation = float(data.get("precipitation", 0))
    precip_type = data.get("precipType", "无降水")
    history = data.get("history", "无明显历史覆冰记录")

    if -8 <= temperature <= 0:
        score += 25
        factors.append("温度处于易覆冰区间")
    elif temperature < -8:
        score += 12
        factors.append("温度较低，需关注积雪或霜冻影响")
    elif 0 < temperature <= 3:
        score += 10
        factors.append("温度接近冰点")

    if humidity >= 90:
        score += 20
        factors.append("空气湿度高")
    elif humidity >= 80:
        score += 12
        factors.append("空气湿度较高")

    if precip_type in ["冻雨", "雨夹雪"]:
        score += 25
        factors.append("存在冻雨或雨夹雪")
    elif precip_type == "降雪":
        score += 15
        factors.append("存在降雪过程")
    elif precip_type == "小雨":
        score += 8
        factors.append("存在降水过程")

    if precipitation >= 10:
        score += 12
        factors.append("24小时降水量较大")
    elif precipitation > 0:
        score += 6
        factors.append("存在一定降水量")

    if 4 <= wind_speed <= 12:
        score += 10
        factors.append("风速可能促进过冷水滴碰撞积冰")
    elif wind_speed > 12:
        score += 6
        factors.append("风速较大，需关注线路舞动风险")

    if altitude >= 1000:
        score += 10
        factors.append("高海拔区段覆冰风险较高")
    elif altitude >= 600:
        score += 5
        factors.append("中高海拔区段需关注局地覆冰")

    if history == "历史覆冰频发":
        score += 15
        factors.append("历史覆冰频发")
    elif history == "偶发覆冰":
        score += 8
        factors.append("存在历史覆冰记录")

    score = min(score, 100)

    if score >= 70:
        risk_level = "高风险"
        action_level = "立即预警"
    elif score >= 40:
        risk_level = "中风险"
        action_level = "加强巡检"
    else:
        risk_level = "低风险"
        action_level = "常规监测"

    return {
        "score": score,
        "riskLevel": risk_level,
        "actionLevel": action_level,
        "factors": factors,
    }


def call_doubao_agent(data: Dict[str, Any], rule_result: Dict[str, Any]) -> str:
    api_key = os.getenv("ARK_API_KEY")
    model = os.getenv("ARK_MODEL")

    if not api_key or not model:
        return build_fallback_report(data, rule_result)

    system_prompt = (
        "你是一个电力系统输电线路覆冰风险预警AI Agent。"
        "你的任务是根据气象数据、线路环境和规则模型初判结果，"
        "生成专业、清晰、适合运维人员阅读的中文覆冰风险预警报告。"
        "不要夸大结论，要说明这是原型系统分析结果。"
    )

    user_prompt = f"""
请根据以下数据生成《输电线路覆冰风险预警报告》。

输入数据：
{json.dumps(data, ensure_ascii=False, indent=2)}

规则模型初判：
{json.dumps(rule_result, ensure_ascii=False, indent=2)}

报告要求：
1. 包含监测对象、气象条件、风险等级、主要风险因子。
2. 给出巡检、监测、除冰或应急建议。
3. 语言要像正式项目报告，不要太口语化。
4. 字数控制在 500-800 字。
"""

    response = requests.post(
        "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        },
        timeout=60,
    )

    response.raise_for_status()
    payload = response.json()
    return payload["choices"][0]["message"]["content"]

def build_fallback_report(data: Dict[str, Any], result: Dict[str, Any]) -> str:
    suggestions = []
    if result["riskLevel"] == "高风险":
        suggestions = [
            "建议立即发布覆冰风险预警，通知运维人员关注重点区段。",
            "建议提高在线监测频率，必要时安排无人机巡检或人工巡检。",
            "建议提前准备除冰、融冰和应急抢修资源。",
            "重点关注高海拔、迎风坡、跨越区段以及历史覆冰严重区域。",
        ]
    elif result["riskLevel"] == "中风险":
        suggestions = [
            "建议加强监测，关注气象条件是否进一步恶化。",
            "建议对历史覆冰区段进行重点排查。",
            "如温度继续下降或出现冻雨，应及时升级预警等级。",
        ]
    else:
        suggestions = [
            "建议维持常规监测，继续跟踪温度、湿度和降水变化。",
            "暂不建议启动大规模除冰或应急处置流程。",
        ]

    return f"""输电线路覆冰风险预警报告

一、监测对象
线路名称：{data.get("lineName")}
监测区域：{data.get("region")}

二、气象输入数据
温度：{data.get("temperature")} ℃
相对湿度：{data.get("humidity")} %
风速：{data.get("windSpeed")} m/s
海拔：{data.get("altitude")} m
降水类型：{data.get("precipType")}
24小时降水量：{data.get("precipitation")} mm
历史覆冰情况：{data.get("history")}

三、AI Agent 分析结论
系统综合分析温度、湿度、降水、风速、海拔和历史覆冰情况后，得到覆冰风险分为 {result["score"]}/100，风险等级为【{result["riskLevel"]}】。

主要风险因子：{"、".join(result["factors"]) if result["factors"] else "暂无明显高风险因子"}。

四、预警与运维建议
{chr(10).join(f"{i + 1}. {item}" for i, item in enumerate(suggestions))}

五、补充说明
{data.get("notes", "无")}

六、系统说明
本报告由输电线路覆冰风险预警 AI Agent 原型自动生成。当前系统采用“规则模型初判 + 大模型报告生成”的方式，后续可接入实时气象数据 API、覆冰图像识别模型和历史运维数据库，提高工程实用性。
"""


@app.route("/analyze", methods=["POST"])
def analyze() -> Any:
    data = request.get_json(force=True)
    rule_result = evaluate_rule_risk(data)

    try:
        report = call_doubao_agent(data, rule_result)
    except Exception as exc:
        report = build_fallback_report(data, rule_result) + f"\n\n提示：大模型 API 调用失败，已使用本地规则报告。错误信息：{exc}"

    workflow = [
        "<strong>数据读取 Agent：</strong>读取线路名称、监测区域、温度、湿度、风速、海拔、降水和历史覆冰记录。",
        "<strong>规则初判 Agent：</strong>根据低温、高湿、冻雨、雨夹雪、高海拔和历史覆冰记录计算风险分。",
        "<strong>大模型分析 Agent：</strong>结合规则初判结果生成风险解释、预警结论和运维建议。",
        "<strong>报告生成 Agent：</strong>输出可用于展示、申请材料或原型验证的覆冰风险预警报告。",
    ]

    return jsonify({
        "score": rule_result["score"],
        "riskLevel": rule_result["riskLevel"],
        "actionLevel": rule_result["actionLevel"],
        "factors": rule_result["factors"],
        "workflow": workflow,
        "report": report,
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)
