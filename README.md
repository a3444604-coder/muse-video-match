# Muse Video Match

## 简介

Muse Video Match 是一个面向支持 `SKILL.md` 的本地 Agent 的视频动作复刻技能。用户提供自己有权使用的参考视频和定妆照后，Agent 可以拆解视频动作、编写适合目标生成工具的分镜提示词，并可在本地复核、增强和处理导出的视频。

本仓库不附带人物素材、模型权重、账号、密钥或 Muse 登录功能，也没有内置 Muse 接口。参考视频、定妆照和生成结果请保存在自己的私有工作区中。

## 功能

- 分析参考视频，拆解动作、镜头、节奏与分镜。
- 以用户提供的定妆照作为角色参考，生成可用于目标工具的提示词。
- 优先精确复刻；无法精确复刻时，可改为相似的背景、服装和动作。
- 从视频中按时间或帧率抽取关键帧，便于检查动作与画面。
- 生成人脸复核拼图，辅助检查人物一致性。
- 对导出视频进行锐化、对比度和色彩增强。
- 将视频补帧或转换到 60 FPS。
- 视频抽帧、复核和后处理均可在本地运行。

## 下载

### 方法一：下载 ZIP（推荐给不熟悉 Git 的用户）

点击下面的链接下载完整项目压缩包，下载后解压即可：

**[下载 muse-video-match（ZIP）](https://github.com/a3444604-coder/muse-video-match/archive/refs/heads/main.zip)**

也可以在本仓库页面点击绿色的 **Code** 按钮，再选择 **Download ZIP**。

### 方法二：使用 Git 克隆

```sh
git clone https://github.com/a3444604-coder/muse-video-match.git
cd muse-video-match
```

## 安装

### 环境要求

- Python 3.11 或更高版本
- 支持 `SKILL.md` 的本地 Agent（例如 Codex）
- FFmpeg 可选：已安装时优先使用系统 FFmpeg；未安装时，脚本会尝试使用 `imageio-ffmpeg` 提供的 FFmpeg。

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
```

Windows 用户可以在项目目录中创建并激活虚拟环境：

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

之后使用该虚拟环境中的 Python 运行 `scripts/` 下的脚本。

### 依赖说明

`requirements.txt` 包含以下依赖：

- `Pillow`：图片读取、拼图与处理。
- `imageio-ffmpeg`：在系统未安装 FFmpeg 时提供 FFmpeg 可执行文件。

## 使用

1. 在自己的私有工作区准备一段参考视频，以及本人有权使用的定妆照。文件名任意；正面清晰照一张即可，侧面照可选。
2. 如果视频中有多人，请说明每张定妆照分别对应哪一位人物。
3. 向 Agent 发起请求，例如：

   > 请用 $muse-video-match 以本次定妆照为唯一角色参考，优先精确复刻，必要时改为相似背景、服装和动作。给我分镜提示词。

4. 将 Agent 生成的提示词与对应素材放入所用 Muse 产品支持的输入位置。更换账号后，需要重新选择素材。
5. 导出视频后，可使用本仓库的脚本在本地抽帧复核、检查人脸一致性、增强画质或转换到 60 FPS。

使用外部生成服务前，请先核对该服务的素材、隐私和内容政策。无需把本仓库代码放入视频提示词框。

## 脚本说明

所有脚本都支持 `--help`，可先查看完整参数：

```sh
python scripts/sample.py --help
```

### `scripts/sample.py`：视频抽帧

从视频中抽取指定时间点或指定帧率的画面，用于分析动作和分镜。

```sh
# 抽取第 0、1、2 秒的画面
python scripts/sample.py input.mp4 frames --times 0 1 2

# 按每秒 2 帧抽取，最多 20 帧
python scripts/sample.py input.mp4 frames --fps 2 --max-frames 20
```

主要参数：

- `video`：输入视频路径。
- `out_dir`：抽帧图片的输出目录。
- `--times`：要抽取的时间点，单位为秒。
- `--fps`：抽帧帧率。
- `--max-frames`：最多抽取的帧数。
- `--width`：输出图片宽度，默认 `640`。

### `scripts/face_review.py`：人脸复核拼图

从视频中抽取多帧并拼成一张复核图，方便检查人物面部和一致性。

```sh
python scripts/face_review.py input.mp4 review.jpg --frames 12 --cols 4
```

主要参数：

- `video`：输入视频路径。
- `out`：输出拼图路径。
- `--frames`：抽取帧数，默认 `12`。
- `--cols`：拼图列数，默认 `4`。
- `--cell-width`：每个格子的宽度，默认 `320`。

### `scripts/enhance.py`：视频增强

对视频进行锐化，并调整对比度和饱和度。

```sh
python scripts/enhance.py input.mp4 output.mp4
```

主要参数：

- `video`：输入视频路径。
- `out`：输出视频路径。
- `--sharpen`：锐化强度，默认 `0.6`。
- `--contrast`：对比度，默认 `1.03`。
- `--saturation`：饱和度，默认 `1.05`。

### `scripts/to60.py`：转换到 60 FPS

将视频转换为 60 FPS。默认使用运动插值；如果处理速度较慢，可以改用复制帧模式。

```sh
# 运动插值（默认）
python scripts/to60.py input.mp4 output-60fps.mp4

# 复制帧模式
python scripts/to60.py input.mp4 output-60fps.mp4 --mode dup
```

主要参数：

- `video`：输入视频路径。
- `out`：输出视频路径。
- `--mode`：`motion` 为运动插值，`dup` 为复制帧；默认 `motion`。

## 项目结构

```text
muse-video-match/
├── README.md                 # 项目说明（本文件）
├── SKILL.md                  # Agent 技能说明与工作流程
├── requirements.txt          # Python 依赖
├── .gitignore
├── agents/
│   └── openai.yaml           # Agent 配置
├── references/
│   └── similar.md            # 相似复刻参考说明
└── scripts/
    ├── sample.py             # 视频抽帧
    ├── face_review.py        # 人脸复核拼图
    ├── enhance.py            # 视频增强
    └── to60.py               # 转换到 60 FPS
```

## 注意事项

- 请只使用自己拥有权利或已获得授权的视频、照片和其他素材。
- 不要把账号、密钥、私人素材或生成结果提交到公开仓库。
- 本仓库未附带许可证；下载和使用前请确认适用的权利与条款。
