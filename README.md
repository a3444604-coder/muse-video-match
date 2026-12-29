# Muse Video Match

面向支持 SKILL.md 的本地 Agent。用户各自提供参考视频和定妆照，Agent 拆解动作、编写适合目标工具的提示词，并可在本地复核及处理导出视频。仓库不附带人物、模型权重、账号、密钥或 Muse 登录功能。

## 安装到 Codex

将本目录放在 `$CODEX_HOME/skills/muse-video-match`，默认是 `~/.codex/skills/muse-video-match`。使用 Python 3.11 或更高版本。以下命令在技能目录执行，适用于 macOS 和 Linux。

```sh
R="${CODEX_HOME:-$HOME/.codex}/runtime/muse-video-match"
python3 -m venv "$R"
"$R/bin/python" -m pip install -r requirements.txt
```

Windows 可创建并激活独立虚拟环境，使用该环境的 python 运行脚本。已安装的 FFmpeg 优先使用，否则使用 imageio-ffmpeg。视频处理在本地运行，使用外部生成服务前请核对服务、授权、费用及上传范围。

## 每位用户如何使用

1. 在自己的私有工作区上传一段视频和本人有权使用的定妆照。文件名任意，正面清晰照一张即可，侧面照可选。多人时说明每张照片对应谁。
2. 示例请求为“请用 $muse-video-match 以本次定妆照为唯一角色参考，优先精确复刻，必要时改为相似背景、服装和动作。给我分镜提示词。”
3. 将提示词与对应素材放入所用 Muse 产品支持的输入位置。换账号后重新选择素材。此仓库没有内置 Muse 接口，也无需把代码放入视频提示词框。
4. 将导出视频交回 Agent，要求“用本次定妆照复核，列出疑似变脸时间，轻度增强清晰度，原片为恒定 30 fps 时转为 60 fps”。

## 能力边界

- 锁脸依靠生成工具支持的角色参考和视觉复核。face_review.py 检查报告完整性及文件绑定，不做人脸识别，不能保证每帧身份一致。
- enhance.py 做轻度锐化和可选等比放大。to60.py 使用光流补帧，快速运动可能出现伪影。二者面向常规 SDR 视频，保留兼容 MP4 的音轨。
- 每个任务在仓库外单独保存素材与结果。仓库的 .gitignore 仅放行发布所需文件，增加源码文件时也需要更新名单。发布前仍须检查暂存区和历史记录。不要上传真实用户素材。
