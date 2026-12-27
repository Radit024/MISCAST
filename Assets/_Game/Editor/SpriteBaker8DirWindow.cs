using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using UnityEditor;
using UnityEngine;

namespace Miscast.Game.Editor
{
    [Serializable]
    public class SpriteBakeManifest
    {
        public string characterId;
        public int cellResolution;
        public int sampleFps;
        public float cameraPitchDegrees;
        public int directionCount = 8;
        public List<SpriteBakeSheetEntry> sheets = new List<SpriteBakeSheetEntry>();
    }

    [Serializable]
    public class SpriteBakeSheetEntry
    {
        public string clipName;
        public string assetPath;
        public int columns;
        public int rows;
        public int totalSprites;
    }

    /// <summary>
    /// One-click 8-Direction 3D-to-2D Sprite Sheet Baker per docs/features/sprite-baker/design.md (D-007).
    /// Renders any 3D character prefab or FBX model from fixed 38-deg orthographic camera across 8 yaws at 30 fps
    /// into transparent PNG atlases with automatic SpriteImportMode.Multiple slicing.
    /// </summary>
    public class SpriteBaker8DirWindow : EditorWindow
    {
        private const string PrefKeyCharacterId = "MISCAST.SpriteBaker.CharacterId";
        private const string PrefKeyCellSize = "MISCAST.SpriteBaker.CellSize";
        private const string PrefKeyFps = "MISCAST.SpriteBaker.Fps";
        private const string PrefKeyPitch = "MISCAST.SpriteBaker.Pitch";
        private const string PrefKeyOutputFolder = "MISCAST.SpriteBaker.OutputFolder";
        private const int IsolatedBakeLayer = 31;

        private static readonly string[] DirectionNames = { "S", "SW", "W", "NW", "N", "NE", "E", "SE" };

        [SerializeField] private GameObject targetAsset;
        [SerializeField] private string characterId = "Hero_Miscast";
        [SerializeField] private int cellResolution = 256;
        [SerializeField] private int sampleFps = 30;
        [SerializeField] private float cameraPitchDegrees = 38f;
        [SerializeField] private float boundsPaddingFraction = 0.16f;
        [SerializeField] private string outputRootFolder = "Assets/_Game/Art/BakedSprites";

        private string _lastStatusMessage = string.Empty;
        private MessageType _lastMessageType = MessageType.Info;

        [MenuItem("MISCAST/Art Pipeline/8-Direction Sprite Baker")]
        public static void ShowWindow()
        {
            var win = GetWindow<SpriteBaker8DirWindow>("8-Dir Sprite Baker");
            win.minSize = new Vector2(420f, 340f);
        }

        private void OnEnable()
        {
            characterId = EditorPrefs.GetString(PrefKeyCharacterId, characterId);
            cellResolution = EditorPrefs.GetInt(PrefKeyCellSize, cellResolution);
            sampleFps = EditorPrefs.GetInt(PrefKeyFps, sampleFps);
            cameraPitchDegrees = EditorPrefs.GetFloat(PrefKeyPitch, cameraPitchDegrees);
            outputRootFolder = EditorPrefs.GetString(PrefKeyOutputFolder, outputRootFolder);

            if (targetAsset == null)
            {
                targetAsset = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Game/Prefabs/Hero_Miscast_3D.prefab");
                if (targetAsset == null)
                {
                    targetAsset = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Game/Art/Models/Hero_Miscast.fbx");
                }
            }
        }

