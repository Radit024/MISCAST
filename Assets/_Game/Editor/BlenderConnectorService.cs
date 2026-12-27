using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net.Sockets;
using UnityEditor;
using UnityEngine;

namespace Miscast.Game.Editor
{
    [Serializable]
    public class BlenderSyncClipEntry
    {
        public string track;
        public string action;
        public int frameStart;
        public int frameEnd;
        public bool muted;
    }

    [Serializable]
    public class BlenderSyncManifest
    {
        public string assetName;
        public string fbxPath;
        public string unityAssetPath;
        public string sourceBlend;
        public string blenderVersion;
        public string exportedAtUtc;
        public bool hasArmature;
        public int triangleCount;
        public List<string> materials = new List<string>();
        public List<BlenderSyncClipEntry> clips = new List<BlenderSyncClipEntry>();
    }

    public readonly struct BlenderProcessResult
    {
        public readonly int ExitCode;
        public readonly string StandardOutput;
        public readonly string StandardError;

        public bool Succeeded => ExitCode == 0;

        public BlenderProcessResult(int exitCode, string stdOut, string stdErr)
        {
            ExitCode = exitCode;
            StandardOutput = stdOut ?? string.Empty;
            StandardError = stdErr ?? string.Empty;
        }
    }

    /// <summary>
    /// Bridges Unity Editor to Blender 5.2 (E:\Blender\blender.exe) and Tools/BlenderConnector.
    /// </summary>
    public static class BlenderConnectorService
    {
        public const string DefaultBlenderPath = @"E:\Blender\blender.exe";
        public const int DefaultLivePort = 7981;

        private const string PrefKeyBlenderPath = "MISCAST.BlenderConnector.ExecutablePath";
        private const string PrefKeyLivePort = "MISCAST.BlenderConnector.LivePort";

        public static string ProjectRoot => Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
        public static string ArtSourceBlenderDir => Path.Combine(ProjectRoot, "ArtSource", "Blender");
        public static string UnityModelsAbsoluteDir => Path.Combine(ProjectRoot, "Assets", "_Game", "Art", "Models");
        public static string AddonScriptPath => Path.Combine(ProjectRoot, "Tools", "BlenderConnector", "miscast_blender_addon.py");

        public static string BlenderExecutablePath
        {
            get => EditorPrefs.GetString(PrefKeyBlenderPath, DefaultBlenderPath);
            set => EditorPrefs.SetString(PrefKeyBlenderPath, string.IsNullOrWhiteSpace(value) ? DefaultBlenderPath : value.Trim());
        }

        public static int LivePort
        {
            get => EditorPrefs.GetInt(PrefKeyLivePort, DefaultLivePort);
            set => EditorPrefs.SetInt(PrefKeyLivePort, Mathf.Clamp(value, 1024, 65535));
        }

        public static bool IsBlenderExecutableAvailable()
        {
            return File.Exists(BlenderExecutablePath);
        }

        public static bool IsAddonScriptAvailable()
        {
            return File.Exists(AddonScriptPath);
        }

        public static bool IsLiveBridgeListening(int port = -1, int timeoutMs = 150)
        {
            int targetPort = port > 0 ? port : LivePort;
            try
            {
                using (var client = new TcpClient())
                {
                    IAsyncResult ar = client.BeginConnect("127.0.0.1", targetPort, null, null);
                    bool connected = ar.AsyncWaitHandle.WaitOne(timeoutMs, false);
                    if (!connected)
                    {
                        return false;
                    }
                    client.EndConnect(ar);
                    return true;
                }
            }
            catch
            {
                return false;
            }
        }

        public static List<string> DiscoverBlendFiles()
        {
            var results = new List<string>();
            if (!Directory.Exists(ArtSourceBlenderDir))
            {
                return results;
            }

            foreach (string file in Directory.GetFiles(ArtSourceBlenderDir, "*.blend", SearchOption.TopDirectoryOnly))
            {
                results.Add(file);
            }
            results.Sort(StringComparer.OrdinalIgnoreCase);
            return results;
        }

        public static string GetExpectedFbxAssetPath(string blendPath)
        {
            string stem = Path.GetFileNameWithoutExtension(blendPath);
            return $"Assets/_Game/Art/Models/{stem}.fbx";
        }

        public static BlenderSyncManifest TryReadSyncManifestForStem(string assetStem)
        {
            if (string.IsNullOrWhiteSpace(assetStem)) return null;
            string manifestPath = Path.Combine(UnityModelsAbsoluteDir, $"{assetStem}.sync.json");
            if (!File.Exists(manifestPath)) return null;

            try
            {
                string json = File.ReadAllText(manifestPath);
                return ParseSyncManifestJson(json);
            }
            catch
            {
                return null;
            }
        }

