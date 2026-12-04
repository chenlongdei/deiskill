# 剪辑时间线：cut.py 执行这个文件（已经 from recap import *）。函数说明见 Skill 的 references/edit-api.md，
# 完整例子见 templates/edit_example.py。先写 剪辑方案.md 给用户确认，再照方案写这里；改完跑 cut.py --plan 看检查。

# ================= 0 钩子：一个问题 + 2–3 个具体结果，大字 + 快切，全是在动的现场画面 =================
# for k, specs, text, word in [("h0", [V("cam", "素材名", 1.0), V("cam", "素材名", .5)], "一句钩子", "高亮词")]:
#     t0 = now(); n = max(1, -(-(vo_len(k) + .25) // bars(1)))
#     vo(k, t0 + .05, caption=False)
#     G("kinetic", t0 + .02, t0 + bars(n) - .08, text=text, hi=word)
#     shots(specs, bars(n) / len(specs))

# ================= 1 标题页 =================
# T0 = now(); shot(V("cam", "全景", .5, dim=.2), bars(3)); G("title", T0 + .1, now() - .15); vo("t1", T0 + bars(.35), caption=False)

# ================= 2 分场：章节条 + 旁白 + 标签；现场原声；纯音乐空镜 =================

# ================= 3 高潮混剪 + 观点旁白 + 集体时刻（合影、口号）=================

# ================= 4 参与者原声收尾 + 片尾 =================
# E0 = now(); shot(BLACK(), bars(2.4)); G("end", E0 + .05, now())
