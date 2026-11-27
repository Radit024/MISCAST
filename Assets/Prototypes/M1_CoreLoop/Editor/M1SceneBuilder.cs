using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Miscast.Prototypes.M1.Editor
{
    /// <summary>
    /// Builds Assets/Prototypes/M1_CoreLoop/M1_CoreLoop.unity deterministically so the user can open and press Play immediately.
    /// </summary>
    public static class M1SceneBuilder
    {
        public const string SceneAssetPath = "Assets/Prototypes/M1_CoreLoop/M1_CoreLoop.unity";

        [MenuItem("MISCAST/Prototype M1/Build and Open M1 Scene")]
        public static void BuildAndOpenMenu()
        {
            BuildSceneInternal();
            Debug.Log($"[MISCAST M1] Scene ready at {SceneAssetPath}. Press Play to test!");
        }

        public static void BuildSceneBatch()
        {
            BuildSceneInternal();
            AssetDatabase.SaveAssets();
        }

        private static void BuildSceneInternal()
        {
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // 1. Directional Light (+ URP Additional Light Data if present)
            GameObject lightGo = new GameObject("Directional Light");
            Light dirLight = lightGo.AddComponent<Light>();
            dirLight.type = LightType.Directional;
            dirLight.color = new Color(0.92f, 0.89f, 0.84f);
            dirLight.intensity = 1.15f;
            lightGo.transform.rotation = Quaternion.Euler(48f, -35f, 0f);
            TryAddUrpComponent(lightGo, "UnityEngine.Rendering.Universal.UniversalAdditionalLightData, Unity.RenderPipelines.Universal.Runtime");

            // 2. Isometric Camera (+ URP Additional Camera Data if present)
            GameObject camGo = new GameObject("Main Camera");
            camGo.tag = "MainCamera";
            Camera cam = camGo.AddComponent<Camera>();
            camGo.AddComponent<AudioListener>();
            TryAddUrpComponent(camGo, "UnityEngine.Rendering.Universal.UniversalAdditionalCameraData, Unity.RenderPipelines.Universal.Runtime");
            M1IsometricCamera isoCam = camGo.AddComponent<M1IsometricCamera>();

            // 3. Player
            GameObject playerGo = new GameObject("Player_Miscast");
            playerGo.AddComponent<M1InputReader>();
            M1PlayerController player = playerGo.AddComponent<M1PlayerController>();
            player.SetCameraReference(cam);

            // 4. Run Manager (Kemah + 5-Room Loop)
            GameObject runGo = new GameObject("M1_RunManager");
            runGo.AddComponent<M1RunManager>();

            // 5. Prototype HUD
            GameObject hudGo = new GameObject("M1_HUD");
            hudGo.AddComponent<M1PrototypeHud>();

            isoCam.BindTarget(player);

            EditorSceneManager.SaveScene(scene, SceneAssetPath);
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
