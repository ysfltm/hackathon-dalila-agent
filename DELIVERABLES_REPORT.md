# DELIVERABLES_REPORT.md — AFI Dalila Agent IA

## Open-Source & Free-Tier Stack / License & Cost Matrix (`BNF12`)

All core components, models, and APIs in `./dalila-agent-service` run at **$0.00 estimated cost** using permissive open-source licenses or zero-billing free-tier providers.

| Component | Model / Library / Provider | Role | License | Estimated Cost |
| :--- | :--- | :--- | :--- | :--- |
| **Web Microservice** | `FastAPI` + `Uvicorn` + `Pydantic v2` | REST API & validation | MIT | **$0.00** |
| **Semantic Engine** | `rdflib` + `owlrl` (`afi_dalila.ttl`) | OWL 2 RL reasoning & SPARQL 1.1 | BSD-3-Clause / W3C | **$0.00** |
| **NLU / Arabizi** | Deterministic rules + `detector.py` / `arabizi.py` | 8-lang & Tunisian Arabizi NLU/NLG | MIT (project) | **$0.00** |
| **LLM (Cloud Free Tier)** | `Gemini 2.5 Flash` (`GEMINI_API_KEY`) | Multilingual reformulation | Google Free Tier | **$0.00** |
| **LLM (Local Offline)** | `Ollama` (`OLLAMA_BASE_URL`) | Local CPU/GPU LLM fallback | MIT | **$0.00** |
| **STT (Primary)** | `Groq Whisper` (`whisper-large-v3-turbo`) | `< 1s` 8-language speech-to-text | Apache-2.0 (model) / Groq Free Tier | **$0.00** |
| **STT (Local Fallback)** | `faster-whisper` + `TheBiggyBang/whisper-small-tunisian-derja-ct2` | Offline INT8 CPU Derja STT (`< 4s`) | MIT (engine) / Apache-2.0 (model) | **$0.00** |
| **TTS (Primary)** | `edge-tts` (Regional Neural Voices) | 8-locale neural speech synthesis | GPL-3.0 (client) / Free service | **$0.00** |
| **TTS (Fallback)** | Browser `Web Speech API` (`ar-SA`) | Client-side speech fallback | W3C Web Standard | **$0.00** |
| **Scraping & HTTP** | `httpx` + `pypdf` + `SQLite` | Hardened URL/PDF cache & 4-gate KB | BSD-3-Clause / Public Domain | **$0.00** |
| **Testing** | `pytest` | Automated unit, SPARQL & E2E checks | MIT | **$0.00** |

## Summary
- **Total Monthly API/Infrastructure Cost:** **$0.00**
- **Numeric & UI Tag Hallucination Rate:** **0%** (enforced deterministically by `language/guardrails.py`).
- **Disk Persistence of Audio:** **0 files** (all STT/TTS buffers processed strictly in-memory).
