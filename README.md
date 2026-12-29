# Muse Video Match

## 简介

Muse Video Match 是一个面向支持 `SKILL.md` 的本地 Agent 的视频复刻技能。用户提供自己有权使用的参考视频和定妆照后，Agent 默认先生成并展示换角定妆图，再拆解动作、镜头与服装，编写适合目标生成工具的分镜提示词，并可在本地抽帧复核、轻度增强和补帧处理导出的视频。

本仓库不附带人物素材、模型权重、账号、密钥或 Muse 登录功能，也没有内置 Muse 接口。参考视频、定妆照和生成结果请保存在自己的私有工作区中，不要提交到公开仓库。

## 功能

- 换角优先保留目标人物。默认只在本地读取原片动作，生成时用目标角色图、经核验的首帧和动作描述，降低沿用原演员外貌的风险。代价是动作路径可能不如直接引用原片准确。

- **默认先看换角效果。** 上传视频和角色照，调用复刻后会先从视频选取清晰画面，按目标人物、服装、场景和姿势生成一张新定妆图。精确版与相似版都适用。说“只要提示词”可跳过，说“先看图再做视频”可在出图后暂停。
- 出图依赖宿主提供可用且已授权的参考图生图或编辑工具。五个本地 Python 脚本负责视频处理与复核，不含生成模型。没有工具时会明确说明并给出备用生图指令。

- 分析参考视频，拆解动作、镜头、节奏、服装与分镜。
- 以用户本次提供的定妆照为唯一角色参考，编写可粘贴的分镜提示词；支持精确复刻与相似复刻（背景、服装、动作可单独放宽）。
- 按时间间隔抽取实际显示帧，生成带源时间戳的 `frames.csv`，便于逐帧复核。
- 生成视觉复核清单（CSV + 绑定校验文件），由 Agent 逐项看图标记角色一致性；脚本只校验记录完整性与文件绑定，不做人脸识别、不打分。
- 对导出视频做保守的亮度锐化，可选等比放大短边到 1080。
- 将恒定 30 fps 视频用双向光流补帧到 60 fps，保留原音轨与时长。
- 抽帧、复核与后处理均在本地运行。

## 下载

### 方法一：下载 ZIP

