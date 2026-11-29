# 🚀 1) Title of the Project

**KootTog: The Open-Source Local Feature Flag & A/B Experiment Engine for Flagsmith (Toggle Wars Track 3 Entry)**

---

## 📖 2) Description of the Project

When modern software engineering teams build complex web applications, feature flags have become an indispensable architectural pattern for releasing software safely, rolling out new features gradually, and toggling experimental capabilities on the fly without undergoing slow and risky production redeployments. Enterprise-grade open-source feature flag platforms like Flagsmith provide exceptional capabilities for managing feature toggles, organizing remote configurations, and orchestrating multivariate traffic distributions in the cloud. However, software developers frequently encounter intense operational friction and cognitive overhead during day-to-day local engineering cycles. Setting up and running a complete enterprise feature flag management stack locally typically demands heavy container orchestrations, complex Docker Compose configurations, dedicated PostgreSQL or MySQL database provisioning, custom network port mappings, and cumbersome manual environment file synchronization across multiple terminal windows. During rapid agile software development sprints, time-sensitive hackathons, and early-stage startup prototyping, this operational burden severely slows down developer velocity and interrupts deep focus. Developers often find themselves spending hours troubleshooting local container networking, resolving port collisions, or writing brittle custom scripts just to test a straightforward boolean toggle or a simple user interface color change. Furthermore, if a developer loses internet access while traveling, works behind strict corporate proxies, or hits cloud API rate limits during repetitive local testing, the application under development can stall entirely due to unreachable remote flag endpoints. KootTog completely eliminates these developer pain points by acting as a lightweight, developer-first bridge and intuitive local control plane built specifically around the Flagsmith ecosystem. Instead of wrestling with bulky container stacks just to test local features, an engineer can launch KootTog with a single terminal command. KootTog securely connects to Flagsmith Cloud, synchronizes remote flags and multivariate percentage options in under one second, persists them inside an ultra-fast local SQLite database, and automatically generates a clean `.env.koottog` configuration file that any local service can consume with zero latency. By seamlessly bridging cloud-hosted governance with a resilient local workflow, KootTog provides instant real-time feedback loops, zero server restarts, and a frictionless developer experience.

KootTog is purposefully designed for a broad spectrum of modern software creators, including full-stack software engineers, front-end developers, UI/UX designers, quality assurance testers, product managers, and agile engineering squads who need an ultra-fast, dependable mechanism to experiment with feature toggles and multivariate A/B variations before committing code to production repositories. In fast-paced technology startups and distributed engineering teams, developers working on consumer-facing web applications can use KootTog to run feature toggles locally with complete confidence, ensuring that unfinished experiments remain hidden from standard user views while staying completely testable in their local workspaces. UI/UX designers and product managers can test multivariate user interface themes, compare alternate design color palettes, and observe dynamic pricing variations in real time without having to ask backend engineers to modify database seeds or re-run deployment pipelines. Quality assurance specialists can immediately toggle individual flags, test complex multi-flag combinations, and verify system recovery during simulated network failures without needing privileged write access to production cloud environments. Furthermore, KootTog has immense practical value for solo builders, hackathon competitors, open-source contributors, and computer science students. Hackathon participants building prototypes under intense time constraints frequently struggle to demonstrate dynamic feature rollouts or interactive multi-tier customer journeys during short pitch presentations. With KootTog's integrated A/B Experiment Simulator, hackathon presenters can simulate realistic user cohorts of hundreds or thousands of visitors, demonstrate deterministic percentage-based traffic splits derived straight from Flagsmith, inspect conversion metrics live on stage, and ship the winning variation with a single click. In educational classrooms and technical workshops, KootTog provides a clean, visual, and hands-on laboratory for learners exploring trunk-based development, continuous delivery, and progressive rollout strategies without requiring paid cloud tiers or high-spec hardware. Ultimately, any developer or software team looking for an accessible, offline-resilient, and hassle-free companion to Flagsmith will find KootTog to be an indispensable addition to their daily engineering toolkit.

---

