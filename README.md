# MailLens — MVP интеллектуальной категоризации почтового трафика

MVP сервиса для классификации писем по **произвольным пользовательским категориям** (zero-shot / optional few-shot),
с поддержкой **.eml/.msg**, **вложений**, порога **«Не определена»**, экспортом результатов и веб-интерфейсом.

## Ключевые возможности
- Upload `.eml` (стабильно) и `.msg` (best-effort через `extract-msg`)
- Извлечение: subject/body/headers + ссылки + вложения
- Вложения (MVP): `pdf/docx/txt` → текст (частично, с лимитами); unknown types → метаданные без падений
- Мультиязычная zero-shot классификация через **multilingual embeddings** + **cosine similarity**
- `top-N` категорий с оценками близости + `Не определена`, если `max_similarity < threshold`
- Экспорт `results.csv` и `results.jsonl`
- Логирование (`logs/app.log`)
- Docker + docker-compose (2 сервиса: API + UI)

## Быстрый старт (Docker)
```bash
cd mail_lens
docker compose -f docker/docker-compose.yml up --build
```

Откройте:
- UI: http://localhost:8501
- API health: http://localhost:8000/health

## Запуск без Docker
```bash
pip install -r requirements.txt
uvicorn app.api:app --host 0.0.0.0 --port 8000
# в другом терминале
API_URL=http://localhost:8000 streamlit run ui/streamlit_app.py
```

## Как работает классификация
1) Письмо парсится → объединяется в единый текст:
`SUBJECT + BODY + ATTACHMENT_META + ATTACHMENT_TEXT + URLS`
2) Строится embedding письма и embedding каждой категории
3) Считается cosine similarity
4) Формируется top-N
5) Если `max_similarity < threshold` → категория = **«Не определена»**

## Артефакты
- `results/results.csv`
- `results/results.jsonl`
- `logs/app.log`

## Ограничения (MVP)
- PDF извлекается до `MAX_PDF_PAGES` страниц
- Вложения > `MAX_ATTACHMENT_BYTES` пропускаются (логируется)
- `.msg` поддерживается best-effort и может отличаться по стабильности

См. также:
- `ARCHITECTURE.md`
- `EVALUATION.md`
