-- Language seed (pt) — coverage completion.
-- Finishes what 202612241201.sql left out: 9 ai_model_provider.name rows that
-- had their JSON `fields` translated but not their `name` (so they still showed
-- Chinese), fixes two ASR/TTS mislabels in that seed, and translates the
-- remaining user-facing sys_params.remark rows. Additive UPDATEs keyed by
-- stable ids, idempotent, and a fresh changeSet so it also patches databases
-- already seeded before this.

-- ai_model_provider.name — the 9 missing provider names
UPDATE ai_model_provider SET name='ASR Alibaba Cloud' WHERE id='SYSTEM_ASR_AliyunASR';
UPDATE ai_model_provider SET name='ASR Volcano Engine' WHERE id='SYSTEM_ASR_DoubaoASR';
UPDATE ai_model_provider SET name='ASR OpenAI' WHERE id='SYSTEM_ASR_OpenaiASR';
UPDATE ai_model_provider SET name='ASR Tencent' WHERE id='SYSTEM_ASR_TencentASR';
UPDATE ai_model_provider SET name='API OpenAI' WHERE id='SYSTEM_LLM_openai';
UPDATE ai_model_provider SET name='TTS Alibaba Cloud' WHERE id='SYSTEM_TTS_aliyun';
UPDATE ai_model_provider SET name='TTS Volcano Engine' WHERE id='SYSTEM_TTS_doubao';
UPDATE ai_model_provider SET name='TTS Tencent' WHERE id='SYSTEM_TTS_TencentTTS';
UPDATE ai_model_provider SET name='API OpenAI' WHERE id='SYSTEM_VLLM_openai';

-- Fix mislabels in 202612241201.sql (these are TTS providers, not ASR)
UPDATE ai_model_provider SET name='TTS Alibaba Cloud (streaming)' WHERE id='SYSTEM_TTS_AliyunStreamTTS';
UPDATE ai_model_provider SET name='TTS iFlytek (streaming)' WHERE id='SYSTEM_TTS_XunFeiStreamTTS';

-- sys_params.remark — user-facing parameters not covered by 202612241201.sql
UPDATE sys_params SET remark='Endereço IP de escuta do servidor' WHERE id='100';
UPDATE sys_params SET remark='Porta de escuta do servidor' WHERE id='101';
UPDATE sys_params SET remark='Permitir registro além do administrador' WHERE id='103';
UPDATE sys_params SET remark='Endereço do painel exibido no código de 6 dígitos' WHERE id='104';
UPDATE sys_params SET remark='Máx. de caracteres/dia por dispositivo (0 = ilimitado)' WHERE id='105';
UPDATE sys_params SET remark='Endereço OTA' WHERE id='107';
UPDATE sys_params SET remark='Nome do sistema' WHERE id='108';
UPDATE sys_params SET remark='Número de registro ICP (null = não definir)' WHERE id='109';
UPDATE sys_params SET remark='Número de registro policial (null = não definir)' WHERE id='110';
UPDATE sys_params SET remark='Ativar registro por celular' WHERE id='111';
UPDATE sys_params SET remark='Máx. de SMS por número por dia' WHERE id='112';
UPDATE sys_params SET remark='Endereço do ponto de acesso MCP' WHERE id='113';
UPDATE sys_params SET remark='Endereço da API de impressão vocal' WHERE id='114';
UPDATE sys_params SET remark='Limiar de similaridade de impressão vocal (0.0-1.0, padrão 0.4)' WHERE id='115';
UPDATE sys_params SET remark='Configuração do gateway MQTT' WHERE id='116';
UPDATE sys_params SET remark='Configuração do gateway UDP' WHERE id='118';
UPDATE sys_params SET remark='Endereço da API de gestão do gateway MQTT' WHERE id='119';
UPDATE sys_params SET remark='Ativar autenticação por token no módulo server' WHERE id='122';
UPDATE sys_params SET remark='Formato de log do console' WHERE id='201';
UPDATE sys_params SET remark='Formato de log em arquivo' WHERE id='202';
UPDATE sys_params SET remark='Nível de log' WHERE id='203';
UPDATE sys_params SET remark='Diretório de logs' WHERE id='204';
UPDATE sys_params SET remark='Nome do arquivo de log' WHERE id='205';
UPDATE sys_params SET remark='Diretório de dados' WHERE id='206';
UPDATE sys_params SET remark='Excluir arquivos de áudio após o uso' WHERE id='301';
UPDATE sys_params SET remark='Tempo p/ desconexão sem entrada de voz (s)' WHERE id='302';
UPDATE sys_params SET remark='Timeout de requisição TTS (s)' WHERE id='303';
UPDATE sys_params SET remark='Ativar aceleração de palavra de ativação' WHERE id='304';
UPDATE sys_params SET remark='Ativar resposta de abertura' WHERE id='305';
UPDATE sys_params SET remark='Ativar som de encerramento' WHERE id='306';
UPDATE sys_params SET remark='Caminho do arquivo de som de encerramento' WHERE id='307';
UPDATE sys_params SET remark='Tipo de Xiaozhi' WHERE id='309';
UPDATE sys_params SET remark='Ativar keep-alive (heartbeat) do WebSocket' WHERE id='311';
UPDATE sys_params SET remark='Timeout de chamada de ferramenta (s)' WHERE id='312';
UPDATE sys_params SET remark='Incluir identidade do falante nas chamadas MCP' WHERE id='313';
UPDATE sys_params SET remark='Chave de API do plugin de clima' WHERE id='400';
UPDATE sys_params SET remark='Cidade padrão do plugin de clima' WHERE id='401';
UPDATE sys_params SET remark='Host da API do desenvolvedor' WHERE id='402';
UPDATE sys_params SET remark='URL RSS padrão do plugin de notícias' WHERE id='410';
UPDATE sys_params SET remark='URLs RSS por categoria do plugin de notícias' WHERE id='411';
UPDATE sys_params SET remark='Endereço do servidor Home Assistant' WHERE id='422';
UPDATE sys_params SET remark='Chave de API do Home Assistant' WHERE id='423';
UPDATE sys_params SET remark='Caminho de armazenamento dos arquivos de música' WHERE id='430';
UPDATE sys_params SET remark='Intervalo de atualização da lista de músicas (s)' WHERE id='432';
UPDATE sys_params SET remark='Ativar frase de encerramento' WHERE id='500';
UPDATE sys_params SET remark='Prompt de encerramento' WHERE id='501';
UPDATE sys_params SET remark='Resposta em caso de erro do sistema' WHERE id='502';