        private void OnGUI()
        {
            EditorGUILayout.Space(6f);
            EditorGUILayout.LabelField("MISCAST 8-Direction Sprite Baker (D-007)", EditorStyles.boldLabel);
            EditorGUILayout.HelpBox(
                "Merekam model/prefab karakter 3D dari kamera orthographic tetap ke 8 arah mata angin dan menyimpannya sebagai sprite sheet PNG transparan siap pakai.",
                MessageType.None);

            EditorGUILayout.Space(6f);
            EditorGUI.BeginChangeCheck();

            targetAsset = (GameObject)EditorGUILayout.ObjectField(
                new GUIContent("Target 3D Model / Prefab", "Prefab atau FBX karakter 3D yang akan direkam."),
                targetAsset,
                typeof(GameObject),
                allowSceneObjects: false);

            characterId = EditorGUILayout.TextField(
                new GUIContent("Character ID", "Awalan nama berkas keluaran PNG dan manifes JSON."),
                characterId);

            cellResolution = EditorGUILayout.IntPopup(
                "Ukuran Sel (px)",
                cellResolution,
                new[] { "128 x 128", "256 x 256", "384 x 384", "512 x 512" },
                new[] { 128, 256, 384, 512 });

            sampleFps = EditorGUILayout.IntSlider(
                new GUIContent("Sample FPS", "Jumlah sampel per detik untuk tiap klip animasi (baku: 30 fps)."),
                sampleFps,
                8,
                60);

            cameraPitchDegrees = EditorGUILayout.Slider(
                new GUIContent("Sudut Tunduk Kamera", "Sudut pitch kamera isometrik (baku: 38 derajat)."),
                cameraPitchDegrees,
                25f,
                60f);

            boundsPaddingFraction = EditorGUILayout.Slider(
                new GUIContent("Ruang Aman Tepi", "Batas ekstra di sekeliling siluet agar pedang dan garis tinta tidak terpotong."),
                boundsPaddingFraction,
                0.08f,
                0.35f);

            outputRootFolder = EditorGUILayout.TextField(
                new GUIContent("Folder Keluaran", "Folder proyek tempat sprite sheet disimpan."),
                outputRootFolder);

            if (EditorGUI.EndChangeCheck())
            {
                EditorPrefs.SetString(PrefKeyCharacterId, characterId);
                EditorPrefs.SetInt(PrefKeyCellSize, cellResolution);
                EditorPrefs.SetInt(PrefKeyFps, sampleFps);
                EditorPrefs.SetFloat(PrefKeyPitch, cameraPitchDegrees);
                EditorPrefs.SetString(PrefKeyOutputFolder, outputRootFolder);
            }

            EditorGUILayout.Space(10f);
            using (new EditorGUI.DisabledScope(targetAsset == null || string.IsNullOrWhiteSpace(characterId)))
            {
                if (GUILayout.Button("Bake 8-Direction Sprite Sheets", GUILayout.Height(36f)))
                {
                    try
                    {
                        SpriteBakeManifest manifest = BakeCharacterToSpriteSheets(
                            targetAsset,
                            characterId.Trim(),
                            outputRootFolder.Trim(),
                            cellResolution,
                            sampleFps,
                            cameraPitchDegrees,
                            boundsPaddingFraction);

                        _lastMessageType = MessageType.Info;
                        _lastStatusMessage = $"Berhasil merekam {manifest.sheets.Count} lembar sprite 8 arah untuk '{manifest.characterId}' di {outputRootFolder}/{manifest.characterId}.";
                    }
                    catch (Exception ex)
                    {
                        _lastMessageType = MessageType.Error;
                        _lastStatusMessage = $"Gagal merekam sprite: {ex.Message}";
                        Debug.LogException(ex);
                    }
                }
            }

            if (!string.IsNullOrEmpty(_lastStatusMessage))
            {
                EditorGUILayout.Space(6f);
                EditorGUILayout.HelpBox(_lastStatusMessage, _lastMessageType);
            }
        }

