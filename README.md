# MiniMax H3 Image · 单卡原生 2K

**单张摩尔线程 MTT S4000，原生 2K 文生图低至 5 分钱一张。** 镜像内置 ComfyUI，提供文生图和单张参考图编辑两个可编辑工作流。

| 单张实测 | 原生分辨率 | 出图耗时 | 算力折算 |
| --- | --- | --- | --- |
| 文生图 | 1728 × 2304 | 约 96 秒 | **约 ¥0.05** |
| 参考图编辑 | 1888 × 2240 | 约 4 分 37 秒 | **约 ¥0.14** |

按实测机位 ¥1.86/小时及表中出图耗时折算。S4000 版集成融合注意力、三组高频矩阵 TF32 优化和显存常驻。同一张文生图的六步去噪从 191 秒降到 59 秒，耗时减少约 69%。

### 旗舰生图 API 单张输出价格

| 生图模型（人民币／张） | 1K | 2K | 4K |
| --- | ---: | ---: | ---: |
| OpenAI GPT‑Image‑2.6 Sunburst（高画质） | 约 ¥0.35 | 约 ¥0.72 | 约 ¥0.67 |
| xAI Grok Imagine Image 2.0（Medium） | 约 ¥0.40 | 约 ¥0.54 | 不支持 |
| Google Gemini Nano Banana 2.1 | 约 ¥0.23 | 约 ¥0.34 | 约 ¥0.76 |
| 火山方舟 Seedream 5.5 | ¥0.13 | ¥0.23 | ¥0.52 |

