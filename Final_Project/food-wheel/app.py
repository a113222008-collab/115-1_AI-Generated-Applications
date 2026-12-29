import json
import math
import random
import re
import time
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

MAX_ASKS = 10
CSV_PATH = Path(__file__).parent / "restaurants.csv"
load_dotenv(Path(__file__).parent / ".env")
COLORS = ["#ffd166", "#ef8354", "#8ecae6", "#b5d99c", "#f4a6b8", "#cdb4db"]

st.set_page_config(page_title="外食決策轉盤", page_icon="🍜")


def secret(name, default=None):
    import os
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)


@st.cache_data
def load_data():
    return pd.read_csv(CSV_PATH)


df = load_data()
CATEGORIES = sorted(df["類別"].unique())

TOOL = {
    "type": "function",
    "name": "search_restaurants",
    "description": "依條件從餐廳清單篩選候選店家。使用者沒提到的條件填 null。",
    "strict": True,
    "parameters": {
        "type": "object",
        "properties": {
            "max_price": {"type": ["integer", "null"], "description": "每人預算上限（元），50到2000。只有使用者明確說出金額時才填；「很窮」「便宜」等沒有數字的說法一律填 null"},
            "max_walk": {"type": ["integer", "null"], "description": "步行分鐘上限，1到60"},
            "category": {"type": ["string", "null"], "enum": CATEGORIES + [None]},
            "exclude_spicy": {"type": "boolean", "description": "不吃辣時為 true"},
        },
        "required": ["max_price", "max_walk", "category", "exclude_spicy"],
        "additionalProperties": False,
    },
}

SYSTEM = (
    "你是外食決策助理，只回答吃什麼相關的問題，使用繁體中文。"
    "使用者要找餐廳時呼叫 search_restaurants；打招呼或範圍外的問題直接簡短回答，不呼叫工具。"
    "只能依工具結果描述店家，不得編造店名、價格或營業時間。清單沒有的條件要說明無法篩選。"
    "拿到結果後用兩句話說明篩了什麼、有幾家候選，不要替使用者選。"
    "使用者沒有說出金額時，不得自行設定預算。"
)


def check_args(args):
    """模型給的參數一律檢查後才執行。"""
    for key, low, high in (("max_price", 50, 2000), ("max_walk", 1, 60)):
        value = args.get(key)
        if value is not None and (type(value) is not int or not low <= value <= high):
            raise ValueError(f"{key} 需介於 {low} 到 {high}")
    if args.get("category") not in CATEGORIES + [None]:
        raise ValueError("沒有這個類別")
    if type(args.get("exclude_spicy")) is not bool:
        raise ValueError("exclude_spicy 需為布林值")


def search(args):
    check_args(args)
    result = df
    if args["max_price"] is not None:
        result = result[result["價格"] <= args["max_price"]]
    if args["max_walk"] is not None:
        result = result[result["步行分鐘"] <= args["max_walk"]]
    if args["category"]:
        result = result[result["類別"] == args["category"]]
    if args["exclude_spicy"]:
        result = result[result["辣"] == "否"]
    return result.to_dict("records")


def ask(question):
    """回傳 (回答文字, 候選清單或 None)。最多 2 次 API、1 次工具。"""
    client = OpenAI(api_key=secret("OPENAI_API_KEY"), timeout=60)
    model = secret("OPENAI_MODEL", "gpt-6-luna")
    messages = [{"role": "user", "content": question}]
    first = client.responses.create(
        model=model, instructions=SYSTEM, input=messages, tools=[TOOL],
        parallel_tool_calls=False, max_output_tokens=2000,
    )
    call = next((x for x in first.output if x.type == "function_call"), None)
    if call is None:
        return first.output_text, None
    try:
        rows = search(json.loads(call.arguments))
        output = {"count": len(rows), "restaurants": rows}
    except ValueError as error:
        rows, output = None, {"error": str(error)}
    second = client.responses.create(
        model=model, instructions=SYSTEM, max_output_tokens=2000,
        input=messages + first.output + [{
            "type": "function_call_output",
            "call_id": call.call_id,
            "output": json.dumps(output, ensure_ascii=False),
        }],
    )
    return second.output_text, rows


def ask_mock(question):
    """模擬模式：用簡單規則取代模型，不呼叫 API。只用來測畫面與流程。"""
    price = re.search(r"(負|-)?\s*(\d+)\s*(?:元|塊)", question)
    walk = re.search(r"(\d+)\s*分", question)
    category = next((c for c in CATEGORIES if c in question), None)
    if category is None and "拉麵" in question and "日式" in CATEGORIES:
        category = "日式"
    args = {
        "max_price": int(price[2]) * (-1 if price[1] else 1) if price else None,
        "max_walk": int(walk[1]) if walk else None,
        "category": category,
        "exclude_spicy": any(w in question for w in ("不吃辣", "不辣", "怕辣", "不能吃辣")),
    }
    if not any((price, walk, category, args["exclude_spicy"])):
        return "【模擬模式】沒有讀到篩選條件，候選清單不變。", None
    try:
        rows = search(args)
    except ValueError as error:
        return f"【模擬模式】條件有誤：{error}", None
    return f"【模擬模式】依規則篩選，共 {len(rows)} 家候選。", rows


