---
name: autodl
description: AutoDL 上部署 ComfyUI 视频生成(Wan2.2)时使用。含模型下载、磁盘迁移、计费规则全流程。
version: 1.0.0
author: hermes
license: MIT
metadata:
  hermes:
    tags: [autodl, comfyui, wan, 视频生成, gpu]
    related_skills: [youtube-batch-download, douyin-video-pipeline]
---

# AutoDL + ComfyUI 视频生成部署

## When to Use
用户在 AutoDL（autodl.com）租的 GPU 实例上操作 ComfyUI 生视频时使用：装/修 ComfyUI、下载 Wan2.2 模型、磁盘满、扩容数据盘、关机计费、工作流打不开等问题。另一台电脑的 Hermes 加载本技能后即可全程带用户操作（用户不熟悉 Linux/ComfyUI，需一步步给可复制命令）。

## 背景
用户（昆山佳康顺医疗器械，新媒体运营）在 AutoDL 租 GPU 实例部署 ComfyUI，用 Wan2.2 等主流开源视频模型生成产品视频（电动轮椅等）。此技能供任何一台电脑的 Hermes 全程辅助操作。

## 关键环境事实
- AutoDL 实例：RTX 5090 32G（普通价 2.78元/时，会员 95 折），实例 ID pwr6zxx5jh-dc48d6bc（西北B区/F11机）
- 镜像：预装 ComfyUI 汉化版（含 LTXV 演示 + AutoDL 云端 API 节点「Wan 图生视频」，每次 105.5 credits）
- **系统盘 30G 极易满**；数据盘挂载点 `/root/autodl-tmp`（已扩容 200G）
- ComfyUI 路径 `/root/ComfyUI`；模型目录已软链接到数据盘：`/root/autodl-tmp/models`
- 已装模型：Wan2.2-T2V-14B-FP8 + I2V-14B-FP8 + umt5_xxl_fp8 文本编码器 + wan2.2_vae + 官方工作流 json（在 `/root/autodl-tmp/wan22`）

## 一、进入 ComfyUI
1. AutoDL 控制台（autodl.com）→ 容器实例 → 快捷工具 →「**自定义服务**」→ 点 ComfyUI（端口 8188）的公网链接
2. 服务没显示：点「JupyterLab」→ 终端 → `cd /root/ComfyUI && nohup python main.py --port 8188 > /tmp/comfy.log 2>&1 &` → 30 秒后刷新自定义服务

## 二、JupyterLab 终端
控制台 → 快捷工具 → JupyterLab → 左上角「+」→「终端 Terminal」。所有 shell 命令在这里执行。

## 三、磁盘管理（最重要，先查）
```bash
df -h /          # 系统盘：必须保持 <90%，满则报 Errno 28 下载失败
df -h /root/autodl-tmp   # 数据盘：模型都放这里
```
- **所有大文件（模型下载）一律进 `/root/autodl-tmp/`**，禁止写 /root 其他位置
- 模型目录软链接（一劳永逸，避免系统盘爆）：
```bash
mkdir -p /root/autodl-tmp/models && mv /root/ComfyUI/models/* /root/autodl-tmp/models/ && rm -rf /root/ComfyUI/models && ln -s /root/autodl-tmp/models /root/ComfyUI/models
```
- 扩容数据盘：控制台 → 实例 → 更多 → 扩容数据盘（按量计费）→ **扩容后必须重启实例才生效**

## 四、下载 Wan2.2 模型（ModelScope 国内源）
```bash
pip install modelscope -q
cd /root/autodl-tmp && modelscope download --model Comfy-Org/Wan_2.2_ComfyUI_Repackaged --include 'split_files/diffusion_models/*' 'split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors' 'split_files/vae/wan2.2_vae.safetensors' 'workflows/*.json' --local_dir /root/autodl-tmp/wan22
```
- 约 40GB，10-30 分钟；**断点续传**：中断后重跑同一条命令即补缺失文件

## 五、安装进 ComfyUI
```bash
cp /root/autodl-tmp/wan22/split_files/diffusion_models/*.safetensors /root/autodl-tmp/models/diffusion_models/
cp /root/autodl-tmp/wan22/split_files/text_encoders/*.safetensors /root/autodl-tmp/models/text_encoders/
cp /root/autodl-tmp/wan22/split_files/vae/*.safetensors /root/autodl-tmp/models/vae/
mkdir -p /root/ComfyUI/user/default/workflows && cp /root/autodl-tmp/wan22/workflows/*.json /root/ComfyUI/user/default/workflows/
```
完成后 ComfyUI 页面按 F5 刷新。

## 六、使用
- **本地模型（免费）**：左侧「工作流」点 wan2.2 官方模板（t2v=文生视频，i2v=图生视频）；图生视频需「加载图像」节点上传图片 → Image 输出连到模型输入；提示词写中文即可；右上角「运行」
- **云端 API 节点（计费）**：镜像自带「Wan 图生视频」节点 = AutoDL 云端 API（105.5 credits/次），图片用「加载图像」节点连线输入；需账户 credits 余额

## 七、关机与计费
- **按量计费：关机不收费**（开机才扣费）；下班/不用就关机省钱
- **连续关机超 15 天 → 实例释放、数据清空不可恢复**；长期不用每 2 周开机一次保数据
- 数据盘扩容按量计费，几十元/月

## 坑清单（全部实测踩过）
1. **系统盘 30G 满（Errno 28）**：下载到 /root 导致；修复=删残留 + 模型目录软链到数据盘 + 重下
2. 扩容数据盘后不生效 → 重启实例
3. 「工作流/模板」侧边栏按钮可能点不动（镜像版本小毛病）→ 用 JupyterLab 把 json 下载到本地再拖进画布
4. ComfyUI 模型文件按类别在「模型」侧边栏看：diffusion_models（模型本体）/ text_encoders（文本编码器）/ vae
5. 5090 32G 跑 Wan2.2-14B FP8 可行；24G 卡需 lowvram 或换 GGUF 量化版；5B 版更轻
6. 模型下载 40GB，注意数据盘余额
7. 无 GPU 云厂商（阿里/腾讯/火山）4090/H20 贵 5-10 倍且需自装环境 → AutoDL 社区镜像一键开箱才是正解

## 验证清单
- [ ] `ls -la /root/ComfyUI/models` 显示软链接 → 数据盘
- [ ] ComfyUI「模型」→ diffusion_models 能看到 wan2.2_*.safetensors
- [ ] 跑通一条 Wan2.2 视频（本地模型，不扣 credits）
