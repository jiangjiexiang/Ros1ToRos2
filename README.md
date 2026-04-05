# ROS1 Rosbag 转 ROS2 Rosbag

把 ROS1 录制的 `.bag` 文件转换为 ROS2 可读取的 bag 目录。

本仓库提供两个脚本：

- `setup_conda.sh`：一键安装 Miniconda（如未安装）、创建 conda 环境并安装转换依赖
- `ros1_to_ros2_bag.py`：执行 ROS1 -> ROS2 bag 转换

## 1. 快速开始（推荐）

```bash
cd /home/jiang/workspace/Ros1ToRos2
bash setup_conda.sh
```

完成后执行：

```bash
source ~/.bashrc
conda activate bagconv
./ros1_to_ros2_bag.py /path/to/input.bag /path/to/output_bag_dir
```

示例：

```bash
./ros1_to_ros2_bag.py ./demo.bag ./demo_ros2_bag
```

## 2. 环境部署

### 2.1 一键部署（自动安装 conda）

默认环境名：`bagconv`，默认 Python 版本：`3.10`。

```bash
bash setup_conda.sh
```

行为说明：

- 若系统已有 `conda`，直接复用
- 若没有 `conda`，自动下载并安装 Miniconda 到 `~/miniconda3`
- 自动创建环境并安装 `rosbags`
- 自动执行 `conda init bash`（后续 bash 终端可直接使用 `conda`）

自定义环境名：

```bash
bash setup_conda.sh my_bag_env
```

自定义 Python 版本：

```bash
PY_VER=3.11 bash setup_conda.sh
```

自定义 Miniconda 安装目录：

```bash
MINICONDA_DIR=/opt/miniconda3 bash setup_conda.sh
```

### 2.2 手动安装（可选）

```bash
pip install rosbags
```

## 3. 转换脚本参数

```bash
./ros1_to_ros2_bag.py [-h] [--force] [--dry-run] input_bag [output_bag]
```

参数说明：

- `input_bag`：ROS1 bag 文件路径（通常为 `.bag`）
- `output_bag`：输出 ROS2 bag 目录路径（可选；默认 `输入文件同目录/输入文件名_ros2_bag`）
- `--force`：若输出目录已存在，强制覆盖
- `--dry-run`：仅打印实际执行的 `rosbags-convert` 命令，不执行转换

常用命令：

```bash
# 正常转换
./ros1_to_ros2_bag.py /data/a.bag /data/a_ros2

# 使用默认输出目录（/data/a_ros2_bag）
./ros1_to_ros2_bag.py /data/a.bag

# 输出目录已存在时覆盖
./ros1_to_ros2_bag.py /data/a.bag /data/a_ros2 --force

# 只看命令，不执行
./ros1_to_ros2_bag.py /data/a.bag /data/a_ros2 --dry-run
```

## 4. 输出结果说明

转换成功后，`output_bag` 会是一个目录，通常包含：

- `metadata.yaml`
- 一个或多个数据文件（如 `.db3`）

可以在 ROS2 环境中验证：

```bash
ros2 bag info /path/to/output_bag_dir
```

## 5. 注意事项

- 自动安装 Miniconda 需要联网，并且系统需要 `curl` 或 `wget`。
- 部分新版 conda 需要先接受默认 channel 的 ToS；`setup_conda.sh` 会自动尝试处理。
- 此方案不要求完整安装 ROS1/ROS2 开发环境，核心依赖是 Python 包 `rosbags`。
- 如果 bag 中包含自定义消息类型，可能需要额外提供对应消息定义，才能完整解析并转换。
- 如果转换后在 ROS2 中读包异常，先检查消息定义是否完整一致。
- 若在 ROS2 Humble 上执行 `ros2 bag info` 出现 `yaml-cpp ... bad conversion`，
  通常是 `metadata.yaml` 里的 `offered_qos_profiles: []` 导致；当前脚本已自动兼容处理。

## 6. 常见问题

### Q1: 当前终端里 `conda` 命令不可用

先执行：

```bash
source ~/.bashrc
```

若仍不可用，再执行一次初始化：

```bash
~/miniconda3/bin/conda init bash
source ~/.bashrc
```

### Q2: 提示输出目录已存在

使用 `--force` 覆盖：

```bash
./ros1_to_ros2_bag.py /path/to/in.bag /path/to/out_dir --force
```

### Q3: 转换失败但命令看不出问题

先用 `--dry-run` 确认实际执行命令，再检查：

- 输入文件是否完整、可读
- 是否包含自定义消息且本地缺少定义
- 当前 Python/依赖版本是否冲突（建议新建干净 conda 环境）

### Q4: 出现 `CondaToSNonInteractiveError`

手动接受 ToS 后重试：

```bash
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r
bash setup_conda.sh
```

## 7. 文件结构

```text
Ros1ToRos2/
├── README.md
├── setup_conda.sh
└── ros1_to_ros2_bag.py
```
