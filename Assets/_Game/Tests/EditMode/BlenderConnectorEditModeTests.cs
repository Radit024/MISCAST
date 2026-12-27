using System.IO;
using Miscast.Game.Editor;
using NUnit.Framework;

namespace Miscast.Game.Tests
{
    public class BlenderConnectorEditModeTests
    {
        [Test]
        public void ConnectorPaths_ResolveProjectAddonAndDirectories()
        {
            Assert.IsTrue(File.Exists(BlenderConnectorService.AddonScriptPath),
                $"Expected Blender connector addon script at {BlenderConnectorService.AddonScriptPath}");
            Assert.IsTrue(Directory.Exists(BlenderConnectorService.ArtSourceBlenderDir),
                $"Expected ArtSource/Blender directory at {BlenderConnectorService.ArtSourceBlenderDir}");
            Assert.AreEqual("Enemy_Rootcrawler", BlenderConnectorService.SanitizeAssetName("  Enemy Rootcrawler "));
        }

        [Test]
        public void SyncManifestJson_ParsesClipsAndTriangleCount()
        {
            const string sampleJson = @"{
                ""assetName"": ""Hero_Miscast"",
                ""fbxPath"": ""D:/Unity Project/MISCAST/Assets/_Game/Art/Models/Hero_Miscast.fbx"",
                ""unityAssetPath"": ""Assets/_Game/Art/Models/Hero_Miscast.fbx"",
                ""hasArmature"": true,
                ""triangleCount"": 4820,
                ""materials"": [""Mat_Hero_MaroonTorso"", ""Mat_Hero_NavySleeves""],
                ""clips"": [
                    { ""track"": ""Hero_Idle"", ""action"": ""Hero_Idle"", ""frameStart"": 1, ""frameEnd"": 36, ""muted"": false },
                    { ""track"": ""Hero_Slash"", ""action"": ""Hero_Slash"", ""frameStart"": 1, ""frameEnd"": 18, ""muted"": false }
                ]
            }";

            BlenderSyncManifest parsed = BlenderConnectorService.ParseSyncManifestJson(sampleJson);
            Assert.IsNotNull(parsed);
            Assert.AreEqual("Hero_Miscast", parsed.assetName);
            Assert.IsTrue(parsed.hasArmature);
            Assert.AreEqual(4820, parsed.triangleCount);
            Assert.AreEqual(2, parsed.clips.Count);
            Assert.AreEqual("Hero_Idle", parsed.clips[0].action);
        }

        [Test]
        public void ModelPostprocessor_ClassifiesLoopingAndManagedPaths()
        {
            Assert.IsTrue(MiscastModelImportPostprocessor.IsManagedModelPath("Assets/_Game/Art/Models/Enemy_Rootcrawler.fbx"));
            Assert.IsFalse(MiscastModelImportPostprocessor.IsManagedModelPath("Assets/SourceFiles/Sample.fbx"));

            Assert.IsTrue(MiscastModelImportPostprocessor.ShouldLoopClip("Hero_Idle"));
            Assert.IsTrue(MiscastModelImportPostprocessor.ShouldLoopClip("Enemy_Run"));
            Assert.IsTrue(MiscastModelImportPostprocessor.ShouldLoopClip("Rootcrawler_Move"));
            Assert.IsFalse(MiscastModelImportPostprocessor.ShouldLoopClip("Hero_Slash"));
            Assert.IsFalse(MiscastModelImportPostprocessor.ShouldLoopClip("Hero_Dash"));
            Assert.IsFalse(MiscastModelImportPostprocessor.ShouldLoopClip("Boss_Telegraph"));
        }
    }
}