## 🚩 3) How Flagsmith is Used in This Project

Flagsmith functions as the central cloud brain and single source of truth for all feature toggles in KootTog:

- **Remote REST API Polling:** KootTog communicates directly with Flagsmith's edge API (`https://edge.api.flagsmith.com/api/v1`) using standard HTTP requests. Authenticating with an Environment API Key, KootTog queries the environment document endpoint to fetch every defined feature flag along with its state, value, and multivariate distribution rules.
- **Local Environment Export (`.env.koottog`):** Once flags are fetched from Flagsmith, KootTog maps them into structured environment key-value pairs (e.g., `FLAG_CHECKOUT_THEME="purple"`, `FLAG_SEARCH_V2="instant_search"`) and automatically writes them to `.env.koottog`. Consumer apps can read this file directly on every request without making external API calls.
- **Multivariate Testing Support:** Flagsmith allows teams to configure multi-value variations with custom percentage allocations (such as blue, amber, purple, and emerald color schemes allocated at 25% each). KootTog parses these multivariate configurations, exposes them in the local UI, and feeds them directly into its local A/B experiment simulator.
- **Fallback & Offline Resilience:** If the network goes down or Flagsmith becomes unreachable, KootTog activates a resilient local snapshot mode. It serves the most recent cached flag configuration from its local SQLite database (`koottog.db`), allowing engineers to keep coding, testing, and simulating offline without interruption.

---

## 🎯 4) Alignment with Track 03 Criteria & Judge's Scorecard

KootTog is built directly for **Toggle Wars Track 03** (*Run Flagsmith yourself and build around it: an integration, a dashboard, a plugin, or a starter template*):

| Evaluation Criteria | How KootTog Meets & Exceeds the Requirement |
| :--- | :--- |
| **Use of Flagsmith** | Flagsmith is the foundation of KootTog. Remote flags, multivariate distributions, and environment keys defined in Flagsmith drive the entire local synchronization, simulation engine, and live storefront. |
| **Real-World Impact** | Solves the widespread developer pain point of high-latency API queries and complex local setups during flag testing, providing instant local lookups and zero-downtime hot-reloading. |
| **Creativity** | Introduces an interactive A/B Experiment Simulator that performs deterministic hashing of user cohorts using Flagsmith percentage splits, paired with a live consumer store that adapts dynamically. |
| **Innovation & Reuse** | Built cleanly with modern Python (FastAPI), vanilla JavaScript, and TailwindCSS. Designed as an open-source tool that any team using Flagsmith can clone and use immediately. |

---

## ⚙️ 5) Working of This Project

1. **Remote Flag Definition:** The developer or product manager creates feature flags in Flagsmith Cloud (e.g., `checkout_theme`, `search_v2`, `free_shipping_banner`, `product_base_price`).
2. **One-Click Synchronization:** The developer opens the KootTog Dashboard on port 8080 (or on the deployed web link) and clicks **"⚡ Sync Flags"**.
3. **Local Ingestion & Caching:** KootTog fetches the flags from Flagsmith's API, stores the current state and variants inside `koottog.db` (SQLite), and creates an audit trail entry.
4. **Environment File Generation:** KootTog automatically writes out the active flags into `.env.koottog` in the project root.
5. **Local Overrides & Presets:** The developer can click quick presets (such as *Amber Theme*, *Purple Theme*, or *AI Search*) or use inline *Override* controls to test specific values locally without modifying production cloud flags.
6. **A/B Simulation:** In the A/B Simulator, the developer picks a flag, selects variants defined in Flagsmith, runs a cohort simulation, and clicks **"Ship Winner"** to promote the top-performing variant.
7. **Reactive Application Consumption:** The consumer storefront on port 5000 (or at `/store/`) re-reads `.env.koottog` dynamically on every request, displaying the active theme, dynamic pricing calculations, and search features with zero server restarts.

---

## 📊 6) Architecture & Workflow Diagrams

### Diagram 1: End-to-End Flag Sync & Export Flow

