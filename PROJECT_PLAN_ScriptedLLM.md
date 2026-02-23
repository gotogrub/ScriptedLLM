# ScriptedLLM — Контролируемый диалоговый агент

> LLM который говорит только то, что ему разрешено. Без галлюцинаций, без импровизации.

---

## Проблема

LLM любят выдумывать. Для чатботов в бизнесе это катастрофа:
- Интернет-магазин: бот обещает скидку которой нет
- Консультация: бот даёт неверную информацию о продукте
- Опрос: бот уходит от сценария и не собирает нужные данные
- Поддержка: бот придумывает несуществующие функции

**Текущие решения:**
- Жёсткие промпты — не работают надёжно
- RAG — помогает, но не гарантирует
- Fine-tuning — дорого и не гибко

---

## Решение

Агент с **жёстким контролем потока диалога**:

1. **Сценарий** — пользователь описывает шаги диалога (FSM/граф)
2. **База знаний** — только эти факты можно использовать
3. **Валидатор** — проверяет каждый ответ перед отправкой
4. **Fallback** — если LLM хочет выйти за рамки → "Я не могу ответить на этот вопрос"

```
User Input → Intent Detection → State Machine → LLM Generation → Validator → Output
                                      ↓                              ↓
                               Knowledge Base                   Block/Rephrase
```

---

## Архитектура

```
┌─────────────────────────────────────────────────────────────────┐
│                         ScriptedLLM                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │   Scenario   │    │  Knowledge   │    │  Integrations│       │
│  │   Engine     │    │     Base     │    │   (Plugins)  │       │
│  │              │    │              │    │              │       │
│  │  - States    │    │  - Facts     │    │  - Telegram  │       │
│  │  - Triggers  │    │  - Products  │    │  - WhatsApp  │       │
│  │  - Actions   │    │  - FAQ       │    │  - Web Chat  │       │
│  │  - Fallbacks │    │  - Prices    │    │  - REST API  │       │
│  └──────┬───────┘    └──────┬───────┘    │  - Webhooks  │       │
│         │                   │            │  - CRM       │       │
│         ▼                   ▼            └──────────────┘       │
│  ┌─────────────────────────────────────┐                        │
│  │           Core Engine               │                        │
│  │                                     │                        │
│  │  - Intent Classifier                │                        │
│  │  - State Manager                    │                        │
│  │  - Response Generator (LLM)         │                        │
│  │  - Output Validator                 │                        │
│  │  - Hallucination Detector           │                        │
│  └─────────────────────────────────────┘                        │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Ключевые компоненты

### 1. Scenario Engine (DSL для сценариев)

```yaml
# scenarios/shop_consultation.yaml
name: "Консультация интернет-магазина"
initial_state: greeting

states:
  greeting:
    message: "Здравствуйте! Я консультант магазина {shop_name}. Чем могу помочь?"
    transitions:
      - intent: ask_product → product_search
      - intent: ask_price → price_check
      - intent: ask_delivery → delivery_info
      - intent: other → fallback
  
  product_search:
    action: search_knowledge_base
    message_template: "По вашему запросу нашёл: {results}"
    allowed_facts: [products, categories, specs]
    transitions:
      - intent: add_to_cart → cart_add
      - intent: ask_price → price_check
      - intent: back → greeting

  fallback:
    message: "К сожалению, я могу помочь только с вопросами о товарах, ценах и доставке. Хотите связаться с оператором?"
    transitions:
      - intent: yes → transfer_to_human
      - intent: no → greeting

constraints:
  - never_promise_discounts_not_in_kb
  - never_discuss_competitors
  - never_make_up_product_features
```

### 2. Knowledge Base (Только правда)

```yaml
# knowledge/products.yaml
products:
  - id: "SKU001"
    name: "Ноутбук XYZ Pro"
    price: 89990
    specs:
      cpu: "Intel i7-12700H"
      ram: "16GB"
      storage: "512GB SSD"
    in_stock: true
    allowed_claims:
      - "Подходит для работы и игр"
      - "Гарантия 2 года"
    forbidden_claims:
      - Любые сравнения с конкурентами
      - Обещания скидок без подтверждения

delivery:
  moscow: "1-2 дня"
  russia: "3-7 дней"
  free_from: 5000
```

### 3. Output Validator (Антигаллюцинатор)

```python
class OutputValidator:
    """Проверяет ответ LLM перед отправкой"""
    
    def validate(self, response: str, context: Context) -> ValidationResult:
        checks = [
            self.check_facts_exist(response, context.knowledge_base),
            self.check_prices_match(response, context.knowledge_base),
            self.check_no_forbidden_claims(response, context.constraints),
            self.check_stays_on_topic(response, context.current_state),
            self.check_no_promises(response, context.allowed_promises),
        ]
        
        if all(checks):
            return ValidationResult(valid=True, response=response)
        else:
            return ValidationResult(
                valid=False, 
                response=self.get_safe_fallback(context),
                violations=self.get_violations(checks)
            )
```

### 4. Plugin System (Интеграции)

```python
# plugins/telegram.py
class TelegramPlugin(BasePlugin):
    name = "telegram"
    
    async def on_message(self, message: Message) -> None:
        response = await self.engine.process(
            user_id=message.from_user.id,
            text=message.text,
            channel="telegram"
        )
        await message.reply(response.text)

# plugins/webhook.py  
class WebhookPlugin(BasePlugin):
    name = "webhook"
    
    async def on_state_change(self, old_state: str, new_state: str, context: Context):
        await self.http.post(self.config.webhook_url, json={
            "event": "state_change",
            "user_id": context.user_id,
            "old_state": old_state,
            "new_state": new_state,
            "timestamp": datetime.now().isoformat()
        })

