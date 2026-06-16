financial-ai-assistant/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   │
│   │   ├── api/
│   │   │   ├── upload.py
│   │   │   ├── chat.py
│   │   │   ├── reports.py
│   │   │   └── companies.py
│   │   │
│   │   ├── services/
│   │   │   ├── pdf_extractor.py
│   │   │   ├── table_extractor.py
│   │   │   ├── chunker.py
│   │   │   ├── embeddings.py
│   │   │   ├── vector_store.py
│   │   │   ├── query_router.py
│   │   │   ├── rag_engine.py
│   │   │   └── financial_analyzer.py
│   │   │
│   │   ├── db/
│   │   │   ├── models.py
│   │   │   ├── session.py
│   │   │   └── migrations/
│   │   │
│   │   ├── schemas/
│   │   │   ├── report.py
│   │   │   ├── chat.py
│   │   │   └── kpi.py
│   │   │
│   │   └── prompts/
│   │       ├── financial_qa.txt
│   │       ├── query_classifier.txt
│   │       └── kpi_extractor.txt
│   │
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   └── nextjs-app/
│
└── docker-compose.yml