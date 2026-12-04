# 安装与配置

doctor 分三档：❌ 必需项；🟠 质量项（字体、large 转写模型、配乐库、ElevenLabs 旁白、Gemini 听审——能跑，但成片明显变差，默认也算不通过）；⚪ 可选。用户明确同意时才加 `--lite`。

**剪辑素材包**：字体、`ggml-large-v3-turbo.bin`、配乐库、认可过的样片放在一个文件夹里（根目录有 `素材包.json`），三个剪辑 Skill 共用。查找顺序：环境变量 `DEI_MEDIA_KIT` → `config.json` 的 `media_kit` → 每个挂载盘上的 `03_资源/06_剪辑素材库/` → `~/deiskill-素材包`。`config.json` 里的路径在这台电脑上不存在时，自动改用素材包里的同名项（`scripts/media_kit.py`）。ElevenLabs key 默认读 `~/.config/elevenlabs/key`。素材包里的字体和配乐不能再分发，不进 Git。

先跑 `python3 scripts/doctor.py`，缺什么按下表装（**用户同意后再装**）。Windows 上 `python3` 换成 `python`。

| 依赖 | 用在哪 | macOS | Windows | Linux |
| --- | --- | --- | --- | --- |
| Python 3.9+、numpy、pillow | 全部脚本 | `pip3 install numpy pillow` | `pip install numpy pillow` | 同左 |
| librosa | 量配乐拍点（beats.py） | `pip3 install librosa`，或 `uv run --with librosa --with numpy python scripts/beats.py ...` | 同左 | 同左 |
| ffmpeg | 剪、调色、混音、响度 | `brew install ffmpeg` | `winget install Gyan.FFmpeg` | `sudo apt install ffmpeg` |
| whisper.cpp + ggml-large-v3-turbo | 素材转写、成片核对 | `brew install whisper-cpp` | GitHub ggml-org/whisper.cpp Releases | 自行编译 |
| Node.js 18+ | HyperFrames 渲染（`npx --yes hyperframes@0.9.85`） | `brew install node` | `winget install OpenJS.NodeJS.LTS` | `sudo apt install nodejs npm` |
| Chrome | HyperFrames 渲染 | 已装即可 | 已装即可 | 已装即可 |
| ElevenLabs key（可选） | 旁白 | 写进 config.json | | |
| Antigravity CLI `agy`（可选） | Gemini 看片听审 | 装好后登录 Google | | |

whisper 模型：下载 `ggml-large-v3-turbo.bin`（约 1.6 GB，Hugging Face 的 ggerganov/whisper.cpp），放到 `~/.cache/whisper-models/`，或把路径写进 config.json 的 `whisper_model`。

## config.json（Skill 目录下，不进 Git）

从 `config.example.json` 复制一份：

- `font_bold` / `font_black`：阿里巴巴普惠体 3.0 Bold / Black（免费商用）
- `font_number`：抖音美好体（免费商用）
- `font_serif`：思源宋体 Heavy（SIL OFL）
- `font_title`：封面大标题，优设标题黑（免费商用）
- `elevenlabs_api_key` 或 `elevenlabs_key_file`；也可以用环境变量 `ELEVENLABS_API_KEY`
- `music_library`：用户的可商用配乐库文件夹（挑曲子时先看这里）
- `whisper_cli` / `whisper_model` / `reviewer_cli`：不在默认位置时填

字体没配也能出片（退回系统字体），但换电脑会变样；先出一版，告诉用户推荐的字体。

## 配乐

只用能商用的：用户自己的可商用库、Mixkit、YouTube 音频库里标明可商用的。「仅供学习交流」的不进成品。挑 3–5 首明亮、有鼓点的给用户选。
