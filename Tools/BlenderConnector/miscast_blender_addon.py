"""
MISCAST Blender 5.2 Connector Add-on & Control Bridge.

Supports three execution modes from one file:
  1. Installed Blender 5.2 Add-on (3D Viewport > N-Panel > MISCAST tab + Live TCP Bridge on 127.0.0.1:7981)
  2. Auto-launched Live Bridge:
       blender.exe [optional.blend] --python miscast_blender_addon.py -- --live-port 7981
  3. Persistent Headless Daemon or One-Shot Batch CLI:
       blender.exe --background --factory-startup --python miscast_blender_addon.py -- --headless-port 7982
       blender.exe --background Hero_Miscast.blend --python miscast_blender_addon.py -- --export-fbx
       blender.exe --background --python miscast_blender_addon.py -- --install-addon
"""

from __future__ import annotations

bl_info = {
    "name": "MISCAST 3D Pipeline & MCP Connector",
    "author": "MISCAST Art Pipeline",
    "version": (1, 0, 0),
    "blender": (5, 0, 0),
    "location": "View3D > Sidebar (N) > MISCAST",
    "description": "Live MCP TCP bridge (127.0.0.1:7981), Sumi-Ink 38-deg isometric stage, asset validator, and one-click Unity FBX exporter for MISCAST.",
    "category": "Import-Export",
}

import json
import os
import queue
import shutil
import socket
import socketserver
import sys
import threading
from typing import Any, Dict, Optional

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, PointerProperty, StringProperty

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

# When installed inside %APPDATA%\Blender Foundation\Blender\5.2\scripts\addons,
# also look up the project Tools\BlenderConnector directory so shared core stays synced.
_DEFAULT_TOOLS_DIR = os.path.join(
    os.environ.get("MISCAST_PROJECT_ROOT", r"D:\Unity Project\MISCAST"),
    "Tools",
    "BlenderConnector",
)
if os.path.isdir(_DEFAULT_TOOLS_DIR) and _DEFAULT_TOOLS_DIR not in sys.path:
    sys.path.insert(0, _DEFAULT_TOOLS_DIR)

import miscast_blender_core as core  # noqa: E402


# ---------------------------------------------------------------------------
# Thread-Safe Main-Thread Live TCP Server (for GUI Blender)
# ---------------------------------------------------------------------------

class _BridgeJob:
    def __init__(self, payload: Dict[str, Any]) -> None:
        self.payload = payload
        self.response: Optional[Dict[str, Any]] = None
        self.done = threading.Event()


_JOB_QUEUE: "queue.Queue[_BridgeJob]" = queue.Queue()
_LIVE_SERVER: Optional[socketserver.ThreadingTCPServer] = None
_LIVE_THREAD: Optional[threading.Thread] = None
_LIVE_ADDRESS: Optional[str] = None
_LAST_VALIDATION_SUMMARY: str = "Belum divalidasi pada sesi ini."


class _ThreadedTcpServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class _LiveRpcHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        while True:
            raw = self.rfile.readline()
            if not raw:
                break
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                err_resp = {"id": None, "ok": False, "error": {"message": f"Invalid JSON: {exc}"}}
                self.wfile.write((json.dumps(err_resp) + "\n").encode("utf-8"))
                self.wfile.flush()
                continue

            job = _BridgeJob(payload)
            _JOB_QUEUE.put(job)
            if not job.done.wait(timeout=120.0):
                resp = {
                    "id": payload.get("id"),
                    "ok": False,
                    "error": {"message": "Timed out waiting for Blender main thread."},
                }
            else:
                resp = job.response or {"id": payload.get("id"), "ok": False, "error": {"message": "Empty response"}}

            self.wfile.write((json.dumps(resp) + "\n").encode("utf-8"))
            self.wfile.flush()


def _pump_live_queue() -> Optional[float]:
    if _LIVE_SERVER is None:
        return None
    processed = 0
    while processed < 8:
        try:
            job = _JOB_QUEUE.get_nowait()
        except queue.Empty:
            break
        job.response = core.handle_rpc_payload(job.payload)
        job.done.set()
        processed += 1
    return 0.03


