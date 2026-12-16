# 快板教学数字人

课程项目，覆盖三维高斯重建与快板动作、克隆语音和检索增强问答。当前已完成课堂离线媒体播放，并验证了新知识问题从检索、语音合成到数字人离线渲染和浏览器播放的链路。实时口型与实时高斯渲染仍在联调阶段。

- [60 秒课堂实机演示](results/classroom-demo-60s.mp4)
- [2026 年 12 月阶段进度与验收](docs/progress-2026-12.md)

- [板上有声 · 快板数字人课堂](kuaiban-teacher/README.md)（整合网页源码、启动说明与界面截图）
- [三维重建技术与尝试过程](reconstruction/TECHNICAL-NOTES.md)
- [语音联调交付包](packages/voice-round1.zip)（含参考音频、样例 WAV 和配套文档）
- [RAG 知识库交付包](packages/rag-knowledge-base.zip)（已剔除带密钥的本地配置与缓存；按包内示例配置，默认可使用摘录模式）
- [58.2 秒人物与快板动作对比](results/body-prop-v5-58s.mp4) · [V4/V5 握持片段](results/grip-v4-v5.mp4)
- [全身回答演示](results/full-body-29s.mp4) · [正面口型对比](results/lips-front.mp4) · [侧面口型对比](results/lips-side.mp4)
- [正侧面关键帧](results/front-side-review.jpg) · [长句验收数据](results/validation.json)

后三个口型视频仅展示前 15.12 秒，长句验收记录对应完整 29.53 秒测试。权重和第三方模型未随包分发。教学音色与素材用于课程成果展示。

## 效果预览

### 早期成果：仅使用 LHM++ 的静态点云

从单张参考图生成 **160,000 个高斯中心**。这一阶段只做静态重建，尚未加入 LAM 头脸融合、快板驱动或语音口型。下图为原始 PLY 的两个正交点投影。

![LHM++ 静态点云的两个正交视角](results/lhmpp-point-cloud.png)

[下载原始 PLY（10.88 MB）](results/lhmpp-frame-000001.ply)

### 三维高斯重建与快板动作

融合人物静态预览，以及 V4 到 V5 的握持与击板动作对比。动图为局部节选。

![融合人物静态预览](results/team2-static.png)

![快板握持与击板动作对比](results/grip-preview.gif)

[握持修正关键帧](results/grip-frame.png) · [关键片段视频](results/grip-v4-v5.mp4) · [58.2 秒动作底稿](results/body-prop-v5-58s.mp4)

### 语音驱动口型

每段动图左侧为上一版，右侧为优化版。正面看闭唇的渐进收拢，侧面看唇部轮廓。动图不含声音，完整前段演示可看下方视频。

**正面**

![正面口型前后对比](results/lips-front-preview.gif)

**约 65° 侧面**

![侧面口型前后对比](results/lips-side-preview.gif)

![正侧面验收关键帧](results/front-side-review.jpg)

[正面视频](results/lips-front.mp4) · [侧面视频](results/lips-side.mp4) · [长句验收记录](results/validation.json)
