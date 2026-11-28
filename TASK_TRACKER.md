# TASK_TRACKER.md — Dalila Sprint Progress

- [ ] **Phase 0: Recon & Scaffolding**
  - [ ] Inspect Laravel routes, `ChatService.php`, `ChatbotController.php`, and `chatbot.blade.php` (read-only audit).
  - [x] Initialize `./dalila-agent-service` (Python 3.12+, FastAPI, `rdflib`, `owlrl`, `httpx`, `pydantic`, `pytest`).
- [ ] **Phase 1: Semantic Ontology & Deterministic Grounding (`BF16`, `BF17`, `BF22–BF24`, `BNF19`)**
  - [x] Generate `afi_dalila.ttl` covering all 9 concept families with 8-language `rdfs:label` tags (including Arabizi).
  - [ ] Build SPARQL 1.1 query engine + deterministic MariaDB bridge for `carte_v_*` views and the 8 AFI services (SPARQL engine complete; MariaDB bridge pending 14:00 codebase).
  - [x] Verify OWL consistency and pass 9 SPARQL unit tests.
- [x] **Phase 2: 8-Language & Arabizi NLU/NLG (`BF1–BF5`, `BNF1`, `BNF13`)**
  - [x] Implement language/dialect detector (`tn`, `dz`, `ly`, `ar`, `fr`, `en`, `de`, `tr`) + Arabizi normalizer.
  - [x] Implement response reformulator that locks numbers and `[[ZONE:...]]` / `[[LOT:...]]` / `[[CHOIX:...]]` tags.
- [ ] **Phase 3: Voice Pipeline & Frontend Integration (`BF7–BF9`, `BNF3`, `BNF6–BNF8`)**
  - [x] Implement `/v1/voice/stt` and `/v1/voice/tts` (with Arabizi-to-Arabic pre-TTS conversion).
  - [ ] Update `chatbot.blade.php` with mic consent modal, toggle buttons, RTL support, and `POST /carte/chatbot` bridge.
- [ ] **Phase 4: Autonomous Learning & URL Ingestion (`BF14`, `BF18–BF21`, `BNF14–BNF18`)**
  - [x] Build hardened URL/PDF ingestion + status tracker.
  - [x] Build 4-gate autonomous learning pipeline (PII scrub -> 3-session quorum -> OWL/source/test check -> versioned publish).
  - [ ] Add Laravel AdminLTE learning log & rollback button.
- [ ] **Phase 5: Benchmarking & Final Deliverables (`BNF1–BNF19`)**
  - [ ] Run automated test suite across all 8 languages + Arabizi + voice; export metrics table, API cost sheet, and 1-page note.

## Pre-Kickoff Readiness (Verified)
- Python `3.12.10` `.venv` ready; `56/56` pytest tests passing (0 errors, 0 warnings); E2E mock Arabizi/MariaDB pipeline & `tests/test_final_health_and_e2e.py` verified.
- `$0.00` open-source/free-tier voice & LLM stack active (`Groq whisper-large-v3-turbo` + `faster-whisper` INT8 Derja fallback + `edge-tts` 8-locale neural voices); license/cost matrix documented in `DELIVERABLES_REPORT.md`.