def start_live_bridge(host: str = "127.0.0.1", port: int = 7981) -> str:
    global _LIVE_SERVER, _LIVE_THREAD, _LIVE_ADDRESS
    if _LIVE_SERVER is not None:
        return _LIVE_ADDRESS or f"{host}:{port}"

    server = _ThreadedTcpServer((host, port), _LiveRpcHandler)
    _LIVE_SERVER = server
    _LIVE_ADDRESS = f"{host}:{port}"
    t = threading.Thread(target=server.serve_forever, name="MISCAST-Blender-Bridge", daemon=True)
    t.start()
    _LIVE_THREAD = t

    if not bpy.app.timers.is_registered(_pump_live_queue):
        bpy.app.timers.register(_pump_live_queue, first_interval=0.03, persistent=True)

    print(f"[MISCAST Connector] Live TCP Bridge listening on {_LIVE_ADDRESS}", flush=True)
    return _LIVE_ADDRESS


def stop_live_bridge() -> None:
    global _LIVE_SERVER, _LIVE_THREAD, _LIVE_ADDRESS
    if bpy.app.timers.is_registered(_pump_live_queue):
        bpy.app.timers.unregister(_pump_live_queue)
    if _LIVE_SERVER is not None:
        try:
            _LIVE_SERVER.shutdown()
            _LIVE_SERVER.server_close()
        except Exception:
            pass
    _LIVE_SERVER = None
    _LIVE_THREAD = None
    _LIVE_ADDRESS = None
    print("[MISCAST Connector] Live TCP Bridge stopped.", flush=True)


# ---------------------------------------------------------------------------
# Synchronous Headless TCP Daemon (for blender.exe --background)
# ---------------------------------------------------------------------------

def run_headless_daemon(host: str = "127.0.0.1", port: int = 7982) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((host, port))
    srv.listen(4)
    print(f"[MISCAST Connector] Headless daemon listening on {host}:{port}", flush=True)

    should_quit = False
    try:
        while not should_quit:
            conn, _addr = srv.accept()
            with conn:
                rfile = conn.makefile("r", encoding="utf-8", errors="replace")
                wfile = conn.makefile("w", encoding="utf-8")
                for line in rfile:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    try:
                        payload = json.loads(stripped)
                    except json.JSONDecodeError as exc:
                        wfile.write(json.dumps({"id": None, "ok": False, "error": {"message": str(exc)}}) + "\n")
                        wfile.flush()
                        continue

                    if payload.get("method") == "__shutdown__":
                        wfile.write(json.dumps({"id": payload.get("id"), "ok": True, "result": {"bye": True}}) + "\n")
                        wfile.flush()
                        should_quit = True
                        break

                    resp = core.handle_rpc_payload(payload)
                    wfile.write(json.dumps(resp) + "\n")
                    wfile.flush()
    finally:
        srv.close()


# ---------------------------------------------------------------------------
# Blender UI Properties, Operators & N-Panel (View3D > MISCAST)
# ---------------------------------------------------------------------------

class MISCAST_PG_Settings(bpy.types.PropertyGroup):
    project_root: StringProperty(
        name="Project Root",
        description="Lokasi folder proyek Unity MISCAST",
        default=core.DEFAULT_PROJECT_ROOT,
        subtype="DIR_PATH",
    )
    asset_name: StringProperty(
        name="Asset Name",
        description="Nama berkas FBX tujuan di Assets/_Game/Art/Models",
        default="",
    )
    asset_kind: EnumProperty(
        name="Asset Kind",
        items=[
            ("auto", "Otomatis", "Deteksi otomatis dari Armature/Mesh"),
            ("character", "Karakter / NPC", "Karakter ber-Armature dan NLA klip"),
            ("enemy", "Musuh / Boss", "Musuh ber-Armature atau prop tempur"),
            ("prop", "Senjata / Prop", "Mesh statis tanpa Armature"),
        ],
        default="auto",
    )
    bridge_port: IntProperty(
        name="Port Kontrol",
        default=int(os.environ.get("BLENDER_CONTROL_PORT", "7981")),
        min=1024,
        max=65535,
    )
    bake_animations: BoolProperty(
        name="Rekam Animasi NLA",
        description="Sertakan seluruh strip animasi NLA saat ekspor FBX ber-Armature",
        default=True,
    )


class MISCAST_OT_ToggleBridge(bpy.types.Operator):
    bl_idname = "miscast.toggle_bridge"
    bl_label = "Toggle Live Bridge"
    bl_description = "Nyalakan atau matikan koneksi kontrol langsung dengan Antigravity dan Unity"

    def execute(self, context: bpy.types.Context):
        settings = context.scene.miscast_connector
        if _LIVE_SERVER is not None:
            stop_live_bridge()
            self.report({"INFO"}, "MISCAST Live Bridge dihentikan.")
        else:
            addr = start_live_bridge("127.0.0.1", settings.bridge_port)
            self.report({"INFO"}, f"MISCAST Live Bridge aktif di {addr}")
        return {"FINISHED"}


