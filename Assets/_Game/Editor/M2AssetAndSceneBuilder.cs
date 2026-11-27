using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;

namespace Miscast.Game.Editor
{
    /// <summary>
    /// Generates all Milestone 2 ScriptableObject .asset files (CombatConfig, GameEventBus, 9 Boons, 3 Shop Items, 5 Enemies, Biome 1),
    /// URP Material assets, and pre-bakes Assets/_Game/Scenes/M2_Biome1_WitheredForest.unity automatically on compile or via menu.
    /// </summary>
    [InitializeOnLoad]
    public static class M2AssetAndSceneBuilder
    {
        public const string RootPath = "Assets/_Game";
        public const string DataPath = "Assets/_Game/Data";
        public const string BoonsPath = "Assets/_Game/Data/Boons";
        public const string ShopPath = "Assets/_Game/Data/Shop";
        public const string EnemiesPath = "Assets/_Game/Data/Enemies";
        public const string MaterialsPath = "Assets/_Game/Materials";
        public const string ScenesPath = "Assets/_Game/Scenes";
        public const string SceneAssetPath = "Assets/_Game/Scenes/M2_Biome1_WitheredForest.unity";

        static M2AssetAndSceneBuilder()
        {
            EditorApplication.delayCall += AutoInitializeIfMissing;
        }

        private static void AutoInitializeIfMissing()
        {
            if (Application.isBatchMode || EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling)
            {
                return;
            }

            if (!File.Exists(SceneAssetPath))
            {
                BuildAllInternal(openSceneInEditor: true);
            }
        }

        [MenuItem("MISCAST/Milestone 2/Rebuild M2 Assets and Open Biome 1 Scene")]
        public static void RebuildAndOpenMenu()
        {
            BuildAllInternal(openSceneInEditor: true);
            Debug.Log($"[MISCAST M2] Biome 1 Data Assets and Scene ready at {SceneAssetPath}. Press Play to start!");
        }

        public static void BuildAllBatch()
        {
            BuildAllInternal(openSceneInEditor: false);
        }

