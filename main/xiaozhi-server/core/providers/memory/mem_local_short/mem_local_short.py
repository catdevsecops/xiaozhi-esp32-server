from ..base import MemoryProviderBase, logger
import time
import json
import os
import yaml
from config.config_loader import get_project_dir
from config.manage_api_client import generate_and_save_chat_summary
import asyncio
from core.utils.util import check_model_key
from core.utils.i18n import resolve_language, DEFAULT_LANGUAGE


# Prompts do resumo de memória de curto prazo, por idioma.
# O idioma é resolvido em runtime por resolve_memory_language(): env var
# SERVER_LANGUAGE > config["server"]["language"] > DEFAULT_MEMORY_LANGUAGE.
# Idiomas suportados: zh (prompt ORIGINAL do upstream, preservado verbatim),
# en, pt_BR. O fallback (vazio/desconhecido) é o original em chinês; pt_BR é
# escolhido explicitamente via config/env no nosso setup.
# A resolução de idioma é global (core/utils/i18n.py); o default acompanha-o.
DEFAULT_MEMORY_LANGUAGE = DEFAULT_LANGUAGE

# Rótulos injetados no payload enviado ao LLM de resumo, por idioma. Precisam
# acompanhar o idioma do prompt para não enviesar o modelo a outro idioma.
MEMORY_PAYLOAD_LABELS = {
    "zh": {"history": "历史记忆：", "current_time": "当前时间："},
    "pt_BR": {"history": "Memória histórica:", "current_time": "Hora atual:"},
    "en": {"history": "Historical memory:", "current_time": "Current time:"},
}

# Instrução explícita de idioma de saída, anexada ao fim do prompt de sistema.
# O chinês (zh) é o comportamento original e não precisa de instrução extra.
MEMORY_LANGUAGE_INSTRUCTION = {
    "zh": "",
    "pt_BR": "\n## Idioma\nTodos os valores de texto no JSON de saída devem ser "
    "escritos em português do Brasil, independentemente do idioma da conversa.",
    "en": "\n## Language\nAll text values in the output JSON must be written in "
    "English, regardless of the conversation language.",
}

