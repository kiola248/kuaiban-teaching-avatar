# 第一阶段现场问答联调

网页先显示知识库回答和来源。点击「数字人回答」后，Flask 将同一份回答正文交给 VoxCPM2，并将生成的原始 WAV 送到 ty1。网页收到成片后会尝试自动播放，也可以手动点击播放。首版采用按回答离线渲染的方式。

## 启动语音

可复用语音交付包中的 Windows 服务。将 `VOXCPM2_VOICE` 设为 `ref_16k`，适配器会在 OpenAI 兼容接口请求中发送固定音色和 WAV 格式。

也可用独立 Python 环境安装 CUDA 版 PyTorch、匹配的 torchaudio、`voxcpm==2.0.3` 和 Flask。解压语音联调包，使用其中的单人参考音频。自带服务启动示例如下。

```powershell
python -m tools.voice_server --reference '路径/reference/ref_16k.wav'
Invoke-RestMethod http://127.0.0.1:8420/health
```

自带服务启动时加载模型，只监听本机。可通过 `--model` 指定已有模型路径；默认使用 `openbmb/VoxCPM2`。首次下载模型较大。接口返回采样率为 48 kHz 的单声道 PCM16 WAV 后，才能接入口型。

VoxCPM2 在 ty1 容器内运行时，在 Windows 另开终端运行 `.\.venv\Scripts\python.exe -m tools.ty1_voice_relay`，并将网页的 `VOXCPM2_API_URL` 设为 `http://127.0.0.1:8421`。转接程序通过已有 WinSCP 会话传输请求和生成音频。

## 启动网页和 ty1 传输

确保本机可调用带 libx264 的 FFmpeg，用原始 WAV 封装浏览器可播的 H.264/AAC 视频。在 Windows 的 `kuaiban-teacher` 目录执行。WinSCP 使用此前保存并能正常登录的 `node4` 会话。默认容器是 `lahm-gpu-priv-test`，GPU 序号可用 `TY1_GPU` 指定。

```powershell
$env:KNOWLEDGE_USE_MODEL = '0'
$env:VOXCPM2_API_URL = 'http://127.0.0.1:8420'
$env:AVATAR_RENDER_COMMAND = @(
    (Resolve-Path .venv/Scripts/python.exe).Path,
    (Resolve-Path tools/ty1_render.py).Path
) | ConvertTo-Json -Compress
.\.venv\Scripts\python.exe -m backend.app
```

此前端命令用 `npm run dev` 另开终端运行，或先构建后直接访问 Flask。若移动了知识库目录，按项目 README 设置 `KNOWLEDGE_ROOT`。

## 验收

- 用短讲解、发音测试和一条未录过音的知识库问题验证。网络和渲染耗时要单独记录。先选一两句，确保时长在 V5 动作轨道覆盖范围内。
- 本轮标题下的网页视频来自本轮生成的 WAV。检查闭唇、圆唇、长答末段音色及同步，并对照原始 WAV。现有驱动沿用嘴部空间遮罩和 V5 轨道。此前样例的指定修正帧没有套用到新音频。
- 每轮成功后在 `runtime/avatar-replies/<编号>/` 保留正文、原始 WAV、全身及近景视频、时间戳、面部参数曲线和动作保留记录。失败日志放在 `runtime/avatar-failed/`。ty1 资产写入独立的 `phase1_jobs/<编号>/`。

## 第二阶段的按句播放

网页按中文句末标点和换行拆分回答，依次调用原有数字人生成接口。第一句视频可用后交给播放器，同时请求下一句。段间尚未准备好时显示等待，停止或切换问题时清除当前播放队列。每段视频使用对应的原始 WAV 封装音轨。

当前仍由 ty1 逐段渲染。每段从 V5 动作轨道起点开始，句间无缝动作衔接、流式 PCM 和实时高斯渲染需要另行接入。

## 流式 PCM 验证

更新后的 tools/voice_server.py 提供 POST /v1/audio/stream，输出单声道小端 PCM16，并返回 X-Sample-Rate。Flask 通过 VOXCPM2_STREAM_URL 连接该服务，浏览器在 ?pcm-preview 中使用 AudioWorklet 播放。当前播放器预期 48 kHz，并缓冲约 200 ms。已有 WinSCP WAV 转接只支持整段文件，流接口需要直连或可持续转发 HTTP 数据的隧道。

ty1 短窗测试采用 11.2 秒发音样本的 3–4 秒和 4–5 秒。两个窗口均输出 25 帧，包含模型启动和文件传输的用时分别为 25.36 和 25.12 秒。第二窗口首帧下颌参数与整段推理的差值约 0.018 rad。联调继续使用已验证的整句口型，短窗结果用于后续连续推理和跨窗验收。