[下载 muse-video-match（ZIP）](https://github.com/a3444604-coder/muse-video-match/archive/refs/heads/main.zip)，解压即可。也可以在本仓库页面点 **Code → Download ZIP**。

### 方法二：Git 克隆

```sh
git clone https://github.com/a3444604-coder/muse-video-match.git
cd muse-video-match
```

## 安装

### 环境要求

- Python 3.11 或更高版本
- 支持 `SKILL.md` 的本地 Agent（例如 Codex）。其他 Agent 需要能读取技能说明并执行本地 Python 脚本
- FFmpeg：已安装时优先使用系统 FFmpeg，未安装时脚本使用 `imageio-ffmpeg` 提供的 FFmpeg

### 依赖（与 `requirements.txt` 一致）

```text
imageio-ffmpeg>=0.5
numpy>=1.26
opencv-python-headless>=4.9
```

- `imageio-ffmpeg`：系统无 FFmpeg 时提供 FFmpeg 可执行文件（`sample.py`、`enhance.py`、`to60.py` 使用）。
- `numpy` + `opencv-python-headless`：`to60.py` 光流补帧使用。
- `face_review.py` 只用 Python 3.11+ 标准库。视频脚本需要支持 `-fps_mode` 的 FFmpeg，编码时需要 libx264。

### Muse 或其他可运行命令的 Agent

进入含有 SKILL.md 和 requirements.txt 的目录，指定当前项目的 Python 3.11+ 虚拟环境。在同一个终端中进行安装和自检。以下命令适用于 macOS 和 Linux，Windows 见下方 PowerShell 示例。已激活独立环境时跳过创建和激活步骤。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

只需选择一种安装方式。不要在 Muse 环境中强制切换到 Codex 的 Python 路径。

### 安装到 Codex

将下载并解压后的项目目录放到：

```text
$CODEX_HOME/skills/muse-video-match
```

如果没有设置 `CODEX_HOME`，默认位置是：

```text
~/.codex/skills/muse-video-match
```

然后在项目目录中创建独立的 Python 虚拟环境并安装依赖。macOS / Linux 示例：

```sh
R="${CODEX_HOME:-$HOME/.codex}/runtime/muse-video-match"
python3 -m venv "$R"
"$R/bin/python" -m pip install -r requirements.txt
. "$R/bin/activate"
```

Windows 用户可以在项目目录中创建并激活虚拟环境：

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 安装自检

在已激活的环境中执行。记录第一条命令显示的解释器绝对路径，作为 SKILL.md 中的 PY。五个脚本应分别打印帮助信息。

```sh
python -c "import sys; print(sys.executable, sys.version); assert sys.version_info >= (3,11)"
python -m pip check
python -c "import cv2,numpy,shutil,imageio_ffmpeg,subprocess; subprocess.run([shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe(),'-version'],check=True)"
python scripts/compare.py --help
python scripts/sample.py --help
python scripts/face_review.py --help
python scripts/enhance.py --help
python scripts/to60.py --help
```

后续示例中的 `python` 指同一个解释器。命令以技能目录为起点，实际使用时将视频、照片和 work 替换为私有任务目录中的路径。先创建输出父目录，抽帧子目录由脚本新建。

```sh
python -c "from pathlib import Path; Path('work').mkdir(exist_ok=True)"
```

## 使用

1. 在自己的私有工作区准备一段参考视频和本人有权使用的定妆照。文件名任意，正面清晰照一张即可，侧面照可选；多人时说明每张照片对应谁。
2. 向 Agent 发起请求，例如：“请用 $muse-video-match 以本次定妆照为唯一角色参考，优先精确复刻，必要时改为相似背景、服装和动作。”
3. 查看换角定妆图。预览和开头姿势不一致时，单独制作首帧。将提示词与对应素材放入所用 Muse 产品支持的输入位置；换账号后重新选择素材。无需把本仓库代码放入视频提示词框。
4. 导出视频后交回 Agent 复核：抽帧、逐项看图标记一致性，必要时轻度增强清晰度，原片为恒定 30 fps 时可补帧到 60 fps。

使用外部生成服务前，请核对该服务的素材、隐私、费用与内容政策。

## 脚本说明（参数以现版脚本为准）

所有脚本支持 `--help` 查看参数。注意：输出路径不能已存在（`sample.py` 的输出目录须为新路径，`enhance.py` / `to60.py` 的输出文件不能已存在，也不能覆盖输入）。

### `scripts/sample.py`：抽帧

抽取实际显示帧，输出图片、`frames.csv`（含源时间戳）与 `decode.log`，并提示疑似切镜。

```sh
# 全片每 0.5 秒抽一帧（默认），图片最大宽度 960（默认）
python scripts/sample.py input.mp4 work/base --step 0.5

# 局部加密：1.2–2.1 秒每 0.1 秒一帧
python scripts/sample.py input.mp4 work/detail --start 1.2 --end 2.1 --step 0.1

# 逐帧：--step 0
python scripts/sample.py input.mp4 work/cut --start 1.6 --end 1.9 --step 0
```

参数：

- `video`：输入视频路径（必填，位置参数）。
- `out`：输出目录（必填，位置参数，须为新路径）。
- `--step`：抽帧间隔秒数，默认 `0.5`；`0` 表示逐帧。
- `--start`：起始秒数，默认 `0`。
- `--end`：结束秒数，默认到片尾；区间左闭右开。
- `--width`：输出图片最大宽度，默认 `960`。

### `scripts/compare.py` 离线构图对照

用前面的 sample.py 分别抽取原片和成片。下方示例中的 work/base 是原片抽样目录，work/final-frames 是成片抽样目录。无需成片即可先检查原片。页面可切换辅助图、10% 网格和采样时间，支持按左右键浏览。

```sh
python scripts/compare.py work/base work/source.html
python scripts/compare.py work/base work/compare.html --render work/final-frames --ref main.jpg side.png --offset 0 --tolerance 0.08
```

位置参数依次为原片抽样目录和新 HTML 文件。可选 --ref 后接一张或多张 JPEG、PNG 或 WebP，主图在前。--render 指定成片抽样目录。成片目标时间等于原片时间加 --offset 秒，默认偏移 0。--tolerance 为允许的最大采样误差，默认 0.08 秒。超出范围不匹配。页面内嵌私人图片，不要提交到仓库。详细操作见 [分段与返工](references/generation.md)。

### 换角任务必用的三栏复核

先对 render.mp4 运行 sample.py 得到 work/final-frames。reference.jpg 是用户主图，look.png 是新生成的换角图，original.mp4 是原始动作视频。下列命令在同一个任务目录执行。图片可用 JPEG、PNG 或 WebP。

```sh
python scripts/compare.py work/final-frames work/role.html --ref reference.jpg --look look.png
python scripts/face_review.py init render.mp4 reference.jpg work/final-frames work/role.csv --look look.png --source original.mp4
# 打开 role.html 对照查看，填写 CSV 后再校验
python scripts/face_review.py check render.mp4 reference.jpg work/final-frames work/role.csv --look look.png --source original.mp4
```

compare.py 的 --look 模式把成片抽样作为第一个参数，不与 --render 或偏移同用。复核页可点击看大图。face_review.py 的 --look 与 --source 必须成对提供，init 和 check 都要带。先检查 LOOK 行，再逐帧记录至少两处具体面部依据。工具拒绝字节相同的原片和成片、缺失或改动的抽样、未通过的检查点和整表重复记录。报告完整不等于人物一致，仍须看图。旧版普通检查不能用于换角验收。页面内含私人照片。

### `scripts/face_review.py`：视觉复核清单

为成片生成逐项看图复核清单并校验填写完整性与文件绑定。不做人脸识别、不评分；视觉判断由 Agent / 人工逐项完成。

```sh
# 1) 先用 sample.py 抽帧，再初始化清单（--events 为额外复核时间点，逗号分隔秒数）
python scripts/sample.py render.mp4 work/final-frames --step 0.5 --width 1440
python scripts/face_review.py init render.mp4 reference.jpg work/final-frames work/face.csv --events "1.2,3.5"

# 2) 逐项看图填写 work/face.csv 后校验
python scripts/face_review.py check render.mp4 reference.jpg work/final-frames work/face.csv
```

参数：

- `mode`：`init`（生成清单）或 `check`（校验清单），必填位置参数。
- `video`：成片路径（必填）。
- `reference`：定妆照路径（必填）。
- `samples`：该成片的 `sample.py` 输出目录（必填，内含 `frames.csv`）。
- `report`：复核报告 CSV 路径（必填）；同目录生成绑定校验文件 `<报告名>.review.json`。
- `--events`：`init` 时额外加入的时间点，逗号分隔秒数，默认空。示例的 3.5 秒不能超过末帧时间，短视频可省略整个 `--events` 选项。

### `scripts/enhance.py`：清晰度增强

保守的亮度锐化，可选等比放大；不合成人脸、不恢复丢失细节。适用于常规 SDR、偶数尺寸、音轨可直接封装到 MP4 的视频；输出须为新的 `.mp4` 路径。

```sh
python scripts/enhance.py input.mp4 work/clear.mp4 --strength 0.38

# 小尺寸等比放大短边到 1080（原有大尺寸不变）
python scripts/enhance.py input.mp4 work/clear-1080.mp4 --strength 0.38 --min-side 1080
```

参数：

- `source`：输入视频路径（必填）。
- `out`：输出 MP4 路径（必填，不能已存在）。
- `--strength`：锐化强度，默认 `0.38`，取值 `(0, 0.65]`；过锐时从原文件降低（如 `0.2`）。
- `--min-side`：仅可选 `0`（默认，不放大）或 `1080`（短边等比放大到至少 1080）。

### `scripts/to60.py`：30 fps 补帧到 60 fps

双向光流插入中间帧，原速输出 H.264 MP4 并保留原音轨。仅适用于恒定 30.000 fps、偶数尺寸、普通 SDR 视频；其他帧率或可变帧率需另行处理。无模式参数。

```sh
python scripts/to60.py input-30fps.mp4 work/render-60fps.mp4
```

参数：

- `source`：输入视频路径（必填，须为恒定 30 fps）。
- `out`：输出 MP4 路径（必填，不能已存在、不能覆盖输入）。

补帧不能恢复拍摄时未记录的细节，快速运动、切镜与遮挡处可能出现伪影，请抽查奇数帧。

## 项目结构

```text
muse-video-match/
├── README.md
├── SKILL.md                  # Agent 技能说明与工作流程
├── requirements.txt          # imageio-ffmpeg / numpy / opencv-python-headless
├── .gitignore
├── agents/
│   └── openai.yaml
├── references/
│   ├── generation.md         # 生成、分段与局部返工
│   └── similar.md            # 相似复刻参考说明
└── scripts/
    ├── compare.py           # 离线网格对照
    ├── sample.py             # 抽帧
    ├── face_review.py        # 视觉复核清单
    ├── enhance.py            # 清晰度增强
    └── to60.py               # 30 fps 补帧到 60 fps
```

## 注意事项

- 请只使用自己拥有权利或已获得授权的视频、照片和其他素材。
- 不要把账号、密钥、私人素材或生成结果提交到公开仓库；每个任务在仓库外单独保存素材与结果。
- 锁脸依靠生成工具的角色参考与视觉复核，不能保证每帧身份一致；复核通过仅指所查画面角色一致。
- 本仓库未附带许可证；下载和使用前请确认适用的权利与条款。

## 方法参考

参考 [muse-video-skills 的固定版本](https://github.com/laichi333333-png/muse-video-skills/tree/d014cdbe5ca1f6cc6d057ebbc4731ca8f54a4504/skills) 中 muse-video-replica 的构图分析、character-refs 的参考图管理、multi-model-shot-prompts 的输入适配和 ai-video-replica 的跨镜复核思路。本项目独立编写流程与离线工具，不捆绑上述项目的程序、提示词库或用户素材。使用时无需安装该合集。
