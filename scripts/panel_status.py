#!/usr/bin/env python3
"""防降智养护面板状态：本地可测指标估算，不冒充 Muse 内部上下文。

口径明说：只测本地文件量、技能数与规则一致性；回复质量、积压与
真实上下文占用测不到，须结合对话自查。每个扣分都带原因（学
ai-agent-observatory「分数必须带解释」与 AgentWatch 分项加权思路，
只借逻辑、不复制代码）。分级：>=90正常 70~89注意 50~69预警 <50严重，
扣分项分档累加，预警/严重可达，不再是永远100的假面板。
"""
import json, os, glob, datetime

def level_for(score):
    return "正常" if score >= 90 else "注意" if score >= 70 else "预警" if score >= 50 else "严重"

def main():
    home = os.path.expanduser("~")
    def size(p):
        f = os.path.join(home, p)
        return os.path.getsize(f) if os.path.exists(f) else 0
    skills = len(glob.glob(os.path.join(home, "workspace/custom-skills/*/SKILL.md")))
    mem_paths = glob.glob(os.path.join(home, "memory/**/*.md"), recursive=True)
    memory_files = len(mem_paths)
    memory_total_kb = round(sum(os.path.getsize(p) for p in mem_paths) / 1024, 1)
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d")
    today_kb = round(size(f"memory/{today}.md") / 1024, 1)
    agents_kb = round(size("AGENTS.md") / 1024, 1)
    memory_kb = round(size("MEMORY.md") / 1024, 1)

    score = 100
    breakdown = []  # 每项: {item, delta, reason}，无扣分也留痕
    def deduct(item, delta, reason):
        nonlocal score
        score -= delta
        breakdown.append({"item": item, "delta": -delta, "reason": reason})

    # 分档扣分：越偏离阈值扣越多，极端情况下可达预警/严重
    if memory_kb > 120: deduct("MEMORY.md", 20, f"MEMORY.md {memory_kb}KB 严重偏大，须整理摘要")
    elif memory_kb > 60: deduct("MEMORY.md", 10, f"MEMORY.md {memory_kb}KB 偏大，建议整理摘要")
    if agents_kb > 60: deduct("AGENTS.md", 15, f"AGENTS.md {agents_kb}KB 严重偏大，须合并规则")
    elif agents_kb > 30: deduct("AGENTS.md", 5, f"AGENTS.md {agents_kb}KB 偏大，建议合并规则")
    if skills > 200: deduct("技能数", 15, f"技能 {skills} 个过多，路由易错")
    elif skills > 150: deduct("技能数", 5, f"技能 {skills} 个偏多，注意路由准确")
    elif skills > 120: deduct("技能数", 3, f"技能 {skills} 个已超120，路由需盯紧")
    if today_kb > 300: deduct("当日记忆", 15, f"当日记忆 {today_kb}KB 过大，闲聊正事须分开整理")
    elif today_kb > 150: deduct("当日记忆", 5, f"当日记忆 {today_kb}KB 偏大，注意整理摘要")
    if memory_total_kb > 3000: deduct("记忆总量", 15, f"记忆总量 {memory_total_kb}KB 过大")
    elif memory_total_kb > 1000: deduct("记忆总量", 5, f"记忆总量 {memory_total_kb}KB 偏大，旧状态须归档更新")
    # 规则一致性：老板定版每1小时，本地 GitHub 仓库副本若还写旧周期即漂移
    drift = []
    stale = ("每" + "5小时", "约" + "5小时", "每" + "3小时", "约" + "3小时")  # 拼接避免脚本自身字面量误报
    for rel in ("workspace/apps/ai-anti-degradation/SKILL.md",
                "workspace/apps/ai-anti-degradation/README.md",
                "workspace/custom-skills/anti-degradation-care/SKILL.md"):
        p = os.path.join(home, rel)
        if os.path.exists(p):
            with open(p, encoding="utf-8", errors="ignore") as f:
                text = f.read()
            if any(k in text for k in stale):
                drift.append(rel)
    if drift:
        deduct("规则一致性", 10, f"仍写旧周期（定版每1小时）: {', '.join(drift)}")

    score = max(0, score)
    reasons = [b["reason"] for b in breakdown] or ["各项指标在阈值内"]
    print(json.dumps({
        "time": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec="seconds"),
        "score": score, "level": level_for(score), "skills": skills,
        "memory_files": memory_files, "agents_kb": agents_kb, "memory_kb": memory_kb,
        "memory_total_kb": memory_total_kb, "today_memory_kb": today_kb,
        "rule_drift_files": drift, "breakdown": breakdown, "reasons": reasons,
        "note": "本地估算，非 Muse 内部真实上下文；回复质量与积压需结合对话自查，分数是产品判断不是科学测量",
        "next_check": "约1小时后（每1小时定时）",
    }, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
