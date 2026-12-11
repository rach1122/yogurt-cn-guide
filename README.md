# Yogurt 中文推荐与上手指南

> **Yogurt** = 完全本地运行的 AI 会议笔记桌面应用。不开机器人进会、不上传任何会议内容，也能得到实时转写和会议摘要。
>
> 项目地址：<https://github.com/FrigadeHQ/yogurt>　|　协议：MIT　|　本文对应版本：`v0.3.116`

这是一个第三方中文指南，不是官方仓库。写它的原因很简单：我在国内网络下把它装起来时，卡在了"首次启动下载模型"这一步——应用直连 Hugging Face 超时，反复失败。排查后我用国内镜像把模型补齐、让应用识别为已安装，最终跑通。把这个过程写下来，希望能帮到同样被卡住的人。

---

## 为什么推荐它

市面上好用的 AI 会议笔记（Granola / Otter / Fireflies）大多是云端服务：机器人进会、音频上传到服务器、按月付费。Yogurt 走的是另一条路：

- **真·本地优先**：音频、转写、笔记、模型全在你自己电脑上，没有账号体系，没有遥测。联网只做三件事——下载模型、检查更新、可选的日历同步。
- **不开机器人**：不用把一个 bot 拉进会议，它在本机录你听到的声音（麦克风 + 系统音频）。
- **免费开源**：MIT 协议，代码可审计。
- **功能不弱**：实时转写、会后摘要、跨会议 Ask 问答（带来源引用）、99 种语言、说话人识别、Markdown 导出、可选本地 MCP 服务。

代价是：它要在本机跑 AI 模型，第一次要下载几个 GB，对硬件有要求（建议 8 GB 内存起，16 GB 以上体验更好）。这是"隐私换资源"的取舍，能接受就很香。

## 核心功能

| 能力 | 说明 |
|---|---|
| 实时转写 | 边说边出文字，会议结束自动生成摘要 |
| 说话人区分 | 网络会议从 Zoom / Teams / Meet 读名字；线下会议可选用 TitaNet 声纹模型按 Speaker 1/2/3 拆分 |
| 多语言 | 99 种语言，对话双方各说各的也能跟，中途切换语言也处理得了 |
| Ask 问答 | 跨所有会议提问，答案带编号引用可跳转原文 |
| 听写 Dictation | 在任意应用里按住快捷键说话，文字直接打进当前输入框（新版功能） |
| 本地 MCP | 可选开启，让本机其他 AI 应用只读访问会议/笔记/转写（默认关闭） |
| 生态 | Raycast / Obsidian 集成，另有 iOS + Apple Watch 配套 |

## 技术栈（按需了解）

Electron + React 19 + TypeScript + Vite 做界面；转写用 whisper.cpp 与 Parakeet TDT 0.6B（新版对 25 种语言更快更准，其余走 Whisper）；摘要与问答用 `node-llama-cpp` 跑本地 GGUF 模型（Gemma / Qwen3 等）；Windows/Linux 的音频采集与系统辅助是 Rust 编译的原生 exe。

## 快速开始

1. 到 Releases 页下载安装包：<https://github.com/FrigadeHQ/yogurt/releases>
   - Windows：`Yogurt-windows-x64-setup.exe`
   - macOS / Linux：对应安装包
2. 安装并首次启动。引导第 2 步"连接日历"**可跳过**——不连也能用全部核心功能，只是每次要手动填会议标题。
3. 首次启动会自动下载 AI 模型。**国内网络这一步极可能失败**，如果卡在"无法完成设置 / 下载失败"，看下一节。

> 系统要求：Windows 10 2004+ x64 / macOS 14.4+ Apple Silicon / Ubuntu 22.04+；内存至少 8 GB。

---

## ⭐ 重点：国内模型下载超时的完整解法

### 现象

首次启动走到模型下载，进度不动，最后提示失败 / "无法完成设置"。

### 原因

应用内置下载器从 `huggingface.co` 拉模型。国内直连 HF 经常超时——实测日志里是三次 `Connect Timeout`（IPv6 节点和美国节点都连不上），系统也没配代理，重试全失败。**不是安装包坏了，也不是你网络断了，是 HF 连不上。**

### 思路

国内镜像 `hf-mirror.com` 是通的（实测下载速度约 7.6 MB/s）。思路是：

1. 从镜像把模型下下来，逐个用官方 SHA256 校验；
2. 放到应用的数据目录里对应的子目录（`models/asr`、`models/llm`、`models/embed`、`models/voices`）；
3. 给每个模型写一个**同名 `.ok` 文件**，内容就是该模型的 SHA256 字符串。

应用启动时会检查：模型文件存在 + `.ok` 存在且 ≤128 字节 + `.ok` 内容 === 模型 SHA256 → 认定已安装，**跳过下载**。这样就不碰 HF 了。

### 数据与路径

应用数据目录（`$DATA`）：

| 系统 | `$DATA` |
|---|---|
| Windows | `%APPDATA%\Yogurt` |
| macOS | `~/Library/Application Support/Yogurt` |
| Linux | `~/.config/Yogurt` |

模型放在 `$DATA/models/` 下。日志在 `$DATA/logs/`，排查时很有用。

### 一键脚本（推荐）

仓库里的 [`setup_models.py`](setup_models.py) 做了全部事情：从镜像下载 → SHA256 校验 → 放到正确目录 → 写 `.ok` 标记。断点续传，校验失败自动重下。