# plugins/crm.py
class CRMPlugin(BasePlugin):
    name = "crm"
    
    async def on_lead_detected(self, context: Context):
        await self.crm_client.create_lead(
            phone=context.user_data.get("phone"),
            interest=context.current_state,
            conversation_id=context.conversation_id
        )
```

---

## Tech Stack

| Компонент | Технология |
|-----------|------------|
| Core | Python 3.11+, asyncio |
| LLM | LangChain / LangGraph, OpenAI / Local (Ollama) |
| State Machine | transitions / custom FSM |
| Knowledge Base | ChromaDB / Qdrant (vector) + SQLite (structured) |
| Validation | Pydantic, custom rules engine |
| API | FastAPI |
| Plugins | Pluggy или custom loader |
| Config | YAML / TOML |
| Queue | Redis (для масштабирования) |

---

## Этапы разработки

### Phase 1: MVP (2-3 недели)
- [ ] Core engine с базовым FSM
- [ ] YAML-конфиг для сценариев
- [ ] Простая Knowledge Base (JSON/YAML)
- [ ] Базовый валидатор (проверка фактов)
- [ ] CLI интерфейс для тестирования
- [ ] README с примерами

### Phase 2: Integrations (2 недели)
- [ ] Plugin system architecture
- [ ] Telegram интеграция
- [ ] REST API (FastAPI)
- [ ] Webhook support
- [ ] Web Widget (простой chat UI)

### Phase 3: Advanced (2-3 недели)
- [ ] Vector Knowledge Base (RAG, но контролируемый)
- [ ] Продвинутый валидатор (semantic similarity check)
- [ ] A/B тестирование сценариев
- [ ] Analytics dashboard
- [ ] Multi-language support

### Phase 4: Scale (опционально)
- [ ] Redis queue для high-load
- [ ] Kubernetes deployment
- [ ] Мониторинг (Prometheus/Grafana)
- [ ] Admin UI для редактирования сценариев

---

## Примеры использования

### 1. Интернет-магазин
```yaml
scenario: shop
knowledge: products.yaml, delivery.yaml, faq.yaml
constraints:
  - no_discount_promises
  - no_competitor_mentions
  - prices_only_from_kb
```

### 2. Опрос/Анкетирование
```yaml
scenario: survey
flow: linear  # строго по шагам
questions:
  - "Как вас зовут?"
  - "Оцените сервис от 1 до 10"
  - "Что можно улучшить?"
constraints:
  - no_off_topic
  - collect_all_answers
```

### 3. Техподдержка (L1)
```yaml
scenario: support_l1
knowledge: troubleshooting.yaml
max_attempts: 3  # после 3 неудач → человек
constraints:
  - only_documented_solutions
  - never_promise_fix_time
```

---

## Структура репозитория

```
scriptedllm/
├── README.md
├── docs/
│   ├── ARCHITECTURE.md
│   ├── SCENARIO_DSL.md
│   └── PLUGINS.md
├── src/
│   └── scriptedllm/
│       ├── __init__.py
│       ├── core/
│       │   ├── engine.py
│       │   ├── fsm.py
│       │   ├── llm.py
│       │   └── validator.py
│       ├── knowledge/
│       │   ├── base.py
│       │   ├── vector.py
│       │   └── loader.py
│       ├── plugins/
│       │   ├── base.py
│       │   ├── telegram.py
│       │   ├── api.py
│       │   └── webhook.py
│       └── config/
│           └── loader.py
├── examples/
│   ├── shop/
│   │   ├── scenario.yaml
│   │   └── knowledge.yaml
│   ├── survey/
│   └── support/
├── tests/
├── pyproject.toml
└── docker-compose.yaml
```

---

## README структура (для GitHub)

```markdown
# ScriptedLLM

> LLM that follows the script. No hallucinations. No improvisation.

[Badges: Python, License, Stars]

## The Problem
LLMs hallucinate. For business chatbots, this is a disaster...

## The Solution
Constrained dialog agent with strict flow control...

## Quick Start
[3 команды для запуска]

## Example
[Простой пример сценария + результат]

## Why This Exists
[Твой опыт в Neuro.net, боль с галлюцинациями]

## Features
- ✅ YAML-based scenarios
- ✅ Knowledge base validation
- ✅ Hallucination detection
- ✅ Plugin system
- ...

## Integrations
[Список плагинов]

## Architecture
[Диаграмма]

## Benchmarks
[Сравнение: vanilla LLM vs ScriptedLLM на тестах галлюцинаций]

## License
MIT
```

---

## Почему это хороший проект для портфолио

1. **Тренд** — LLM, но не просто обёртка над API
2. **Бизнес-проблема** — галлюцинации это реальная боль
3. **Твой опыт** — ты это делал в Neuro.net для банков
4. **Расширяемость** — plugin system показывает архитектурное мышление
5. **Демонстрируемо** — можно сделать live demo

---

## Название (варианты)

- **ScriptedLLM** — понятно, что делает
- **GuardedAI** — акцент на безопасность
- **FlowLLM** — про контроль потока
- **ConstrainedChat** — техническое
- **TruthBot** — маркетинговое

---

## Следующий шаг

1. Выбрать название
2. Создать репозиторий
3. Начать с Phase 1 MVP
4. Сделать один working example (магазин)
5. Записать demo video / gif

Погнали?
