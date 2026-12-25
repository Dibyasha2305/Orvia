# ORVIA
### THE AGENT INTELLIGENCE LAB

**01 / AUTONOMOUS SYSTEMS** · **02 / MULTI-AGENT SIMULATION** · **03 / EXPERIMENTAL AI**

*Where artificial worlds come alive.*

<p align="center">
  <a href="https://orvia-eight.vercel.app/"><img src="https://img.shields.io/badge/PLATFORM-LIVE-63D9E8?style=flat-square" /></a>
  <img src="https://img.shields.io/badge/BUILD-1.0.0-8B83FF?style=flat-square" />
  <img src="https://img.shields.io/badge/STATUS-ACTIVE-63D9E8?style=flat-square" />
  <img src="https://img.shields.io/badge/FOCUS-AGENTIC_AI-8B83FF?style=flat-square" />
</p>

<p align="center">
  <a href="https://orvia-eight.vercel.app/">LIVE PLATFORM ↗</a> &nbsp; / &nbsp;
  <a href="https://github.com/Dibyasha2305/ORVIA">SOURCE CODE ↗</a> &nbsp; / &nbsp;
  <a href="https://orvia-backend-aypb.onrender.com/docs">API DOCUMENTATION ↗</a>
</p>

---

> **An experimental infrastructure for creating, configuring, observing, and evaluating autonomous AI agents inside interactive simulated environments.**

ORVIA explores autonomous intelligence beyond isolated prompt-response interactions.

It provides a structured environment in which agents perceive state, retrieve memories, select actions, execute tools, interact with other agents, and respond to environmental conditions.

Every simulation becomes an opportunity to inspect agent behaviour, study decision-making strategies, and evaluate system outcomes.

---

## 00. SYSTEM OVERVIEW

<details>
<summary><b>PLATFORM SPECIFICATION</b></summary>

| PROPERTY | DESCRIPTION |
|:---|:---|
| System | ORVIA — The Agent Intelligence Lab |
| Build | 1.0.0 |
| Category | Agentic AI / Autonomous Systems |
| Architecture | Frontend + API + Simulation Engine |
| Agent Paradigm | Autonomous, Tool-Using, Multi-Agent |
| Decision Models | Rules / LLM / Hybrid |
| Memory | Working + Episodic |
| Environments | Survival Island / Coordination Lab |
| Backend | Python + FastAPI |
| Frontend | React + Vite |
| Persistence | PostgreSQL |
| Inference | Ollama |
| Deployment | Vercel + Render |

</details>

## 01. THE PROBLEM

Traditional AI demonstrations often focus on individual model outputs.

Autonomous systems introduce a different set of engineering challenges:

- How does an agent interpret its environment?
- How does it maintain context across multiple decision cycles?
- How should it select and execute tools?
- What happens when an action fails?
- How can multiple agents coordinate around shared objectives?
- How do we measure and inspect agent behaviour?

ORVIA approaches these questions through an interactive simulation and experimentation framework.

**The central idea: move from observing AI responses to observing autonomous behaviour.**

## 02. CORE SYSTEMS

### 2.1 / Agent Intelligence

Configurable agents operate with individual identities, goals, personalities, internal state, and available tools.

Each agent maintains:

| COMPONENT | FUNCTION |
|:---|:---|
| Perception | Collects environmental and internal state |
| Working Memory | Maintains decision-relevant context |
| Episodic Memory | Retains previous experiences |
| Planning | Tracks targets and current plans |
| Decision Engine | Selects actions using configured policies |
| Tool Interface | Executes permitted environment actions |
| Feedback Loop | Records outcomes and supports replanning |

### 2.2 / Decision Architecture

ORVIA implements three decision strategies.

| MODE | OPERATION |
|:---|:---|
| `RULES` | Deterministic rule-based decision-making |
| `LLM` | Language-model-assisted decision-making |
| `HYBRID` | Rule-based safeguards combined with periodic LLM decisions |

The hybrid architecture provides a combination of deterministic safety logic and language-model reasoning.

### 2.3 / Memory Architecture

Agents retain information across simulation cycles through two memory layers.

**01 — Working Memory**

Maintains relevant information for current planning and decisions.

**02 — Episodic Memory**

Stores previous experiences, action outcomes, and contextual information.

Memory can be enabled or disabled through agent configuration.

### 2.4 / Tool Execution

Agents interact with the simulation through a configurable tool interface.

```text
AGENT
  │
  ▼
DECISION ENGINE
  │
  ▼
TOOL VALIDATION
  │
  ▼
ENVIRONMENT EXECUTION
  │
  ▼
EXECUTION FEEDBACK
  │
  ▼
AGENT STATE UPDATE
```

Available actions include:

