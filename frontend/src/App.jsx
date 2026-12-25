
import { useCallback, useEffect, useRef, useState } from "react";
import {
  Play,
  Pause,
  RotateCcw,
  SkipForward,
  Activity,
  Droplets,
  Wheat,
  Heart,
  Zap,
  Bot,
  Radio,
  ChevronRight,
  MapPin,
  BrainCircuit,
  Clock3,
  Search,
  CheckCircle2,
  XCircle,
  Sun,
  Moon
} from "lucide-react";

import "./App.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// API REQUEST HELPER
async function request(path, method = "GET", body = undefined) {
  const response = await fetch(`${API}${path}`, { method, headers: body ? { "Content-Type": "application/json" } : undefined, body: body ? JSON.stringify(body) : undefined });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "API request failed");
  }

  return data;
}

export default function App() {
  const [world, setWorld] = useState(null);
  const [logs, setLogs] = useState([]);
  const [traces, setTraces] = useState([]);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [traceAgentFilter, setTraceAgentFilter] = useState("all");
  const [traceSourceFilter, setTraceSourceFilter] = useState("all");
  const [traceOutcomeFilter, setTraceOutcomeFilter] = useState("all");

  const [busy, setBusy] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [error, setError] = useState("");
  const [activeView, setActiveView] = useState("simulation");
  const [simulationEnvironment, setSimulationEnvironment] = useState("survival_island");
  const [savedAgents, setSavedAgents] = useState([]);
  const [experiments, setExperiments] = useState([]);
  const [agentDraft, setAgentDraft] = useState({ name: "", goal: "Survive and gather resources", decision_mode: "rules", personality: "balanced", model: "qwen3:4b", memory_enabled: true, available_tools: ["move_to_food", "move_to_water", "collect_food", "collect_water", "eat", "drink", "rest", "share_food", "share_water"] });
  const [experimentDraft, setExperimentDraft] = useState({ name: "Rule vs LLM baseline", environment: "survival_island", tick_limit: 20, trials: 3, seed: 42, food: 40, water: 40, decision_mode: "rules" });
  const [experimentBusy, setExperimentBusy] = useState(false);
  const [selectedExperiment, setSelectedExperiment] = useState(null);
  const [compareIds, setCompareIds] = useState([]);
  const [compareResult, setCompareResult] = useState(null);
  const [platformError, setPlatformError] = useState("");
  const [theme, setTheme] = useState(() => {
    try {
      const saved = localStorage.getItem("orvia-theme");
      if (saved === "light" || saved === "dark") return saved;
      return window.matchMedia?.("(prefers-color-scheme: light)").matches ? "light" : "dark";
    } catch {
      return "dark";
    }
  });

  const busyRef = useRef(false);

  useEffect(() => {
    document.documentElement.dataset.orviaTheme = theme;
    try { localStorage.setItem("orvia-theme", theme); } catch { /* storage may be unavailable */ }
  }, [theme]);

  // SIMULATION STATUS COMES FROM BACKEND
  const running = world?.status === "running";

  // REFRESH WORLD AND EVENT LOGS
  const refresh = useCallback(async () => {
    const [state, activity, traceData] = await Promise.all([
      request("/simulation/state"),
      request("/simulation/logs"),
      request("/simulation/traces")
    ]);

    setWorld(state);
    setLogs(activity.logs || []);
    setTraces(traceData.traces || []);

    // Keep a valid selected agent
    setSelectedAgent(previous => {
      const exists = state.agents.some(
        agent => agent.id === previous
      );

      return exists
        ? previous
        : state.agents[0]?.id ?? null;
    });
  }, []);

  // INITIALIZE SIMULATION
  const initialize = async () => {
    if (busy) return;

    setBusy(true);
    setError("");

    try {
      const result = await request(
        "/simulation/start",
        "POST",
        { environment: simulationEnvironment }
      );

      setWorld(result.world);
      setLogs([]);
      setTraces([]);

      setSelectedAgent(
        result.world.agents[0]?.id ?? null
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  // RESET SIMULATION
  const reset = async () => {
    if (busy || !world) return;

    setBusy(true);
    setError("");

    try {
      const result = await request(
        "/simulation/reset",
        "POST",
        { environment: simulationEnvironment }
      );

      setWorld(result.world);
      setLogs([]);
      setTraces([]);

      setSelectedAgent(
        result.world.agents[0]?.id ?? null
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  // RUN / PAUSE SIMULATION
  const toggleSimulation = async () => {
    if (!world || busy) return;

    setBusy(true);
    setError("");

    try {
      const result = await request(
        running
          ? "/simulation/pause"
          : "/simulation/resume",
        "POST"
      );

      setWorld(previous => ({
        ...previous,
        status: result.status
      }));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  // EXECUTE ONE SIMULATION TICK
  const step = useCallback(async () => {
    if (busyRef.current || !world) return;

    busyRef.current = true;
    setBusy(true);
    setError("");

    try {
      await request("/simulation/tick", "POST");

      await refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }, [world, refresh]);

  // KEEP LATEST STEP FUNCTION AVAILABLE TO INTERVAL
  const stepRef = useRef(step);

  stepRef.current = step;

  // AUTOMATIC SIMULATION LOOP
  useEffect(() => {
    if (!running || !world || activeView !== "simulation") return;

    const timer = setInterval(() => {
      stepRef.current();
    }, speed * 1000);

    return () => clearInterval(timer);
  }, [running, speed, Boolean(world), activeView]);

  const loadPlatformData = useCallback(async () => {
    const [agentRows, experimentRows] = await Promise.all([request("/agents"), request("/experiments")]);
    setSavedAgents(agentRows);
    setExperiments(experimentRows);
  }, []);

  useEffect(() => { loadPlatformData().catch(() => {}); }, [loadPlatformData]);

  const saveAgent = async (event) => {
    event.preventDefault(); setPlatformError("");
    try {
      await request("/agents", "POST", agentDraft);
      setAgentDraft({ name: "", goal: "Survive and gather resources", decision_mode: "rules", personality: "balanced", model: "qwen3:4b", memory_enabled: true, available_tools: ["move_to_food", "move_to_water", "collect_food", "collect_water", "eat", "drink", "rest", "share_food", "share_water"] });
      await loadPlatformData();
    } catch (err) { setPlatformError(err.message); }
  };

  const removeAgent = async (id) => {
    try { await request(`/agents/${id}`, "DELETE"); await loadPlatformData(); }
    catch (err) { setPlatformError(err.message); }
  };

  const launchSavedAgent = async (agent) => {
    try {
      const result = await request("/simulation/start", "POST", { agents: [{ name: agent.name, goal: agent.goal, decision_mode: agent.decision_mode, model: agent.model, personality: agent.personality, memory_enabled: agent.memory_enabled }], environment: "survival_island" });
      setWorld(result.world); setLogs([]); setTraces([]); setSelectedAgent(result.world.agents[0]?.id ?? null); setActiveView("simulation");
    } catch (err) { setPlatformError(err.message); }
  };

  const runExperiment = async (event) => {
    event.preventDefault(); setExperimentBusy(true); setPlatformError(""); setSelectedExperiment(null);
    const mode = experimentDraft.decision_mode;
    const agentsConfig = [
      { name: "Arav", goal: "Survive and gather resources", decision_mode: mode, personality: "adventurous", model: "qwen3:4b", memory_enabled: true },
      { name: "Navya", goal: "Survive using available resources", decision_mode: mode, personality: "cautious", model: "qwen3:4b", memory_enabled: true }
    ];
    try {
      const result = await request("/experiments", "POST", { ...experimentDraft, agents: agentsConfig, tick_limit: Number(experimentDraft.tick_limit), trials: Number(experimentDraft.trials), seed: Number(experimentDraft.seed), food: Number(experimentDraft.food), water: Number(experimentDraft.water) });
      setSelectedExperiment(result); await loadPlatformData();
    } catch (err) { setPlatformError(err.message); }
    finally { setExperimentBusy(false); }
  };

  const openExperiment = async (id) => {
    try { setSelectedExperiment(await request(`/experiments/${id}`)); }
    catch (err) { setPlatformError(err.message); }
  };

  const compareExperiments = async () => {
    try { setCompareResult(await request("/experiments/compare", "POST", { ids: compareIds })); }
    catch (err) { setPlatformError(err.message); }
  };

  // INITIAL DATA LOAD
  useEffect(() => {
    refresh().catch(() => {
      // No simulation exists yet.
    });
  }, [refresh]);

  // DERIVED DATA
  const agents = world?.agents || [];

  const selected = agents.find(
    agent => agent.id === selectedAgent
  );

  const alive = agents.filter(
    agent => agent.alive
  ).length;

  const filteredTraces = [...traces]
    .filter(trace => traceAgentFilter === "all" || String(trace.agent_id) === traceAgentFilter)
    .filter(trace => traceSourceFilter === "all" || trace.source === traceSourceFilter)
    .filter(trace => traceOutcomeFilter === "all" || (traceOutcomeFilter === "success" ? trace.success : !trace.success))
    .reverse()
    .slice(0, 30);

  const averageLatency = traces.length
    ? traces.reduce((sum, trace) => sum + (Number(trace.latency_ms) || 0), 0) / traces.length
    : 0;

  return (
    <div className={`orvia theme-${theme}`} data-theme={theme}>

      {/* HEADER */}
      <header className="header">
        <div className="brand">
          <span className="brand-mark">O.</span>
          <span>ORVIA</span>
          <span className="brand-divider" />
          <span className="brand-subtitle">
            SIMULATION SYSTEMS
          </span>
        </div>

        <div className="header-right">
          <span className="connection">
            <i /> LOCAL ENGINE
          </span>

          <span className="version">
            BUILD 1.0.0
          </span>
          <button
            className="theme-toggle"
            type="button"
            onClick={() => setTheme(current => current === "dark" ? "light" : "dark")}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            {theme === "dark" ? <Sun size={15} /> : <Moon size={15} />}
            <span>{theme === "dark" ? "LIGHT" : "DARK"}</span>
          </button>
        </div>
      </header>

      <main className="main">
        <nav className="orvia-nav">
          {[ ["simulation", "Simulation"], ["agents", "Agent Studio"], ["experiments", "Experiment Lab"] ].map(([key, label]) => (
            <button key={key} className={activeView === key ? "nav-active" : ""} onClick={() => { setActiveView(key); setPlatformError(""); }}>{label}</button>
          ))}
          <span className="nav-spacer" />
          <span className="nav-version">AGENT INTELLIGENCE LAB / 1.0.0</span>
        </nav>
        {activeView === "simulation" ? <>
        {/* PAGE HEADING */}
        <section className="heading">
          <div>
            <div className="eyebrow">
              FIELD STUDY / 001
            </div>

            <h1>Survival Island</h1>

            <p>
              Observe autonomous agents in a
              resource-constrained environment.
            </p>
          </div>

          <div className="tick-display">
            <span>SIMULATION TICK</span>

            <strong>
              {String(world?.tick ?? 0).padStart(4, "0")}
            </strong>
          </div>
        </section>

        {/* ERROR MESSAGE */}
        {error && (
          <div className="error">
            {error}
          </div>
        )}

        {/* SIMULATION CONTROLS */}
        <section className="control-bar">

          <div className="simulation-status">
            <span
              className={`status-light ${
                running ? "active" : ""
              }`}
            />

            <div>
              <strong>
                {!world
                  ? "ENGINE STANDBY"
                  : `SIMULATION ${(
                      world.status || "ready"
                    ).toUpperCase()}`}
              </strong>

              <small>
                {!world
                  ? "Initialize the environment to begin"
                  : `Environment initialized · Tick ${world.tick}`}
              </small>
            </div>
          </div>

          <div className="controls">
            <select
              className="environment-select"
              aria-label="Simulation environment"
              value={simulationEnvironment}
              onChange={event => setSimulationEnvironment(event.target.value)}
              disabled={running || busy}
            >
              <option value="survival_island">Survival Island</option>
              <option value="coordination_lab">Coordination Lab</option>
            </select>

            <button
              className="control-btn dark"
              onClick={initialize}
              disabled={busy}
            >
              <Play size={14} />
              Initialize
            </button>

            <button
              className="control-btn orange"
              onClick={toggleSimulation}
              disabled={!world || busy}
            >
              {running
                ? <Pause size={14} />
                : <Play size={14} />}

              {running ? "Pause" : "Run"}
            </button>

            <button
              className="control-btn"
              onClick={step}
              disabled={!world || busy}
            >
              <SkipForward size={14} />
              Step
            </button>

            <button
              className="control-btn"
              onClick={reset}
              disabled={!world || busy}
            >
              <RotateCcw size={14} />
              Reset
            </button>

          </div>
        </section>

        {/* MAIN CONTENT */}
        <div className="content-grid">

          {/* ENVIRONMENT MAP */}
          <section className="map-section">

            <div className="panel-heading">
              <div>
                <span className="eyebrow">
                  01 — ENVIRONMENT
                </span>

                <h2>World overview</h2>
              </div>

              <span className="map-tag">
                <MapPin size={12} />
                LIVE POSITIONS
              </span>
            </div>

            <div className="map-frame">

              <div className="map-topline">
                <span>ORVIA / TERRAIN SCHEMATIC</span>
                <span>100 × 100 GRID</span>
              </div>

              <div className="map-canvas">

                <svg
                  viewBox="0 0 800 520"
                  className="island-svg"
                >
                  <defs>

                    <pattern
                      id="mapGrid"
                      width="25"
                      height="25"
                      patternUnits="userSpaceOnUse"
                    >
                      <path
                        d="M25 0H0V25"
                        fill="none"
                        stroke="#aeb9a5"
                        strokeWidth=".65"
                        opacity=".55"
                      />
                    </pattern>

                    <pattern
                      id="waterPattern"
                      width="34"
                      height="34"
                      patternUnits="userSpaceOnUse"
                    >
                      <path
                        d="M0 17 Q8 12 17 17 T34 17"
                        fill="none"
                        stroke="#a6c1c1"
                        strokeWidth="1"
                        opacity=".45"
                      />
                    </pattern>

                  </defs>

                  <rect
                    width="800"
                    height="520"
                    fill="#dce6dc"
                  />

                  <rect
                    width="800"
                    height="520"
                    fill="url(#waterPattern)"
                  />

                  <path
                    d="M91 247 C94 145 202 83 309 99 C382 48 532 91 580 149 C695 162 744 268 681 354 C629 433 514 432 429 415 C314 456 179 403 119 337 C94 309 80 277 91 247Z"
                    fill="#b9c9a9"
                    stroke="#71876b"
                    strokeWidth="3"
                  />

                  <path
                    d="M160 244 C186 160 274 140 347 157 C425 104 528 151 557 205 C627 239 633 318 570 353 C505 391 423 350 360 374 C274 399 191 344 160 296Z"
                    fill="#9eaf8d"
                  />

                  <path
                    d="M191 271 C252 224 300 234 361 261 C424 289 469 251 491 211 C515 177 550 193 584 224"
                    fill="none"
                    stroke="#d7e3d2"
                    strokeWidth="31"
                    strokeLinecap="round"
                  />

                  <path
                    d="M191 271 C252 224 300 234 361 261 C424 289 469 251 491 211 C515 177 550 193 584 224"
                    fill="none"
                    stroke="#8cabb0"
                    strokeWidth="20"
                    strokeLinecap="round"
                  />

                  <g fill="#708667">
                    {[
                      [224,183],
                      [247,170],
                      [264,188],
                      [290,163],
                      [310,183],
                      [510,315],
                      [531,302],
                      [548,325],
                      [570,305],
                      [460,140],
                      [483,132],
                      [501,151],
                      [350,328],
                      [372,338],
                      [392,320]
                    ].map(([x, y], i) => (
                      <circle
                        key={i}
                        cx={x}
                        cy={y}
                        r={i % 3 === 0 ? 13 : 9}
                      />
                    ))}
                  </g>

                  <g className="map-label">
                    <text x="172" y="129">
                      WOODLAND
                    </text>

                    <text x="536" y="383">
                      RESOURCE AREA
                    </text>

                    <text x="350" y="293">
                      FRESH WATER
                    </text>

                    <text x="38" y="38">
                      N ↑
                    </text>

                    <text x="38" y="490">
                      ENVIRONMENT MAP / 001
                    </text>
                  </g>

                  {/* RESOURCE NODES */}
                  {world?.map?.nodes && (
                    <>
                      <g className="resource-marker">
                        <circle
                          cx={world.map.nodes.food.x * 8}
                          cy={world.map.nodes.food.y * 5.2}
                          r="12"
                        />

                        <text
                          x={world.map.nodes.food.x * 8 + 17}
                          y={world.map.nodes.food.y * 5.2 + 4}
                        >
                          FOOD
                        </text>
                      </g>

                      <g className="water-marker">
                        <circle
                          cx={world.map.nodes.water.x * 8}
                          cy={world.map.nodes.water.y * 5.2}
                          r="12"
                        />

                        <text
                          x={world.map.nodes.water.x * 8 + 17}
                          y={world.map.nodes.water.y * 5.2 + 4}
                        >
                          WATER
                        </text>
                      </g>
                    </>
                  )}

                  {/* AGENTS */}
                  {agents.map(agent => {
                    const x =
                      (agent.position?.x ?? 50) * 8;

                    const y =
                      (agent.position?.y ?? 50) * 5.2;

                    const isSelected =
                      selectedAgent === agent.id;

                    return (
                      <g
                        key={agent.id}
                        className={`agent-marker ${
                          isSelected ? "selected" : ""
                        } ${
                          !agent.alive ? "dead" : ""
                        }`}
                        onClick={() =>
                          setSelectedAgent(agent.id)
                        }
                        role="button"
                        tabIndex="0"
                        onKeyDown={e => {
                          if (e.key === "Enter") {
                            setSelectedAgent(agent.id);
                          }
                        }}
                      >
                        {isSelected && (
                          <circle
                            cx={x}
                            cy={y}
                            r="25"
                            className="selection-ring"
                          />
                        )}

                        <circle
                          cx={x}
                          cy={y}
                          r="15"
                          className="agent-dot"
                        />

                        <text
                          x={x}
                          y={y + 4}
                          textAnchor="middle"
                          className="agent-letter"
                        >
                          {agent.name[0]}
                        </text>

                        <text
                          x={x + 23}
                          y={y - 13}
                          className="agent-name"
                        >
                          {agent.name.toUpperCase()}
                        </text>
                      </g>
                    );
                  })}

                </svg>
              </div>

              <div className="map-legend">
                <span>
                  <i className="legend-agent" />
                  AGENT
                </span>

                <span>
                  <i className="legend-food" />
                  FOOD NODE
                </span>

                <span>
                  <i className="legend-water" />
                  WATER NODE
                </span>

                <span className="legend-right">
                  SCHEMATIC VIEW · NOT TO SCALE
                </span>
              </div>

            </div>

            {/* WORLD RESOURCES */}
            <div className="resource-strip">

              <Resource
                icon={<Wheat size={16} />}
                label="WORLD FOOD"
                value={world?.resources?.food}
              />

              <Resource
                icon={<Droplets size={16} />}
                label="WORLD WATER"
                value={world?.resources?.water}
              />

              <Resource
                icon={<Bot size={16} />}
                label="POPULATION"
                value={
                  world
                    ? `${alive} / ${agents.length}`
                    : "—"
                }
              />

            </div>
          </section>

          {/* ENTITY INSPECTOR */}
          <aside className="inspector">

            <div className="panel-heading">
              <div>
                <span className="eyebrow">
                  02 — TELEMETRY
                </span>

                <h2>Entity inspector</h2>
              </div>

              <Activity size={16} />
            </div>

            {selected ? (
              <>

                <div className="entity-header">

                  <div className="entity-avatar">
                    <Bot size={25} />
                  </div>

                  <div>
                    <h3>{selected.name}</h3>

                    <span>
                      ENTITY #
                      {String(selected.id).padStart(3, "0")}
                    </span>
                  </div>

                  <span
                    className={`entity-live ${
                      selected.alive ? "" : "dead"
                    }`}
                  >
                    {selected.alive ? "ALIVE" : "DEAD"}
                  </span>

                </div>

                <p className="entity-goal">
                  {selected.goal}
                </p>

                {/* NEEDS */}
                <div className="telemetry-title">
                  BIOLOGICAL METRICS
                </div>

                <Metric
                  icon={<Heart size={14} />}
                  label="Health"
                  value={selected.needs.health}
                />

                <Metric
                  icon={<Wheat size={14} />}
                  label="Hunger"
                  value={selected.needs.hunger}
                  inverse
                />

                <Metric
                  icon={<Droplets size={14} />}
                  label="Thirst"
                  value={selected.needs.thirst}
                  inverse
                />

                <Metric
                  icon={<Zap size={14} />}
                  label="Energy"
                  value={selected.needs.energy}
                />

                {/* INVENTORY */}
                <div className="telemetry-title inventory-title">
                  INVENTORY
                </div>

                <div className="inventory-grid">

                  <div>
                    <Wheat size={15} />
                    <span>FOOD</span>
                    <strong>
                      {selected.inventory.food}
                    </strong>
                  </div>

                  <div>
                    <Droplets size={15} />
                    <span>WATER</span>
                    <strong>
                      {selected.inventory.water}
                    </strong>
                  </div>

                </div>

                {/* AGENT INFORMATION */}
                <div className="telemetry-title inventory-title">
                  AGENT INFORMATION
                </div>

                <div className="info-line">
                  <span>Decision engine</span>
                  <strong>
                    {selected.decision_mode?.toUpperCase()}
                  </strong>
                </div>

                <div className="info-line">
                  <span>Last action</span>
                  <strong>
                    {selected.last_action?.replaceAll("_", " ") || "—"}
                  </strong>
                </div>

                <div className="info-line">
                  <span>Coordinates</span>
                  <strong>
                    {selected.position?.x},{" "}
                    {selected.position?.y}
                  </strong>
                </div>

                {/* AGENT SELECTOR */}
                <div className="agent-selector">

                  {agents.map(agent => (
                    <button
                      key={agent.id}
                      className={
                        selectedAgent === agent.id
                          ? "chosen"
                          : ""
                      }
                      onClick={() =>
                        setSelectedAgent(agent.id)
                      }
                    >
                      {agent.name}
                      <ChevronRight size={13} />
                    </button>
                  ))}

                </div>

              </>
            ) : (
              <div className="inspector-empty">
                Initialize the simulation to inspect agents.
              </div>
            )}

          </aside>
        </div>

        {/* EVENT STREAM */}
        <section className="events-section">

          <div className="panel-heading">
            <div>
              <span className="eyebrow">
                03 — OBSERVABILITY
              </span>

              <h2>Event stream</h2>
            </div>

            <span className="event-count">
              {logs.length} EVENTS
            </span>
          </div>

          <div className="event-header">
            <span>TICK</span>
            <span>ENTITY</span>
            <span>ACTION</span>
            <span>RESULT</span>
          </div>

          {logs.length ? (
            [...logs]
              .reverse()
              .slice(0, 12)
              .map((log, index) => (
                <div
                  className="event-row"
                  key={`${log.tick}-${log.agent_id}-${index}`}
                >
                  <span className="event-number">
                    {String(log.tick).padStart(4, "0")}
                  </span>

                  <strong>{log.agent}</strong>

                  <span className="event-action">
                    {log.action?.replaceAll("_", " ")}
                  </span>

                  <span
                    className={
                      log.success ? "success" : "failure"
                    }
                  >
                    {log.success ? "SUCCESS" : "FAILED"}
                  </span>
                </div>
              ))
          ) : (
            <div className="events-empty">
              No events recorded. Run the simulation to
              observe agent behaviour.
            </div>
          )}

        </section>



        {/* DECISION INSPECTOR */}
        <section className="decision-section">
          <div className="panel-heading decision-heading">
            <div>
              <span className="eyebrow">04 — AGENT OBSERVABILITY</span>
              <h2>Decision inspector</h2>
              <p className="decision-subtitle">
                Inspect the decision source, agent explanation, execution outcome and measured latency.
              </p>
            </div>
            <span className="event-count">{traces.length} TRACES</span>
          </div>

          <div className="decision-summary">
            <div className="decision-stat">
              <span>TOTAL DECISIONS</span>
              <strong>{traces.length}</strong>
            </div>
            <div className="decision-stat">
              <span>SUCCESS RATE</span>
              <strong>
                {traces.length
                  ? `${Math.round((traces.filter(trace => trace.success).length / traces.length) * 100)}%`
                  : "—"}
              </strong>
            </div>
            <div className="decision-stat">
              <span>AVG. DECISION LATENCY</span>
              <strong>{traces.length ? `${averageLatency.toFixed(1)} ms` : "—"}</strong>
            </div>
            <div className="decision-stat">
              <span>LLM / FALLBACK</span>
              <strong>{traces.filter(trace => trace.source === "llm" || trace.source === "rule_fallback").length}</strong>
            </div>
          </div>

          <div className="trace-filters">
            <label>
              <Search size={13} />
              AGENT
              <select value={traceAgentFilter} onChange={event => setTraceAgentFilter(event.target.value)}>
                <option value="all">All agents</option>
                {agents.map(agent => (
                  <option key={agent.id} value={String(agent.id)}>{agent.name}</option>
                ))}
              </select>
            </label>
            <label>
              SOURCE
              <select value={traceSourceFilter} onChange={event => setTraceSourceFilter(event.target.value)}>
                <option value="all">All sources</option>
                <option value="rule">Rule-based</option>
                <option value="llm">LLM</option>
                <option value="rule_fallback">Rule fallback</option>
              </select>
            </label>
            <label>
              OUTCOME
              <select value={traceOutcomeFilter} onChange={event => setTraceOutcomeFilter(event.target.value)}>
                <option value="all">All outcomes</option>
                <option value="success">Successful</option>
                <option value="failure">Failed</option>
              </select>
            </label>
          </div>

          {filteredTraces.length ? (
            <div className="trace-list">
              {filteredTraces.map(trace => (
                <article className="trace-card" key={trace.trace_id}>
                  <div className="trace-card-top">
                    <div className="trace-agent">
                      <span className="trace-avatar"><BrainCircuit size={16} /></span>
                      <div>
                        <strong>{trace.agent}</strong>
                        <small>ENTITY #{String(trace.agent_id).padStart(3, "0")} · TICK {String(trace.tick).padStart(4, "0")}</small>
                      </div>
                    </div>
                    <div className="trace-tags">
                      <span className={`source-tag ${trace.source}`}>
                        {trace.source === "rule_fallback" ? "RULE FALLBACK" : trace.source.toUpperCase()}
                      </span>
                      <span className={trace.success ? "outcome-tag good" : "outcome-tag bad"}>
                        {trace.success ? <CheckCircle2 size={12} /> : <XCircle size={12} />}
                        {trace.success ? "SUCCESS" : "FAILED"}
                      </span>
                    </div>
                  </div>

                  <div className="trace-action-line">
                    <span>SELECTED ACTION</span>
                    <strong>{trace.action?.replaceAll("_", " ")}</strong>
                    <span className="trace-latency"><Clock3 size={12} /> {Number(trace.latency_ms || 0).toFixed(2)} ms</span>
                  </div>

                  <p className="trace-reason">{trace.reason || "No decision explanation supplied."}</p>

                  <div className="trace-result">
                    <span>EXECUTION RESULT</span>
                    <p>{trace.result_reason || (trace.success ? "Action completed." : "Action failed.")}</p>
                  </div>
                  <details className="trace-context">
                    <summary>INSPECT AGENT CYCLE</summary>
                    <div><b>GOAL</b><p>{trace.goal || "Not recorded"}</p></div>
                    <div><b>PLAN</b><pre>{JSON.stringify(trace.plan || {}, null, 2)}</pre></div>
                    <div><b>OBSERVATION</b><pre>{JSON.stringify(trace.observation || {}, null, 2)}</pre></div>
                    <div><b>RETRIEVED MEMORY</b><pre>{JSON.stringify(trace.memory_retrieved || [], null, 2)}</pre></div>
                    <small>REPLANS: {trace.replanning_count ?? 0}</small>
                  </details>
                </article>
              ))}
            </div>
          ) : (
            <div className="events-empty">
              {traces.length
                ? "No decision traces match the selected filters."
                : "No decisions recorded yet. Initialize the environment and advance the simulation."}
            </div>
          )}
        </section>
\n        {/* FOOTER */}
        <footer className="footer">
          <span>
            ORVIA / WHERE ARTIFICIAL WORLDS COME ALIVE.
          </span>

          <span>
            <Radio size={11} />
            LOCAL INSTANCE · {world ? "CONNECTED" : "STANDBY"}
          </span>
        </footer>

        </> : activeView === "agents" ? <section className="platform-page">
          <div className="eyebrow">AGENT CONFIGURATION / STUDIO</div>
          <h1>Agent Studio</h1>
          <p className="platform-lede">Create reusable agent profiles with explicit goals, decision policies and memory settings.</p>
          {platformError && <div className="platform-error">{platformError}</div>}
          <div className="platform-grid">
            <form className="platform-panel" onSubmit={saveAgent}>
              <div className="panel-kicker">NEW PROFILE</div><h2>Configure an agent</h2>
              <label>Agent name<input required maxLength="80" value={agentDraft.name} onChange={e => setAgentDraft({...agentDraft, name:e.target.value})} placeholder="e.g. Scout-01" /></label>
              <label>Primary goal<input value={agentDraft.goal} onChange={e => setAgentDraft({...agentDraft, goal:e.target.value})} /></label>
              <div className="form-row"><label>Decision policy<select value={agentDraft.decision_mode} onChange={e => setAgentDraft({...agentDraft, decision_mode:e.target.value})}><option value="rules">Rule-based</option><option value="llm">Ollama LLM</option><option value="hybrid">Hybrid</option></select></label><label>Personality<select value={agentDraft.personality} onChange={e => setAgentDraft({...agentDraft, personality:e.target.value})}><option value="balanced">Balanced</option><option value="cautious">Cautious</option><option value="adventurous">Adventurous</option></select></label></div>
              <label>Ollama model<input value={agentDraft.model} onChange={e => setAgentDraft({...agentDraft, model:e.target.value})} /></label>
              <label className="check-label"><input type="checkbox" checked={agentDraft.memory_enabled} onChange={e => setAgentDraft({...agentDraft, memory_enabled:e.target.checked})} /> Enable short-term memory</label>
              <label>Available tools<select multiple className="tool-select" value={agentDraft.available_tools || []} onChange={e => setAgentDraft({...agentDraft, available_tools:Array.from(e.target.selectedOptions, option => option.value)})}>
                {["move_to_food","move_to_water","collect_food","collect_water","eat","drink","rest","share_food","share_water"].map(tool => <option key={tool} value={tool}>{tool.replaceAll("_"," ")}</option>)}
              </select><small>Use Ctrl / Cmd to select multiple tools.</small></label>
              <button className="primary-action" type="submit">Save agent profile</button>
            </form>
            <div className="platform-panel"><div className="panel-kicker">PERSISTED PROFILES · {savedAgents.length}</div><h2>Agent library</h2>
              {savedAgents.length ? savedAgents.map(agent => <div className="saved-agent" key={agent.id}><div><strong>{agent.name}</strong><span>{agent.decision_mode.toUpperCase()} · {agent.personality} · {agent.model}</span><small>{agent.goal}</small><small>{(agent.available_tools || []).length} tools enabled · {agent.memory_enabled ? "memory on" : "memory off"}</small><button className="launch-agent" onClick={() => launchSavedAgent(agent)}>Launch</button></div><button onClick={() => removeAgent(agent.id)} aria-label={`Delete ${agent.name}`}>×</button></div>) : <div className="empty-state">No saved profiles yet. Create your first reusable agent.</div>}
            </div>
          </div>
        </section> : <section className="platform-page">
          <div className="eyebrow">CONTROLLED EVALUATION / EXPERIMENTS</div>
          <h1>Experiment Lab</h1>
          <p className="platform-lede">Run isolated trials, preserve their configurations and compare measurable outcomes.</p>
          {platformError && <div className="platform-error">{platformError}</div>}
          <div className="platform-grid">
            <form className="platform-panel" onSubmit={runExperiment}>
              <div className="panel-kicker">NEW EXPERIMENT</div><h2>Define a study</h2>
              <label>Experiment name<input required value={experimentDraft.name} onChange={e => setExperimentDraft({...experimentDraft, name:e.target.value})} /></label>
              <div className="form-row"><label>Environment<select value={experimentDraft.environment} onChange={e => setExperimentDraft({...experimentDraft, environment:e.target.value})}><option value="survival_island">Survival Island</option><option value="coordination_lab">Coordination Lab</option></select></label><label>Policy<select value={experimentDraft.decision_mode} onChange={e => setExperimentDraft({...experimentDraft, decision_mode:e.target.value})}><option value="rules">Rule-based</option><option value="llm">Ollama LLM</option><option value="hybrid">Hybrid (rules + LLM)</option></select></label></div>
              <div className="form-row"><label>Ticks per trial<input type="number" min="1" max="250" value={experimentDraft.tick_limit} onChange={e => setExperimentDraft({...experimentDraft, tick_limit:e.target.value})} /></label><label>Repeated trials<input type="number" min="1" max="20" value={experimentDraft.trials} onChange={e => setExperimentDraft({...experimentDraft, trials:e.target.value})} /></label></div>
              <div className="form-row"><label>Initial food<input type="number" min="0" value={experimentDraft.food} onChange={e => setExperimentDraft({...experimentDraft, food:e.target.value})} /></label><label>Initial water<input type="number" min="0" value={experimentDraft.water} onChange={e => setExperimentDraft({...experimentDraft, water:e.target.value})} /></label></div>
              <label>Base seed<input type="number" value={experimentDraft.seed} onChange={e => setExperimentDraft({...experimentDraft, seed:e.target.value})} /></label>
              <p className="form-note">Ollama trials execute locally and may take several minutes. Rule-based trials are deterministic with the current engine.</p>
              <button className="primary-action" disabled={experimentBusy}>{experimentBusy ? "Running trials…" : "Run experiment"}</button>
            </form>
            <div className="platform-panel"><div className="panel-kicker">PERSISTENT HISTORY · {experiments.length}</div><h2>Previous experiments</h2>
              {experiments.length ? <>{experiments.map(exp => <div className="experiment-row" key={exp.id}><button className="experiment-open" onClick={() => openExperiment(exp.id)}><strong>{exp.name}</strong><small>{exp.environment.replaceAll("_", " ")} · {exp.trials_requested} trials · {exp.tick_limit} ticks</small></button><label className="compare-check"><input type="checkbox" disabled={exp.status !== "completed"} checked={compareIds.includes(exp.id)} onChange={e => { setCompareIds(old => e.target.checked ? [...old, exp.id].slice(-5) : old.filter(id => id !== exp.id)); setCompareResult(null); }} />Compare</label><em>{exp.status}</em></div>)}<button className="primary-action compare-action" disabled={compareIds.length < 2} onClick={compareExperiments}>Compare selected experiments ({compareIds.length})</button></> : <div className="empty-state">Your completed experiments will appear here.</div>}
            </div>
          </div>
          {compareResult && <div className="platform-panel results-panel"><div className="panel-kicker">CROSS-EXPERIMENT COMPARISON</div><h2>Comparative evaluation</h2>{compareResult.metrics.map(row => <div className="compare-metric" key={row.metric}><strong>{row.metric.replaceAll("_", " ")}</strong><div>{row.values.map(item => <span key={item.experiment_id}>{item.experiment_name}: <b>{item.value}{row.metric.includes("rate") ? "%" : ""}</b> <small>± {item.stddev ?? 0}</small></span>)}</div></div>)}</div>}
          {selectedExperiment && <div className="platform-panel results-panel"><div className="panel-kicker">EXPERIMENT #{selectedExperiment.id} · {selectedExperiment.status.toUpperCase()}</div><h2>{selectedExperiment.name}</h2><div className="result-metrics">{Object.entries(selectedExperiment.summary || {}).map(([key,value]) => <div key={key}><strong>{value}{key.includes("rate") ? "%" : ""}</strong><span>{key.replaceAll("_", " ")}</span><small>σ {selectedExperiment.summary_stddev?.[key] ?? 0}</small></div>)}</div><h3>Trial results</h3>{selectedExperiment.trials.map(trial => <div className="trial-row" key={trial.id}><strong>Trial {trial.trial_number}</strong><span>Seed {trial.seed}</span><span>Survival {trial.metrics.survival_rate}%</span><span>Health {trial.metrics.mean_health}</span><span>Decisions {trial.metrics.decisions}</span></div>)}</div>}
        </section>}
      </main>

      {/* BOTTOM SIMULATION DECK */}
      {activeView === "simulation" && <div className="bottom-deck">

        <div className="deck-left">
          <span className="deck-label">
            SIMULATION CONTROL
          </span>

          <span className="deck-tick">
            TICK {String(world?.tick ?? 0).padStart(4, "0")}
          </span>
        </div>

        <div className="speed-control">
          <span>SPEED</span>

          {[4, 8, 12].map(value => (
            <button
              key={value}
              className={
                speed === value ? "speed-active" : ""
              }
              onClick={() => setSpeed(value)}
            >
              {value === 4
                ? "1×"
                : value === 8
                  ? "0.5×"
                  : "0.33×"}
            </button>
          ))}
        </div>

        <span className="deck-status">
          {busy
            ? "PROCESSING..."
            : (world?.status || "STANDBY").toUpperCase()}
        </span>

      </div>}

    </div>
  );
}

// RESOURCE CARD
function Resource({ icon, label, value }) {
  return (
    <div className="resource-card">
      {icon}

      <div>
        <span>{label}</span>
        <strong>{value ?? "—"}</strong>
      </div>
    </div>
  );
}

// AGENT METRIC BAR
function Metric({
  icon,
  label,
  value,
  inverse = false
}) {
  const amount = Math.max(
    0,
    Math.min(100, Number(value) || 0)
  );

  const color = inverse
    ? amount >= 75
      ? "danger"
      : amount >= 50
        ? "warning"
        : ""
    : amount <= 25
      ? "danger"
      : "";

  return (
    <div className="metric">

      <div className="metric-label">
        {icon}
        <span>{label}</span>
        <strong>{value}%</strong>
      </div>

      <div className="metric-track">
        <div
          className={`metric-fill ${color}`}
          style={{ width: `${amount}%` }}
        />
      </div>

    </div>
  );
}
