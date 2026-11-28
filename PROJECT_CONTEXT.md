# PROJECT_CONTEXT.md — Agent IA AFI (Dalila) Hackathon Sprint

## 1. Mission & Non-Negotiable Rules
Evolve **Dalila** (AFI's industrial land advisor on `carte.afi.local`) from a keyword chatbot into a modular, neuro-symbolic, voice-enabled, self-learning **Agent IA** supporting **8 languages** (`tn`, `fr`, `en`, `ar`, `dz`, `ly`, `de`, `tr`), including **Tunisian Derja & Arabizi** (`3`=ع, `7`=ح, `9`=ق).
- **Zero Hallucination (`BNF1`, `BNF13`):** 100% of lot surfaces, prices/m², availabilities, subsidies, and service fees MUST come from MariaDB `carte_v_*` views or verified `chatbot_sources`. LLM reformulation MUST NEVER alter numbers or tags.
- **UI Tag Preservation (`BF5`):** Every response must preserve clickable map/UI tags: `[[ZONE:id:nom]]`, `[[LOT:id:nom]]`, `[[CHOIX:texte]]`, `[[PDF:url:libellé]]`.
- **Scope Boundaries:** Dalila NEVER allocates lots, binds AFI legally, guarantees prices, or exposes private data of other investors (neighboring lots reveal *sector only*).
- **Graceful Fallback (`BNF4`):** If any AI/dialect/voice API fails or times out, return a clean text response via `ChatbotController::reponseDeSecours`—never raw stack traces.
- **Security (`BNF9`, `BNF14`):** Zero API keys in repo (`.env` only). Scraped web URLs are untrusted data, never system instructions.

## 2. Existing Infrastructure & Codebase Hooks
- **Server:** Ubuntu 24.04, 8 vCPU, 16 GB RAM, NO GPU (use external APIs for heavy STT/TTS/LLM + lightweight local Python services).
- **Monolith:** Laravel 8.83 (`PHP 8.3`), `MariaDB 10.11` (`dbzimetier`), Nginx.
- **Key Laravel Classes:**
  - Endpoint: `POST /carte/chatbot` (inputs: `message` <= 500 chars, `history` <= 20 msgs, `lang`, `contexte`; outputs: `message`, `log_id`, `source`, `action`).
  - Core Services: `ChatService`, `QualificationProjet`, `ConseilProjet`, `RechercheTerrain`, `RechercheProximite`, `ChatbotConnaissances`, `ChatbotSources`, `EtudeProjetGuidee`, `AnalyseConversation`, `ChatbotController::reponseDeSecours`.
- **Database Tables & Views:**
  - Read-only AFI Views (24): `carte_v_lots`, `carte_v_zones`, `zone_services`, etc.
  - Dalila Tables (6): `chatbot_logs`, `chatbot_connaissances` (85 rows), `chatbot_sources` (150 rows), `chatbot_besoins` (22 rows), `chatbot_etudes` (6 rows), `chatbot_rapports` (1 row).

## 3. Target Modular Architecture (`BNF11`)
Build a standalone **Python 3.12 FastAPI Microservice** (`./dalila-agent-service`, port `8001`) called by Laravel over HTTP, containing:
1. **`module_langue` (`BF1–BF3`):** Detects 8 languages (`tn`, `dz`, `ly`, `ar`, `fr`, `en`, `de`, `tr`), normalizes Arabizi (`n7eb terrain f Sfax` -> canonical query), and formats output back in the user's exact language & script (Arabizi -> Arabizi, Arabic -> RTL Arabic).
2. **`module_voix` (`BF7–BF9`, `BNF3`, `BNF8`):** STT (`<= 4s` latency) & TTS (`ar-TN-ReemNeural`/`HediNeural` via Azure Speech + Google `chirp_3` fallback). Transliterates Arabizi to Arabic script before TTS. Requires explicit mic consent; no audio saved.
3. **`module_semantique` (`BF16–BF17`, `BF20`, `BNF19`):** OWL 2 / RDF ontology (`afi_dalila.ttl`, Turtle export) queried via SPARQL 1.1 (`rdflib`). Covers 9 concept families: `Lieu`, `Lot`, `SecteurActivite`, `CommoditeProximite`, `Demarche`, `Incitation`, `Organisme`, `Projet`, `ServiceAFI` with multilingual `rdfs:label` tags. Links URIs to MariaDB IDs.
4. **`module_services` (`BF22–BF24`):** Guided choice flows (`[[CHOIX:...]]`) for all 8 AFI services (*Acquisition, Vente aux enchères, Attestation de situation foncière, Insertion d'hypothèque, Mainlevée, Acte de précision, Autorisation de vente, Copie conforme*) with exact conditions, documents, fees, deposit location, and source links.
5. **`module_sources` (`BF14–BF15`, `BNF14`):** Config-driven URL/PDF reader with status health tracking, weekly refresh, cached fallback on failure, and prompt-injection sandboxing.
6. **`module_apprentissage` (`BF18–BF21`, `BNF15–BNF18`):** Autonomous learning loop on misunderstood/downvoted queries (`avis`). Gates: (1) PII scrubber (no names/phones/CIN/RNE), (2) Multi-session quorum (>= 3 distinct `session_id`), (3) Source verification + OWL reasoner consistency check + automated regression test pass, (4) Versioned Turtle/KB commit + Admin LTE audit/rollback log.

## 4. SLAs & Jury Deliverables
- Text response `< 35s` (`BNF2`), STT `< 4s` (`BNF3`), Numeric accuracy `100%` (`BNF1`), Cross-language consistency `100%` (`BNF13`).
- Deliverables: Clean repo + setup guide, live 8-lang/Arabizi/voice demo, benchmark measurement table, API license/cost sheet, 1-page production readiness note.