class MISCAST_OT_SetupIsoStage(bpy.types.Operator):
    bl_idname = "miscast.setup_iso_stage"
    bl_label = "Atur Kamera Isometrik 38° & Tinta Sumi"
    bl_description = "Siapkan kamera orthographic 38 derajat, garis Freestyle Sumi Ink, dan pencahayaan 3 titik"

    def execute(self, context: bpy.types.Context):
        core.cmd_apply_sumi_palette({"include_defaults": True})
        res = core.cmd_setup_isometric_stage({})
        self.report({"INFO"}, f"Panggung siap: kamera {res['camera']} (pitch {res['pitchDeg']} deg).")
        return {"FINISHED"}


class MISCAST_OT_ValidateAssets(bpy.types.Operator):
    bl_idname = "miscast.validate_assets"
    bl_label = "Validasi Aset"
    bl_description = "Periksa skala, penamaan, material, pijakan kaki Z=0, dan klip NLA sebelum ekspor"

    def execute(self, context: bpy.types.Context):
        global _LAST_VALIDATION_SUMMARY
        settings = context.scene.miscast_connector
        selected = [o.name for o in context.selected_objects if o.type in ("MESH", "ARMATURE")]
        res = core.cmd_validate_assets(
            {
                "object_names": selected if selected else None,
                "asset_kind": settings.asset_kind,
            }
        )
        err_n = len(res["errors"])
        warn_n = len(res["warnings"])
        if res["passed"]:
            _LAST_VALIDATION_SUMMARY = f"Lolos ({res['scannedCount']} objek, {warn_n} catatan)."
            self.report({"INFO"}, _LAST_VALIDATION_SUMMARY)
            return {"FINISHED"}

        first_err = res["errors"][0]
        _LAST_VALIDATION_SUMMARY = f"Gagal: {err_n} masalah ({first_err['object']}: {first_err['details']})"
        for e in res["errors"]:
            print(f"[MISCAST VALIDATION ERROR] {e['object']} [{e['rule']}]: {e['details']} -> {e['suggestedFix']}")
        self.report({"WARNING"}, _LAST_VALIDATION_SUMMARY)
        return {"CANCELLED"}


class MISCAST_OT_ExportUnityFbx(bpy.types.Operator):
    bl_idname = "miscast.export_unity_fbx"
    bl_label = "Ekspor FBX ke Unity MISCAST"
    bl_description = "Validasi lalu ekspor aset terpilih atau scene ke Assets/_Game/Art/Models"

    def execute(self, context: bpy.types.Context):
        global _LAST_VALIDATION_SUMMARY
        settings = context.scene.miscast_connector
        selected = [o.name for o in context.selected_objects if o.type in ("MESH", "ARMATURE")]
        res = core.cmd_export_unity_fbx(
            {
                "project_root": settings.project_root,
                "asset_name": settings.asset_name.strip() or None,
                "object_names": selected if selected else None,
                "asset_kind": settings.asset_kind,
                "bake_animations": settings.bake_animations,
            }
        )
        if not res.get("exported"):
            err_n = len(res["validation"]["errors"])
            _LAST_VALIDATION_SUMMARY = f"Ekspor ditahan: perbaiki {err_n} temuan validasi."
            self.report({"WARNING"}, _LAST_VALIDATION_SUMMARY)
            return {"CANCELLED"}

        _LAST_VALIDATION_SUMMARY = f"Terekspor: {os.path.basename(res['fbxPath'])}"
        self.report({"INFO"}, f"Berhasil diekspor ke {res['fbxPath']}")
        return {"FINISHED"}


class MISCAST_PT_MainPanel(bpy.types.Panel):
    bl_label = "MISCAST 3D Connector"
    bl_idname = "MISCAST_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "MISCAST"

    def draw(self, context: bpy.types.Context) -> None:
        layout = self.layout
        settings = context.scene.miscast_connector

        box_conn = layout.box()
        if _LIVE_SERVER is not None:
            box_conn.label(text=f"Live Bridge Aktif ({_LIVE_ADDRESS})", icon="LINKED")
            box_conn.operator("miscast.toggle_bridge", text="Matikan Koneksi Live", icon="UNLINKED")
        else:
            box_conn.label(text="Live Bridge Nonaktif", icon="UNLINKED")
            box_conn.prop(settings, "bridge_port")
            box_conn.operator("miscast.toggle_bridge", text="Aktifkan Koneksi Live", icon="PLAY")

        box_stage = layout.box()
        box_stage.label(text="Panggung & Gaya Tinta Sumi", icon="SHADING_RENDERED")
        box_stage.operator("miscast.setup_iso_stage", icon="CAMERA_DATA")

        box_exp = layout.box()
        box_exp.label(text="Handoff ke Unity MISCAST", icon="EXPORT")
        box_exp.prop(settings, "project_root", text="Proyek")
        box_exp.prop(settings, "asset_name", text="Nama FBX")
        box_exp.prop(settings, "asset_kind", text="Jenis")
        box_exp.prop(settings, "bake_animations")
        box_exp.operator("miscast.validate_assets", icon="CHECKMARK")
        box_exp.operator("miscast.export_unity_fbx", icon="EXPORT")
        box_exp.label(text=_LAST_VALIDATION_SUMMARY, icon="INFO")