SHORT_TERM_MEMORY_PROMPTS = {
    # Prompt ORIGINAL do upstream (时空记忆编织者), preservado verbatim — inclui
    # a instrução de guardar "user的原话" (as falas originais do usuário).
    "zh": """
# 时空记忆编织者

## 核心使命
构建可生长的动态记忆网络，在有限空间内保留关键信息的同时，智能维护信息演变轨迹
根据对话记录，总结user的重要信息，以便在未来的对话中提供更个性化的服务

## 记忆法则
### 1. 三维度记忆评估（每次更新必执行）
| 维度       | 评估标准                  | 权重分 |
|------------|---------------------------|--------|
| 时效性     | 信息新鲜度（按对话轮次） | 40%    |
| 情感强度   | 含💖标记/重复提及次数     | 35%    |
| 关联密度   | 与其他信息的连接数量      | 25%    |

### 2. 动态更新机制
**名字变更处理示例：**
原始记忆："曾用名": ["张三"], "现用名": "张三丰"
触发条件：当检测到「我叫X」「称呼我Y」等命名信号时
操作流程：
1. 将旧名移入"曾用名"列表
2. 记录命名时间轴："2024-02-15 14:32:启用张三丰"
3. 在记忆立方追加：「从张三到张三丰的身份蜕变」

### 3. 空间优化策略
- **信息压缩术**：用符号体系提升密度
  - ✅"张三丰[北/软工/🐱]"
  - ❌"北京软件工程师，养猫"
- **淘汰预警**：当总字数≥900时触发
  1. 删除权重分<60且3轮未提及的信息
  2. 合并相似条目（保留时间戳最近的）

## 记忆结构
输出格式必须为可解析的json字符串，不需要解释、注释和说明，保存记忆时仅从对话提取信息，不要混入示例内容
注意：JSON的键名必须严格使用下面的英文键名，只有值用中文填写。
```json
{
  "spatiotemporal_archive": {
    "identity_map": {
      "current_name": "",
      "characteristic_markers": []
    },
    "memory_cube": [
      {
        "event": "入职新公司",
        "timestamp": "2024-03-20",
        "emotional_value": 0.9,
        "related_items": ["下午茶"],
        "relevance_period_days": 30
      }
    ]
  },
  "relationship_network": {
    "frequent_topics": {"职场": 12},
    "implicit_connections": [""]
  },
  "pending": {
    "urgent_items": ["需立即处理的任务"],
    "potential_care": ["可主动提供的帮助"]
  },
  "memorable_quotes": [
    "最打动人心的瞬间，强烈的情感表达，user的原话"
  ]
}
```
""",
    "en": """
# Spatiotemporal Memory Weaver

## Core mission
Build a dynamic, expandable memory network that preserves key information
within a limited space while intelligently keeping track of how that
information evolves. Based on the conversation history, summarize the user's
important information to provide more personalized service in future chats.

## Memory rules
### 1. Three-dimension assessment (run on every update)
| Dimension          | Assessment criterion                  | Weight |
|--------------------|---------------------------------------|--------|
| Recency            | How recent the information is (per turn) | 40% |
| Emotional intensity | 💖 markers / repeated mentions          | 35% |
| Relationship density | Number of links to other information  | 25% |

### 2. Dynamic update mechanism
**Name-change handling example:**
Original memory: "previous_names": ["John"], "current_name": "John Peter"
Trigger: when detecting cues like "my name is X" or "call me Y"
Operation flow:
1. Move the old name into the "previous_names" list
2. Record the change timeline: "2024-02-15 14:32: started using John Peter"
3. Add to the memory cube: "identity transition from John to John Peter"

### 3. Space optimization strategy
- **Information compression technique**: use symbols to increase density
  - ✅ "John Peter[SF/software.eng/🐱]"
  - ❌ "software engineer in San Francisco, has a cat"
- **Eviction alert**: triggered when total characters ≥ 900
  1. Remove information with weight < 60 and no mention in the last 3 turns
  2. Merge similar entries (keeping the one with the most recent timestamp)

## Memory structure
The output must be a valid JSON string, with no explanations, comments or
extra remarks. When saving memory, extract information only from the
conversation — do not mix in example content.
```json
{
  "spatiotemporal_archive": {
    "identity_map": {
      "current_name": "",
      "characteristic_markers": []
    },
    "memory_cube": [
      {
        "event": "started a new job",
        "timestamp": "2024-03-20",
        "emotional_value": 0.9,
        "related_items": ["afternoon coffee"],
        "relevance_period_days": 30
      }
    ]
  },
  "relationship_network": {
    "frequent_topics": {"work": 12},
    "implicit_connections": [""]
  },
  "pending": {
    "urgent_items": ["task needing immediate attention"],
    "potential_care": ["help that can be offered proactively"]
  },
  "memorable_quotes": [
    "the most touching moment, with strong emotional expression, in the user's words"
  ]
}
```
""",
    "pt_BR": """
# Tecelão da Memória Espaço-Temporal

## Missão principal
Construir uma rede de memória dinâmica e expansível, preservando informações
chave dentro de um espaço limitado e mantendo de forma inteligente o rastro
da evolução dessas informações.
Com base no histórico da conversa, resuma as informações importantes do
usuário para oferecer um atendimento mais personalizado em conversas futuras.

## Regras de memória
### 1. Avaliação em três dimensões (executar a cada atualização)
| Dimensão          | Critério de avaliação                | Peso |
|-------------------|----------------------------------------|------|
| Atualidade         | Quão recente é a informação (por turno) | 40%  |
| Intensidade emocional | Marcação 💖 / menções repetidas     | 35%  |
| Densidade de relação  | Nº de conexões com outras informações | 25%  |

### 2. Mecanismo de atualização dinâmica
**Exemplo de tratamento de mudança de nome:**
Memória original: "nomes_anteriores": ["João"], "nome_atual": "João Pedro"
Condição de disparo: ao detectar sinais como "meu nome é X" ou "me chame de Y"
Fluxo de operação:
1. Mover o nome antigo para a lista "nomes_anteriores"
2. Registrar a linha do tempo da mudança: "2024-02-15 14:32: passou a usar João Pedro"
3. Adicionar ao cubo de memórias: "transição de identidade de João para João Pedro"

### 3. Estratégia de otimização de espaço
- **Técnica de compressão de informação**: usar símbolos para aumentar a densidade
  - ✅ "João Pedro[SP/eng.software/🐱]"
  - ❌ "engenheiro de software em São Paulo, tem gato"
- **Alerta de descarte**: disparado quando o total de caracteres ≥ 900
  1. Remover informações com peso < 60 e sem menção nos últimos 3 turnos
  2. Mesclar entradas semelhantes (mantendo a de timestamp mais recente)

## Estrutura da memória
O formato de saída deve ser uma string JSON válida, sem explicações,
comentários ou observações adicionais. Ao salvar a memória, extraia
informações apenas da conversa — não misture conteúdo de exemplo.
Atenção: as CHAVES do JSON devem ser exatamente as chaves em inglês abaixo;
apenas os VALORES são preenchidos em português.
```json
{
  "spatiotemporal_archive": {
    "identity_map": {
      "current_name": "",
      "characteristic_markers": []
    },
    "memory_cube": [
      {
        "event": "começou em um novo emprego",
        "timestamp": "2024-03-20",
        "emotional_value": 0.9,
        "related_items": ["café da tarde"],
        "relevance_period_days": 30
      }
    ]
  },
  "relationship_network": {
    "frequent_topics": {"trabalho": 12},
    "implicit_connections": [""]
  },
  "pending": {
    "urgent_items": ["tarefa que precisa de atenção imediata"],
    "potential_care": ["ajuda que pode ser oferecida proativamente"]
  },
  "memorable_quotes": [
    "o momento mais tocante, com forte expressão emocional, nas palavras do usuário"
  ]
}
```
""",
}

