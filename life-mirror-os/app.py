import streamlit as st
import json
import os
import requests
from datetime import date

CONFIG_FILE = "config.json"
NOTION_VERSION = "2022-06-28"

# ── Notion helpers ─────────────────────────────────────────────────────────────

def headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Notion-Version": NOTION_VERSION,
    }

def rt(text):
    """Rich text block."""
    return [{"text": {"content": text}}] if text else []

def create_db(token, parent_id, title, schema):
    r = requests.post(
        "https://api.notion.com/v1/databases",
        headers=headers(token),
        json={
            "parent": {"type": "page_id", "page_id": parent_id},
            "title": [{"type": "text", "text": {"content": title}}],
            "properties": schema,
        },
    )
    r.raise_for_status()
    return r.json()["id"]

def add_page(token, db_id, props, body_md=""):
    children = []
    if body_md:
        children = [
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"type": "text", "text": {"content": body_md}}]},
            }
        ]
    r = requests.post(
        "https://api.notion.com/v1/pages",
        headers=headers(token),
        json={"parent": {"database_id": db_id}, "properties": props, "children": children},
    )
    r.raise_for_status()
    return r.json().get("url", "")

# ── Config ─────────────────────────────────────────────────────────────────────

def load_cfg():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}

def save_cfg(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

# ── Database schemas ───────────────────────────────────────────────────────────

def sel(opts):
    return {"select": {"options": [{"name": o} for o in opts]}}

def msel(opts):
    return {"multi_select": {"options": [{"name": o} for o in opts]}}

DOMAINS = ["科研", "人际", "决策", "创业", "情绪", "领导力", "道德", "金钱", "权力"]

SCHEMAS = {
    "mirror_cases": (
        "Mirror Cases｜镜像案例",
        {
            "Title": {"title": {}},
            "Type": sel(["人物镜子", "身边镜子", "历史事件", "新闻事件", "自我经历", "科研案例", "创业案例"]),
            "Source": sel(["亲身观察", "朋友讲述", "新闻", "书籍", "论文", "访谈", "NotebookLM"]),
            "Privacy Level": sel(["公开", "匿名化", "私密"]),
            "Domain": msel(DOMAINS),
            "Main Question": {"rich_text": {}},
            "What Happened": {"rich_text": {}},
            "Context": {"rich_text": {}},
            "Actors": {"rich_text": {}},
            "Constraint": {"rich_text": {}},
            "Decision or Reaction": {"rich_text": {}},
            "Consequence": {"rich_text": {}},
            "Hidden Pattern": {"rich_text": {}},
            "Lesson": {"rich_text": {}},
            "Warning": {"rich_text": {}},
            "My Mirror": {"rich_text": {}},
            "Review Date": {"date": {}},
        },
    ),
    "patterns": (
        "Patterns｜人性模式库",
        {
            "Pattern": {"title": {}},
            "Description": {"rich_text": {}},
            "Domain": msel(DOMAINS + ["组织"]),
            "Trigger Condition": {"rich_text": {}},
            "Why It Happens": {"rich_text": {}},
            "Frequency": sel(["极其常见", "常见", "偶发", "罕见"]),
            "Example Cases": {"rich_text": {}},
            "My Personal Reminder": {"rich_text": {}},
        },
    ),
    "principles": (
        "Principles｜原则库",
        {
            "Principle": {"title": {}},
            "Core Statement": {"rich_text": {}},
            "When to Apply": {"rich_text": {}},
            "When NOT to Apply": {"rich_text": {}},
            "Misuse Risk": {"rich_text": {}},
            "Domain": msel(DOMAINS),
            "Confidence": sel(["试验中", "有效", "核心原则", "已推翻"]),
            "Source Cases": {"rich_text": {}},
        },
    ),
    "experiments": (
        "Experiments｜行动实验",
        {
            "Experiment": {"title": {}},
            "Hypothesis": {"rich_text": {}},
            "Action": {"rich_text": {}},
            "Success Metric": {"rich_text": {}},
            "Result": {"rich_text": {}},
            "Lesson Learned": {"rich_text": {}},
            "Principle Tested": {"rich_text": {}},
            "Status": sel(["计划中", "进行中", "已完成", "暂停", "放弃"]),
            "Start Date": {"date": {}},
            "Deadline": {"date": {}},
        },
    ),
    "reflections": (
        "Reflections｜日常反思",
        {
            "Title": {"title": {}},
            "Type": sel(["Daily Mirror", "Weekly Review", "Deep Dive"]),
            "Date": {"date": {}},
            "Mirror Category": sel(["人物镜子", "身边镜子", "历史事件", "新闻事件", "自我经历"]),
            "Triggered By": {"rich_text": {}},
            "Emotional Reaction": sel(["佩服", "羡慕", "反感", "困惑", "警觉", "感动", "不安"]),
            "Key Insight": {"rich_text": {}},
            "Pattern Spotted": {"rich_text": {}},
            "My Mirror": {"rich_text": {}},
            "Principle Draft": {"rich_text": {}},
            "Next Action": {"rich_text": {}},
        },
    ),
}

# ── Setup page ─────────────────────────────────────────────────────────────────

def setup_page():
    st.title("🪞 以人为镜 Life Mirror OS")
    st.subheader("首次设置")

    st.markdown("""
**步骤：**
1. 打开 [notion.so/my-integrations](https://www.notion.so/my-integrations) → 新建 integration → 复制 **Internal Integration Secret**
2. 在 Notion 里新建一个空白页面（作为所有数据库的父页面）
3. 点击该页面右上角 `...` → **Connect to** → 选择你刚创建的 integration
4. 复制该页面 URL 最后的 32 位 ID，例如 `notion.so/My-Page-**abc123def456...**`
""")

    with st.form("setup_form"):
        token = st.text_input("Notion Integration Secret", type="password", placeholder="secret_xxx...")
        parent_raw = st.text_input("父页面 ID 或 URL", placeholder="abc123def456... 或完整 URL")
        submit = st.form_submit_button("🚀 初始化系统（自动创建所有数据库）")

    if submit:
        if not token or not parent_raw:
            st.error("请填写所有字段")
            return

        # Extract page ID from URL if needed
        parent_id = parent_raw.strip().split("-")[-1].split("?")[0]
        if "/" in parent_id:
            parent_id = parent_id.split("/")[-1]

        cfg = {"token": token, "parent_id": parent_id}

        progress = st.progress(0, text="正在创建数据库...")
        keys = list(SCHEMAS.keys())
        errors = []
        for i, key in enumerate(keys):
            title, schema = SCHEMAS[key]
            try:
                db_id = create_db(token, parent_id, title, schema)
                cfg[f"{key}_db"] = db_id
                progress.progress((i + 1) / len(keys), text=f"✅ {title}")
            except Exception as e:
                errors.append(f"{title}: {e}")

        if errors:
            st.error("部分数据库创建失败：\n" + "\n".join(errors))
            st.info("常见原因：没有把 integration 连接到父页面。请检查步骤 3。")
        else:
            save_cfg(cfg)
            st.success("✅ 全部完成！请刷新页面开始使用。")
            st.balloons()

# ── Forms ──────────────────────────────────────────────────────────────────────

def daily_mirror(cfg):
    st.header("🌅 Daily Mirror")
    st.caption("每天 5 分钟，把今天触动你的人/事记录下来。")

    with st.form("daily"):
        title = st.text_input("今天的标题", placeholder="例：组会上被突然打断")
        col1, col2 = st.columns(2)
        category = col1.selectbox("镜子类型", ["人物镜子", "身边镜子", "历史事件", "新闻事件", "自我经历"])
        emotion = col2.selectbox("第一反应", ["佩服", "羡慕", "反感", "困惑", "警觉", "感动", "不安"])

        triggered = st.text_area("今天什么人/事触动了你？", height=80)
        insight = st.text_area("最重要的一个洞察", height=80)
        pattern = st.text_area("看见了什么模式？", height=60)
        mirror = st.text_area("照见了我自己的什么？", height=60)
        principle = st.text_area("可以提炼成什么原则？（草稿）", height=60)
        action = st.text_area("下一步可以做什么？", height=60)

        submit = st.form_submit_button("📝 保存到 Notion", type="primary")

    if submit and title:
        props = {
            "Title": {"title": rt(title)},
            "Type": {"select": {"name": "Daily Mirror"}},
            "Date": {"date": {"start": str(date.today())}},
            "Mirror Category": {"select": {"name": category}},
            "Emotional Reaction": {"select": {"name": emotion}},
            "Triggered By": {"rich_text": rt(triggered)},
            "Key Insight": {"rich_text": rt(insight)},
            "Pattern Spotted": {"rich_text": rt(pattern)},
            "My Mirror": {"rich_text": rt(mirror)},
            "Principle Draft": {"rich_text": rt(principle)},
            "Next Action": {"rich_text": rt(action)},
        }
        try:
            url = add_page(cfg["token"], cfg["reflections_db"], props)
            st.success(f"✅ 已保存！[在 Notion 中查看]({url})")
        except Exception as e:
            st.error(f"保存失败：{e}")


def mirror_case(cfg):
    st.header("📖 Mirror Case｜镜像案例")
    st.caption("详细记录一个人物、事件或身边故事，用 5 层框架分析。")

    with st.form("case"):
        title = st.text_input("案例标题", placeholder="例：Oppenheimer 与曼哈顿计划")

        col1, col2, col3 = st.columns(3)
        c_type = col1.selectbox("类型", ["人物镜子", "身边镜子", "历史事件", "新闻事件", "自我经历", "科研案例", "创业案例"])
        c_source = col2.selectbox("来源", ["亲身观察", "朋友讲述", "新闻", "书籍", "论文", "访谈", "NotebookLM"])
        c_privacy = col3.selectbox("隐私级别", ["公开", "匿名化", "私密"])

        domains = st.multiselect("领域", DOMAINS)
        main_q = st.text_area("核心问题：这个案例让我想理解什么？", height=60)

        st.divider()
        st.markdown("**Level 1 — 事实层**")
        what = st.text_area("发生了什么？（谁、什么背景、发生了什么、结果是什么）", height=100)
        actors = st.text_area("涉及哪些角色？（身边人请用代号：Labmate A、Friend B）", height=60)
        context = st.text_area("背景是什么？", height=60)
        constraint = st.text_area("当事人受到什么约束？", height=60)
        reaction = st.text_area("当事人做了什么 / 有什么反应？", height=60)
        consequence = st.text_area("结果是什么？", height=60)

        st.divider()
        st.markdown("**Level 2-3 — 解释层 + 结构层**")
        pattern = st.text_area("背后的模式是什么？（不要急着下道德判断，先列可能解释）", height=100)

        st.divider()
        st.markdown("**Level 4-5 — 以人为镜 + 原则**")
        my_mirror = st.text_area("这件事照见了我的什么？（欲望 / 恐惧 / 盲点 / 成长机会）", height=100)
        lesson = st.text_area("我能学到什么？", height=60)
        warning = st.text_area("我需要警惕什么？", height=60)

        review_date = st.date_input("复盘日期（留空也可以）", value=None)

        submit = st.form_submit_button("📝 保存到 Notion", type="primary")

    if submit and title:
        props = {
            "Title": {"title": rt(title)},
            "Type": {"select": {"name": c_type}},
            "Source": {"select": {"name": c_source}},
            "Privacy Level": {"select": {"name": c_privacy}},
            "Domain": {"multi_select": [{"name": d} for d in domains]},
            "Main Question": {"rich_text": rt(main_q)},
            "What Happened": {"rich_text": rt(what)},
            "Context": {"rich_text": rt(context)},
            "Actors": {"rich_text": rt(actors)},
            "Constraint": {"rich_text": rt(constraint)},
            "Decision or Reaction": {"rich_text": rt(reaction)},
            "Consequence": {"rich_text": rt(consequence)},
            "Hidden Pattern": {"rich_text": rt(pattern)},
            "Lesson": {"rich_text": rt(lesson)},
            "Warning": {"rich_text": rt(warning)},
            "My Mirror": {"rich_text": rt(my_mirror)},
        }
        if review_date:
            props["Review Date"] = {"date": {"start": str(review_date)}}
        try:
            url = add_page(cfg["token"], cfg["mirror_cases_db"], props)
            st.success(f"✅ 已保存！[在 Notion 中查看]({url})")
        except Exception as e:
            st.error(f"保存失败：{e}")


def pattern_form(cfg):
    st.header("🔄 Pattern｜人性模式")
    st.caption("记录反复出现的人性、组织、社会、心理模式。")

    with st.form("pattern"):
        name = st.text_input("模式名称", placeholder="例：被忽视触发撤退")
        desc = st.text_area("描述（一两句话）", height=80)
        domains = st.multiselect("领域", DOMAINS + ["组织"])
        trigger = st.text_area("在什么情况下出现？", height=60)
        why = st.text_area("背后的心理 / 结构原因？", height=80)
        freq = st.selectbox("出现频率", ["极其常见", "常见", "偶发", "罕见"])
        cases = st.text_area("哪些案例出现过这个模式？", height=60)
        reminder = st.text_area("这个模式提醒我什么？", height=80)
        submit = st.form_submit_button("📝 保存到 Notion", type="primary")

    if submit and name:
        props = {
            "Pattern": {"title": rt(name)},
            "Description": {"rich_text": rt(desc)},
            "Domain": {"multi_select": [{"name": d} for d in domains]},
            "Trigger Condition": {"rich_text": rt(trigger)},
            "Why It Happens": {"rich_text": rt(why)},
            "Frequency": {"select": {"name": freq}},
            "Example Cases": {"rich_text": rt(cases)},
            "My Personal Reminder": {"rich_text": rt(reminder)},
        }
        try:
            url = add_page(cfg["token"], cfg["patterns_db"], props)
            st.success(f"✅ 已保存！[在 Notion 中查看]({url})")
        except Exception as e:
            st.error(f"保存失败：{e}")


def principle_form(cfg):
    st.header("💡 Principle｜原则")
    st.caption("提炼可操作的人生原则——不是道理，是经过测试的行为准则。")

    with st.form("principle"):
        name = st.text_input("原则名称", placeholder="例：被打断时，先接回表达，再决定是否撤退")
        core = st.text_area("核心陈述（一句话）", height=60)
        when_yes = st.text_area("适用于什么场景？", height=80)
        when_no = st.text_area("不适用于什么场景？（这很重要）", height=80)
        risk = st.text_area("误用风险？", height=60)
        domains = st.multiselect("领域", DOMAINS)
        confidence = st.selectbox("置信度", ["试验中", "有效", "核心原则", "已推翻"])
        source = st.text_area("来自哪些案例？", height=60)
        submit = st.form_submit_button("📝 保存到 Notion", type="primary")

    if submit and name:
        props = {
            "Principle": {"title": rt(name)},
            "Core Statement": {"rich_text": rt(core)},
            "When to Apply": {"rich_text": rt(when_yes)},
            "When NOT to Apply": {"rich_text": rt(when_no)},
            "Misuse Risk": {"rich_text": rt(risk)},
            "Domain": {"multi_select": [{"name": d} for d in domains]},
            "Confidence": {"select": {"name": confidence}},
            "Source Cases": {"rich_text": rt(source)},
        }
        try:
            url = add_page(cfg["token"], cfg["principles_db"], props)
            st.success(f"✅ 已保存！[在 Notion 中查看]({url})")
        except Exception as e:
            st.error(f"保存失败：{e}")


def experiment_form(cfg):
    st.header("🧪 Experiment｜行动实验")
    st.caption("把原则变成行动——每个实验都是一次真实的自我测试。")

    with st.form("experiment"):
        name = st.text_input("实验名称", placeholder="例：被打断时用一句话接回表达")
        hypothesis = st.text_area("假设：如果我做 X，会发生 Y", height=80)
        action = st.text_area("具体要做什么？（越具体越好）", height=80)
        metric = st.text_area("如何判断这个实验有没有用？", height=60)
        principle_tested = st.text_input("在测试哪个原则？")
        col1, col2 = st.columns(2)
        start = col1.date_input("开始日期", value=date.today())
        deadline = col2.date_input("截止日期", value=None)
        status = st.selectbox("状态", ["计划中", "进行中", "已完成", "暂停", "放弃"])
        submit = st.form_submit_button("📝 保存到 Notion", type="primary")

    if submit and name:
        props = {
            "Experiment": {"title": rt(name)},
            "Hypothesis": {"rich_text": rt(hypothesis)},
            "Action": {"rich_text": rt(action)},
            "Success Metric": {"rich_text": rt(metric)},
            "Principle Tested": {"rich_text": rt(principle_tested)},
            "Status": {"select": {"name": status}},
            "Start Date": {"date": {"start": str(start)}},
        }
        if deadline:
            props["Deadline"] = {"date": {"start": str(deadline)}}
        try:
            url = add_page(cfg["token"], cfg["experiments_db"], props)
            st.success(f"✅ 已保存！[在 Notion 中查看]({url})")
        except Exception as e:
            st.error(f"保存失败：{e}")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    st.set_page_config(
        page_title="以人为镜 Life Mirror OS",
        page_icon="🪞",
        layout="wide",
    )

    cfg = load_cfg()

    if not cfg.get("token"):
        setup_page()
        return

    with st.sidebar:
        st.title("🪞 以人为镜")
        st.caption("Life Mirror OS")
        st.divider()
        st.markdown("""
**闭环**
```
Case → Pattern
  → Principle
    → Experiment
      → Reflection
```
        """)
        st.divider()
        if st.button("⚙️ 重置设置"):
            os.remove(CONFIG_FILE)
            st.rerun()

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🌅 Daily Mirror",
        "📖 Mirror Case",
        "🔄 Pattern",
        "💡 Principle",
        "🧪 Experiment",
    ])

    with tab1:
        daily_mirror(cfg)
    with tab2:
        mirror_case(cfg)
    with tab3:
        pattern_form(cfg)
    with tab4:
        principle_form(cfg)
    with tab5:
        experiment_form(cfg)


if __name__ == "__main__":
    main()