        private static void BuildAllInternal(bool openSceneInEditor)
        {
            EnsureFolder("Assets/_Game");
            EnsureFolder(DataPath);
            EnsureFolder(BoonsPath);
            EnsureFolder(ShopPath);
            EnsureFolder(EnemiesPath);
            EnsureFolder(MaterialsPath);
            EnsureFolder(ScenesPath);

            // 1. Core Config & Event Bus ScriptableObjects
            CombatConfigSO combatCfg = CreateOrUpdateSO<CombatConfigSO>($"{DataPath}/CombatConfig_Default.asset", cfg =>
            {
                cfg.playerMaxHp = 50;
                cfg.moveSpeed = 6.5f;
                cfg.dashDistance = 4.0f;
                cfg.dashDuration = 0.15f;
                cfg.baseDashCharges = 1;
                cfg.stanceBurstDamage = 40;
                cfg.stanceBurstRadius = 3.0f;
            });

            GameEventBusSO eventBus = CreateOrUpdateSO<GameEventBusSO>($"{DataPath}/GameEventBus.asset", _ => { });

            // 2. Nine M2 Spirit Contract Boons (3 Karasu, 3 Raiju, 3 Komainu)
            var boons = new List<BoonDefinitionSO>
            {
                CreateBoon("Boon_Karasu_ExtraDash", "karasu_extra_dash", SpiritPatron.Karasu, "Sayap Ganda Tengu",
                    "Menambah kapasitas maksimal Dash sebesar +1 charge.", BoonEffectKind.KarasuExtraDashCharge, 1f, 0f),
                CreateBoon("Boon_Karasu_WindStep", "karasu_wind_step", SpiritPatron.Karasu, "Langkah Angin",
                    "Kecepatan gerak naik +20% dan waktu pulih Dash lebih cepat 25%.", BoonEffectKind.KarasuWindStep, 0.20f, 0.25f),
                CreateBoon("Boon_Karasu_RazorFeathers", "karasu_razor_feathers", SpiritPatron.Karasu, "Bulu Silet",
                    "Setiap kali melakukan Dash, menyayat musuh di sepanjang lintasan sebesar 18 kerusakan.", BoonEffectKind.KarasuRazorFeathers, 18f, 0f),

                CreateBoon("Boon_Raiju_ChainClaw", "raiju_chain_claw", SpiritPatron.Raiju, "Cakar Kilat",
                    "Serangan kombo menyambar hingga 2 musuh terdekat lainnya sebesar 12 kerusakan petir.", BoonEffectKind.RaijuChainClaw, 12f, 2f),
                CreateBoon("Boon_Raiju_ThunderRoar", "raiju_thunder_roar", SpiritPatron.Raiju, "Gemuruh Guntur",
                    "Kerusakan Ledakan Stance naik +25 dan jangkauan areanya melebar +1 meter.", BoonEffectKind.RaijuThunderRoar, 25f, 1.0f),
                CreateBoon("Boon_Raiju_BoltWake", "raiju_bolt_wake", SpiritPatron.Raiju, "Jejak Halilintar",
                    "Mengaktifkan Skill Khusus memanggil sambaran petir 30 kerusakan ke musuh terdekat.", BoonEffectKind.RaijuBoltWake, 30f, 0f),

                CreateBoon("Boon_Komainu_GuardianFang", "komainu_guardian_fang", SpiritPatron.Komainu, "Taring Penjaga",
                    "Ayunan serangan dasar otomatis memantulkan proyektil musuh di depan sebesar 100% kerusakan.", BoonEffectKind.KomainuGuardianFang, 1f, 0f),
                CreateBoon("Boon_Komainu_SacredStep", "komainu_sacred_step", SpiritPatron.Komainu, "Langkah Suci",
                    "Melakukan Dash otomatis memantulkan proyektil yang tersentuh sebesar 100% kerusakan.", BoonEffectKind.KomainuSacredStep, 1f, 0f),
                CreateBoon("Boon_Komainu_GateWard", "komainu_gate_ward", SpiritPatron.Komainu, "Perisai Gerbang",
                    "Memberi 1 lapis perisai kuil setiap masuk ruangan baru yang menahan penuh 1 serangan musuh.", BoonEffectKind.KomainuGateWard, 1f, 0f)
            };

            // 3. Three Merchant Shop Items
            var shopItems = new List<MerchantItemSO>
            {
                CreateShopItem("Shop_WarmCampCoffee", "shop_warm_coffee", "Kopi Hangat Kemah",
                    "Memulihkan 40% HP maksimal secara instan.", MerchantItemKind.WarmCampCoffeeHeal, 40, 0.40f),
                CreateShopItem("Shop_SpiritScroll", "shop_spirit_scroll", "Gulungan Kontrak Roh",
                    "Membuka pemilihan 1 dari 3 Boon roh secara langsung.", MerchantItemKind.SpiritContractScroll, 65, 1f),
                CreateShopItem("Shop_FlashWhetstone", "shop_flash_whetstone", "Batu Asah Kilat",
                    "Meningkatkan kerusakan dasar serangan sebesar +20% selama sisa run.", MerchantItemKind.FlashWhetstoneDamage, 55, 0.20f)
            };

            // 4. Five Biome 1 Enemies (Swarm, Zoner, Bruiser, Room 5 Mid-Boss, Room 10 2-Phase Boss Titania)
            EnemyDefinitionSO swarm = CreateOrUpdateSO<EnemyDefinitionSO>($"{EnemiesPath}/Enemy_Rootcrawler.asset", e =>
            {
                e.enemyId = "rootcrawler";
                e.displayName = "Rootcrawler";
                e.role = EnemyRole.Swarm;
                e.maxHp = 35;
                e.moveSpeed = 4.6f;
                e.attackRange = 1.8f;
                e.telegraphSeconds = 0.45f;
                e.recoverSeconds = 0.55f;
                e.attackDamage = 10;
                e.coinReward = 6;
                e.frontShielded = false;
                e.bodyScale = new Vector3(0.85f, 0.65f, 1.15f);
                e.primaryColor = new Color(0.24f, 0.34f, 0.22f);
                e.accentColor = new Color(0.88f, 0.86f, 0.80f);
            });

            EnemyDefinitionSO zoner = CreateOrUpdateSO<EnemyDefinitionSO>($"{EnemiesPath}/Enemy_SporeSpitter.asset", e =>
            {
                e.enemyId = "spore_spitter";
                e.displayName = "Spore-Spitter Dryad";
                e.role = EnemyRole.Zoner;
                e.maxHp = 50;
                e.moveSpeed = 3.0f;
                e.attackRange = 8.8f;
                e.preferredMinRange = 4.2f;
                e.telegraphSeconds = 0.60f;
                e.recoverSeconds = 1.05f;
                e.attackDamage = 12;
                e.projectileSpeed = 9.0f;
                e.coinReward = 7;
                e.bodyScale = new Vector3(0.75f, 1.45f, 0.75f);
                e.primaryColor = new Color(0.36f, 0.32f, 0.20f);
                e.accentColor = new Color(0.72f, 0.90f, 0.24f);
            });

            EnemyDefinitionSO bruiser = CreateOrUpdateSO<EnemyDefinitionSO>($"{EnemiesPath}/Enemy_BlightedSentinel.asset", e =>
            {
                e.enemyId = "blighted_sentinel";
                e.displayName = "Blighted Sentinel";
                e.role = EnemyRole.Bruiser;
                e.maxHp = 120;
                e.moveSpeed = 2.8f;
                e.attackRange = 2.6f;
                e.telegraphSeconds = 0.85f;
                e.recoverSeconds = 0.90f;
                e.attackDamage = 18;
                e.coinReward = 14;
                e.frontShielded = true;
                e.bodyScale = new Vector3(1.35f, 1.95f, 1.25f);
                e.primaryColor = new Color(0.62f, 0.64f, 0.58f);
                e.accentColor = new Color(0.32f, 0.68f, 0.30f);
            });

            EnemyDefinitionSO midBoss = CreateOrUpdateSO<EnemyDefinitionSO>($"{EnemiesPath}/MidBoss_ElderSentinel.asset", e =>
            {
                e.enemyId = "midboss_elder_sentinel";
                e.displayName = "Penjaga Akar Kuno";
                e.role = EnemyRole.MidBoss;
                e.maxHp = 340;
                e.moveSpeed = 3.1f;
                e.attackRange = 2.9f;
                e.telegraphSeconds = 0.75f;
                e.recoverSeconds = 0.85f;
                e.attackDamage = 20;
                e.projectileSpeed = 9.5f;
                e.coinReward = 30;
                e.frontShielded = false;
                e.bodyScale = new Vector3(1.75f, 2.5f, 1.65f);
                e.primaryColor = new Color(0.46f, 0.50f, 0.42f);
                e.accentColor = new Color(0.85f, 0.68f, 0.24f);
            });

            EnemyDefinitionSO bossTitania = CreateOrUpdateSO<EnemyDefinitionSO>($"{EnemiesPath}/Boss_Titania.asset", e =>
            {
                e.enemyId = "boss_titania";
                e.displayName = "Titania, Arch-Dryad yang Layu";
                e.role = EnemyRole.BiomeBoss;
                e.maxHp = 900; // Matches docs/features/enemies/design.md
                e.moveSpeed = 3.6f;
                e.attackRange = 3.2f;
                e.telegraphSeconds = 0.72f;
                e.recoverSeconds = 0.82f;
                e.attackDamage = 22;
                e.projectileSpeed = 10.2f;
                e.coinReward = 60;
                e.isTwoPhaseBoss = true;
                e.phase2HpThreshold = 0.50f;
                e.bodyScale = new Vector3(1.55f, 3.1f, 1.55f);
                e.primaryColor = new Color(0.30f, 0.46f, 0.34f);
                e.accentColor = new Color(0.42f, 0.92f, 0.60f);
            });

            // 5. Biome 1 Definition SO
            BiomeDefinitionSO biome1 = CreateOrUpdateSO<BiomeDefinitionSO>($"{DataPath}/Biome1_WitheredForest.asset", b =>
            {
                b.biomeId = "withered_fairy_forest";
                b.biomeDisplayName = "Hutan Peri yang Layu";
                b.totalRooms = 10;
                b.midBossRoomNumber = 5;
                b.merchantRoomNumber = 9;
                b.bossRoomNumber = 10;
                b.roomOneSafeGraceSeconds = 2.0f;
                b.healDoorFraction = 0.30f;
                b.swarmEnemy = swarm;
                b.zonerEnemy = zoner;
                b.bruiserEnemy = bruiser;
                b.midBossEnemy = midBoss;
                b.biomeBossEnemy = bossTitania;
                b.boonPool = boons;
                b.merchantItems = shopItems;
            });

            // 6. Pre-bake M2_Biome1_WitheredForest.unity Scene
            Scene previousActive = SceneManager.GetActiveScene();
            bool canSwitchScene = openSceneInEditor && !previousActive.isDirty;

            Scene m2Scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            GameObject lightGo = new GameObject("Directional Light");
            Light dirLight = lightGo.AddComponent<Light>();
            dirLight.type = LightType.Directional;
            dirLight.color = new Color(0.90f, 0.92f, 0.84f);
            dirLight.intensity = 1.2f;
            lightGo.transform.rotation = Quaternion.Euler(48f, -35f, 0f);
            TryAddUrpComponent(lightGo, "UnityEngine.Rendering.Universal.UniversalAdditionalLightData, Unity.RenderPipelines.Universal.Runtime");

            GameObject camGo = new GameObject("Main Camera");
            camGo.tag = "MainCamera";
            Camera cam = camGo.AddComponent<Camera>();
            camGo.AddComponent<AudioListener>();
            TryAddUrpComponent(camGo, "UnityEngine.Rendering.Universal.UniversalAdditionalCameraData, Unity.RenderPipelines.Universal.Runtime");
            IsometricFollowCamera isoCam = camGo.AddComponent<IsometricFollowCamera>();

            GameObject playerGo = new GameObject("Player_Miscast");
            playerGo.transform.position = new Vector3(0f, 0f, -0.5f);
            playerGo.transform.forward = Vector3.forward;
            playerGo.AddComponent<GameInputReader>();
            playerGo.AddComponent<PlayerBoonLoadout>();
            PlayerActor player = playerGo.AddComponent<PlayerActor>();
            player.ConfigureReferences(combatCfg, eventBus, cam);
            player.EnsureVisualsBuilt(GetOrCreateMaterial);

            GameObject directorGo = new GameObject("M2_BiomeRunDirector");
            BiomeRunDirector director = directorGo.AddComponent<BiomeRunDirector>();
            director.EnsureEnvironmentBuilt(GetOrCreateMaterial);
            director.Bind(player, isoCam, biome1, eventBus);

            GameObject esGo = new GameObject("EventSystem");
            esGo.AddComponent<EventSystem>();
            esGo.AddComponent<InputSystemUIInputModule>();

            GameObject uiGo = new GameObject("M2_GameUI", typeof(RectTransform));
            M2GameUiController ui = uiGo.AddComponent<M2GameUiController>();
            ui.EnsureUiBuilt();
            ui.Bind(player, director, eventBus);

            isoCam.Bind(player, eventBus);
            isoCam.SnapToTarget();

            EditorSceneManager.MarkSceneDirty(m2Scene);
            EditorSceneManager.SaveScene(m2Scene, SceneAssetPath);
            RegisterSceneFirstInBuildSettings(SceneAssetPath);
            AssetDatabase.SaveAssets();

            if (canSwitchScene)
            {
                SceneView view = SceneView.lastActiveSceneView;
                if (view != null)
                {
                    view.LookAt(new Vector3(0f, 0.5f, 0f), Quaternion.Euler(38f, 45f, 0f), 19f);
                    view.Repaint();
                }
            }
        }

