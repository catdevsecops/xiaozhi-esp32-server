-- Language seed (en) — coverage completion.
-- Finishes what 202612241200.sql left out: 9 ai_model_provider.name rows that
-- had their JSON `fields` translated but not their `name` (so they still showed
-- Chinese), fixes two ASR/TTS mislabels in that seed, and translates the
-- remaining user-facing sys_params.remark rows. Additive UPDATEs keyed by
-- stable ids, idempotent, and a fresh changeSet so it also patches databases
-- already seeded before this.

-- ai_model_provider.name — the 9 missing provider names
UPDATE ai_model_provider SET name='Alibaba Cloud ASR' WHERE id='SYSTEM_ASR_AliyunASR';
UPDATE ai_model_provider SET name='Volcano Engine ASR' WHERE id='SYSTEM_ASR_DoubaoASR';
UPDATE ai_model_provider SET name='OpenAI ASR' WHERE id='SYSTEM_ASR_OpenaiASR';
UPDATE ai_model_provider SET name='Tencent ASR' WHERE id='SYSTEM_ASR_TencentASR';
UPDATE ai_model_provider SET name='OpenAI API' WHERE id='SYSTEM_LLM_openai';
UPDATE ai_model_provider SET name='Alibaba Cloud TTS' WHERE id='SYSTEM_TTS_aliyun';
UPDATE ai_model_provider SET name='Volcano Engine TTS' WHERE id='SYSTEM_TTS_doubao';
UPDATE ai_model_provider SET name='Tencent TTS' WHERE id='SYSTEM_TTS_TencentTTS';
UPDATE ai_model_provider SET name='OpenAI API' WHERE id='SYSTEM_VLLM_openai';

-- Fix mislabels in 202612241200.sql (these are TTS providers, not ASR)
UPDATE ai_model_provider SET name='Alibaba Cloud TTS (streaming)' WHERE id='SYSTEM_TTS_AliyunStreamTTS';
UPDATE ai_model_provider SET name='iFlytek TTS (streaming)' WHERE id='SYSTEM_TTS_XunFeiStreamTTS';

-- sys_params.remark — user-facing parameters not covered by 202612241200.sql
UPDATE sys_params SET remark='Server listen IP address' WHERE id='100';
UPDATE sys_params SET remark='Server listen port' WHERE id='101';
UPDATE sys_params SET remark='Allow registration beyond admin' WHERE id='103';
UPDATE sys_params SET remark='Control panel address shown with 6-digit code' WHERE id='104';
UPDATE sys_params SET remark='Max chars/day per device (0 = unlimited)' WHERE id='105';
UPDATE sys_params SET remark='OTA address' WHERE id='107';
UPDATE sys_params SET remark='System name' WHERE id='108';
UPDATE sys_params SET remark='ICP license number (null = unset)' WHERE id='109';
UPDATE sys_params SET remark='Public security license number (null = unset)' WHERE id='110';
UPDATE sys_params SET remark='Enable mobile phone registration' WHERE id='111';
UPDATE sys_params SET remark='Max SMS per number per day' WHERE id='112';
UPDATE sys_params SET remark='MCP endpoint address' WHERE id='113';
UPDATE sys_params SET remark='Voiceprint API address' WHERE id='114';
UPDATE sys_params SET remark='Voiceprint similarity threshold (0.0-1.0, default 0.4)' WHERE id='115';
UPDATE sys_params SET remark='MQTT gateway config' WHERE id='116';
UPDATE sys_params SET remark='UDP gateway config' WHERE id='118';
UPDATE sys_params SET remark='MQTT gateway management API address' WHERE id='119';
UPDATE sys_params SET remark='Enable token auth in server module' WHERE id='122';
UPDATE sys_params SET remark='Console log format' WHERE id='201';
UPDATE sys_params SET remark='File log format' WHERE id='202';
UPDATE sys_params SET remark='Log level' WHERE id='203';
UPDATE sys_params SET remark='Log directory' WHERE id='204';
UPDATE sys_params SET remark='Log file name' WHERE id='205';
UPDATE sys_params SET remark='Data directory' WHERE id='206';
UPDATE sys_params SET remark='Delete audio files after use' WHERE id='301';
UPDATE sys_params SET remark='Disconnect timeout on no voice input (s)' WHERE id='302';
UPDATE sys_params SET remark='TTS request timeout (s)' WHERE id='303';
UPDATE sys_params SET remark='Enable wake word acceleration' WHERE id='304';
UPDATE sys_params SET remark='Enable opening reply' WHERE id='305';
UPDATE sys_params SET remark='Enable end prompt tone' WHERE id='306';
UPDATE sys_params SET remark='End prompt tone file path' WHERE id='307';
UPDATE sys_params SET remark='Xiaozhi type' WHERE id='309';
UPDATE sys_params SET remark='Enable WebSocket heartbeat keep-alive' WHERE id='311';
UPDATE sys_params SET remark='Tool call timeout (s)' WHERE id='312';
UPDATE sys_params SET remark='Include speaker identity in MCP calls' WHERE id='313';
UPDATE sys_params SET remark='Weather plugin API key' WHERE id='400';
UPDATE sys_params SET remark='Weather plugin default city' WHERE id='401';
UPDATE sys_params SET remark='Developer API host' WHERE id='402';
UPDATE sys_params SET remark='News plugin default RSS URL' WHERE id='410';
UPDATE sys_params SET remark='News plugin category RSS URLs' WHERE id='411';
UPDATE sys_params SET remark='Home Assistant server address' WHERE id='422';
UPDATE sys_params SET remark='Home Assistant API key' WHERE id='423';
UPDATE sys_params SET remark='Music files storage path' WHERE id='430';
UPDATE sys_params SET remark='Music list refresh interval (s)' WHERE id='432';
UPDATE sys_params SET remark='Enable closing phrase' WHERE id='500';
UPDATE sys_params SET remark='Closing prompt' WHERE id='501';
UPDATE sys_params SET remark='Reply on system error' WHERE id='502';