        public static SpriteBakeManifest BakeCharacterToSpriteSheets(
            GameObject sourceAsset,
            string charId,
            string outputRoot = "Assets/_Game/Art/BakedSprites",
            int cellSize = 256,
            int fps = 30,
            float pitchDegrees = 38f,
            float paddingFraction = 0.16f)
        {
            if (sourceAsset == null) throw new ArgumentNullException(nameof(sourceAsset));
            if (string.IsNullOrWhiteSpace(charId)) charId = sourceAsset.name;

            cellSize = Mathf.Clamp(cellSize, 64, 1024);
            fps = Mathf.Clamp(fps, 4, 60);

            string charFolder = $"{outputRoot.TrimEnd('/')}/{charId}";
            EnsureAssetFolderExists(charFolder);

            Vector3 stageOrigin = new Vector3(5000f, 5000f, 5000f);
            GameObject stageRoot = new GameObject("__SpriteBakerStage_Temp") { hideFlags = HideFlags.HideAndDontSave };
            stageRoot.transform.position = stageOrigin;

            GameObject subject = Instantiate(sourceAsset, stageOrigin, Quaternion.identity, stageRoot.transform);
            subject.name = charId;
            SetLayerRecursively(subject, IsolatedBakeLayer);

            GameObject keyLightGo = new GameObject("BakeKeyLight");
            keyLightGo.transform.SetParent(stageRoot.transform, false);
            keyLightGo.transform.localRotation = Quaternion.Euler(48f, -35f, 0f);
            Light keyLight = keyLightGo.AddComponent<Light>();
            keyLight.type = LightType.Directional;
            keyLight.color = new Color(0.98f, 0.96f, 0.92f);
            keyLight.intensity = 1.25f;
            keyLight.cullingMask = 1 << IsolatedBakeLayer;
            keyLight.shadows = LightShadows.None;

            GameObject camGo = new GameObject("BakeCamera");
            camGo.transform.SetParent(stageRoot.transform, false);
            Camera cam = camGo.AddComponent<Camera>();
            cam.orthographic = true;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0f, 0f, 0f, 0f);
            cam.cullingMask = 1 << IsolatedBakeLayer;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 40f;
            cam.allowHDR = false;
            cam.allowMSAA = false;
            DisableUrpPostProcessing(camGo);

            RenderTexture rt = new RenderTexture(cellSize, cellSize, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            rt.Create();

            var manifest = new SpriteBakeManifest
            {
                characterId = charId,
                cellResolution = cellSize,
                sampleFps = fps,
                cameraPitchDegrees = pitchDegrees,
                directionCount = 8
            };

            try
            {
                List<AnimationClip> clips = DiscoverAnimationClips(sourceAsset, subject);
                Bounds maxBounds = ComputeWorstCaseBounds(subject, clips);
                float halfHeight = Mathf.Max(maxBounds.extents.y, maxBounds.extents.x, maxBounds.extents.z, 0.5f);
                cam.orthographicSize = halfHeight * (1f + Mathf.Clamp(paddingFraction, 0.08f, 0.45f));

                Vector3 focusCenter = new Vector3(stageOrigin.x, maxBounds.center.y, stageOrigin.z);
                cam.transform.rotation = Quaternion.Euler(pitchDegrees, 0f, 0f);
                cam.transform.position = focusCenter - cam.transform.forward * 12f;
                cam.targetTexture = rt;

                int totalClips = Mathf.Max(1, clips.Count);
                for (int cIdx = 0; cIdx < totalClips; cIdx++)
                {
                    AnimationClip clip = clips.Count > 0 ? clips[cIdx] : null;
                    string rawClipName = clip != null ? SanitizeClipName(clip.name, charId) : "Static";
                    int frameCount = clip != null ? Mathf.Clamp(Mathf.RoundToInt(clip.length * fps), 1, 48) : 1;

                    EditorUtility.DisplayProgressBar(
                        "MISCAST 8-Direction Sprite Baker",
                        $"Merekam {charId} - {rawClipName} ({frameCount} frame x 8 arah)...",
                        (float)cIdx / totalClips);

                    Texture2D atlas = new Texture2D(frameCount * cellSize, 8 * cellSize, TextureFormat.RGBA32, mipChain: false);
                    RenderTexture prevActive = RenderTexture.active;
                    RenderTexture.active = rt;

                    for (int dir = 0; dir < 8; dir++)
                    {
                        // Row 7 (top) = dir 0 (South / facing camera: yaw 180 so +Z faces toward camera), stepping 45 deg
                        float yaw = 180f + dir * 45f;
                        subject.transform.localPosition = Vector3.zero;
                        subject.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);

                        int atlasRowFromBottom = 7 - dir;
                        for (int f = 0; f < frameCount; f++)
                        {
                            if (clip != null)
                            {
                                float sampleTime = frameCount > 1 ? (clip.length * f) / frameCount : 0f;
                                clip.SampleAnimation(subject, sampleTime);
                            }

                            GL.Clear(true, true, new Color(0f, 0f, 0f, 0f));
                            cam.Render();
                            atlas.ReadPixels(new Rect(0, 0, cellSize, cellSize), f * cellSize, atlasRowFromBottom * cellSize, recalculateMipMaps: false);
                        }
                    }

                    RenderTexture.active = prevActive;
                    atlas.Apply(updateMipmaps: false, makeNoLongerReadable: false);

                    string pngAssetPath = $"{charFolder}/{charId}_{rawClipName}_8dir.png";
                    File.WriteAllBytes(pngAssetPath, atlas.EncodeToPNG());
                    DestroyImmediate(atlas);

                    AssetDatabase.ImportAsset(pngAssetPath, ImportAssetOptions.ForceUpdate);
                    ConfigureSlicedSpriteSheet(pngAssetPath, charId, rawClipName, frameCount, cellSize);

                    manifest.sheets.Add(new SpriteBakeSheetEntry
                    {
                        clipName = rawClipName,
                        assetPath = pngAssetPath,
                        columns = frameCount,
                        rows = 8,
                        totalSprites = frameCount * 8
                    });
                }

                string manifestPath = $"{charFolder}/{charId}_bake_manifest.json";
                File.WriteAllText(manifestPath, JsonUtility.ToJson(manifest, prettyPrint: true));
                AssetDatabase.ImportAsset(manifestPath, ImportAssetOptions.ForceUpdate);
                AssetDatabase.SaveAssets();
            }
            finally
            {
                EditorUtility.ClearProgressBar();
                cam.targetTexture = null;
                rt.Release();
                DestroyImmediate(rt);
                DestroyImmediate(stageRoot);
            }