        private static BoonDefinitionSO CreateBoon(
            string fileName,
            string id,
            SpiritPatron patron,
            string title,
            string desc,
            BoonEffectKind kind,
            float primary,
            float secondary)
        {
            return CreateOrUpdateSO<BoonDefinitionSO>($"{BoonsPath}/{fileName}.asset", b =>
            {
                b.boonId = id;
                b.patron = patron;
                b.displayName = title;
                b.description = desc;
                b.effectKind = kind;
                b.primaryValue = primary;
                b.secondaryValue = secondary;
            });
        }

        private static MerchantItemSO CreateShopItem(
            string fileName,
            string id,
            string title,
            string desc,
            MerchantItemKind kind,
            int cost,
            float value)
        {
            return CreateOrUpdateSO<MerchantItemSO>($"{ShopPath}/{fileName}.asset", m =>
            {
                m.itemId = id;
                m.displayName = title;
                m.description = desc;
                m.itemKind = kind;
                m.coinCost = cost;
                m.effectValue = value;
            });
        }

        private static T CreateOrUpdateSO<T>(string assetPath, Action<T> configure) where T : ScriptableObject
        {
            T asset = AssetDatabase.LoadAssetAtPath<T>(assetPath);
            if (asset == null)
            {
                asset = ScriptableObject.CreateInstance<T>();
                configure(asset);
                AssetDatabase.CreateAsset(asset, assetPath);
            }
            else
            {
                configure(asset);
                EditorUtility.SetDirty(asset);
            }
            return asset;
        }

        private static Material GetOrCreateMaterial(string matName, Color color)
        {
            string path = $"{MaterialsPath}/{matName}.mat";
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                Shader shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) shader = Shader.Find("Standard");
                if (shader == null) shader = Shader.Find("Sprites/Default");

                mat = new Material(shader) { name = matName };
                SafeMaterialUtil.SetColor(mat, color);
                AssetDatabase.CreateAsset(mat, path);
            }
            else
            {
                SafeMaterialUtil.SetColor(mat, color);
                EditorUtility.SetDirty(mat);
            }
            return mat;
        }

        private static void RegisterSceneFirstInBuildSettings(string scenePath)
        {
            var list = new List<EditorBuildSettingsScene>
            {
                new EditorBuildSettingsScene(scenePath, true)
            };

            foreach (var existing in EditorBuildSettings.scenes)
            {
                if (existing.path != scenePath)
                {
                    list.Add(existing);
                }
            }

            EditorBuildSettings.scenes = list.ToArray();
        }

        private static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path)?.Replace("\\", "/") ?? "Assets";
            string name = Path.GetFileName(path);
            AssetDatabase.CreateFolder(parent, name);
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
