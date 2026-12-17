#!/usr/bin/env python3
"""把 Claude Code / Codex 的对话记录抽成可读的复盘底稿。

只抽「用户亲口说的话」+ 每轮 AI 最后一段回复的开头，丢掉工具输出、图片、系统提示。
密钥自动打码；--share 时再把手机号、邮箱、本机路径里的用户名一起打码，方便发给别人看。

用法：
  python3 extract.py --days 7 --out <输出目录>
  python3 extract.py --from 2026-11-26 --to 2026-12-17 --out <目录> --share
  python3 extract.py --days 30 --out <目录> --source claude      # 只看 Claude Code

输出：
  <目录>/digest_01.md, digest_02.md ...   每份约 28k 字，按时间顺序，可以逐份读完
  <目录>/stats.json                         量化指标（下一期复盘拿来对比）
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CHUNK = 28000
USER_CAP = 1500
REPLY_CAP = 200

SECRET_RES = [
    re.compile(r"sk-[A-Za-z0-9._\-]{12,}"),
    re.compile(r"(?i)(api[_ -]?key|secret|token|apikey|client[_ ]?id)\s*[:：=]\s*\S{8,}"),
    re.compile(r"\b[a-z]+_live_[A-Za-z0-9]{12,}"),
    re.compile(r"\b[A-Za-z0-9+/]{40,}={0,2}"),
    re.compile(r"\b[0-9a-f]{32,}\b"),
]
SHARE_RES = [
    (re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"), "[手机号]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[邮箱]"),
    (re.compile(r"/Users/[^/\s]+"), "/Users/<我>"),
]
NOISE_RES = [
    re.compile(r"<system-reminder>.*?</system-reminder>", re.S),
    re.compile(r"<local-command-(stdout|stderr)>.*?</local-command-\1>", re.S),
    re.compile(r"<bash-(stdout|stderr)>.*?</bash-\1>", re.S),
]
# 返工信号词：出现说明上一轮没对上。可用 --signals 覆盖。
DEFAULT_SIGNALS = ["我说的是", "我是要", "我的意思是", "不是我", "不对", "重新", "差远了", "low", "丑", "粗糙", "垃圾",
                   "没懂", "看不懂", "听懂", "别瞎", "太复杂", "太简单", "太浅", "算了", "回退", "还记得", "你记得",
                   "参考", "对标", "继续"]


def mask(text: str, share: bool) -> str:
    for r in SECRET_RES:
        text = r.sub("[密钥已打码]", text)
    if share:
        for r, rep in SHARE_RES:
            text = r.sub(rep, text)
    return text


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    out = []
    for b in content or []:
        if isinstance(b, dict) and b.get("type") in ("text", "input_text", "output_text"):
            out.append(b.get("text", ""))
    return "\n".join(out)


def parse_ts(s: str | None) -> dt.datetime | None:
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def claude_roots() -> list[Path]:
    cands = []
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        cands.append(Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects")
    cands.append(Path.home() / ".claude" / "projects")
    seen, roots = set(), []
    for c in cands:
        if c.is_dir() and c.resolve() not in seen:
            seen.add(c.resolve())
            roots.append(c)
    return roots


def read_claude(path: Path) -> dict:
    turns, cwd, scripted, skills = [], None, False, Counter()
    for ln in open(path, encoding="utf-8", errors="ignore"):
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if r.get("entrypoint") == "sdk-cli":
            scripted = True
        cwd = cwd or r.get("cwd")
        if r.get("isSidechain") or r.get("isMeta"):
            continue
        m = r.get("message") or {}
        ts = parse_ts(r.get("timestamp"))
        if r.get("type") == "user":
            c = m.get("content")
            if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                continue
            turns.append(("user", ts, text_of(c), isinstance(c, list) and sum(1 for b in c if isinstance(b, dict) and b.get("type") == "image")))
        elif r.get("type") == "assistant":
            c = m.get("content")
            if isinstance(c, list):
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill":
                        skills[(b.get("input") or {}).get("skill", "?")] += 1
            t = text_of(c).strip()
            if t:
                turns.append(("ai", ts, t, 0))
    return {"agent": "Claude Code", "cwd": cwd, "scripted": scripted, "turns": turns, "skills": skills}


def read_codex(path: Path) -> dict:
    turns, cwd, scripted = [], None, False
    for ln in open(path, encoding="utf-8", errors="ignore"):
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            continue
        p = r.get("payload") or {}
        if r.get("type") == "session_meta":
            cwd = p.get("cwd")
            scripted = p.get("source") == "exec" or p.get("originator") == "codex_exec"
        if r.get("type") == "response_item" and p.get("type") == "message":
            role = p.get("role")
            if role not in ("user", "assistant"):
                continue
            t = text_of(p.get("content")).strip()
            if role == "user" and (t.startswith("<environment_context>") or t.startswith("# AGENTS.md") or "<user_instructions>" in t):
                continue
            turns.append(("user" if role == "user" else "ai", parse_ts(r.get("timestamp")), t, 0))
    return {"agent": "Codex", "cwd": cwd, "scripted": scripted, "turns": turns, "skills": Counter()}


def clean_user(t: str) -> str | None:
    for r in NOISE_RES:
        t = r.sub("", t)
    t = t.strip()
    if not t or t.startswith("Caveat:") or t.startswith("<task-notification>"):
        return None
    if t.startswith("This session is being continued"):
        return "[上下文压缩后续接]"
    if "Request interrupted" in t:
        return "[用户打断]"
    return t


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, help="最近 N 天")
    ap.add_argument("--from", dest="date_from")
    ap.add_argument("--to", dest="date_to")
    ap.add_argument("--out", required=True)
    ap.add_argument("--source", choices=["all", "claude", "codex"], default="all")
    ap.add_argument("--share", action="store_true", help="对外分享：额外打码手机号、邮箱、用户名")
    ap.add_argument("--include-scripted", action="store_true", help="保留 claude -p / codex exec 这类脚本会话")
    ap.add_argument("--signals", help="逗号分隔的返工信号词，覆盖默认")
    a = ap.parse_args()

    now = dt.datetime.now(dt.timezone.utc)
    start = now - dt.timedelta(days=a.days) if a.days else (parse_ts(a.date_from + "T00:00:00+00:00") if a.date_from else now - dt.timedelta(days=7))
    end = parse_ts(a.date_to + "T23:59:59+00:00") if a.date_to else now
    signals = a.signals.split(",") if a.signals else DEFAULT_SIGNALS

    files: list[tuple[str, Path]] = []
    if a.source in ("all", "claude"):
        for root in claude_roots():
            files += [("claude", Path(p)) for p in glob.glob(str(root / "*" / "*.jsonl"))]
    if a.source in ("all", "codex"):
        files += [("codex", Path(p)) for p in glob.glob(str(Path.home() / ".codex" / "sessions" / "**" / "*.jsonl"), recursive=True)]

    sessions, skipped_scripted = [], 0
    for kind, f in files:
        if dt.datetime.fromtimestamp(f.stat().st_mtime, dt.timezone.utc) < start:
            continue
        s = read_claude(f) if kind == "claude" else read_codex(f)
        if s["scripted"] and not a.include_scripted:
            skipped_scripted += 1
            continue
        s["turns"] = [t for t in s["turns"] if t[1] is None or start <= t[1] <= end]
        users = [t for t in s["turns"] if t[0] == "user"]
        if not users:
            continue
        s["id"] = f.stem[:8]
        s["first"] = next((t[1] for t in s["turns"] if t[1]), None)
        sessions.append(s)
    sessions.sort(key=lambda s: s["first"] or now)

    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("digest_*.md"):
        old.unlink()

    lens, sig, skills, n_img, n_interrupt, n_cont = [], Counter(), Counter(), 0, 0, 0
    blocks = []
    for s in sessions:
        skills.update(s["skills"])
        where = mask(s["cwd"] or "?", a.share)
        lines = [f"\n===== {s['first']:%Y-%m-%d %H:%M} · {s['agent']} · {where} · {s['id']}" if s["first"] else f"\n===== {s['agent']} · {s['id']}"]
        last_ai = None
        for role, ts, text, imgs in s["turns"]:
            if role == "ai":
                last_ai = text
                continue
            u = clean_user(text)
            if u is None:
                continue
            if last_ai:
                lines.append("   AI: " + mask(last_ai.replace("\n", " ")[:REPLY_CAP], a.share))
                last_ai = None
            if u == "[用户打断]":
                n_interrupt += 1
            elif u != "[上下文压缩后续接]":
                lens.append(len(u))
                n_img += imgs + u.count("[Image #")
                if u.strip() in ("继续", "继续吧", "接着", "go on"):
                    n_cont += 1
                for w in signals:
                    if w in u:
                        sig[w] += 1
            if len(u) > USER_CAP:
                u = u[:USER_CAP - 300] + f"…[截断，原长 {len(u)} 字]"
            stamp = f"{ts:%m-%d %H:%M} " if ts else ""
            lines.append(f"\n[{stamp}用户] {mask(u, a.share)}")
        if last_ai:
            lines.append("   AI: " + mask(last_ai.replace("\n", " ")[:REPLY_CAP], a.share))
        blocks.append("\n".join(lines))

    parts, cur = [], ""
    for b in blocks:
        if len(cur) + len(b) > CHUNK and cur:
            parts.append(cur)
            cur = ""
        cur += b + "\n"
    if cur:
        parts.append(cur)
    for i, p in enumerate(parts, 1):
        (out / f"digest_{i:02d}.md").write_text(p, encoding="utf-8")

    lens_sorted = sorted(lens)
    stats = {
        "range": [start.date().isoformat(), end.date().isoformat()],
        "sessions": len(sessions),
        "skipped_scripted_sessions": skipped_scripted,
        "user_messages": len(lens),
        "median_len": int(statistics.median(lens)) if lens else 0,
        "p90_len": lens_sorted[int(len(lens_sorted) * 0.9)] if lens else 0,
        "long_messages_over_500": sum(1 for x in lens if x > 500),
        "screenshots": n_img,
        "interrupts": n_interrupt,
        "bare_continue": n_cont,
        "signal_words": dict(sig.most_common()),
        "skill_calls": dict(skills.most_common()),
        "by_agent": dict(Counter(s["agent"] for s in sessions)),
        "digest_files": [f"digest_{i:02d}.md" for i in range(1, len(parts) + 1)],
    }
    (out / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