            return manifest;
        }

        private static List<AnimationClip> DiscoverAnimationClips(GameObject sourceAsset, GameObject subjectInstance)
        {
            var result = new List<AnimationClip>();
            var seen = new HashSet<string>();

            Animator anim = subjectInstance.GetComponentInChildren<Animator>();
            if (anim != null && anim.runtimeAnimatorController != null)
            {
                foreach (AnimationClip c in anim.runtimeAnimatorController.animationClips)
                {
                    if (c != null && !c.name.StartsWith("__preview__") && seen.Add(c.name))
                    {
                        result.Add(c);
                    }
                }
            }

            // Also inspect FBX model sub-assets directly (either on sourceAsset or any SkinnedMeshRenderer sharedMesh path)
            var candidatePaths = new HashSet<string>();
            string rootPath = AssetDatabase.GetAssetPath(sourceAsset);
            if (!string.IsNullOrEmpty(rootPath)) candidatePaths.Add(rootPath);

            foreach (SkinnedMeshRenderer smr in subjectInstance.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (smr.sharedMesh != null)
                {
                    string meshPath = AssetDatabase.GetAssetPath(smr.sharedMesh);
                    if (!string.IsNullOrEmpty(meshPath)) candidatePaths.Add(meshPath);
                }
            }

            foreach (string path in candidatePaths)
            {
                foreach (UnityEngine.Object sub in AssetDatabase.LoadAllAssetsAtPath(path))
                {
                    if (sub is AnimationClip clip && !clip.name.StartsWith("__preview__") && seen.Add(clip.name))
                    {
                        result.Add(clip);
                    }
                }
            }

            return result;
        }

        private static Bounds ComputeWorstCaseBounds(GameObject subject, List<AnimationClip> clips)
        {
            Renderer[] renderers = subject.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0)
            {
                return new Bounds(subject.transform.position + Vector3.up * 0.9f, new Vector3(1.5f, 1.8f, 1.5f));
            }