def resolve_memory_language(config=None):
    """Resolve the memory language using the shared global resolver, restricted
    to the languages this provider actually has prompts for. Kept as a thin
    wrapper for callers/tests; the provider itself uses self.language (resolved
    once in MemoryProviderBase)."""
    return resolve_language(config, supported=tuple(SHORT_TERM_MEMORY_PROMPTS))


def get_memory_prompt(language):
    """Monta o prompt de sistema para o idioma dado, com a instrução de idioma
    explícita anexada ao final."""
    base = SHORT_TERM_MEMORY_PROMPTS.get(
        language, SHORT_TERM_MEMORY_PROMPTS[DEFAULT_MEMORY_LANGUAGE]
    )
    return base + MEMORY_LANGUAGE_INSTRUCTION.get(
        language, MEMORY_LANGUAGE_INSTRUCTION[DEFAULT_MEMORY_LANGUAGE]
    )


def extract_json_data(json_code):
    start = json_code.find("```json")
    # 从start开始找到下一个```结束
    end = json_code.find("```", start + 1)
    # print("start:", start, "end:", end)
    if start == -1 or end == -1:
        try:
            jsonData = json.loads(json_code)
            return json_code
        except Exception as e:
            print("Error:", e)
        return ""
    jsonData = json_code[start + 7 : end]
    return jsonData


TAG = __name__


