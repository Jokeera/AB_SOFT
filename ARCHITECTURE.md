# Архитектура MailLens (MVP)

## Компоненты
- **UI (Streamlit)**: `ui/streamlit_app.py`
  - загрузка письма
  - ввод категорий
  - отображение top-N и результатов
  - скачивание экспортов

- **API (FastAPI)**: `app/api.py`
  - `/classify` принимает файл письма + категории
  - парсинг письма + вложений
  - эмбеддинги + similarity + порог `Не определена`
  - запись результатов в CSV/JSONL, логирование

## Data Flow
Upload → parse (.eml/.msg) → preprocess → build canonical text →
embeddings(email + categories) → cosine similarity → top-N →
threshold → result → export + logs

## Устойчивость
- лимиты на размер вложений и число страниц PDF
- unknown types: не падаем, сохраняем метаданные
- при ошибках парсинга: `parse_errors` + работаем по доступному тексту

## Security (MVP flags)
- `prompt_injection_flag`: простые паттерны
- `phishing_risk_score`: эвристика (ключевые слова + количество/тип ссылок)
