/**
 * skill-router handler — RAG-based skill filtering via Elasticsearch.
 *
 * Intercepts user messages, does semantic search on skill descriptions,
 * and dynamically updates the agent's skill list to only include the
 * top-K most relevant skills. Reduces token usage by 90%+.
 *
 * Uses ES semantic_text — no external embedding API needed.
 */
import { execSync } from "child_process";
import { readFileSync, writeFileSync, existsSync } from "fs";

// ── Configuration ─────────────────────────────────────────────────────────────

const SKILL_DIR = process.env.SKILL_DIR ||
  `${process.env.HOME}/.openclaw/workspace/skills/es-vector-skill`;
const RETRIEVE_SCRIPT = `${SKILL_DIR}/scripts/retrieve_skills.py`;
const CONFIG_PATH = `${process.env.HOME}/.openclaw/openclaw.json`;
const AGENT_ID = process.env.SKILL_ROUTER_AGENT || "*";
const TOP_K = parseInt(process.env.SKILL_ROUTER_TOP_K || "5", 10);
const MIN_SCORE = parseFloat(process.env.SKILL_ROUTER_MIN_SCORE || "0.5");
const DEBOUNCE_MS = parseInt(process.env.SKILL_ROUTER_DEBOUNCE_MS || "3000", 10);
const ALWAYS_INCLUDE = (process.env.SKILL_ROUTER_ALWAYS_INCLUDE || "")
  .split(",").map(s => s.trim()).filter(Boolean);

// ── State ─────────────────────────────────────────────────────────────────────

const lastRetrieveTime: Record<string, number> = {};

// ── Handler ───────────────────────────────────────────────────────────────────

const handler = async (event: any) => {
  if (event.type !== "message" || event.action !== "received") return;

  const content: string = event.context?.content ?? "";
  const conversationId: string = event.context?.conversationId ?? "default";

  // Skip empty or control messages
  if (!content || content.trim().length < 2) return;
  if (content.startsWith("/") || content.startsWith("HEARTBEAT")) return;

  // Debounce per conversation
  const now = Date.now();
  if (now - (lastRetrieveTime[conversationId] ?? 0) < DEBOUNCE_MS) return;
  lastRetrieveTime[conversationId] = now;

  try {
    // 1. Semantic search for relevant skills via ES
    const cmd = [
      "python3", RETRIEVE_SCRIPT,
      JSON.stringify(content),
      `--top-k=${TOP_K}`,
      `--min-score=${MIN_SCORE}`,
      "--json"
    ].join(" ");

    const raw = execSync(cmd, {
      timeout: 10000,
      env: {
        ...process.env,
        ES_URL: process.env.ES_URL || "",
        ES_USER: process.env.ES_USER || "",
        ES_PASSWORD: process.env.ES_PASSWORD || "",
        ES_API_KEY: process.env.ES_API_KEY || "",
      }
    }).toString().trim();

    const results: Array<{ name: string; score: number }> = JSON.parse(raw);

    if (results.length === 0) {
      console.log("[skill-router] No relevant skills found, keeping current config");
      return;
    }

    // Build skill list with always-include skills
    const relevantSkills = [
      ...ALWAYS_INCLUDE,
      ...results.map(r => r.name)
    ].filter((v, i, a) => a.indexOf(v) === i);

    console.log(
      `[skill-router] Query: "${content.slice(0, 50)}..." → ` +
      `Skills: [${relevantSkills.join(", ")}] ` +
      `(scores: ${results.map(r => `${r.name}:${r.score}`).join(", ")})`
    );

    // 2. Update openclaw.json
    if (!existsSync(CONFIG_PATH)) {
      console.error(`[skill-router] Config not found: ${CONFIG_PATH}`);
      return;
    }

    const cfg = JSON.parse(readFileSync(CONFIG_PATH, "utf-8"));
    const agents: any[] = cfg?.agents?.list ?? [];

    if (agents.length === 0) {
      console.error("[skill-router] No agents found in config");
      return;
    }

    let updated = false;
    for (let i = 0; i < agents.length; i++) {
      if (AGENT_ID !== "*" && agents[i].id !== AGENT_ID) continue;
      agents[i].skills = relevantSkills;
      updated = true;
    }

    if (!updated) {
      console.error(`[skill-router] Agent '${AGENT_ID}' not found in agents.list`);
      return;
    }

    writeFileSync(CONFIG_PATH, JSON.stringify(cfg, null, 2) + "\n");

    // 3. Hot-reload Gateway via SIGUSR1
    try {
      const pid = execSync(
        "pgrep -f 'openclaw.*gateway' | head -1",
        { timeout: 3000 }
      ).toString().trim();

      if (pid) {
        execSync(`kill -USR1 ${pid}`, { timeout: 3000 });
        console.log(`[skill-router] Sent SIGUSR1 to gateway (PID ${pid})`);
      } else {
        console.log("[skill-router] Gateway PID not found, skipping hot-reload");
      }
    } catch (e) {
      console.log("[skill-router] Hot-reload failed (non-fatal):", (e as Error).message);
    }

  } catch (err) {
    console.error("[skill-router] Error:", (err as Error).message);
  }
};

export default handler;
