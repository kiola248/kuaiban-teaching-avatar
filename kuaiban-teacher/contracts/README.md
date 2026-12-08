# Integration contracts

All API responses are UTF-8 JSON. Development frontend proxies /api and /media to localhost:8787. No credentials are stored in browser code.

## Teaching
POST /api/teaching/ask: {question: string (1..500), audience: child|general|professional, conversation_id?: string}.
Returns {answer, sources:[{entry_id,title,locator,source_title,source_type,author,source_status,reviewed_at,excerpt,url}], action_ids:[], provider, audience, question, message_id, conversation_id}.
Default provider is knowledge. The local C-module engine uses approved entries only; model keys enable rewriting, otherwise verified entries are excerpted. No sample fallback is used.
The default is direct local invocation of kuaiban_core.ask; KNOWLEDGE_ROOT overrides its directory. KNOWLEDGE_API_URL optionally connects the existing C module POST /api/ask with {message,audience,use_model}. Audience values match the existing app.json IDs (child/general/professional); source id/title/timecode/source_title are mapped into the frontend contract. Errors return 502, without silently switching factual providers. action_ids must match /api/actions.

## Speech
POST /api/speech/synthesize: {text:string (1..2000)}.
Returns {provider:browser|voxcpm2, audio_url:string|null, face_status:not_connected}.
Default browser mode is browser speech synthesis, not cloned voice. Existing /media/voice.wav is a separate recorded sample and never claimed to speak the generated answer.
VOXCPM2_API_URL enables POST /v1/audio/speech. VOXCPM2_REFERENCE_AUDIO_PATH is a path on the TTS service host, not necessarily this computer.

## Avatar / face driver
GET /api/avatar/manifest currently returns renderer:video. GAUSSIAN_MANIFEST_URL is reserved configuration; it does not enable a renderer automatically.
GaussianRendererAdapter (frontend/src/features/avatar/TeacherStage.tsx) defines load/playAction/applyFaceFrames/pause/dispose.
A future manifest should identify asset_url, format, driver, time_unit:seconds and capabilities.
Face frames: [{time:seconds,weights:{controllerName:number}}]. ARTalk/OVR output requires an explicit conversion into the target model's actual controller names and ranges. No generic cross-model coefficient compatibility is assumed.
Static PLY is not an animated model. Never claim pre-rendered action video has synchronized lips for new TTS audio.

## Media
GET /api/actions returns the action catalog. /media uses an allowlist to read the existing project assets; originals are not moved. Flask handles HTTP Range for seeking.
Production: replace local media path with versioned asset storage; add auth and persistent jobs before public deployment. Generated TTS files in runtime/speech require a retention policy.

Answer metadata: mode=model|extractive, boundary:boolean, notice:string. Local extractive citations cover the two excerpts actually used. Pending/rejected entries are excluded. Original project source metadata is preserved; empty URLs stay empty. Transport failures never silently fall back to demo answers. LLM failure uses reviewed excerpts and a sanitized notice.

Optional teaching request history:string[] (max 5 entries, 500 chars each); response inherited:boolean reports contextual follow-up. Conversation IDs must be strings at most 100 chars. X-Request-ID identifies each HTTP request and Server-Timing reports total app duration. JSON is no-store. Client cancellation stops waiting; it does not guarantee provider-side computation cancellation.
