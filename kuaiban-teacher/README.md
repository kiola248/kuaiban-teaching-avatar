# 板上有声 · 快板数字人课堂

React + TypeScript + Vite 前端，Flask 后端。仓库随附动作视频、封面和克隆音色试听，后端按媒体白名单提供播放。
- [60 秒课堂实机演示](../results/classroom-demo-60s.mp4)
- [运行时语音与口型联调](PHASE1.md)

## 启动

在 `kuaiban-teacher` 目录用 PowerShell 解压仓库的知识库交付包，并设置本地摘录模式：

```powershell
python -m zipfile -e ../packages/rag-knowledge-base.zip runtime/rag
$env:KNOWLEDGE_ROOT = (Get-ChildItem -LiteralPath runtime/rag -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'src/kuaiban_core.py') } | Select-Object -First 1).FullName
$env:KNOWLEDGE_USE_MODEL = '0'
```

在 `kuaiban-teacher` 目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
.\.venv\Scripts\python -m backend.app
```

另开终端：

```powershell
cd frontend
npm ci
npm run dev
```

已有构建时，也可以在本目录运行 `./start.ps1` 直接启动。

访问 http://127.0.0.1:5173 。后端为 http://127.0.0.1:8787 。也可执行 `npm run build` 后只运行后端，访问 8787。

## 已有功能

- 儿童、大众、专业三种讲解方式；切换后重新生成当前问题的讲解。
- 自由提问、五个预设问题、真实命中条目、原始资料与原文展开；无依据问题明确说明。
- 真实动作视频切换、播放/暂停/重播、倍速与原生进度控制。
- 浏览器中文朗读、停止、独立的已有克隆音频试听。
- 知识库、VoxCPM2、GaussianRendererAdapter 接口预留。

当前默认直接调用已有 C 模块 kuaiban_core.ask，使用其 BM25 检索与三受众表述。只检索 approved 条目（当前 16 条），pending 条目（当前 1 条）不参与回答。未配置模型密钥时使用真实已审核条目的摘录回答，配置原模块支持的 DEEPSEEK_API_KEY 或其 .env.local 后自动启用模型改写。页面明确显示摘录/模型模式。样例文件已不参与运行。普通朗读依赖系统中文声音；浏览器不可用时仍可阅读文字并播放已有试听。动作视频不代表新回答口型同步。

## 知识库与真实服务

设置 `.env.example` 中对应环境变量（不会自动读取 .env）后重启后端：

```powershell
$env:KNOWLEDGE_API_URL='http://127.0.0.1:8765'
$env:VOXCPM2_API_URL='http://127.0.0.1:18890'
python -m backend.app
```

本地知识库由 Flask 进程直接加载。将上方步骤解压的目录设为 KNOWLEDGE_ROOT 即可使用 C 模块。设置 KNOWLEDGE_API_URL 可切换至原模块 POST /api/ask。集成索引单独写入 runtime/knowledge/。VoxCPM2 配置后生成回答音频。实时高斯和面部驱动的对接约定见 [接口契约](contracts/README.md)。

## 检查

```powershell
python -m unittest discover -s backend/tests -v
cd frontend
npm run build
npm run test:e2e
```

## 模块分工

A：assets 清单、GaussianRendererAdapter、动作资源。B：backend/adapters/voxcpm2.py、面部参数转换。C：knowledge/、backend/adapters/knowledge.py。D：frontend/ 与 backend/api 组装（路由按业务拆在 backend/api/，入口为 create_app）。

本工程是按 SoulLink 的分层思路独立实现的精简框架，没有复制其源码，也不依赖缺失的 mesh2motion/faymcp。暂未启用语音输入、用户账号、实时高斯或面部驱动。

浏览器测试需要先启动后端，默认使用本机 Chrome，可通过 CHROME_PATH 指定浏览器路径。测试截图与报告写入 runtime/verification/。来源为原知识库项目审核记录，项目技术资料不等同于外部权威文献；无 URL 的来源不生成虚假链接。

## 网页与架构优化

- 手机优先显示问答；桌面采用可阅读字号、独立动作面板和原文来源展开。
- 支持停止等待、重试、本次最近六条讲解回看与清空；记录仅存当前页面内存。
- 停止等待会取消浏览器请求并忽略迟到结果；同步模型服务可能仍继续计算。
- 追问发送最多五条问题上下文，沿用问答模块原有追问检索规则；不把多轮用户问题写入审核知识库。
- 动作资源加载与知识库状态独立，知识库异常时可继续观看已加载动作。
- app.py 只负责工厂、路由注册与请求诊断；api/ 做输入校验，services/ 编排，adapters/ 对接外部模块。
- 媒体白名单和动作目录共用 assets/manifests/actions.json；素材目录可通过 MEDIA_ROOT 覆盖。
- 知识库锁仅覆盖索引和本地检索，外部模型等待不占锁。接口返回 X-Request-ID 与 Server-Timing，JSON 不缓存。
- 前端 shared/contracts.ts 定义数据约定；会话、资源连接、语音与视频分别管理，播放器通过显式句柄协调，不查询全局 DOM。

```text
backend/app.py → api/{teaching,speech,assets,health}.py
                    ↓
             services/{teaching,speech,assets}.py
                    ↓
             adapters/{knowledge,voxcpm2,gaussian}.py

frontend/src/app/App.tsx（布局与媒体协调）
  ├─ useClassroomResources（连接、资源及重连）
  ├─ ConversationPanel + useTeachingSession（问答、上下文、回看）
  ├─ DemonstrationPanel + TeacherStage（动作及渲染适配）
  └─ useSpeechPlayback（语音请求、播放、中止）
```

高斯和口型仍为预留接口，尚未连接真实面部驱动。当前仍为本机应用，未新增账号或线上部署。

## 页面预览

![桌面端课堂与知识库回答](docs/knowledge-desktop.png)

[查看移动端截图](docs/knowledge-mobile.png)