```bash
# 需要 Python 3，装好直接运行
python setup_models.py
```

脚本会按 `v0.3.116` 在这台机器上默认选择的模型清单处理 4 个核心模型：

| 目录 | 模型文件 | 用途 | 大小 |
|---|---|---|---|
| `asr/` | `ggml-parakeet-tdt-0.6b-v3-q8_0.bin` | 主力语音转写（25 种语言） | ~638 MB |
| `asr/` | `ggml-base-q5_1.bin` | 语言识别 / 备用 | ~57 MB |
| `asr/` | `ggml-large-v3-turbo-q5_0.bin` | Whisper 备用转写 | ~547 MB |
| `llm/` | `gemma-4-E4B_q4_0-it.gguf` | 摘要与 Ask 问答 | ~4.8 GB |
| `embed/` | `embeddinggemma-300M-Q8_0.gguf` | 跨会议搜索 | ~318 MB |

> **重要：模型清单是按硬件选的，不一定和你一样。** 显卡/内存更强会选更大的摘要模型（如 Gemma 4 26B-A4B），弱一些会选 E2B 或更小的 Q3_K_S。请先看你自己日志里实际在下载哪几个文件（见下），再决定要不要往脚本的 `MODELS` 列表里增删条目。**方法是通用的，清单是可改的。**

### 手动步骤（不想跑脚本的话）

以 Windows 下装 Parakeet 为例，其余文件同理：

```powershell
# 1) 建目录
mkdir "$env:APPDATA\Yogurt\models\asr" -Force

# 2) 用镜像下载（URL 从你自己的日志里取，把 huggingface.co 换成 hf-mirror.com）
curl.exe -L -C - `
  -o "$env:APPDATA\Yogurt\models\asr\ggml-parakeet-tdt-0.6b-v3-q8_0.bin" `
  "https://hf-mirror.com/ggml-org/parakeet-GGUF/resolve/35156454d1a39de06863303dd209fd2bed6ee079/ggml-parakeet-tdt-0.6b-v3-q8_0.bin"

# 3) 校验（应输出模型文件的 SHA256）
certutil -hashfile "$env:APPDATA\Yogurt\models\asr\ggml-parakeet-tdt-0.6b-v3-q8_0.bin" SHA256

# 4) 写 .ok 标记：文件名 = 模型名 + .ok，内容 = 上一步的 SHA256（纯字符串，无多余字符）
"4d64e9e96c2792186d072fde0034df0ad670cf680a2f53069052ead827fd600e" | `
  Set-Content "$env:APPDATA\Yogurt\models\asr\ggml-parakeet-tdt-0.6b-v3-q8_0.bin.ok" -NoNewline
```

`macOS` / `Linux` 把路径换成上表里的 `$DATA` 即可，校验用 `shasum -a 256` 或 `sha256sum`。

### 怎么确认你的机器到底要哪些模型

1. 让应用跑一次下载（哪怕失败），打开 `$DATA/logs/` 里最新的日志；
2. 找 `huggingface.co/...` 的 URL 和下载失败的文件名——那就是它为你选的清单；
3. 或者打开应用自带的模型管理界面，看它列出哪些待下载项；
4. 把这些条目加进 `setup_models.py` 的 `MODELS`（照着已有格式填：文件名、HF 路径、SHA256、字节数），再跑脚本。

### 收尾

模型放好后，**完全退出 Yogurt 再重开**（托盘图标 → 退出，确认进程结束）。它会重新检测，发现模型齐全就直接进主界面。试着录一段音，能出字就说明真实模式跑通了。

> 补充：说话人区分用的 TitaNet 模型来自 GitHub 而非 HF，如果你要用"线下会议区分说话人"，新装环境可能还需要单独下它（约 100 MB）。不用的话可以忽略。

---

## 常见问题

**Q：改了 hosts 或开了全局代理还不行？**
A：Yogurt 的下载器走 Node 内置 `fetch`，未必读系统代理。与其和它较劲，不如直接用上面的镜像方案，把文件塞进数据目录最省事。

**Q：` .ok` 文件内容要不要换行？**
A：不要。应用是拿文件内容做精确字符串比较（`=== sha256`），多一个换行就校验不过。脚本和上面的 `Set-Content -NoNewline` 都是无换行的。

**Q：下载到一半断了？**
A：脚本用了 `curl -C -` 断点续传，重跑会接着下。校验不通过它会删掉重下，不会产生"看起来下完了但用不了"的坏文件。

**Q：这么折腾值得吗？**
A：如果你在意会议内容不外泄，值得。模型下完一次就永久本地可用，之后完全离线。

---

## 相关链接

- 项目主页：<https://github.com/FrigadeHQ/yogurt>
- 官方 Releases：<https://github.com/FrigadeHQ/yogurt/releases>
- 构建文档：<https://github.com/FrigadeHQ/yogurt/blob/main/docs/building.md>
- 国内模型镜像：<https://hf-mirror.com>

## 免责声明

本文是第三方使用笔记，与 FrigadeHQ 官方无关联。Yogurt 名称及商标归原作者所有，项目采用 MIT 协议。文中列出的模型文件版权归各自发布方（Google、ggml-org、NVIDIA 等）所有，请遵守其相应许可。镜像仅用于加速下载，请自行判断网络环境的合规性。
