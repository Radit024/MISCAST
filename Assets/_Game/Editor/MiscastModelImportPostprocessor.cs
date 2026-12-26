using System;
using UnityEditor;

namespace Miscast.Game.Editor
{
    /// <summary>
    /// Automatically standardizes Unity FBX import settings for 3D assets exported
    /// from the MISCAST Blender Connector into Assets/_Game/Art/Models/.
    /// </summary>
    public class MiscastModelImportPostprocessor : AssetPostprocessor
    {
        public const string ManagedModelsPrefix = "Assets/_Game/Art/Models/";

        public static bool IsManagedModelPath(string path)
        {
            if (string.IsNullOrEmpty(path)) return false;
            string normalized = path.Replace('\\', '/');
            return normalized.StartsWith(ManagedModelsPrefix, StringComparison.OrdinalIgnoreCase) &&
                   normalized.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase);
        }

        public static bool ShouldLoopClip(string clipName)
        {
            if (string.IsNullOrEmpty(clipName)) return false;
            return clipName.IndexOf("Idle", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   clipName.IndexOf("Run", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   clipName.IndexOf("Walk", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   clipName.IndexOf("Move", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private void OnPreprocessModel()
        {
            if (!IsManagedModelPath(assetPath)) return;
            var importer = assetImporter as ModelImporter;
            if (importer == null) return;

            importer.globalScale = 1.0f;
            importer.useFileScale = true;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importBlendShapes = true;
            importer.isReadable = true;
        }

        private void OnPreprocessAnimation()
        {
            if (!IsManagedModelPath(assetPath)) return;
            var importer = assetImporter as ModelImporter;
            if (importer == null) return;

            ModelImporterClipAnimation[] clips = importer.clipAnimations;
            if (clips == null || clips.Length == 0)
            {
                clips = importer.defaultClipAnimations;
            }
            if (clips == null || clips.Length == 0) return;

            bool changed = importer.clipAnimations == null || importer.clipAnimations.Length == 0;
            for (int i = 0; i < clips.Length; i++)
            {
                bool shouldLoop = ShouldLoopClip(clips[i].name);
                if (clips[i].loopTime != shouldLoop)
                {
                    clips[i].loopTime = shouldLoop;
                    changed = true;
                }
            }

            if (changed)
            {
                importer.clipAnimations = clips;
            }
        }
    }
}