```text
+-----------------------+
|    Flagsmith Cloud    |  <-- Remote Source of Truth (API Key Auth)
| (app.flagsmith.com)   |
+-----------+-----------+
            |  HTTPS GET /api/v1/environment-document/
            v
+-----------------------+
|  KootTog Sync Engine  |  <-- FastAPI Service (Port 8080)
|   (backend/sync.py)   |
+-----------+-----------+
            |
      +-----+-----+
      |           |
      v           v
+-----------+  +-------------------+
| SQLite DB |  |   .env.koottog    |  <-- Flat environment file
| koottog.db|  | (Local Flag File) |
+-----------+  +---------+---------+
                         |
                         | Read on every incoming request
                         v
               +-------------------+
               |  Demo Storefront  |  <-- Consumer App (Port 5000 or /store/)
               |   (demo_app.py)   |      Dynamic Pricing: Base - Discount + Shipping
               +-------------------+
```

### Diagram 2: A/B Experiment Simulation & Cohort Traffic Split Flow

```text
+-------------------------------------------------------+
|           Select Flag: checkout_theme                 |
|   Variants from Flagsmith: Blue, Amber, Purple, Emerald|
+---------------------------+---------------------------+
                            |
                            v
+-------------------------------------------------------+
|             Cohort Size Input (e.g. 1,000 Users)      |
+---------------------------+---------------------------+
                            |
                            v
+-------------------------------------------------------+
|          Deterministic User Hashing Simulation         |
|   Applies weight percentages configured in Flagsmith  |
+---------------------------+---------------------------+
                            |
            +---------------+---------------+
            |                               |
            v                               v
    Variant A: Control              Variant B: Challenger
    (e.g., Blue: 25% traffic)       (e.g., Purple: 25% traffic)
            |                               |
            v                               v
    Track Conversions & Lift        Track Conversions & Lift
            |                               |
            +---------------+---------------+
                            |
                            v
+-------------------------------------------------------+
|             Outcome: Purple Winner Detected           |
|                Click: [🚀 Ship Winner]                 |
+---------------------------+---------------------------+
                            |
                            v
+-------------------------------------------------------+
|  Updates SQLite -> Writes .env.koottog -> Storefront  |
|          Live Theme switches to Purple instantly      |
+-------------------------------------------------------+
```

---

## ⚖️ 7) Comparison Table

| Feature / Capability | Traditional Cloud-Only Setup | Heavy Local Docker Stack | KootTog (This Project) |
| :--- | :--- | :--- | :--- |
| **Setup Time** | Several hours to configure | 30–60 minutes (Docker compose, DBs) | **Under 2 minutes** (`pip install` & run) |
| **Network Reliance** | Requires 100% constant internet | Complex container networking | **Fully offline-resilient** via local SQLite cache |
| **Local Service Latency**| 150ms – 400ms per API call | 10ms – 50ms internal Docker | **< 1ms instant lookup** from `.env.koottog` |
| **Local Overrides** | Modifies cloud state directly | Manual container DB edits | **1-click UI presets & inline overrides** |
| **A/B Simulation** | Needs third-party paid tool | Manual code scripting | **Built-in Monte Carlo cohort simulator** |
| **Hosting Cost** | Tier-based monthly costs | High local resource usage | **100% Free & Open-Source** |
| **Cross-Device UI** | Desktop-focused enterprise console| Minimal CLI tools | **Fully responsive on phone, tablet & desktop** |

---

## 🔭 8) Scope and Scale

- **Multi-Environment Support:** KootTog can be configured with multiple environment keys (Development, Staging, Production) to switch synchronization profiles with a single click.
- **Payload Extension:** Beyond simple string and boolean flags, KootTog supports JSON payloads, numeric configuration overrides, and dynamic pricing rules.
- **CI/CD Integration:** The `.env.koottog` export format can be incorporated into automated testing pipelines, GitHub Actions workflows, and Docker build arguments to inject evaluated feature flags at build time.
- **Enterprise Ready:** Easily containerized with the included `docker-compose.yml` or deployed on modern platforms like Render and Vercel.