| TOOL | DESCRIPTION |
|:---|:---|
| `move_to_food` | Navigate towards food resources |
| `move_to_water` | Navigate towards water resources |
| `collect_food` | Gather available food |
| `collect_water` | Gather available water |
| `eat` | Consume food |
| `drink` | Consume water |
| `rest` | Recover energy |
| `share_food` | Transfer food to another agent |
| `share_water` | Transfer water to another agent |

---

## 03. SIMULATION ENVIRONMENTS

ORVIA currently includes two experimental environments.

### ENV / 001 — SURVIVAL ISLAND

**RESOURCE-CONSTRAINED AUTONOMOUS ENVIRONMENT**

<sub>ENVIRONMENT TYPE: SURVIVAL · AGENT COUNT: CONFIGURABLE</sub>

Agents operate in a shared world with limited food and water resources.

They must manage internal needs, navigate towards resources, collect supplies, and maintain their survival state.

**System variables**
- Food availability
- Water availability
- Health
- Hunger
- Thirst
- Energy
- Agent position
- Resource inventory

**Research focus:** Autonomous decision-making under resource constraints.

### ENV / 002 — COORDINATION LAB

**MULTI-AGENT RESOURCE COORDINATION**

<sub>ENVIRONMENT TYPE: COOPERATIVE · SHARED WORLD</sub>

Multiple agents operate within a common environment and receive complementary resource-gathering assignments.

Agents can transfer resources to teammates, allowing the system to explore cooperative task execution.

**System variables**
- Agent assignments
- Shared resources
- Agent inventory
- Resource distribution
- Coordination messages
- Individual agent state

**Research focus:** Multi-agent cooperation and resource distribution.

---

## 04. EXPERIMENT LAB

**CONFIGURE → EXECUTE → OBSERVE → EVALUATE**

The Experiment Lab provides a structured workflow for testing agent configurations under different simulation conditions.

### Experiment configuration

| PARAMETER | PURPOSE |
|:---|:---|
| Environment | Select the simulation world |
| Decision mode | Select agent intelligence strategy |
| Tick limit | Define simulation duration |
| Trial count | Repeat an experiment |
| Initial food | Configure world food resources |
| Initial water | Configure world water resources |
| Agent configuration | Define individual agent behaviour |

### Evaluation metrics

| METRIC | MEANING |
|:---|:---|
| Survival Rate | Percentage of agents surviving |
| Mean Health | Average final health |
| Mean Hunger | Average final hunger |
| Mean Thirst | Average final thirst |
| Mean Energy | Average final energy |
| Decision Success | Successful execution ratio |
| Decision Latency | Measured decision-cycle latency |
| LLM Decisions | Number of LLM-attributed decisions |
| Fallback Rate | Proportion of fallback decisions |
| Resource Collection | Successful collection actions |
| Action Distribution | Frequency of executed actions |

Repeated trials and experiment comparisons provide a foundation for studying differences between configurations.

*Evaluation note: Some current metrics are proxies. Survival is used as the goal-completion proxy in Survival Island, and the recorded seed does not yet control stochastic transitions. See `EVALUATION.md` for metric definitions and limitations.*

---

## 05. OBSERVABILITY

**NO BLACK-BOX AGENT EXECUTION.**

ORVIA exposes the decision and execution lifecycle through inspectable traces.

The observability layer records:

```text
TRACE / AGENT_001

01  OBSERVATION
    Environment state and internal needs

02  MEMORY RETRIEVAL
    Relevant episodic context

03  DECISION
    Selected action and decision source

04  EXECUTION
    Tool invocation and execution result

05  FEEDBACK
    Updated state and action outcome

06  REPLANNING
    Target and plan updates
```

This enables developers to investigate agent behaviour beyond its final outcome.

---

## 06. SYSTEM ARCHITECTURE

```mermaid
flowchart TB
    USER["USER / DEVELOPER"]
    FRONTEND["REACT + VITE"]
    API["FASTAPI SERVICE"]
    DATABASE[("POSTGRESQL")]
    EXP["EXPERIMENT RUNNER"]
    SIM["SIMULATION ENGINE"]
    AGENTS["AUTONOMOUS AGENTS"]
    MEMORY["MEMORY SYSTEM"]
    DECISION["DECISION ENGINE"]
    TOOLS["TOOL EXECUTION"]
    WORLD["SIMULATION ENVIRONMENT"]
    LLM["OLLAMA / LLM INFERENCE"]

    USER <--> FRONTEND
    FRONTEND <--> API
    API <--> DATABASE
    API --> EXP
    EXP --> SIM
    SIM --> AGENTS
    AGENTS <--> MEMORY
    AGENTS --> DECISION
    DECISION -.-> LLM
    DECISION --> TOOLS
    TOOLS --> WORLD
    WORLD --> AGENTS
    SIM --> API
```

