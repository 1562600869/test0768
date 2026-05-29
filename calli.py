#!/usr/bin/env python3
import sys
import json
import os
from datetime import date, datetime, timedelta

DATA_PATH = os.path.expanduser("~/.calligraphy.json")
VALID_STYLES = ("楷书", "行书", "草书", "隶书", "篆书", "魏碑")
VALID_LEVELS = ("初学", "入门", "进阶", "高级")


def load_data():
    if not os.path.exists(DATA_PATH):
        return {"members": {}, "checkins": []}
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def cmd_add_member(args):
    name = args[0]
    style = None
    level = None
    i = 1
    while i < len(args):
        if args[i] == "--style" and i + 1 < len(args):
            style = args[i + 1]
            i += 2
        elif args[i] == "--level" and i + 1 < len(args):
            level = args[i + 1]
            i += 2
        else:
            i += 1
    if not style or not level:
        print("错误：必须指定 --style 和 --level")
        sys.exit(1)
    if style not in VALID_STYLES:
        print(f"错误：书法风格只能是：{'/'.join(VALID_STYLES)}")
        sys.exit(1)
    if level not in VALID_LEVELS:
        print(f"错误：等级只能是：{'/'.join(VALID_LEVELS)}")
        sys.exit(1)
    data = load_data()
    if name in data["members"]:
        print(f"成员「{name}」已存在")
        sys.exit(1)
    data["members"][name] = {"style": style, "level": level, "joined": date.today().isoformat()}
    save_data(data)
    print(f"✅ 成员「{name}」已加入（{style}·{level}）")


def cmd_checkin(args):
    name = args[0]
    checkin_date = None
    image_url = None
    post = None
    i = 1
    while i < len(args):
        if args[i] == "--date" and i + 1 < len(args):
            checkin_date = args[i + 1]
            i += 2
        elif args[i] == "--image-url" and i + 1 < len(args):
            image_url = args[i + 1]
            i += 2
        elif args[i] == "--post" and i + 1 < len(args):
            post = args[i + 1]
            i += 2
        else:
            i += 1
    if not checkin_date:
        checkin_date = date.today().isoformat()
    if not image_url:
        print("错误：必须指定 --image-url")
        sys.exit(1)
    try:
        datetime.strptime(checkin_date, "%Y-%m-%d")
    except ValueError:
        print("错误：日期格式应为 YYYY-MM-DD")
        sys.exit(1)
    data = load_data()
    if name not in data["members"]:
        print(f"错误：成员「{name}」不存在，请先 add-member")
        sys.exit(1)
    for c in data["checkins"]:
        if c["name"] == name and c["date"] == checkin_date:
            print(f"「{name}」在 {checkin_date} 已打卡")
            sys.exit(1)
    data["checkins"].append({
        "name": name,
        "date": checkin_date,
        "image_url": image_url,
        "post": post or "",
    })
    save_data(data)
    print(f"✅ 「{name}」{checkin_date} 打卡成功")


def cmd_rank(args):
    data = load_data()
    today = date.today()
    year, month = today.year, today.month
    date_set_map = {}
    for c in data["checkins"]:
        d = date.fromisoformat(c["date"])
        if d.year == year and d.month == month:
            if c["name"] not in date_set_map:
                date_set_map[c["name"]] = set()
            date_set_map[c["name"]].add(c["date"])
    count_map = {name: len(dates) for name, dates in date_set_map.items()}
    ranked = sorted(count_map.items(), key=lambda x: x[1], reverse=True)
    if not ranked:
        print("本月暂无打卡记录")
        return
    print(f"📊 {year}年{month}月打卡排行：")
    for i, (name, cnt) in enumerate(ranked, 1):
        style = data["members"].get(name, {}).get("style", "?")
        level = data["members"].get(name, {}).get("level", "?")
        print(f"  {i}. {name}（{style}·{level}）— {cnt}天")


def cmd_feed(args):
    data = load_data()
    checkins = sorted(data["checkins"], key=lambda c: c["date"], reverse=True)
    recent = checkins[:10]
    if not recent:
        print("暂无打卡动态")
        return
    print("📰 最近打卡动态：")
    for c in recent:
        style = data["members"].get(c["name"], {}).get("style", "?")
        level = data["members"].get(c["name"], {}).get("level", "?")
        post_str = f"「{c['post']}」" if c["post"] else ""
        print(f"  {c['date']} {c['name']}（{style}·{level}）{post_str}")
        print(f"    🖼 {c['image_url']}")


def cmd_streak(args):
    name = args[0]
    data = load_data()
    if name not in data["members"]:
        print(f"错误：成员「{name}」不存在")
        sys.exit(1)
    date_set = {c["date"] for c in data["checkins"] if c["name"] == name}
    if not date_set:
        print(f"「{name}」尚未打卡")
        return
    today = date.today()
    yesterday = today - timedelta(days=1)
    start_date = None
    if today.isoformat() in date_set:
        start_date = today
    elif yesterday.isoformat() in date_set:
        start_date = yesterday
    else:
        latest = max(date.fromisoformat(d) for d in date_set)
        print(f"「{name}」当前连续打卡：0天（最近一次打卡：{latest.isoformat()}）")
        return
    streak = 0
    check = start_date
    while check.isoformat() in date_set:
        streak += 1
        check -= timedelta(days=1)
    print(f"🔥 「{name}」当前连续打卡：{streak}天")


COMMANDS = {
    "add-member": cmd_add_member,
    "checkin": cmd_checkin,
    "rank": cmd_rank,
    "feed": cmd_feed,
    "streak": cmd_streak,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("用法：python calli.py <command> [args...]")
        print(f"可用命令：{', '.join(COMMANDS)}")
        sys.exit(1)
    cmd = sys.argv[1]
    cmd_args = sys.argv[2:]
    COMMANDS[cmd](cmd_args)


if __name__ == "__main__":
    main()
