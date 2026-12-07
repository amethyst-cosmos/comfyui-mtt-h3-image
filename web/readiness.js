import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

app.registerExtension({
  name: "H3Image.Readiness",
  setup() {
    document.getElementById("h3-image-loading")?.remove();
    const notice = document.createElement("output");
    notice.setAttribute("aria-live", "polite");
    notice.style.cssText = "position:fixed;bottom:18px;left:72px;z-index:50;padding:8px 12px;border-radius:8px;color:#fff;background:#303742;font:13px system-ui;pointer-events:none";
    notice.textContent = "H3 Image · 正在检查权重";
    document.body.append(notice);

    async function update() {
      try {
        const response = await api.fetchApi("/h3-image/readiness", { cache: "no-store" });
        if (!response.ok) throw new Error(String(response.status));
        const { status } = await response.json();
        if (status === "ready") {
          notice.textContent = "H3 Image · 权重就绪";
        } else {
          notice.textContent = status === "models-unavailable"
            ? "H3 Image · 权重未就绪，请先按镜像说明在无卡模式下载模型"
            : "H3 Image · 推理组件未就绪，请查看启动日志";
          setTimeout(update, 8000);
        }
      } catch {
        notice.textContent = "H3 Image · 正在连接实例";
        setTimeout(update, 8000);
      }
    }

    void update();
  },
});