def wheel(names, angle, spin):
    """畫出 SVG 轉盤；指針在正上方。"""
    step = 360 / len(names)

    def point(deg, r):
        rad = math.radians(deg - 90)
        return f"{r * math.cos(rad):.2f},{r * math.sin(rad):.2f}"

    parts = []
    for i, name in enumerate(names):
        color = COLORS[i % len(COLORS)]
        if len(names) % len(COLORS) == 1 and i == len(names) - 1:
            color = COLORS[2]
        if len(names) == 1:
            parts.append(f'<circle r="100" fill="{color}"/>')
        else:
            parts.append(
                f'<path d="M0,0 L{point(i * step, 100)} A100,100 0 0,1 '
                f'{point((i + 1) * step, 100)} Z" fill="{color}" stroke="white"/>'
            )
        parts.append(
            f'<text transform="rotate({(i + .5) * step - 90})" x="94" y="3" '
            f'text-anchor="end" font-size="8" fill="#222">{escape(name[:8])}</text>'
        )
    motion = ""
    if spin:
        motion = (
            f'<animateTransform attributeName="transform" type="rotate" from="0" '
            f'to="{angle}" dur="4s" fill="freeze" calcMode="spline" '
            f'keyTimes="0;1" keySplines="0.15 0.6 0.2 1"/>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-110 -115 220 225">'
        f'<g transform="rotate({angle})">{"".join(parts)}{motion}</g>'
        '<circle r="9" fill="white" stroke="#222" stroke-width="3"/>'
        '<path d="M-8,-112 L8,-112 L0,-94 Z" fill="#c1121f"/>'
        f"<!-- {random.random()} --></svg>"
    )


state = st.session_state
state.setdefault("rows", df.to_dict("records"))
state.setdefault("asks", 0)
state.setdefault("reply", "")
state.setdefault("winner", None)
state.setdefault("angle", 0.0)

st.title("今天吃什麼？")
st.caption("說出你的條件，篩出候選店家，再讓轉盤決定。")

use_api = st.checkbox(
    "啟用 OpenAI API",
    value=bool(secret("OPENAI_API_KEY")),
    help="關閉時用簡單規則模擬，不花費用，但看不懂口語說法。",
)
if not use_api:
    st.caption("目前是模擬模式：沒有使用 AI。")

with st.form("ask"):
    question = st.text_input("想吃什麼", placeholder="預算 120 元、走路 10 分鐘內、不吃辣", max_chars=200)
    sent = st.form_submit_button("篩選店家")
st.caption(f"本次還能篩選 {MAX_ASKS - state.asks} 次")

if sent and question.strip():
    if state.asks >= MAX_ASKS:
        st.warning("已達提問上限。轉盤仍可使用。")
    elif use_api and not secret("OPENAI_API_KEY"):
        st.error("尚未設定 OPENAI_API_KEY，請設定 .env（本機）或 Secrets（雲端）。")
    else:
        state.asks += 1
        try:
            with st.spinner("篩選中"):
                reply, rows = ask(question) if use_api else ask_mock(question)
            state.reply = reply
            if rows is not None:
                state.rows, state.winner, state.angle = rows, None, 0.0
            st.rerun()
        except Exception as error:
            st.error(f"呼叫 API 失敗（{type(error).__name__}），請稍後再試。")

if state.reply:
    st.info(state.reply)

rows = state.rows
if not rows:
    st.warning("沒有符合的店家，請放寬預算、距離或類別。")
    if st.button("恢復全部店家"):
        state.rows, state.reply, state.winner, state.angle = df.to_dict("records"), "", None, 0.0
        st.rerun()
    st.stop()

left, right = st.columns(2)
spin = left.button("轉！", type="primary", width="stretch")
if right.button("恢復全部店家", width="stretch"):
    state.rows, state.reply, state.winner, state.angle = df.to_dict("records"), "", None, 0.0
    st.rerun()

if spin:
    index = random.randrange(len(rows))
    step = 360 / len(rows)
    state.winner = rows[index]
    state.angle = 360 * 5 + 360 - (index + random.uniform(.15, .85)) * step

st.image(wheel([r["店名"] for r in rows], state.angle, spin), width=380)

if spin:
    time.sleep(4)
if state.winner:
    w = state.winner
    st.success(f"就吃 **{w['店名']}**：{w['類別']}，約 {w['價格']} 元，步行 {w['步行分鐘']} 分鐘")

with st.expander(f"候選清單（{len(rows)} 家）"):
    st.dataframe(pd.DataFrame(rows), hide_index=True)