价格核对于 2026-12-05。表中为在线 API 单张输出价，输入费用按各家规则另计。跨币种按 2026-12-04 的人民币汇率中间价折算。 [人民币汇率中间价](https://www.chinamoney.com.cn/chinese/bkccpr/index.html?tab=2)

1K、2K 按 1024 × 1024、2048 × 2048。4K 按 3840 × 2160，Google 按其 4096 × 4096 档位。OpenAI 价格来自官方计算器，随宽高与画质变化。 [OpenAI 估价](https://developers.openai.com/api/docs/guides/image-generation#calculating-costs) · [xAI 定价](https://docs.x.ai/developers/models/grok-imagine-image-2.0) · [Google 定价](https://aistudio.google.com/docs/pricing#gemini-nano-banana-2.1) · [火山方舟定价](https://console.volcengine.com/ark/region:cn-beijing/docs/model-pricing) · [火山方舟尺寸](https://console.volcengine.com/ark/region:cn-beijing/docs/image-generation-api)

## 项目入口

- [H3 有声短片工作台源码](https://github.com/amethyst-cosmos/comfyui-mtt-h3)
- [Hugging Face 工作流下载](https://huggingface.co/spaces/violet-amethyst/h3-accelerator-workflows)
- [魔搭镜像归档](https://modelscope.cn/models/violetamethyst628/h3-s4000-archive/files)，访问需仓库权限。

## 如何使用

### 1. 创建一台 S4000 实例

[镜像详情页](https://www.autodl.art/i/amethyst-cosmos/comfyui-mtt-h3-image/h3-s4000-image-2k)开放 v2 创建后，选择 **v2 → AutoDL 创建实例**。进入算力云后，选择「摩尔线程专区」，确认已选中 `h3-s4000-image-2k`，配置 **1 张 MTT S4000** 和 **至少 50 GB 可用数据盘**。

![AutoDL 创建实例入口和 50 GB 数据盘要求](gallery/guide/01-create-instance.png)

### 2. 用无卡模式下载模型

在控制台打开「容器实例」。如果实例已自动开机，先点「关机」。等状态变为「已关机」，再点该实例右侧的 **更多 → 无卡模式开机**。状态显示「运行中 · 无卡模式」后，打开 **JupyterLab → Terminal（终端）**。

![实例更多菜单中的无卡模式开机](gallery/guide/02-no-gpu-start.png)

![JupyterLab 启动器中的终端入口](https://www.autodl.com/docs/jupyterlab.assets/image_20250307161553.png)

阅读两份模型协议。如你同意协议并在许可范围内使用，在刚打开的终端输入下面两行。 [MiniMax-H3-Image 协议](licenses/MiniMax-H3-Image.txt) · [MiniMax H3 协议](licenses/MiniMax-H3.txt)

```sh
cd /root/comfyui-mtt-h3-image
python3 prepare_models.py diffusion --accept-model-licenses
```

命令会从 ModelScope 下载约 **40.23 GB** 的 BF16 主权重到 `/root/autodl-tmp/h3-image/models/`。下载中断可以运行同一命令续传。看到 **「已就绪」**或**「已校验」**，就可以切回有卡模式。保留同一实例的数据盘，下次开机可复用这份权重。

### 3. 开机并打开 ComfyUI

回到「容器实例」，关闭无卡实例，等它显示「已关机」后点普通 **开机**。等状态变为「运行中」，点实例右侧的 **JupyterLab**。在启动页下方点 **H3 Image · ComfyUI**。如果 JupyterLab 恢复了已有标签，在左上角点 **＋** 打开启动页。

![在 JupyterLab 启动页打开 H3 Image · ComfyUI](gallery/guide/03-open-comfyui.png)

ComfyUI 会随实例自动启动。首次打开时会显示加载提示，随后进入文生图画布，左下角显示权重状态。界面显示权重已就绪时，修改提示词并点右上角 **运行**。如果显示权重未就绪，回到第 2 步准备权重。

![ComfyUI 打开后显示内置的 H3 文生图工作流](gallery/guide/04-comfyui-workflow.png)

如果启动器暂未连接，稍后重开 **H3 Image · ComfyUI**。需要手动启动时，在 JupyterLab 终端运行 `bash /root/comfyui-mtt-h3-image/start.sh` 并保持终端开启。按下面的命令建立 SSH 隧道，从 AutoDL 的 **SSH 登录指令** 取出 `PORT`、`USER`、`HOST`，再在本机浏览器打开 `http://127.0.0.1:6006`。

```sh
ssh -CN -L 6006:127.0.0.1:6006 -p PORT USER@HOST
```

### 4. 生成并下载图片

做参考图编辑时，在左侧「工作流」打开 `reference.workflow.json`，直接使用内置示例，或在 **Load Image** 上传自己的图，再点 **运行**。 [下载示例参考图](examples/demo-reference.jpg)

生成的 PNG 位于 `/root/autodl-tmp/h3-image/output/`。在 JupyterLab 文件浏览器进入 `autodl-tmp/h3-image/output`，右键图片选择「下载」。跑完可以在 AutoDL 控制台关机。 [AutoDL 的 JupyterLab 图解](https://www.autodl.com/docs/jupyterlab/) · [下载文件图解](https://www.autodl.com/docs/down/)

终端也可直接运行预设文生图。在模型就绪并启动 S4000 后执行：

```sh
cd /root/comfyui-mtt-h3-image
python3 h3_image.py example
```

## 对照

### 2D 转真人

![2D 转真人对照，左为 ChatGPT ImageGen，右为 H3 原生 2K](gallery/comparisons/01-2d-side-by-side.webp)

### 人物真实感

![窗边人像对照，左为 ChatGPT ImageGen，右为 H3 原生 2K](gallery/comparisons/02-portrait-side-by-side.webp)

### 男士汽车街拍

![男士汽车街拍对照，左为 H3 原生 2K，右为 Nano Banana Pro](gallery/comparisons/03-driver-side-by-side.webp)

右图经 Pics Prompt Atlas 收录。[原发布者 @Abhiew_](https://x.com/Abhiew_/status/2008919736219042102)

## 独立作品

![同一位模特的八种表情和角度](gallery/works/01-model-consistency-h3.webp)

![暖色窗光下的皮椅与脚凳](gallery/works/02-window-lounge-chair-h3.webp)

![H3 第 7 轮的半身表情八宫格](gallery/works/03-round-7-portrait-edit-h3.webp)

![酒红色手机的九格概念营销图](gallery/works/04-iphone-marketing-h3.webp)

![英伟达芯片造型的灰色等距微缩海报](gallery/works/05-nvda-diorama-h3.webp)

## 权重与许可证

镜像已内置 MUSA 推理引擎、Q4 文本编码器和 FP16 VAE。图像权重与 VAE 使用 Comfy Org 的格式转换版，Q4 文本编码器使用 Unsloth 发布的 GGUF。文件大小、下载来源和 SHA-256 见 [models.json](models.json)。组件声明见 [NOTICE](NOTICE)。
