# edit.py 的写法

`cut.py` 执行工程里的 `edit.py`，开头已经 `from recap import *`。时间线指针从 0 开始，`shot()` 往后推。完整例子：`templates/edit_example.py`。

## project.json 里先登记的

```json
"sources": {
  "phone": {"dir": "第一晚手机素材文件夹", "contrast": 1.04, "saturation": 1.06},
  "cam":   {"dir": "相机素材文件夹", "lut": "s709.cube", "temperature": 7000, "deflicker": false}
}
```

一个 source = 一个文件夹 + 一套调色。同一个文件夹里不同场次要不同调色（一场色温偏、一场有大屏频闪）时，登记两次（`cam2`、`cam3`），`dir` 相同。

## 拍点

| 函数 | 意思 |
| --- | --- |
| `bars(n)` | n 小节的秒数（4 拍；136 BPM 时一小节 1.76 秒） |
| `beats(n)` | n 拍的秒数 |
| `upb(x)` | x 之后的第一个拍点 |
| `now()` / `seek(x)` | 读 / 移时间线指针；`seek(upb(now()))` 让下一段从拍点开始 |

成片 0 秒 = 配乐的 `music.first_beat`（beats.py 默认取第一个强拍；想从更有劲的段落开始就改它）。

## 画面

| 函数 | 意思 |
| --- | --- |
| `V(src, name, at, ...)` | 视频：`src` 文件夹里名字含 `name` 的文件（多个取最大的），从素材第 `at` 秒开始 |
| `P(path, cx=, cy=)` | 照片，按画面比例裁切 |
| `PAGE(path)` | 课件 / 截图：缩小在深色底上，圆角阴影 |
| `BLACK()` | 黑场（片尾） |
| `shot(spec, dur)` | 放一个镜头 |
| `shots([spec...], each)` | 一串镜头，每个 `each` 秒 |

`V` 的可选参数：`cx` / `cy` 裁切中心（0–1；竖拍裁横版用 `cy`，横拍裁竖版用 `cx`）、`z='in'|'out'|None`（缓推 / 缓拉 / 不动，默认 in）、`speed=.5` 慢放、`dim=.2` 压暗、`room=2.2` 现场声倍数（0 = 静音）、`lut` / `deflicker` / `temperature` / `contrast` / `saturation` 覆盖 source 的调色。

## 声音

| 函数 | 意思 |
| --- | --- |
| `vo(k, at, caption=True, fix={})` | 在 `at` 秒放旁白 `vo/k.wav`，字幕按 `vo/k.srt` 自动出；返回旁白结束时间 |
| `vo_len(k)` | 旁白时长 |
| `live(src, name, a, b, lines, lead=.3, tail=.35, onscreen=True, target=None, **V参数)` | 现场原声：素材 `a`–`b` 秒；`lines=[(素材秒, 素材秒, '字幕')]`；返回 (开始, 结束) |

- `onscreen=True`：画面就是说话的人，从开口前 `lead` 留到说完后 `tail`，长度取到拍点。
- `onscreen=False`：只放声音，自己用 `shot()` 接画面，最后一个镜头写 `shot(..., b_ - now())` 让画面正好接到这句结束。
- `a`、`b`、字幕时间从 `素材清单.md` 的「原声逐句」里抄，再用耳朵确认起止（句首残字、句尾没说完都要躲开）。
- 同一时刻只能有一段人声，`cut.py --plan` 会检查。

## 图形 `G(kind, 开始, 结束, ...)`

| kind | 参数 | 用在哪 |
| --- | --- | --- |
| `kinetic` | `text`, `hi`（高亮词） | 钩子大字、混剪点题 |
| `title` | 默认读 brand；可给 `series` / `sub` / `tagline` | 标题页 |
| `chapter` | `n`, `title`, `meta` | 每场开头 |
| `chips` | `items` | 这场学了什么（2–4 个） |
| `steps` | `items` | 有顺序的方法（带序号） |
| `big` | `num`, `sub` | 一个数字（人数、时长） |
| `speaker` | `name`, `role`, 横版 `x`, `y` 或 `pos='lowleft'`；竖版 `vx`, `vy` | 人名条，放说话人右侧 / 右下 |
| `end` | 默认读 brand 的 `end_lines`、`credit` | 片尾 |

`note("为什么这么剪")` 会写进 `时间线.md`。
