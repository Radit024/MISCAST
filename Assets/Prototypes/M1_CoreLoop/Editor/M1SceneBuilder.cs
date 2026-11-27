using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;

namespace Miscast.Prototypes.M1.Editor
{
    /// <summary>
    /// Pre-bakes all 3D greybox arena meshes, Camp stations, Player visuals, URP materials, Isometric Camera framing,
    /// and uGUI HUD directly into Assets/Prototypes/M1_CoreLoop/M1_CoreLoop.unity so the scene is visibly populated in Edit Mode
    /// AND automatically opens M1_CoreLoop.unity when the project boots onto an untitled/starter scene.
    /// </summary>
    [InitializeOnLoad]
    public static class M1SceneBuilder
    {
        public const string SceneAssetPath = "Assets/Prototypes/M1_CoreLoop/M1_CoreLoop.unity";
        public const string MaterialsFolderPath = "Assets/Prototypes/M1_CoreLoop/Materials";
        private const string AutoOpenedSessionKey = "Miscast.M1.AutoOpenedScene";

        static M1SceneBuilder()
        {
            EditorApplication.delayCall += TryAutoOpenM1SceneOnEditorStartup;
        }

        private static void TryAutoOpenM1SceneOnEditorStartup()
        {
            if (Application.isBatchMode || EditorApplication.isPlayingOrWillChangePlaymode)
            {
                return;
            }

            if (SessionState.GetBool(AutoOpenedSessionKey, false))
            {
                return;
            }
            SessionState.SetBool(AutoOpenedSessionKey, true);

            if (!File.Exists(SceneAssetPath))
            {
                return;
            }

            Scene active = SceneManager.GetActiveScene();
            if (string.IsNullOrEmpty(active.path) || active.path == "Assets/Scenes/GetStarted_Scene.unity")
            {
                if (!active.isDirty)
                {
                    EditorSceneManager.OpenScene(SceneAssetPath, OpenSceneMode.Single);
                    FrameSceneViewOnArena();
                }
            }
        }

        [MenuItem("MISCAST/Prototype M1/Build and Open M1 Scene")]
        public static void BuildAndOpenMenu()
        {
            BuildSceneInternal();
            AssetDatabase.SaveAssets();
            FrameSceneViewOnArena();
            Debug.Log($"[MISCAST M1] Scene pre-baked and opened at {SceneAssetPath}. Press Play to start!");
        }

        public static void BuildSceneBatch()
        {
            BuildSceneInternal();
            AssetDatabase.SaveAssets();
        }

        private static void BuildSceneInternal()
        {
            EnsureFolderExists("Assets/Prototypes");
            EnsureFolderExists("Assets/Prototypes/M1_CoreLoop");
            EnsureFolderExists(MaterialsFolderPath);

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // 1. Directional Light
            GameObject lightGo = new GameObject("Directional Light");
            Light dirLight = lightGo.AddComponent<Light>();
            dirLight.type = LightType.Directional;
            dirLight.color = new Color(0.92f, 0.89f, 0.84f);
            dirLight.intensity = 1.2f;
            lightGo.transform.rotation = Quaternion.Euler(48f, -35f, 0f);
            TryAddUrpComponent(lightGo, "UnityEngine.Rendering.Universal.UniversalAdditionalLightData, Unity.RenderPipelines.Universal.Runtime");

            // 2. Isometric Camera (positioned & angled right in Edit Mode!)
            GameObject camGo = new GameObject("Main Camera");
            camGo.tag = "MainCamera";
            Camera cam = camGo.AddComponent<Camera>();
            camGo.AddComponent<AudioListener>();
            TryAddUrpComponent(camGo, "UnityEngine.Rendering.Universal.UniversalAdditionalCameraData, Unity.RenderPipelines.Universal.Runtime");
            M1IsometricCamera isoCam = camGo.AddComponent<M1IsometricCamera>();

            // 3. Player (with visible 3D maroon/navy raglan torso, sword, and aura serialized in Edit Mode!)
            GameObject playerGo = new GameObject("Player_Miscast");
            playerGo.transform.position = new Vector3(0f, 0f, -0.5f);
            playerGo.transform.forward = Vector3.forward;
            playerGo.AddComponent<M1InputReader>();
            M1PlayerController player = playerGo.AddComponent<M1PlayerController>();
            player.EnsureVisualsBuilt(GetOrCreateMaterialAsset);
            player.SetCameraReference(cam);

            // 4. Run Manager + Full Visible 3D Greybox Camp & Arena serialized in Edit Mode!
            GameObject runGo = new GameObject("M1_RunManager");
            M1RunManager runManager = runGo.AddComponent<M1RunManager>();
            runManager.EnsureEnvironmentBuilt(GetOrCreateMaterialAsset);
            runManager.Bind(player, isoCam);

            // 5. EventSystem (with InputSystemUIInputModule per game-ui-ux Gotcha #4!)
            GameObject eventSystemGo = new GameObject("EventSystem");
            eventSystemGo.AddComponent<EventSystem>();
            eventSystemGo.AddComponent<InputSystemUIInputModule>();

            // 6. Prototype HUD (with full visible uGUI Canvas cards serialized in Edit Mode!)
            GameObject hudGo = new GameObject("M1_HUD", typeof(RectTransform));
            M1PrototypeHud hud = hudGo.AddComponent<M1PrototypeHud>();
            hud.EnsureHudBuilt();
            hud.Bind(player, runManager);

            isoCam.BindTarget(player);
            isoCam.SnapToTarget();

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, SceneAssetPath);
        }

        private static Material GetOrCreateMaterialAsset(string matName, Color color)
        {
            string assetPath = $"{MaterialsFolderPath}/{matName}.mat";
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(assetPath);
            if (mat == null)
            {
                Shader shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) shader = Shader.Find("Standard");
                if (shader == null) shader = Shader.Find("Sprites/Default");

                mat = new Material(shader) { name = matName };
                M1PlayerController.ApplyMaterialColor(mat, color);
                AssetDatabase.CreateAsset(mat, assetPath);
            }
            else
            {
                M1PlayerController.ApplyMaterialColor(mat, color);
                EditorUtility.SetDirty(mat);
            }
            return mat;
        }

        private static void EnsureFolderExists(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path)?.Replace("\\", "/") ?? "Assets";
            string folderName = Path.GetFileName(path);
            AssetDatabase.CreateFolder(parent, folderName);
        }

        private static void FrameSceneViewOnArena()
        {
            SceneView view = SceneView.lastActiveSceneView;
            if (view != null)
            {
                view.LookAt(new Vector3(0f, 0.5f, 0f), Quaternion.Euler(38f, 45f, 0f), 18f);
                view.Repaint();
            }
        }

        private static void TryAddUrpComponent(GameObject target, string assemblyQualifiedName)
        {
            Type urpType = Type.GetType(assemblyQualifiedName);
            if (urpType != null && target.GetComponent(urpType) == null)
            {
                target.AddComponent(urpType);
            }
        }
    }
}