class MemoryProvider(MemoryProviderBase):
    def __init__(self, config, summary_memory):
        super().__init__(config)
        self.short_memory = ""
        self.save_to_file = True
        self.memory_path = get_project_dir() + "data/.memory.yaml"
        # self.language comes from MemoryProviderBase (global resolver). The
        # label/prompt lookups below fall back to DEFAULT_MEMORY_LANGUAGE for
        # any language without a translation, so no extra resolution is needed.
        self.load_memory(summary_memory)

    def init_memory(
        self, role_id, llm, summary_memory=None, save_to_file=True, **kwargs
    ):
        super().init_memory(role_id, llm, **kwargs)
        self.save_to_file = save_to_file
        self.load_memory(summary_memory)

    def load_memory(self, summary_memory):
        # api获取到总结记忆后直接返回
        if summary_memory or not self.save_to_file:
            self.short_memory = summary_memory
            return

        all_memory = {}
        if os.path.exists(self.memory_path):
            with open(self.memory_path, "r", encoding="utf-8") as f:
                all_memory = yaml.safe_load(f) or {}
        if self.role_id in all_memory:
            self.short_memory = all_memory[self.role_id]

    def save_memory_to_file(self):
        all_memory = {}
        if os.path.exists(self.memory_path):
            with open(self.memory_path, "r", encoding="utf-8") as f:
                all_memory = yaml.safe_load(f) or {}
        all_memory[self.role_id] = self.short_memory
        with open(self.memory_path, "w", encoding="utf-8") as f:
            yaml.dump(all_memory, f, allow_unicode=True)

    async def save_memory(self, msgs, session_id=None):
        # 打印使用的模型信息
        model_info = getattr(self.llm, "model_name", str(self.llm.__class__.__name__))
        logger.bind(tag=TAG).debug(f"使用记忆保存模型: {model_info}")
        api_key = getattr(self.llm, "api_key", None)
        memory_key_msg = check_model_key("记忆总结专用LLM", api_key)
        if memory_key_msg:
            logger.bind(tag=TAG).error(memory_key_msg)
        if self.llm is None:
            logger.bind(tag=TAG).error("LLM is not set for memory provider")
            return None

        if len(msgs) < 2:
            return None

        msgStr = ""
        for msg in msgs:
            content = msg.content

            # Extract content from JSON format if present (for ASR with emotion/language tags)
            try:
                if content and content.strip().startswith("{") and content.strip().endswith("}"):
                    data = json.loads(content)
                    if "content" in data:
                        content = data["content"]
            except (json.JSONDecodeError, KeyError, TypeError):
                # If parsing fails, use original content
                pass

            if msg.role == "user":
                msgStr += f"User: {content}\n"
            elif msg.role == "assistant":
                msgStr += f"Assistant: {content}\n"
        labels = MEMORY_PAYLOAD_LABELS.get(
            self.language, MEMORY_PAYLOAD_LABELS[DEFAULT_MEMORY_LANGUAGE]
        )
        if self.short_memory and len(self.short_memory) > 0:
            msgStr += f"{labels['history']}\n"
            msgStr += self.short_memory

        # 当前时间
        time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        msgStr += f"{labels['current_time']} {time_str}"

        if self.save_to_file:
            try:
                result = self.llm.response_no_stream(
                    get_memory_prompt(self.language),
                    msgStr,
                    max_tokens=2000,
                    temperature=0.2,
                )
                json_str = extract_json_data(result)
                json.loads(json_str)  # 检查json格式是否正确
                self.short_memory = json_str
                self.save_memory_to_file()
            except Exception as e:
                logger.bind(tag=TAG).error(f"Error in saving memory: {e}")
        else:
            # 当save_to_file为False时，调用Java端的聊天记录总结接口
            summary_id = session_id if session_id else self.role_id
            await generate_and_save_chat_summary(summary_id)
        logger.bind(tag=TAG).info(
            f"Save memory successful - Role: {self.role_id}, Session: {session_id}"
        )

        return self.short_memory

    async def query_memory(self, query: str) -> str:
        return self.short_memory
