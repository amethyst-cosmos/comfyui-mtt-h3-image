# MiniMax H3 Image · S4000 原生 2K

在 AutoDL 的单张摩尔线程 MTT S4000 上运行 MiniMax-H3-Image。ComfyUI 提供两个中文工作流，可用提示词生成图片，也可上传一张参考图进行编辑。采样采用 BF16 图像权重和 LCM 六步，直接输出所设尺寸的 PNG。

## 第一次使用

1. 在 AutoDL 选择 `h3-s4000-image-2k` 镜像，配置一张 MTT S4000 和至少 50 GB 可用数据盘。首次先用**无卡模式**开机。
2. 阅读 [MiniMax-H3-Image 协议](licenses/MiniMax-H3-Image.txt)和 [MiniMax H3 协议](licenses/MiniMax-H3.txt)（含使用地域与用途限制）。如你同意协议并在其许可范围内使用，在终端运行：

   ```sh
   cd /root/comfyui-mtt-h3-image
   python3 prepare_models.py diffusion --accept-model-licenses
   ```

   镜像已带 ComfyUI、MUSA 推理引擎、Q4 文本编码器、FP16 VAE 和示例。此命令从 ModelScope 下载约 40.23 GB 的 BF16 图像权重到 `/root/autodl-tmp/h3-image/models/`。中断后可用同一命令续传，下载完成后会校验 SHA-256。保留同一实例的数据盘，后续开机可直接使用权重。
3. 关掉无卡实例，再用一张 S4000 开机。在实例终端运行：

   ```sh
   bash /root/comfyui-mtt-h3-image/start.sh
   ```

4. 将实例的 6006 端口经 SSH 转发到本机。把 AutoDL 显示的端口、用户名和主机名填入 `ssh -CN -L 6006:127.0.0.1:6006 -p PORT USER@HOST`，并保持该转发连接。首次打开 `http://127.0.0.1:6006` 会看到 H3 文生图画布，可以直接点击「运行」。工作流栏也提供 `text.workflow.json` 和 `reference.workflow.json`。图片保存在 `/root/autodl-tmp/h3-image/output/`。

参考图示例首次启动时会自动复制到输入目录。想试自己的图，在 **Load Image** 节点上传替换即可。也可以在工作流栏删除两份示例工作流，并从数据盘的 `input/` 中删除 `h3-demo-reference.jpg`。

用终端跑一张预设图也可以。下载就绪并启动 S4000 后，在仓库目录执行：

```sh
python3 h3_image.py check
python3 h3_image.py example
```

## 对照

### 2D 转真人

| ChatGPT ImageGen | H3 原生 2K |
| --- | --- |
| ![ChatGPT ImageGen 的 2D 转真人](gallery/comparisons/01-2d-imagegen.webp) | ![H3 的 2D 转真人](gallery/comparisons/01-2d-h3.webp) |

### 人物真实感

| ChatGPT ImageGen | H3 原生 2K |
| --- | --- |
| ![ChatGPT ImageGen 的窗边人像](gallery/comparisons/02-portrait-imagegen.webp) | ![H3 的窗边人像](gallery/comparisons/02-portrait-h3.webp) |

右图对应镜像里的参考图编辑示例。

### 男士汽车街拍

| H3 原生 2K | Nano Banana Pro |
| --- | --- |
| ![H3 的男士汽车街拍](gallery/comparisons/03-driver-h3.webp) | ![Nano Banana Pro 的男士汽车街拍](gallery/comparisons/03-driver-nano-banana-pro.webp) |

右图由 [@Abhiew_](https://x.com/Abhiew_/status/2008919736219042102) 发布，经 Pics Prompt Atlas 收录。

## 独立作品

### 模特一致性 · H3 原生

![同一位模特的八种表情和角度](gallery/works/01-model-consistency-h3.webp)

### 窗边皮椅与脚凳 · H3 原生

![暖色窗光下的皮椅与脚凳](gallery/works/02-window-lounge-chair-h3.webp)

### 健身第 7 轮半身改图 · H3 原生

![H3 第 7 轮的半身表情八宫格](gallery/works/03-round-7-portrait-edit-h3.webp)

### iPhone 营销九宫格 · H3 原生

![酒红色手机的九格概念营销图](gallery/works/04-iphone-marketing-h3.webp)

### 英伟达等距微缩海报 · H3 原生

![英伟达芯片造型的灰色等距微缩海报](gallery/works/05-nvda-diorama-h3.webp)

海报中的行情文字属于生成样例。

## 权重与许可证

图像权重和 VAE 来自 Comfy Org 的 H3 Image 格式转换，Q4 文本编码器采用 Unsloth 发布的 MiniMax H3 GGUF。各文件大小、下载来源和 SHA-256 见 [models.json](models.json)。组件声明见 [NOTICE](NOTICE)。