### Decision lifecycle

```mermaid
flowchart TD
    A["01 / PERCEIVE"] --> B["02 / RETRIEVE MEMORY"]
    B --> C["03 / EVALUATE STATE"]
    C --> D["04 / SELECT ACTION"]
    D --> E["05 / VALIDATE TOOL"]
    E --> F["06 / EXECUTE"]
    F --> G["07 / OBSERVE OUTCOME"]
    G --> H["08 / UPDATE MEMORY"]
    H --> I["09 / REPLAN"]
    I --> A
```

---

## 07. TECHNOLOGY STACK

| LAYER | TECHNOLOGY |
|:---|:---|
| Frontend | React, Vite, JavaScript |
| Styling | CSS |
| Backend | Python, FastAPI |
| Agent Runtime | Custom Python Agent Architecture |
| LLM Inference | Ollama |
| Database | PostgreSQL |
| Deployment | Vercel, Render |
| API | REST |

---

## 08. LOCAL DEVELOPMENT

### Requirements

- Python 3.10+
- Node.js and npm
- PostgreSQL
- Ollama (optional)

### 8.1 / Clone

```bash
git clone https://github.com/Dibyasha2305/ORVIA.git
cd ORVIA
```

### 8.2 / Backend

```powershell
cd backend

python -m venv venv
.\venv\Scripts\Activate.ps1

pip install -r requirements.txt

uvicorn api.main:app --reload
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

Configure the required PostgreSQL environment variables before starting the application.

### 8.3 / Frontend

Open another terminal:

```powershell
cd frontend

npm install
```

Create a `.env` file:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Start the frontend:

```powershell
npm run dev
```

### 8.4 / Local LLM

Install Ollama and download the configured model:

```bash
ollama pull qwen3:4b
```

Ensure the backend can reach the Ollama service. The deployed Render backend cannot access Ollama running on a developer's local machine through `localhost`.

---

## 09. PROJECT STRUCTURE

```text
ORVIA/
│
├── backend/
│   ├── agents/
│   │   └── agent.py
│   │
│   ├── simulation/
│   │   └── world.py
│   │
│   ├── api/
│   │   └── main.py
│   │
│   ├── experiment_runner.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── README.md
├── AGENT_ARCHITECTURE.md
├── EVALUATION.md
├── DEMO_SCRIPT.md
└── BUILD_STATUS.md
```

*Illustrative structure showing principal modules; additional application files are omitted.*

---

## 10. ENGINEERING PRINCIPLES

| PRINCIPLE | IMPLEMENTATION |
|:---|:---|
| Observability | Decision and execution traces |
| Modularity | Separate agent, world, memory, and tool components |
| Configurability | Agent personalities, policies, and tool allowlists |
| Experimentation | Repeated trials and configurable environments |
| Extensibility | Environment and decision-strategy architecture |
| Transparency | Explicit metric definitions and documented limitations |

---

## 11. ROADMAP

**CURRENT / BUILD 1.0.0**

- [x] Autonomous agent architecture
- [x] Rule-based decision engine
- [x] LLM integration
- [x] Hybrid decision mode
- [x] Working and episodic memory
- [x] Tool validation and execution
- [x] Survival Island
- [x] Coordination Lab
- [x] Experiment Lab
- [x] Decision observability
- [x] Cloud deployment

**NEXT / EXPLORATION**

- [ ] Advanced multi-agent communication
- [ ] More complex autonomous environments
- [ ] Advanced planning strategies
- [ ] Expanded benchmark suite
- [ ] Improved evaluation methodology
- [ ] Additional LLM integrations

---

## 12. PROJECT VISION

ORVIA is built around a broader question:

**How do we build systems that don't just generate answers, but perceive, decide, act, remember, and interact?**

The long-term direction is to develop an extensible experimentation environment for autonomous and multi-agent systems — one where developers can introduce agents into artificial worlds, observe their behaviour, and investigate the intelligence behind their actions.

---

## 13. AUTHOR

**Dibyasha**

AI/ML Engineering · Agentic AI · Autonomous Systems

GitHub: [@Dibyasha2305](https://github.com/Dibyasha2305)

---

<p align="center">

### ORVIA / THE AGENT INTELLIGENCE LAB

`BUILD 1.0.0` &nbsp; · &nbsp; `AUTONOMOUS SYSTEMS` &nbsp; · &nbsp; `EXPERIMENTAL AI`

**WHERE ARTIFICIAL WORLDS COME ALIVE.**

[OPEN PLATFORM ↗](https://orvia-eight.vercel.app/)

</p>
