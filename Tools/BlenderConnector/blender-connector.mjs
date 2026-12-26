#!/usr/bin/env node
/**
 * MISCAST Blender 5.2 MCP Smart Connector for Windows / Antigravity
 *
 * Bridges MCP JSON-RPC 2.0 over stdio to Blender 5.2 (`E:\Blender\blender.exe`) with:
 * - Dual mode:
 *     - `live` (127.0.0.1:7981): syncs live with desktop Blender 5.2 GUI via main-thread bpy.app.timers bridge;
 *       auto-launches Blender with the MISCAST add-on active when a scene tool is invoked.
 *     - `headless` (127.0.0.1:7982): lazily spawns a persistent `blender.exe --background` daemon for silent,
 *       fast procedural modeling, preview rendering, validation, and Unity FBX export.
 * - Port isolation on 7981/7982 so it never collides with FigCraft (7979) or CADCraft (7980).
 * - Zero external dependencies (pure Node.js built-ins).
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const BLENDER_BIN = process.env.BLENDER_BIN || "E:\\Blender\\blender.exe";
const MISCAST_PROJECT_ROOT = process.env.MISCAST_PROJECT_ROOT || "D:\\Unity Project\\MISCAST";
const BLENDER_HOST = process.env.BLENDER_HOST || "127.0.0.1";
const LIVE_PORT = Number.parseInt(process.env.BLENDER_LIVE_PORT || "7981", 10);
const HEADLESS_PORT = Number.parseInt(process.env.BLENDER_HEADLESS_PORT || "7982", 10);
const ADDON_SCRIPT = path.join(__dirname, "miscast_blender_addon.py");

let currentMode =
  (process.env.BLENDER_DEFAULT_MODE || "live").toLowerCase() === "headless"
    ? "headless"
    : "live";
let autoLaunch = !["0", "false", "no", "off"].includes(
  String(process.env.BLENDER_AUTO_LAUNCH ?? "1").toLowerCase()
);

let headlessProc = null;
let launchInFlight = null;
let rpcCounter = 1;

const MISCAST_PIPELINE_SPEC = {
  game: "MISCAST",
  projectRoot: MISCAST_PROJECT_ROOT,
  blenderExecutable: BLENDER_BIN,
  artSourceDir: path.join(MISCAST_PROJECT_ROOT, "ArtSource", "Blender"),
  unityModelsDir: path.join(MISCAST_PROJECT_ROOT, "Assets", "_Game", "Art", "Models"),
  unityBakedSpritesDir: path.join(MISCAST_PROJECT_ROOT, "Assets", "_Game", "Art", "BakedSprites"),
  artDirection: {
    decision: "D-007 & D-009",
    style: "Sumi-ink tapered outlines + gouache/watercolor texture + 70/25/5 chiaroscuro value ratio",
    fps: 30,
    unitScale: "Metric 1.0 (1 Blender unit = 1 Unity meter)",
    isometricCameraPitchDeg: 38,
    spriteDirections: ["S", "SW", "W", "NW", "N", "NE", "E", "SE"],
    footGroundingZ: 0.0,
    unityFbxAxis: { forward: "-Z", up: "Y", scaleOptions: "FBX_SCALE_UNITS", addLeafBones: false },
  },
  sumiPaletteHex: {
    Mat_Sumi_InkDark: "#16181E",
    Mat_Sumi_Maroon: "#7E262B",
    Mat_Sumi_Navy: "#22324D",
    Mat_Sumi_Skin: "#CA9675",
    Mat_Sumi_Leather: "#3C2D24",
    Mat_Sumi_Jeans: "#283342",
    Mat_Sumi_Steel: "#C6D0DA",
    Mat_Sumi_GoldAccent: "#D6A13A",
    Mat_Biome1_Moss: "#3D5738",
    Mat_Biome1_Bark: "#4A3E31",
    Mat_Biome1_SporeAccent: "#9CE03E",
  },
  standardHumanoidBones: [
    "Root",
    "Hips",
    "Spine",
    "Chest",
    "Neck",
    "Head",
    "UpperArm.L",
    "LowerArm.L",
    "Hand.L",
    "UpperArm.R",
    "LowerArm.R",
    "Hand.R",
    "UpperLeg.L",
    "LowerLeg.L",
    "Foot.L",
    "UpperLeg.R",
    "LowerLeg.R",
    "Foot.R",
    "Weapon.R",
  ],
};

const TOOLS = [
  {
    name: "connector_status",
    description:
      "Check Blender 5.2 MCP connector status: active mode ('live' desktop vs 'headless' background), TCP bridge reachability (7981/7982), Blender binary path, and MISCAST project directories.",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "connector_set_mode",
    description:
      "Switch between 'live' mode (synced live with Blender 5.2 desktop window on 127.0.0.1:7981) and 'headless' mode (fast background Blender worker on 127.0.0.1:7982 with no GUI window).",
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: ["live", "headless"],
          description: "'live' connects to Blender desktop; 'headless' runs background Blender worker.",
        },
        auto_launch: {
          type: "boolean",
          description: "Automatically launch Blender when a tool call finds the bridge port closed.",
        },
        launch_now: {
          type: "boolean",
          description: "Start the target mode's Blender instance immediately.",
        },
        open_blend_path: {
          type: "string",
          description: "Optional .blend file path to open when launching Blender live.",
        },
      },
    },
  },
  {
    name: "list_project_assets",
    description:
      "List .blend source files and Python generator scripts in MISCAST ArtSource/Blender plus exported .fbx models and .sync.json manifests in Assets/_Game/Art/Models (no Blender launch required).",
    inputSchema: {
      type: "object",
      properties: {
        project_root: { type: "string", description: "Optional override for MISCAST Unity project root." },
      },
    },
  },
  {
    name: "scene_info",
    description:
      "Inspect the active Blender scene: filepath, FPS, render engine, collections, materials, actions, total vertex/triangle counts, world bounds, and all objects.",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "query_object",
    description:
      "Inspect one Blender object in detail: world bounds, grounding min_z, transforms, modifiers, mesh vertex/triangle/ngon counts, material slots, vertex groups, armature bones, and NLA animation clips.",
    inputSchema: {
      type: "object",
      required: ["name"],
      properties: {
        name: { type: "string", description: "Exact Blender object name." },
      },
    },
  },
  {
    name: "new_miscast_scene",
    description:
      "Create a clean MISCAST 3D design scene (30 fps, Metric 1.0, Sumi-Ink Chiaroscuro palette, 38-deg isometric orthographic camera & Freestyle outline, optional humanoid rig scaffold).",
    inputSchema: {
      type: "object",
      required: ["asset_name"],
      properties: {
        asset_name: {
          type: "string",
          description: "Asset identifier, e.g. 'Enemy_Rootcrawler', 'NPC_Merchant', 'Weapon_KitsuneSpear'.",
        },
        preset: {
          type: "string",
          enum: ["character", "enemy_swarm", "enemy_zoner", "enemy_bruiser", "boss", "weapon", "prop"],
          description: "MISCAST scale & camera framing preset.",
        },
        include_rig: {
          type: "boolean",
          description: "Create the standard MISCAST humanoid armature scaffold.",
        },
        save_blend: {
          type: "boolean",
          description: "Immediately save as ArtSource/Blender/<asset_name>.blend.",
        },
      },
    },
  },
  {
    name: "open_blend",
    description:
      "Open a .blend file (pass filename relative to ArtSource/Blender, e.g. 'Hero_Miscast.blend', or an absolute path).",
    inputSchema: {
      type: "object",
      required: ["path"],
      properties: {
        path: { type: "string", description: "Filename in ArtSource/Blender or absolute path to .blend file." },
      },
    },
  },
  {
    name: "save_blend",
    description:
      "Save the active Blender scene to disk (defaults to current filepath, or pass a filename for ArtSource/Blender/<name>.blend).",
    inputSchema: {
      type: "object",
      properties: {
        path: { type: "string", description: "Optional target filename or absolute .blend path." },
      },
    },
  },
  {
    name: "execute_python",
    description:
      "Execute Python code using bpy/bmesh/mathutils inside the active Blender 5.2 session (live main thread or headless worker). Assign a JSON-serializable value to `result` to return structured data.",
    inputSchema: {
      type: "object",
      properties: {
        code: { type: "string", description: "Inline Python source code to execute inside Blender." },
        script_path: {
          type: "string",
          description: "Path to a .py script file (relative to ArtSource/Blender or absolute).",
        },
      },
    },
  },
  {
    name: "setup_isometric_stage",
    description:
      "Configure MISCAST's 38-deg pitch orthographic game camera, 2.2px Sumi-Ink Freestyle outline, and 3-point Chiaroscuro lighting (KeyLight, CyanRim, FoxfireRim).",
    inputSchema: {
      type: "object",
      properties: {
        pitch_deg: { type: "number", description: "Camera downward pitch in degrees (default 38)." },
        yaw_deg: { type: "number", description: "Camera yaw in degrees (0=South, 45=SW three-quarter, default 45)." },
        ortho_scale: { type: "number", description: "Orthographic scale in meters (default 2.35)." },
        target_z: { type: "number", description: "Target look-at height Z in meters (default 0.92)." },
        ink_thickness: { type: "number", description: "Freestyle Sumi-Ink outline thickness in px (default 2.2)." },
      },
    },
  },
  {
    name: "apply_sumi_palette",
    description:
      "Create or update MISCAST D-009 Sumi-Ink Chiaroscuro materials (with accurate sRGB-to-linear conversion) and optionally assign one to a mesh object.",
    inputSchema: {
      type: "object",
      properties: {
        include_defaults: {
          type: "boolean",
          description: "Ensure all standard Mat_Sumi_* and Mat_Biome1_* materials exist (default true).",
        },
        custom_materials: {
          type: "array",
          description: "Optional extra materials to create or update.",
          items: {
            type: "object",
            required: ["name", "hex"],
            properties: {
              name: { type: "string" },
              hex: { type: "string", description: "6-digit sRGB hex color, e.g. '#7E262B'." },
              roughness: { type: "number" },
              metallic: { type: "number" },
            },
          },
        },
        assign_to_object: { type: "string", description: "Optional mesh object name to assign material to." },
        assign_material: { type: "string", description: "Material name to assign to slot 0." },
      },
    },
  },
  {
    name: "validate_assets",
    description:
      "Run non-destructive MISCAST + Unity asset validation: unapplied scale/rotation, naming conventions, missing material slots, N-gons, Z=0 foot grounding, and NLA animation clips.",
    inputSchema: {
      type: "object",
      properties: {
        object_names: {
          type: "array",
          items: { type: "string" },
          description: "Optional subset of object names to validate.",
        },
        collection: { type: "string", description: "Optional Blender collection name to validate." },
        asset_kind: {
          type: "string",
          enum: ["auto", "character", "enemy", "prop"],
          description: "Validation profile (default 'auto').",
        },
        auto_fix_safe: {
          type: "boolean",
          description: "Explicitly opt in to safe non-destructive fixes (whitespace rename & fallback material slot).",
        },
      },
    },
  },
  {
    name: "render_preview",
    description:
      "Render EEVEE + Sumi-Ink Freestyle PNG preview(s) for visual QA (isometric_game, front_34, back_34, side, turnaround_4view, or eight_dir_iso matching Unity 8-Direction Sprite Baker).",
    inputSchema: {
      type: "object",
      properties: {
        view: {
          type: "string",
          enum: ["isometric_game", "front_34", "back_34", "side", "turnaround_4view", "eight_dir_iso"],
          description: "Camera preset to render (default 'isometric_game').",
        },
        width: { type: "integer", description: "Image width in pixels (default 640)." },
        height: { type: "integer", description: "Image height in pixels (default 760)." },
        yaw_deg: { type: "number", description: "Custom yaw angle when view='isometric_game' (default 45)." },
        pitch_deg: { type: "number", description: "Camera pitch in degrees (default 38)." },
        transparent: { type: "boolean", description: "Render with transparent alpha background (default false)." },
        action: { type: "string", description: "Optional Action name to preview." },
        frame: { type: "integer", description: "Optional frame number to sample." },
        filename_prefix: { type: "string", description: "Output filename prefix (default 'preview')." },
        output_dir: { type: "string", description: "Optional output folder (defaults to ArtSource/Blender/_Previews)." },
      },
    },
  },
  {
    name: "export_unity_fbx",
    description:
      "Validate and export selected/collection/scene 3D asset as a Unity-ready FBX (-Z forward, Y up, FBX_SCALE_UNITS, NLA animation bake) into MISCAST Assets/_Game/Art/Models/<asset_name>.fbx with a .sync.json manifest.",
    inputSchema: {
      type: "object",
      properties: {
        asset_name: {
          type: "string",
          description: "Output FBX basename (e.g. 'Enemy_Rootcrawler'). Auto-detected from Armature/.blend if omitted.",
        },
        object_names: {
          type: "array",
          items: { type: "string" },
          description: "Optional explicit list of object names to export.",
        },
        collection: { type: "string", description: "Optional collection name to export." },
        asset_kind: { type: "string", enum: ["auto", "character", "enemy", "prop"] },
        bake_animations: { type: "boolean", description: "Bake NLA animation strips on armatures (default true)." },
        force_export: {
          type: "boolean",
          description: "Bypass validation errors if explicitly intended (default false).",
        },
        output_dir: { type: "string", description: "Optional override output directory." },
      },
    },
  },
];

const RESOURCES = [
  {
    uri: "blender://scene",
    name: "Active Blender Scene",
    description: "Live JSON snapshot of the active Blender 5.2 scene, objects, materials, bounds, and NLA actions.",
    mimeType: "application/json",
  },
  {
    uri: "blender://miscast-pipeline",
    name: "MISCAST 3D-to-2D Pipeline Spec",
    description: "MISCAST D-007/D-009 art direction, Sumi-Ink hex palette, standard rig bones, and Unity FBX export rules.",
    mimeType: "application/json",
  },
];

function writeStdoutJson(obj) {
  process.stdout.write(JSON.stringify(obj) + "\n");
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function isPortOpen(host, port, timeoutMs = 300) {
  return new Promise((resolve) => {
    const socket = new net.Socket();
    let settled = false;
    const finish = (ok) => {
      if (!settled) {
        settled = true;
        socket.destroy();
        resolve(ok);
      }
    };
    socket.setTimeout(timeoutMs);
    socket.once("connect", () => finish(true));
    socket.once("timeout", () => finish(false));
    socket.once("error", () => finish(false));
    socket.connect(port, host);
  });
}

function targetPortForMode(mode = currentMode) {
  return mode === "headless" ? HEADLESS_PORT : LIVE_PORT;
}

async function ensureBridgeReady({ mode = currentMode, forceLaunch = false, openBlendPath = null } = {}) {
  const port = targetPortForMode(mode);
  if (await isPortOpen(BLENDER_HOST, port, 300)) {
    return { reachable: true, launched: false, port };
  }
  if (!autoLaunch && !forceLaunch) {
    return {
      reachable: false,
      launched: false,
      port,
      error: `Blender ${mode} bridge is not listening on ${BLENDER_HOST}:${port} and auto_launch is disabled.`,
    };
  }
  if (launchInFlight) {
    return launchInFlight;
  }

  launchInFlight = (async () => {
    try {
      if (!fs.existsSync(BLENDER_BIN)) {
        return {
          reachable: false,
          launched: false,
          port,
          error: `Blender executable not found at ${BLENDER_BIN}`,
        };
      }
      if (!fs.existsSync(ADDON_SCRIPT)) {
        return {
          reachable: false,
          launched: false,
          port,
          error: `Blender connector script not found at ${ADDON_SCRIPT}`,
        };
      }

      const env = {
        ...process.env,
        MISCAST_PROJECT_ROOT,
        BLENDER_CONTROL_PORT: String(port),
      };

      if (mode === "headless") {
        const args = [
          "--background",
          "--factory-startup",
          "--python",
          ADDON_SCRIPT,
          "--",
          "--headless-port",
          String(HEADLESS_PORT),
        ];
        headlessProc = spawn(BLENDER_BIN, args, {
          stdio: ["ignore", "pipe", "pipe"],
          windowsHide: true,
          env,
        });
        headlessProc.stdout.on("data", (chunk) => {
          process.stderr.write(`[blender-headless] ${chunk}`);
        });
        headlessProc.stderr.on("data", (chunk) => {
          process.stderr.write(`[blender-headless] ${chunk}`);
        });
        headlessProc.on("exit", () => {
          headlessProc = null;
        });
      } else {
        const args = [];
        if (openBlendPath && fs.existsSync(openBlendPath)) {
          args.push(openBlendPath);
        }
        args.push("--python", ADDON_SCRIPT, "--", "--live-port", String(LIVE_PORT));
        const gui = spawn(BLENDER_BIN, args, {
          detached: true,
          stdio: "ignore",
          windowsHide: false,
          env,
        });
        gui.unref();
      }

      const deadline = Date.now() + 25000;
      while (Date.now() < deadline) {
        await sleep(250);
        if (await isPortOpen(BLENDER_HOST, port, 300)) {
          await sleep(250);
          return { reachable: true, launched: true, port };
        }
      }

      return {
        reachable: false,
        launched: true,
        port,
        error: `Timed out waiting for Blender (${mode}) bridge on ${BLENDER_HOST}:${port}`,
      };
    } catch (err) {
      return {
        reachable: false,
        launched: false,
        port,
        error: err instanceof Error ? err.message : String(err),
      };
    } finally {
      launchInFlight = null;
    }
  })();

  return launchInFlight;
}

function sendBridgeRpc(port, method, params = {}, timeoutMs = 120000) {
  return new Promise((resolve, reject) => {
    const reqId = `req_${rpcCounter++}`;
    const socket = new net.Socket();
    let buffer = "";
    let settled = false;

    const finish = (err, data) => {
      if (!settled) {
        settled = true;
        socket.destroy();
        if (err) reject(err);
        else resolve(data);
      }
    };

    socket.setTimeout(timeoutMs);
    socket.on("timeout", () => finish(new Error(`Blender RPC '${method}' timed out after ${timeoutMs}ms`)));
    socket.on("error", (err) => finish(err));

    socket.on("data", (chunk) => {
      buffer += chunk.toString("utf8");
      const nl = buffer.indexOf("\n");
      if (nl !== -1) {
        const line = buffer.slice(0, nl).trim();
        try {
          const parsed = JSON.parse(line);
          finish(null, parsed);
        } catch (err) {
          finish(new Error(`Invalid JSON from Blender bridge: ${line}`));
        }
      }
    });

    socket.connect(port, BLENDER_HOST, () => {
      const payload = JSON.stringify({ id: reqId, method, params }) + "\n";
      socket.write(payload);
    });
  });
}

function listProjectAssetsLocal(projectRoot = MISCAST_PROJECT_ROOT) {
  const root = path.resolve(projectRoot || MISCAST_PROJECT_ROOT);
  const artDir = path.join(root, "ArtSource", "Blender");
  const modelsDir = path.join(root, "Assets", "_Game", "Art", "Models");
  const previewsDir = path.join(artDir, "_Previews");

  const blendFiles = [];
  const builderScripts = [];
  const unityExportedModels = [];

  if (fs.existsSync(artDir)) {
    for (const entry of fs.readdirSync(artDir).sort()) {
      const full = path.join(artDir, entry);
      const stat = fs.statSync(full);
      if (!stat.isFile()) continue;
      const item = {
        name: entry,
        path: full,
        sizeBytes: stat.size,
        modifiedUtc: stat.mtime.toISOString(),
      };
      if (entry.toLowerCase().endsWith(".blend")) blendFiles.push(item);
      else if (entry.toLowerCase().endsWith(".py")) builderScripts.push(item);
    }
  }

  if (fs.existsSync(modelsDir)) {
    for (const entry of fs.readdirSync(modelsDir).sort()) {
      if (!/\.(fbx|glb|gltf)$/i.test(entry)) continue;
      const full = path.join(modelsDir, entry);
      const stat = fs.statSync(full);
      if (!stat.isFile()) continue;
      const stem = entry.replace(/\.[^.]+$/, "");
      const syncPath = path.join(modelsDir, `${stem}.sync.json`);
      let syncManifest = null;
      if (fs.existsSync(syncPath)) {
        try {
          syncManifest = JSON.parse(fs.readFileSync(syncPath, "utf8"));
        } catch {
          syncManifest = null;
        }
      }
      unityExportedModels.push({
        name: entry,
        path: full,
        sizeBytes: stat.size,
        modifiedUtc: stat.mtime.toISOString(),
        syncManifest,
      });
    }
  }

  return {
    paths: {
      projectRoot: root,
      artSourceBlender: artDir,
      previewsDir,
      unityModelsDir: modelsDir,
    },
    blendFiles,
    builderScripts,
    unityExportedModels,
  };
}

function sendToolResult(id, data, isError = false) {
  writeStdoutJson({
    jsonrpc: "2.0",
    id,
    result: {
      content: [
        {
          type: "text",
          text: typeof data === "string" ? data : JSON.stringify(data, null, 2),
        },
      ],
      ...(isError ? { isError: true } : {}),
    },
  });
}

async function handleConnectorStatus(id) {
  const liveListening = await isPortOpen(BLENDER_HOST, LIVE_PORT, 250);
  const headlessListening = await isPortOpen(BLENDER_HOST, HEADLESS_PORT, 250);
  let livePing = null;
  if (liveListening) {
    try {
      const p = await sendBridgeRpc(LIVE_PORT, "ping", {}, 3000);
      livePing = p.result || null;
    } catch {
      livePing = null;
    }
  }

  sendToolResult(id, {
    mode: currentMode,
    autoLaunch,
    liveAddress: `${BLENDER_HOST}:${LIVE_PORT}`,
    liveDesktopListening: liveListening,
    liveSession: livePing,
    headlessAddress: `${BLENDER_HOST}:${HEADLESS_PORT}`,
    headlessWorkerListening: headlessListening,
    binaries: {
      blenderExecutable: BLENDER_BIN,
      blenderExists: fs.existsSync(BLENDER_BIN),
      addonScript: ADDON_SCRIPT,
      addonExists: fs.existsSync(ADDON_SCRIPT),
    },
    projectRoot: MISCAST_PROJECT_ROOT,
  });
}

async function handleConnectorSetMode(id, args = {}) {
  if (typeof args.auto_launch === "boolean") {
    autoLaunch = args.auto_launch;
  }
  if (args.mode === "live" || args.mode === "headless") {
    currentMode = args.mode;
  }

  let launchResult = null;
  if (args.launch_now === true) {
    launchResult = await ensureBridgeReady({
      mode: currentMode,
      forceLaunch: true,
      openBlendPath: args.open_blend_path || null,
    });
  }

  const port = targetPortForMode(currentMode);
  const listening = await isPortOpen(BLENDER_HOST, port, 300);
  sendToolResult(
    id,
    {
      mode: currentMode,
      autoLaunch,
      activeAddress: `${BLENDER_HOST}:${port}`,
      listening,
      ...(launchResult ? { launchResult } : {}),
    },
    Boolean(launchResult && launchResult.error)
  );
}

async function invokeBlenderTool(id, toolName, args) {
  const ready = await ensureBridgeReady({ mode: currentMode });
  if (!ready.reachable) {
    sendToolResult(
      id,
      {
        error: ready.error || `Unable to reach Blender (${currentMode}) bridge on port ${ready.port}.`,
        hint: "Verify E:\\Blender\\blender.exe exists or switch mode with connector_set_mode.",
      },
      true
    );
    return;
  }

  try {
    const rpcResp = await sendBridgeRpc(ready.port, toolName, {
      project_root: MISCAST_PROJECT_ROOT,
      ...args,
    });
    if (!rpcResp.ok) {
      sendToolResult(id, rpcResp.error || { message: "Unknown Blender error" }, true);
      return;
    }
    sendToolResult(id, rpcResp.result, false);
  } catch (err) {
    sendToolResult(
      id,
      {
        error: err instanceof Error ? err.message : String(err),
        mode: currentMode,
        port: ready.port,
      },
      true
    );
  }
}

async function processClientMessage(line) {
  if (!line.trim()) return;
  let msg;
  try {
    msg = JSON.parse(line);
  } catch {
    return;
  }

  const { id, method, params } = msg;

  if (method === "initialize") {
    writeStdoutJson({
      jsonrpc: "2.0",
      id,
      result: {
        protocolVersion: params?.protocolVersion || "2024-11-05",
        capabilities: {
          tools: {},
          resources: {},
        },
        serverInfo: {
          name: "miscast-blender-connector",
          version: "1.0.0",
        },
        instructions:
          `MISCAST Blender 5.2 Connector ready (default mode=${currentMode}, live=${BLENDER_HOST}:${LIVE_PORT}, headless=${BLENDER_HOST}:${HEADLESS_PORT}, binary=${BLENDER_BIN}). ` +
          `Use connector_status / connector_set_mode to toggle live desktop sync vs headless background Blender. ` +
          `Use new_miscast_scene, execute_python, render_preview, validate_assets, and export_unity_fbx to build 3D designs for MISCAST.`,
      },
    });
    return;
  }

  if (method === "notifications/initialized" || method === "notifications/cancelled") {
    return;
  }

  if (method === "ping") {
    writeStdoutJson({ jsonrpc: "2.0", id, result: {} });
    return;
  }

  if (method === "tools/list") {
    writeStdoutJson({
      jsonrpc: "2.0",
      id,
      result: { tools: TOOLS },
    });
    return;
  }

  if (method === "resources/list") {
    writeStdoutJson({
      jsonrpc: "2.0",
      id,
      result: { resources: RESOURCES },
    });
    return;
  }

  if (method === "resources/read") {
    const uri = params?.uri;
    if (uri === "blender://miscast-pipeline") {
      writeStdoutJson({
        jsonrpc: "2.0",
        id,
        result: {
          contents: [
            {
              uri,
              mimeType: "application/json",
              text: JSON.stringify(MISCAST_PIPELINE_SPEC, null, 2),
            },
          ],
        },
      });
      return;
    }

    if (uri === "blender://scene") {
      const ready = await ensureBridgeReady({ mode: currentMode });
      if (!ready.reachable) {
        writeStdoutJson({
          jsonrpc: "2.0",
          id,
          error: { code: -32000, message: ready.error || "Blender bridge unreachable" },
        });
        return;
      }
      const rpcResp = await sendBridgeRpc(ready.port, "scene_info", {});
      writeStdoutJson({
        jsonrpc: "2.0",
        id,
        result: {
          contents: [
            {
              uri,
              mimeType: "application/json",
              text: JSON.stringify(rpcResp.ok ? rpcResp.result : rpcResp.error, null, 2),
            },
          ],
        },
      });
      return;
    }

    writeStdoutJson({
      jsonrpc: "2.0",
      id,
      error: { code: -32602, message: `Unknown resource URI: ${uri}` },
    });
    return;
  }

  if (method === "tools/call") {
    const toolName = params?.name;
    const toolArgs = params?.arguments || {};

    if (toolName === "connector_status") {
      await handleConnectorStatus(id);
      return;
    }
    if (toolName === "connector_set_mode") {
      await handleConnectorSetMode(id, toolArgs);
      return;
    }
    if (toolName === "list_project_assets") {
      sendToolResult(id, listProjectAssetsLocal(toolArgs.project_root));
      return;
    }

    const known = TOOLS.some((t) => t.name === toolName);
    if (!known) {
      sendToolResult(id, { error: `Unknown tool '${toolName}'` }, true);
      return;
    }

    await invokeBlenderTool(id, toolName, toolArgs);
    return;
  }

  if (id !== undefined && id !== null) {
    writeStdoutJson({
      jsonrpc: "2.0",
      id,
      error: { code: -32601, message: `Method not found: ${method}` },
    });
  }
}

let queue = Promise.resolve();
const rl = readline.createInterface({
  input: process.stdin,
  crlfDelay: Infinity,
});

rl.on("line", (line) => {
  queue = queue
    .then(() => processClientMessage(line))
    .catch((err) => {
      process.stderr.write(
        `[blender-connector] Unhandled error: ${err instanceof Error ? err.stack || err.message : String(err)}\n`
      );
    });
});

let shuttingDown = false;
async function shutdown() {
  if (shuttingDown) return;
  shuttingDown = true;
  if (headlessProc && !headlessProc.killed) {
    try {
      await sendBridgeRpc(HEADLESS_PORT, "__shutdown__", {}, 1500);
    } catch {
      // ignore if already closing
    }
    try {
      headlessProc.kill();
    } catch {
      // ignore
    }
  }
  process.exit(0);
}

rl.on("close", shutdown);
process.on("SIGINT", shutdown);
process.on("SIGTERM", shutdown);