---

## 💻 9) Setup and Installation Commands

### Prerequisites
- Python 3.10+ installed
- Git installed

### 1. Clone the Repository
```bash
git clone https://github.com/p920750/KootTog.git
cd KootTog
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Flagsmith Credentials (Optional)
Copy the example environment file and add your Flagsmith Environment Key:
```bash
cp .env.example .env
```
*(If left unset, KootTog defaults to the pre-configured edge endpoint and demo flags).*

### 4. Run the KootTog Control Plane
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload
```
Open **`http://localhost:8080`** in your browser to view the Dashboard, A/B Simulator, and Audit Trail.

### 5. Run the Live Consumer Storefront (Optional Standalone)
In a second terminal window:
```bash
python demo_app.py
```
Open **`http://localhost:5000`** in your browser to observe the live store dynamically reacting to flag changes. *(The storefront is also mounted directly at `http://localhost:8080/store/`)*.

### 6. Run the Test Suite
```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## 📂 10) Project File Structure

```text
KootTog/
├── backend/
│   ├── __init__.py           # Package initializer
│   ├── database.py           # SQLite connection, schema, flag CRUD & audit logging
│   ├── main.py               # FastAPI backend, CORS, health check & static page routing
│   └── sync.py               # Flagsmith REST client, edge parser & .env generator
├── frontend/
│   ├── audit.html            # Chronological audit trail & live .env previewer
│   ├── config.js             # Runtime client config (auto-detects local vs production)
│   ├── index.html            # Core Dashboard: sync bar, presets, override table
│   └── simulator.html        # A/B Experiment Simulator with cohort distribution
├── tests/
│   ├── test_api.py           # API endpoint integration tests & health check tests
│   ├── test_database.py      # SQLite CRUD, transaction & audit logging tests
│   └── test_demo.py          # Consumer storefront hot-reload & pricing tests
├── .env.example              # Template environment configuration
├── .gitignore                # Production ignore rules (secrets, DBs, large videos)
├── demo_app.py               # Standalone live consumer store with dynamic pricing
├── docker-compose.yml        # Multi-container orchestration configuration
├── requirements.txt          # Minimal Python production dependencies
├── run.bat                   # 1-click Windows launcher
├── run.ps1                   # 1-click PowerShell launcher
├── vercel.json               # Vercel static routing & outputDirectory rules
└── README.md                 # Complete project documentation
```

---

## 🌐 11) Live Deployment Links

| Component | Platform | Live URL |
| :--- | :--- | :--- |
| **Frontend Dashboard & Simulator** | Vercel | [https://koottogfrontend.vercel.app/](https://koottogfrontend.vercel.app/) |
| **Backend REST API** | Render | [https://koottog-backend.onrender.com](https://koottog-backend.onrender.com) |
| **Health Check Endpoint** | Render | [https://koottog-backend.onrender.com/health](https://koottog-backend.onrender.com/health) |
| **Live Consumer Storefront** | Render | [https://koottog-backend.onrender.com/store/](https://koottog-backend.onrender.com/store/) |

---

## 🎬 12) Demo Video Links

- **YouTube Video Walkthrough:** [https://youtu.be/VONpT2_Tang](https://youtu.be/VONpT2_Tang)
- **Google Drive Video Backup:** [https://drive.google.com/file/d/10u0opOTXG98dgM2KcfDUF0DMEOTTTZ3g/view](https://drive.google.com/file/d/10u0opOTXG98dgM2KcfDUF0DMEOTTTZ3g/view)

---

## 📜 13) License

This project is licensed under the terms of the **MIT License**. Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files, to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software.

---

## 🏷️ 14) Acknowledgments & Sponsors

Special thanks to:
- **Flagsmith** for building an outstanding open-source feature flag and remote configuration platform.
- **WeMakeDevs** for organizing **Toggle Wars** and supporting developers worldwide with hackathons and open-source learning.
- The global open-source developer community for building and maintaining FastAPI, SQLite, and TailwindCSS.
