using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Miscast.Game.Editor
{
    /// <summary>
    /// Unity Editor hub for the MISCAST Blender 5.2 Connector.
    /// Open via MISCAST > Art Pipeline > Blender 3D Connector.
    /// </summary>
    public class BlenderConnectorWindow : EditorWindow
    {
        private static readonly string[] PresetKeys =
        {
            "character",
            "enemy_swarm",
            "enemy_zoner",
            "enemy_bruiser",
            "boss",
            "weapon",
            "prop"
        };

        private static readonly string[] PresetLabels =
        {
            "Karakter / NPC (Humanoid Rig)",
            "Musuh Swarm (Ringkas & Rendah)",
            "Musuh Zoner (Ramping & Jarak Jauh)",
            "Musuh Bruiser (Besar & Berperisai)",
            "Boss Biome (Skala Besar + Rig)",
            "Senjata (Statis, Fokus Siluet)",
            "Prop Lingkungan / Kemah"
        };

        private string _newAssetName = "Enemy_Rootcrawler";
        private int _selectedPresetIndex = 1;
        private List<string> _blendFiles = new List<string>();
        private bool _liveListening;
        private Vector2 _scroll;
        private string _statusMessage = string.Empty;
        private MessageType _statusType = MessageType.Info;

        [MenuItem("MISCAST/Art Pipeline/Blender 3D Connector")]
        public static void ShowWindow()
        {
            var win = GetWindow<BlenderConnectorWindow>("Blender 3D Connector");
            win.minSize = new Vector2(480f, 440f);
        }

        private void OnEnable()
        {
            RefreshState();
        }

        private void RefreshState()
        {
            _blendFiles = BlenderConnectorService.DiscoverBlendFiles();
            _liveListening = BlenderConnectorService.IsLiveBridgeListening();
        }

        private void OnGUI()
        {
            EditorGUILayout.Space(6f);
            EditorGUILayout.LabelField("MISCAST Blender 5.2 Connector", EditorStyles.boldLabel);

            DrawConnectionSection();
            EditorGUILayout.Space(8f);
            DrawNewAssetSection();
            EditorGUILayout.Space(8f);
            DrawBlendListSection();

            if (!string.IsNullOrEmpty(_statusMessage))
            {
                EditorGUILayout.Space(6f);
                EditorGUILayout.HelpBox(_statusMessage, _statusType);
            }
        }

        private void DrawConnectionSection()
        {
            using (new EditorGUILayout.VerticalScope(EditorStyles.helpBox))
            {
                EditorGUILayout.LabelField("Koneksi Blender 5.2", EditorStyles.boldLabel);

                string curPath = BlenderConnectorService.BlenderExecutablePath;
                string newPath = EditorGUILayout.TextField("Folder / Exe Blender", curPath);
                if (newPath != curPath)
                {
                    BlenderConnectorService.BlenderExecutablePath = newPath;
                }

                int curPort = BlenderConnectorService.LivePort;
                int newPort = EditorGUILayout.IntField("Port Live Bridge", curPort);
                if (newPort != curPort)
                {
                    BlenderConnectorService.LivePort = newPort;
                }

                bool exeOk = BlenderConnectorService.IsBlenderExecutableAvailable();
                string exeStatus = exeOk ? "Blender 5.2 siap digunakan." : "Berkas blender.exe tidak ditemukan.";
                string liveStatus = _liveListening
                    ? $"Jembatan Live aktif di 127.0.0.1:{BlenderConnectorService.LivePort}"
                    : $"Jembatan Live belum berjalan (port {BlenderConnectorService.LivePort})";

                EditorGUILayout.LabelField($"Status Aplikasi: {exeStatus}");
                EditorGUILayout.LabelField($"Status Live: {liveStatus}");

                EditorGUILayout.Space(4f);
                using (new EditorGUILayout.HorizontalScope())
                {
                    using (new EditorGUI.DisabledScope(!exeOk))
                    {
                        if (GUILayout.Button("Buka Blender Live", GUILayout.Height(28f)))
                        {
                            try
                            {
                                BlenderConnectorService.OpenInBlenderLive();
                                SetStatus("Blender Live diluncurkan dengan jembatan MISCAST aktif.", MessageType.Info);
                            }
                            catch (Exception ex)
                            {
                                SetStatus($"Gagal membuka Blender: {ex.Message}", MessageType.Error);
                            }
                        }

                        if (GUILayout.Button("Pasang Add-on Blender", GUILayout.Height(28f)))
                        {
                            try
                            {
                                BlenderProcessResult res = BlenderConnectorService.InstallAddonToBlenderPreferences();
                                if (res.Succeeded)
                                {
                                    SetStatus("Add-on MISCAST terpasang dan diaktifkan di Blender 5.2.", MessageType.Info);
                                }
                                else
                                {
                                    SetStatus($"Pemasangan add-on gagal: {res.StandardError}", MessageType.Error);
                                }
                            }
                            catch (Exception ex)
                            {
                                SetStatus($"Pemasangan add-on gagal: {ex.Message}", MessageType.Error);
                            }
                        }
                    }

                    if (GUILayout.Button("Segarkan", GUILayout.Width(84f), GUILayout.Height(28f)))
                    {
                        RefreshState();
                    }
                }
            }
        }

        private void DrawNewAssetSection()
        {
            using (new EditorGUILayout.VerticalScope(EditorStyles.helpBox))
            {
                EditorGUILayout.LabelField("Buat Template Desain 3D Baru", EditorStyles.boldLabel);
                _newAssetName = EditorGUILayout.TextField("Nama Aset", _newAssetName);
                _selectedPresetIndex = EditorGUILayout.Popup("Preset Skala & Rig", _selectedPresetIndex, PresetLabels);

                using (new EditorGUI.DisabledScope(!BlenderConnectorService.IsBlenderExecutableAvailable() || string.IsNullOrWhiteSpace(_newAssetName)))
                {
                    if (GUILayout.Button("Buat .blend Template & Buka di Blender Live", GUILayout.Height(28f)))
                    {
                        try
                        {
                            string safeName = BlenderConnectorService.SanitizeAssetName(_newAssetName);
                            string preset = PresetKeys[_selectedPresetIndex];
                            BlenderProcessResult res = BlenderConnectorService.CreateNewAssetBlend(safeName, preset);
                            if (res.Succeeded)
                            {
                                string blendPath = Path.Combine(BlenderConnectorService.ArtSourceBlenderDir, $"{safeName}.blend");
                                RefreshState();
                                BlenderConnectorService.OpenInBlenderLive(blendPath);
                                SetStatus($"Template '{safeName}.blend' dibuat dan dibuka di Blender Live.", MessageType.Info);
                            }
                            else
                            {
                                SetStatus($"Gagal membuat template: {res.StandardError}", MessageType.Error);
                            }
                        }
                        catch (Exception ex)
                        {
                            SetStatus($"Gagal membuat template: {ex.Message}", MessageType.Error);
                        }
                    }
                }
            }
        }

        private void DrawBlendListSection()
        {
            EditorGUILayout.LabelField($"Sumber Desain 3D ({_blendFiles.Count} berkas di ArtSource/Blender)", EditorStyles.boldLabel);

            if (_blendFiles.Count == 0)
            {
                EditorGUILayout.HelpBox("Belum ada berkas .blend di ArtSource/Blender. Buat template baru di atas atau desain lewat Antigravity.", MessageType.Info);
                return;
            }

            _scroll = EditorGUILayout.BeginScrollView(_scroll);
            foreach (string blendPath in _blendFiles)
            {
                string fileName = Path.GetFileName(blendPath);
                string stem = Path.GetFileNameWithoutExtension(blendPath);
                string fbxAssetPath = BlenderConnectorService.GetExpectedFbxAssetPath(blendPath);
                bool fbxExists = File.Exists(Path.Combine(BlenderConnectorService.ProjectRoot, fbxAssetPath));
                BlenderSyncManifest manifest = BlenderConnectorService.TryReadSyncManifestForStem(stem);

                using (new EditorGUILayout.VerticalScope(EditorStyles.helpBox))
                {
                    using (new EditorGUILayout.HorizontalScope())
                    {
                        EditorGUILayout.LabelField(fileName, EditorStyles.boldLabel);
                        GUILayout.FlexibleSpace();
                        string syncLabel = manifest != null
                            ? $"{manifest.triangleCount} tri, {manifest.clips.Count} klip"
                            : (fbxExists ? "FBX tersedia" : "Belum diekspor");
                        EditorGUILayout.LabelField(syncLabel, EditorStyles.miniLabel, GUILayout.Width(135f));
                    }

                    using (new EditorGUILayout.HorizontalScope())
                    {
                        if (GUILayout.Button("Buka Live", GUILayout.Height(24f)))
                        {
                            try
                            {
                                BlenderConnectorService.OpenInBlenderLive(blendPath);
                                SetStatus($"Membuka {fileName} di Blender Live.", MessageType.Info);
                            }
                            catch (Exception ex)
                            {
                                SetStatus($"Gagal membuka {fileName}: {ex.Message}", MessageType.Error);
                            }
                        }

                        if (GUILayout.Button("Sinkron FBX", GUILayout.Height(24f)))
                        {
                            try
                            {
                                BlenderProcessResult res = BlenderConnectorService.ExportBlendToUnityFbx(blendPath);
                                if (res.Succeeded)
                                {
                                    RefreshState();
                                    SetStatus($"Berhasil mengekspor {stem}.fbx ke Assets/_Game/Art/Models.", MessageType.Info);
                                }
                                else
                                {
                                    SetStatus($"Ekspor {fileName} gagal. Periksa Console Unity untuk detail validasi.", MessageType.Warning);
                                    Debug.LogWarning($"[MISCAST BlenderConnector] Export output:\n{res.StandardOutput}\n{res.StandardError}");
                                }
                            }
                            catch (Exception ex)
                            {
                                SetStatus($"Ekspor gagal: {ex.Message}", MessageType.Error);
                            }
                        }

                        using (new EditorGUI.DisabledScope(!fbxExists))
                        {
                            if (GUILayout.Button("Bake 8-Dir", GUILayout.Height(24f)))
                            {
                                GameObject asset = AssetDatabase.LoadAssetAtPath<GameObject>(fbxAssetPath);
                                if (asset != null)
                                {
                                    SpriteBakeManifest bake = SpriteBaker8DirWindow.BakeCharacterToSpriteSheets(asset, stem);
                                    SetStatus($"Berhasil merekam {bake.sheets.Count} lembar sprite 8 arah untuk '{stem}'.", MessageType.Info);
                                }
                                else
                                {
                                    SetStatus($"Model FBX belum termuat di {fbxAssetPath}.", MessageType.Warning);
                                }
                            }
                        }
                    }
                }
            }
            EditorGUILayout.EndScrollView();
        }

        private void SetStatus(string msg, MessageType type)
        {
            _statusMessage = msg;
            _statusType = type;
            Repaint();
        }
    }
}
