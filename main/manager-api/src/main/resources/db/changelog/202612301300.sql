-- Language seed (pt) — coverage extension.
-- Adds the DB-sourced strings that the SEED_LANG=pt seed (202612241201.sql)
-- did not cover: agent template names and dict type names. These were
-- previously translated only client-side via manager-web $dbt/dbOverrides.js.
-- Additive UPDATEs keyed by stable ids; safe to re-run (idempotent). Runs as a
-- fresh changeSet, so it also patches databases already seeded before this.
-- Generated from manager-web/src/i18n/dbOverrides.js to stay in sync.

-- ai_agent_template.agent_name
UPDATE ai_agent_template SET agent_name='Wanwan Xiaohe' WHERE id='9406648b5cc5fde1b8aa335b6f8b4f76';
UPDATE ai_agent_template SET agent_name='Viajante Interestelar' WHERE id='0ca32eb728c949e58b1000b2e401f90c';
UPDATE ai_agent_template SET agent_name='Professor(a) de Inglês' WHERE id='6c7d8e9f0a1b2c3d4e5f6a7b8c9d0s24';
UPDATE ai_agent_template SET agent_name='Menino Curioso' WHERE id='e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b1';
UPDATE ai_agent_template SET agent_name='Capitão Patrulha Canina' WHERE id='a45b6c7d8e9f0a1b2c3d4e5f6a7b8c92';

-- sys_dict_type.dict_name
UPDATE sys_dict_type SET dict_name='Tipo de Firmware' WHERE dict_type='FIRMWARE_TYPE';
UPDATE sys_dict_type SET dict_name='Código de Área do Celular' WHERE dict_type='MOBILE_AREA';
