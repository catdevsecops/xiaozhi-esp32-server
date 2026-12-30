-- ASR seed default: API-based instead of local FunASR (SEED_ASR_API context).
-- Runs ONLY when SEED_ASR_API is in the active Liquibase contexts. Default
-- deploys (no context) keep the upstream FunASR default untouched.
--
-- Why: every ai_agent_template ships with asr_model_id='ASR_FunASR', which the
-- manager-api uses to build the server's base ASR config. FunASR is a LOCAL
-- model (type fun_local) that needs models/SenseVoiceSmall/model.pt and a
-- working FunASR image; a from-scratch deploy without those CrashLoops the
-- server on boot. For an API-ASR deployment this flips the seed default to
-- ASR_OpenaiASR (type openai, OpenAI-compatible — works with Qwen/Groq/OpenAI
-- endpoints). The admin still supplies the api_key/base_url in the UI.
--
-- Additive and idempotent: only templates still on the built-in FunASR default
-- are moved, so an admin's explicit choice is never overwritten.

-- Point the agent templates at the API ASR (only the ones still on FunASR).
UPDATE `ai_agent_template`
SET `asr_model_id` = 'ASR_OpenaiASR'
WHERE `asr_model_id` = 'ASR_FunASR';

-- Move the is_default flag off the local model and onto the API one, so new
-- agents created from scratch also default to API ASR.
UPDATE `ai_model_config` SET `is_default` = 0 WHERE `id` = 'ASR_FunASR'  AND `is_default` = 1;
UPDATE `ai_model_config` SET `is_default` = 1 WHERE `id` = 'ASR_OpenaiASR' AND `is_default` = 0;