        public static BlenderSyncManifest ParseSyncManifestJson(string json)
        {
            if (string.IsNullOrWhiteSpace(json)) return null;
            return JsonUtility.FromJson<BlenderSyncManifest>(json);
        }

        public static void OpenInBlenderLive(string blendFilePath = null)
        {
            EnsurePrereqs();
            string args = string.Empty;
            if (!string.IsNullOrWhiteSpace(blendFilePath) && File.Exists(blendFilePath))
            {
                args += $"\"{blendFilePath}\" ";
            }
            args += $"--python \"{AddonScriptPath}\" -- --live-port {LivePort}";

            var psi = new ProcessStartInfo
            {
                FileName = BlenderExecutablePath,
                Arguments = args,
                WorkingDirectory = ProjectRoot,
                UseShellExecute = false,
                CreateNoWindow = false
            };
            psi.EnvironmentVariables["MISCAST_PROJECT_ROOT"] = ProjectRoot;
            psi.EnvironmentVariables["BLENDER_CONTROL_PORT"] = LivePort.ToString();
            Process.Start(psi);
        }

        public static BlenderProcessResult CreateNewAssetBlend(string assetName, string preset)
        {
            EnsurePrereqs();
            string safeName = SanitizeAssetName(assetName);
            string args =
                $"--background --factory-startup --python \"{AddonScriptPath}\" -- " +
                $"--new-asset \"{safeName}\" --preset \"{preset}\" --project-root \"{ProjectRoot}\"";
            return RunBlenderHeadless(args, 60000);
        }

        public static BlenderProcessResult ExportBlendToUnityFbx(string blendFilePath, string assetNameOverride = null)
        {
            EnsurePrereqs();
            if (string.IsNullOrWhiteSpace(blendFilePath) || !File.Exists(blendFilePath))
            {
                throw new FileNotFoundException("Berkas .blend tidak ditemukan.", blendFilePath);
            }

            string assetArg = string.IsNullOrWhiteSpace(assetNameOverride)
                ? string.Empty
                : $" --asset-name \"{SanitizeAssetName(assetNameOverride)}\"";

            string args =
                $"--background \"{blendFilePath}\" --python \"{AddonScriptPath}\" -- " +
                $"--export-fbx{assetArg} --project-root \"{ProjectRoot}\"";

            BlenderProcessResult res = RunBlenderHeadless(args, 120000);
            if (res.Succeeded)
            {
                AssetDatabase.Refresh();
            }
            return res;
        }

        public static BlenderProcessResult InstallAddonToBlenderPreferences()
        {
            EnsurePrereqs();
            string args = $"--background --python \"{AddonScriptPath}\" -- --install-addon";
            return RunBlenderHeadless(args, 45000);
        }

        public static string SanitizeAssetName(string raw)
        {
            if (string.IsNullOrWhiteSpace(raw)) return "New_MiscastAsset";
            string trimmed = raw.Trim();
            foreach (char invalid in Path.GetInvalidFileNameChars())
            {
                trimmed = trimmed.Replace(invalid, '_');
            }
            return trimmed.Replace(' ', '_');
        }

        private static void EnsurePrereqs()
        {
            if (!IsBlenderExecutableAvailable())
            {
                throw new FileNotFoundException($"Blender tidak ditemukan di: {BlenderExecutablePath}", BlenderExecutablePath);
            }
            if (!IsAddonScriptAvailable())
            {
                throw new FileNotFoundException($"Skrip konektor tidak ditemukan di: {AddonScriptPath}", AddonScriptPath);
            }
        }

        private static BlenderProcessResult RunBlenderHeadless(string arguments, int timeoutMs)
        {
            var psi = new ProcessStartInfo
            {
                FileName = BlenderExecutablePath,
                Arguments = arguments,
                WorkingDirectory = ProjectRoot,
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                CreateNoWindow = true
            };
            psi.EnvironmentVariables["MISCAST_PROJECT_ROOT"] = ProjectRoot;

            using (var proc = Process.Start(psi))
            {
                if (proc == null)
                {
                    return new BlenderProcessResult(-1, string.Empty, "Gagal memulai proses Blender.");
                }

                string stdOut = proc.StandardOutput.ReadToEnd();
                string stdErr = proc.StandardError.ReadToEnd();
                if (!proc.WaitForExit(timeoutMs))
                {
                    try { proc.Kill(); } catch { }
                    return new BlenderProcessResult(-2, stdOut, "Proses Blender melebihi batas waktu.");
                }

                return new BlenderProcessResult(proc.ExitCode, stdOut, stdErr);
            }
        }
    }
}