            Bounds combined = renderers[0].bounds;
            void EncapsulateCurrent()
            {
                for (int i = 0; i < renderers.Length; i++)
                {
                    if (renderers[i] != null) combined.Encapsulate(renderers[i].bounds);
                }
            }

            EncapsulateCurrent();
            for (int c = 0; c < clips.Count; c++)
            {
                AnimationClip clip = clips[c];
                if (clip == null) continue;
                for (int s = 0; s <= 3; s++)
                {
                    clip.SampleAnimation(subject, clip.length * (s / 3f));
                    EncapsulateCurrent();
                }
            }

            return combined;
        }

        private static void ConfigureSlicedSpriteSheet(string assetPath, string charId, string clipName, int cols, int cellSize)
        {
            TextureImporter importer = AssetImporter.GetAtPath(assetPath) as TextureImporter;
            if (importer == null) return;

            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Multiple;
            importer.alphaIsTransparency = true;
            importer.mipmapEnabled = false;
            importer.filterMode = FilterMode.Bilinear;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
            importer.spritePixelsPerUnit = 128f;

            var so = new SerializedObject(importer);
            SerializedProperty spriteSheetSp = so.FindProperty("m_SpriteSheet.m_Sprites");
            if (spriteSheetSp != null)
            {
                spriteSheetSp.ClearArray();
                int idx = 0;
                for (int dir = 0; dir < 8; dir++)
                {
                    int rowFromBottom = 7 - dir;
                    for (int f = 0; f < cols; f++)
                    {
                        spriteSheetSp.InsertArrayElementAtIndex(idx);
                        SerializedProperty elem = spriteSheetSp.GetArrayElementAtIndex(idx);
                        elem.FindPropertyRelative("m_Name").stringValue = $"{charId}_{clipName}_{DirectionNames[dir]}_{f:00}";
                        elem.FindPropertyRelative("m_Rect").rectValue = new Rect(f * cellSize, rowFromBottom * cellSize, cellSize, cellSize);
                        elem.FindPropertyRelative("m_Alignment").intValue = (int)SpriteAlignment.Custom;
                        elem.FindPropertyRelative("m_Pivot").vector2Value = new Vector2(0.5f, 0.08f);
                        idx++;
                    }
                }
                so.ApplyModifiedPropertiesWithoutUndo();
            }

            importer.SaveAndReimport();
        }

        private static string SanitizeClipName(string raw, string charId)
        {
            int pipe = raw.LastIndexOf('|');
            if (pipe >= 0 && pipe < raw.Length - 1) raw = raw.Substring(pipe + 1);
            if (raw.StartsWith(charId + "_", StringComparison.OrdinalIgnoreCase))
            {
                raw = raw.Substring(charId.Length + 1);
            }
            foreach (char invalid in Path.GetInvalidFileNameChars())
            {
                raw = raw.Replace(invalid, '_');
            }
            return raw.Replace(' ', '_');
        }

        private static void SetLayerRecursively(GameObject go, int layer)
        {
            go.layer = layer;
            foreach (Transform child in go.transform)
            {
                SetLayerRecursively(child.gameObject, layer);
            }
        }

        private static void DisableUrpPostProcessing(GameObject camGo)
        {
            Type urpCamType = Type.GetType("UnityEngine.Rendering.Universal.UniversalAdditionalCameraData, Unity.RenderPipelines.Universal.Runtime");
            if (urpCamType == null) return;
            Component comp = camGo.GetComponent(urpCamType) ?? camGo.AddComponent(urpCamType);
            PropertyInfo postProp = urpCamType.GetProperty("renderPostProcessing", BindingFlags.Public | BindingFlags.Instance);
            postProp?.SetValue(comp, false);
        }

        private static void EnsureAssetFolderExists(string folderPath)
        {
            string[] parts = folderPath.Split('/');
            string current = parts[0];
            for (int i = 1; i < parts.Length; i++)
            {
                string next = $"{current}/{parts[i]}";
                if (!AssetDatabase.IsValidFolder(next))
                {
                    AssetDatabase.CreateFolder(current, parts[i]);
                }
                current = next;
            }
        }
    }
}