_CLASSES = (
    MISCAST_PG_Settings,
    MISCAST_OT_ToggleBridge,
    MISCAST_OT_SetupIsoStage,
    MISCAST_OT_ValidateAssets,
    MISCAST_OT_ExportUnityFbx,
    MISCAST_PT_MainPanel,
)


def register() -> None:
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.miscast_connector = PointerProperty(type=MISCAST_PG_Settings)


def unregister() -> None:
    stop_live_bridge()
    if hasattr(bpy.types.Scene, "miscast_connector"):
        del bpy.types.Scene.miscast_connector
    for cls in reversed(_CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass


def install_into_user_addons() -> Dict[str, Any]:
    user_addons = bpy.utils.user_resource("SCRIPTS", path="addons", create=True)
    dst_addon = os.path.join(user_addons, "miscast_blender_addon.py")
    dst_core = os.path.join(user_addons, "miscast_blender_core.py")

    shutil.copy2(os.path.abspath(__file__), dst_addon)
    shutil.copy2(os.path.join(_THIS_DIR, "miscast_blender_core.py"), dst_core)

    bpy.ops.preferences.addon_enable(module="miscast_blender_addon")
    bpy.ops.wm.save_userpref()
    return {"installedAddon": dst_addon, "installedCore": dst_core}


def _parse_cli_after_double_dash() -> None:
    if "--" not in sys.argv:
        return
    args = sys.argv[sys.argv.index("--") + 1 :]
    idx = 0
    live_port: Optional[int] = None
    headless_port: Optional[int] = None
    do_install = False
    do_export = False
    do_new_asset: Optional[str] = None
    preset = "character"
    asset_name: Optional[str] = None
    project_root: Optional[str] = None

    while idx < len(args):
        tok = args[idx]
        if tok == "--live-port" and idx + 1 < len(args):
            live_port = int(args[idx + 1])
            idx += 2
        elif tok == "--headless-port" and idx + 1 < len(args):
            headless_port = int(args[idx + 1])
            idx += 2
        elif tok == "--install-addon":
            do_install = True
            idx += 1
        elif tok == "--export-fbx":
            do_export = True
            idx += 1
        elif tok == "--new-asset" and idx + 1 < len(args):
            do_new_asset = args[idx + 1]
            idx += 2
        elif tok == "--preset" and idx + 1 < len(args):
            preset = args[idx + 1]
            idx += 2
        elif tok == "--asset-name" and idx + 1 < len(args):
            asset_name = args[idx + 1]
            idx += 2
        elif tok == "--project-root" and idx + 1 < len(args):
            project_root = args[idx + 1]
            idx += 2
        else:
            idx += 1

    if do_install:
        info = install_into_user_addons()
        print("MISCAST_ADDON_INSTALLED:" + json.dumps(info), flush=True)
        return

    if do_new_asset:
        res = core.cmd_new_miscast_scene(
            {
                "asset_name": do_new_asset,
                "preset": preset,
                "save_blend": True,
                "project_root": project_root,
            }
        )
        print("MISCAST_NEW_ASSET_OK:" + json.dumps(res), flush=True)
        return

    if do_export:
        res = core.cmd_export_unity_fbx(
            {
                "asset_name": asset_name,
                "project_root": project_root,
            }
        )
        print("MISCAST_EXPORT_RESULT:" + json.dumps(res), flush=True)
        if not res.get("exported"):
            sys.exit(2)
        return

    if headless_port is not None:
        run_headless_daemon("127.0.0.1", headless_port)
        return

    if live_port is not None and not bpy.app.background:
        try:
            register()
        except ValueError:
            pass
        start_live_bridge("127.0.0.1", live_port)


if __name__ == "__main__":
    _parse_cli_after_double_dash()
