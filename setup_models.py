#!/usr/bin/env python3
"""
Yogurt 模型手动安装脚本（国内镜像版）

用途：当 Yogurt 首次启动因无法连接 huggingface.co 而下载模型失败时，
      从国内镜像 hf-mirror.com 下载模型、校验 SHA256、放到应用数据目录，
      并写入 .ok 标记，让应用识别为「已安装」从而跳过联网下载。

用法：
    python setup_models.py

依赖：Python 3 + curl（Windows 10+/macOS/Linux 基本都自带）

注意：模型清单是按硬件选的，不保证和你机器一致！
      请先查看 $DATA/logs/ 里实际下载失败的模型 URL，
      按下面 MODELS 的格式增删条目，再运行本脚本。
"""

import hashlib
import os
import platform
import subprocess
import sys
import time

# ---------------------------------------------------------------------------
# 可编辑区：模型清单
# 格式：(模型文件名, HF 路径, SHA256, 字节数, 子目录)
#   HF 路径 = huggingface.co 后面那一段（resolve/<commit>/<file>）
#   子目录  = asr / llm / embed / voices
#
# 以下是 v0.3.116 在「RTX 5060 Laptop 16GB」上的实际选择，仅作示例。
# 请按你自己日志里的清单增删！
# ---------------------------------------------------------------------------
MODELS = [
    ("ggml-parakeet-tdt-0.6b-v3-q8_0.bin",
     "ggml-org/parakeet-GGUF/resolve/35156454d1a39de06863303dd209fd2bed6ee079/ggml-parakeet-tdt-0.6b-v3-q8_0.bin",
     "4d64e9e96c2792186d072fde0034df0ad670cf680a2f53069052ead827fd600e",
     668757119, "asr"),
    ("ggml-base-q5_1.bin",
     "ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base-q5_1.bin",
     "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898",
     59707625, "asr"),
    ("ggml-large-v3-turbo-q5_0.bin",
     "ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-large-v3-turbo-q5_0.bin",
     "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2",
     574041195, "asr"),
    ("gemma-4-E4B_q4_0-it.gguf",
     "google/gemma-4-E4B-it-qat-q4_0-gguf/resolve/4b4a2c1d584be7264f87aac328a1bc739ce81b6c/gemma-4-E4B_q4_0-it.gguf",
     "676c35070db6dbe52f93e9c864ee0fba4eddea94b9c875d9cb10daff453fbaee",
     5154941280, "llm"),
    ("embeddinggemma-300M-Q8_0.gguf",
     "ggml-org/embeddinggemma-300M-GGUF/resolve/0f741b5a6585bd53aeb15cd1372c56f2a0f65e12/embeddinggemma-300M-Q8_0.gguf",
     "b5ce9d77a3fc4b3b39ccb5643c36777911cc4eb46a66962eadfa3f5f60490d63",
     333590944, "embed"),
]

# 镜像源。若不可用，可自行改为 "https://huggingface.co"
MIRROR = os.environ.get("YOGURT_HF_MIRROR", "https://hf-mirror.com")

# 数据目录可用环境变量覆盖；否则按平台自动推断
DATA_DIR = os.environ.get("YOGURT_DATA_DIR")


def default_data_dir():
    system = platform.system()
    if system == "Windows":
        return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~\\AppData\\Roaming")), "Yogurt")
    if system == "Darwin":
        return os.path.expanduser("~/Library/Application Support/Yogurt")
    return os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")) + "/Yogurt"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    global DATA_DIR
    if not DATA_DIR:
        DATA_DIR = default_data_dir()
    models_dir = os.path.join(DATA_DIR, "models")
    print(f"数据目录: {DATA_DIR}")
    print(f"模型目录: {models_dir}")
    print(f"镜像源  : {MIRROR}\n")

    if not os.path.isdir(models_dir):
        print(f"警告: 模型目录不存在，将创建: {models_dir}")
        os.makedirs(models_dir, exist_ok=True)

    for name, hf_path, expect_sha, size, sub in MODELS:
        folder = os.path.join(models_dir, sub)
        os.makedirs(folder, exist_ok=True)
        dest = os.path.join(folder, name)
        marker = dest + ".ok"

        # 已有且校验通过 -> 只补写标记
        if os.path.exists(dest) and sha256_of(dest) == expect_sha:
            with open(marker, "w", encoding="utf-8", newline="") as f:
                f.write(expect_sha)
            print(f"[已就绪] {name}")
            continue

        url = f"{MIRROR}/{hf_path}"
        print(f"[下载] {name}  ({size / 1e9:.2f} GB)")
        print(f"       {url}")
        ok = False
        for attempt in range(1, 6):
            try:
                result = subprocess.run(
                    ["curl", "-sSL", "--retry", "3", "--retry-delay", "2",
                     "--connect-timeout", "20", "-C", "-", "-o", dest, url,
                     "-w", "%{http_code}"],
                    capture_output=True, text=True, timeout=1800,
                )
                code = result.stdout.strip()[-3:] if result.stdout.strip() else "000"
                actual = sha256_of(dest) if os.path.exists(dest) else ""
                actual_size = os.path.getsize(dest) if os.path.exists(dest) else 0
                print(f"       第 {attempt} 次: http={code} size={actual_size} sha={actual[:12]}", flush=True)
                if actual == expect_sha:
                    ok = True
                    break
                if os.path.exists(dest):
                    # 校验不过：删掉重下，避免留下坏文件
                    os.remove(dest)
            except Exception as exc:  # noqa: BLE001
                print(f"       第 {attempt} 次出错: {exc}", flush=True)
            time.sleep(2)

        if not ok:
            print(f"[失败] {name} —— 校验未通过，请检查网络或镜像后重试。")
            sys.exit(1)

        # 写入 .ok 标记：内容必须精确等于 SHA256，不能有换行/多余字符
        with open(marker, "w", encoding="utf-8", newline="") as f:
            f.write(expect_sha)
        print(f"[完成] {sub}/{name} + .ok")

    print("\n全部模型已下载并校验通过。")
    print("请完全退出 Yogurt（托盘图标 → 退出，确认进程结束）后重新打开。")


if __name__ == "__main__":
    main()
