using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;

namespace Miscast.Game.Editor
{
    /// <summary>
    /// Generates all Milestone 2 ScriptableObject .asset files (CombatConfig, GameEventBus, 9 Boons, 3 Shop Items, 5 Enemies, Biome 1),
    /// Sumi-Ink 3D Hero prefab & AnimatorController, URP Material assets, and pre-bakes Assets/_Game/Scenes/M2_Biome1_WitheredForest.unity.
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
        public const string SumiMaterialsPath = "Assets/_Game/Materials/SumiHero";
        public const string AnimationsPath = "Assets/_Game/Animations";
        public const string PrefabsPath = "Assets/_Game/Prefabs";
        public const string ScenesPath = "Assets/_Game/Scenes";
        public const string HeroFbxPath = "Assets/_Game/Art/Models/Hero_Miscast.fbx";
        public const string HeroPrefabPath = "Assets/_Game/Prefabs/Hero_Miscast_3D.prefab";
        public const string SpritesPath = "Assets/_Game/Art/Sprites";
        public const string HeroSpritesPath = SpritesPath + "/Hero_Miscast";
        public const string HeroSpritePrefabPath = "Assets/_Game/Prefabs/Hero_Miscast_Sprite.prefab";
        public const string HeroControllerPath = "Assets/_Game/Animations/Hero_Miscast.controller";
        private const string FloorTexturePath = "Assets/_Game/Art/Textures/Floor_ElvenSlabs.png";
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

            if (!File.Exists(SceneAssetPath) || (File.Exists(HeroFbxPath) && !File.Exists(HeroPrefabPath)))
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
            EnsureFolder(SumiMaterialsPath);
            EnsureFolder(AnimationsPath);
            EnsureFolder(PrefabsPath);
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
                    "Memulihkan 40% HP maksimal secara instan.", MerchantItemKind.WarmCampCoffeeHeal, 40, 0.40f, "Prop_ShopCoffee"),
                CreateShopItem("Shop_SpiritScroll", "shop_spirit_scroll", "Gulungan Kontrak Roh",
                    "Membuka pemilihan 1 dari 3 Boon roh secara langsung.", MerchantItemKind.SpiritContractScroll, 65, 1f, "Prop_ShopScroll"),
                CreateShopItem("Shop_FlashWhetstone", "shop_flash_whetstone", "Batu Asah Kilat",
                    "Meningkatkan kerusakan dasar serangan sebesar +20% selama sisa run.", MerchantItemKind.FlashWhetstoneDamage, 55, 0.20f, "Prop_ShopWhetstone")
            };

            // 4. Five Biome 1 Enemies (Swarm, Zoner, Bruiser, Room 5 Mid-Boss, Room 10 2-Phase Boss Titania)
            GameObject rootcrawlerSprite = BuildOrUpdateEnemySpritePrefab("Enemy_Rootcrawler");
            GameObject sporeSpitterSprite = BuildOrUpdateEnemySpritePrefab("Enemy_SporeSpitter");
            GameObject blightedSentinelSprite = BuildOrUpdateEnemySpritePrefab("Enemy_BlightedSentinel");
            GameObject elderSentinelSprite = BuildOrUpdateEnemySpritePrefab("MidBoss_ElderSentinel");
            GameObject titaniaSprite = BuildOrUpdateEnemySpritePrefab("Boss_Titania");
            GameObject merchantSprite = BuildSpritePrefab("NPC_Merchant", (root, info, clip, body) =>
                root.AddComponent<NpcSpriteAnimator>().Configure(clip("Idle"), clip("Wave"), body));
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
                e.coinReward = 1;
                e.frontShielded = false;
                e.spritePrefab = rootcrawlerSprite;
                e.kitsunebiMaterial = BuildKitsunebiMaterial();
                e.burnMaterial = BuildBurnMaterial();
                e.dangerRingMaterial = BuildDangerRingMaterial();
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
                e.coinReward = 1;
                e.spritePrefab = sporeSpitterSprite;
                e.kitsunebiMaterial = BuildKitsunebiMaterial();
                e.burnMaterial = BuildBurnMaterial();
                e.projectileMaterial = BuildSporeBoltMaterial();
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
                e.coinReward = 3;
                e.frontShielded = true;
                e.spritePrefab = blightedSentinelSprite;
                e.kitsunebiMaterial = BuildKitsunebiMaterial();
                e.burnMaterial = BuildBurnMaterial();
                e.dangerRingMaterial = BuildDangerRingMaterial();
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
                e.coinReward = 15;
                e.frontShielded = false;
                e.spritePrefab = elderSentinelSprite;
                e.kitsunebiMaterial = BuildKitsunebiMaterial();
                e.burnMaterial = BuildBurnMaterial();
                e.dangerRingMaterial = BuildDangerRingMaterial();
                e.projectileMaterial = BuildSporeBoltMaterial();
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
                e.spritePrefab = titaniaSprite;
                e.kitsunebiMaterial = BuildKitsunebiMaterial();
                e.burnMaterial = BuildBurnMaterial();
                e.dangerRingMaterial = BuildDangerRingMaterial();
                e.projectileMaterial = BuildSporeBoltMaterial();
                e.sporePoolMaterial = BuildSporePoolMaterial();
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
                b.merchantSpritePrefab = merchantSprite;
                b.merchantCartPrefab = BuildPropSpritePrefab("Prop_MerchantCart");
                b.bossGatePrefab = BuildPropSpritePrefab("Prop_BossGate");
                b.rewardGatePrefab = BuildPropSpritePrefab("Prop_RewardGate");
                b.pillarPrefab = BuildPropSpritePrefab("Prop_ArenaPillar_A");
                b.stumpPrefab = BuildPropSpritePrefab("Prop_ArenaPillar_B");
                b.briarPrefab = BuildPropSpritePrefab("Prop_BriarHedge");
                b.sporePoolMaterial = BuildSporePoolMaterial();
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

            GameObject hero3DPrefab = BuildOrUpdateHero3DPrefab();
            GameObject heroSpritePrefab = BuildOrUpdateHeroSpritePrefab();
            GameObject heroPrefab = heroSpritePrefab != null ? heroSpritePrefab : hero3DPrefab;   // D-007: only 2D sprites in game

            GameObject playerGo = new GameObject("Player_Miscast");
            playerGo.transform.position = new Vector3(0f, 0f, -0.5f);
            playerGo.transform.forward = Vector3.forward;
            playerGo.AddComponent<GameInputReader>();
            playerGo.AddComponent<PlayerBoonLoadout>();
            PlayerActor player = playerGo.AddComponent<PlayerActor>();
            player.ConfigureReferences(combatCfg, eventBus, cam);
            player.SetStanceRingMaterial(BuildStanceRingMaterial());
            player.SetStanceBurstMaterial(BuildStanceBurstMaterial());

            if (heroPrefab != null)
            {
                GameObject heroInst = (GameObject)PrefabUtility.InstantiatePrefab(heroPrefab, playerGo.transform);
                heroInst.name = heroSpritePrefab != null ? "Visual_HeroSprite" : "Visual_Hero3D";
                heroInst.transform.localPosition = Vector3.zero;
                heroInst.transform.localRotation = heroSpritePrefab != null ? Quaternion.Euler(0f, 45f, 0f) : Quaternion.identity;
                heroInst.transform.localScale = Vector3.one;
            }

            player.EnsureVisualsBuilt(GetOrCreateMaterial);

            GameObject directorGo = new GameObject("M2_BiomeRunDirector");
            BiomeRunDirector director = directorGo.AddComponent<BiomeRunDirector>();
            var propPrefabs = new Dictionary<string, GameObject>();
            director.EnsureEnvironmentBuilt(GetOrCreateMaterial, (propId, parent) =>
            {
                if (!propPrefabs.TryGetValue(propId, out GameObject prefab))
                {
                    propPrefabs[propId] = prefab = BuildPropSpritePrefab(propId);
                }
                return SpawnPropSprite(prefab, parent);
            });
            foreach (PropSprite prop in UnityEngine.Object.FindObjectsByType<PropSprite>())
            {
                PrefabUtility.RecordPrefabInstancePropertyModifications(prop);   // or the scene drops the wall states
            }
            ApplyFloorTexture();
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
            float value,
            string tableId)
        {
            GameObject table = BuildPropSpritePrefab(tableId);
            return CreateOrUpdateSO<MerchantItemSO>($"{ShopPath}/{fileName}.asset", m =>
            {
                m.itemId = id;
                m.displayName = title;
                m.description = desc;
                m.itemKind = kind;
                m.coinCost = cost;
                m.effectValue = value;
                m.tablePrefab = table;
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

        [Serializable]
        private class SpriteSheetInfo
        {
            [Serializable]
            public class ClipInfo
            {
                public string name;
                public string file;
                public int columns;
                public float fps;
            }

            public string characterId;
            public int cell;
            public int rows = SpriteBillboard.DirectionCount;
            public float pixelsPerUnit;
            public float pivotX;
            public float pivotY;
            public float pitchDegrees;
            public int contactFrame;
            public int holdFrame;
            public int contactFrame2;
            public int holdFrame2;
            public float height;
            public List<ClipInfo> clips;
        }

        private static GameObject BuildOrUpdateHeroSpritePrefab()
        {
            return BuildSpritePrefab("Hero_Miscast", (root, info, clip, body) =>
            {
                Material smear = GetOrCreateSpriteMaterial("Hero_SlashSmear", body.sharedMaterial.shader, zWrite: false);
                root.AddComponent<HeroSpriteAnimator>().Configure(clip("Idle"), clip("Run"), clip("Slash"), clip("Dash"), body, smear);
            });
        }

        // Render queues: pools, then danger rings, then the stance ring and burst, then every sprite (2990), then flames and projectiles
        private static Material BuildSporePoolMaterial() => BuildEffectMaterial("Hazard_SporePool", 2980);
        private static Material BuildDangerRingMaterial() => BuildEffectMaterial("Hazard_DangerRing", 2982);
        private static Material BuildStanceRingMaterial() => BuildEffectMaterial("Hero_StanceRing", 2984);
        private static Material BuildStanceBurstMaterial() => BuildEffectMaterial("Fx_StanceBurst", 2986);
        private static Material BuildSporeBoltMaterial() => BuildEffectMaterial("Proj_SporeBolt", 2995);
        private static Material BuildKitsunebiMaterial() => BuildEffectMaterial("Fx_Kitsunebi", 2996);
        private static Material BuildBurnMaterial() => BuildEffectMaterial("Fx_Burn", 2994);

        private static Material BuildEffectMaterial(string id, int renderQueue)
        {
            Material mat = GetOrCreateSpriteMaterial(id, Shader.Find("MISCAST/URP/SpriteBillboard"), zWrite: false);
            mat.SetTexture("_BaseMap", ImportSpriteSheet($"Assets/_Game/Art/Textures/{id}.png"));
            mat.renderQueue = renderQueue;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        private static void ApplyFloorTexture()
        {
            Material floor = AssetDatabase.LoadAssetAtPath<Material>($"{MaterialsPath}/M2_ArenaFloor.mat");
            Texture2D slabs = AssetDatabase.LoadAssetAtPath<Texture2D>(FloorTexturePath);
            if (floor == null || slabs == null) return;
            floor.SetTexture("_BaseMap", slabs);
            floor.SetTextureScale("_BaseMap", Vector2.one * 3f);   // one tile covers 7 m of the 21 m arena
            floor.SetFloat("_Smoothness", 0.1f);
            EditorUtility.SetDirty(floor);
        }

        private static GameObject SpawnPropSprite(GameObject prefab, Transform parent)
        {
            if (prefab == null) return null;
            GameObject prop = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            prop.transform.localRotation = Quaternion.Euler(0f, 45f, 0f);   // faces the camera in edit mode too
            return prop;
        }

        private static GameObject BuildPropSpritePrefab(string propId)
        {
            return BuildSpritePrefab(propId, (root, info, clip, body) =>
                root.AddComponent<PropSprite>().Configure(clip("Idle").columns, body));
        }

        private static GameObject BuildOrUpdateEnemySpritePrefab(string characterId)
        {
            return BuildSpritePrefab(characterId, (root, info, clip, body) =>
            {
                EnemySpriteAnimator.Strike Strike(string suffix, int contact, int hold) => new EnemySpriteAnimator.Strike
                {
                    telegraph = clip("Telegraph" + suffix),
                    attack = clip("Attack" + suffix),
                    contactFrame = contact,
                    holdFrame = hold
                };
                bool alternates = info.clips.Exists(c => c.name == "Attack2");
                root.AddComponent<EnemySpriteAnimator>().Configure(
                    clip("Idle"), clip("Move"), clip("Death"),
                    Strike("", info.contactFrame, info.holdFrame),
                    alternates ? Strike("2", info.contactFrame2, info.holdFrame2) : null,
                    info.height, body);
            });
        }

        /// <summary>Builds a prefab from the sheets that ArtSource/Blender/render_sprites.py writes. Null when there are none.</summary>
        private static GameObject BuildSpritePrefab(
            string characterId,
            Action<GameObject, SpriteSheetInfo, Func<string, SpriteBillboard.Clip>, MeshRenderer> addAnimator)
        {
            string folder = $"{SpritesPath}/{characterId}";
            string infoPath = $"{folder}/{characterId}_sprites.json";
            Shader shader = Shader.Find("MISCAST/URP/SpriteBillboard");
            if (!File.Exists(infoPath) || shader == null) return null;

            SpriteSheetInfo info = JsonUtility.FromJson<SpriteSheetInfo>(File.ReadAllText(infoPath));
            SpriteBillboard.Clip Clip(string clipName)
            {
                SpriteSheetInfo.ClipInfo c = info.clips.Find(x => x.name == clipName);
                return new SpriteBillboard.Clip
                {
                    name = c.name,
                    sheet = ImportSpriteSheet($"{folder}/{c.file}"),
                    columns = c.columns,
                    fps = c.fps
                };
            }
            SpriteBillboard.Clip idle = Clip("Idle");

            Material bodyMat = GetOrCreateSpriteMaterial($"{characterId}_Sprite", shader, zWrite: true);
            bodyMat.SetTexture("_BaseMap", idle.sheet);           // edit mode shows the first idle frame
            Vector4 st = SpriteBillboard.CellSt(idle.columns, 0, 0, info.rows);
            bodyMat.SetTextureScale("_BaseMap", new Vector2(st.x, st.y));
            bodyMat.SetTextureOffset("_BaseMap", new Vector2(st.z, st.w));

            string meshPath = $"{folder}/{characterId}_quad.asset";
            Mesh built = SpriteBillboard.BuildFoldedQuad(info.cell, info.pixelsPerUnit, new Vector2(info.pivotX, info.pivotY), info.pitchDegrees);
            Mesh mesh = AssetDatabase.LoadAssetAtPath<Mesh>(meshPath);
            if (mesh == null)
            {
                AssetDatabase.CreateAsset(built, meshPath);
                mesh = built;
            }
            else
            {
                built.name = mesh.name;
                EditorUtility.CopySerialized(built, mesh);
                UnityEngine.Object.DestroyImmediate(built);
            }

            GameObject root = new GameObject($"{characterId}_Sprite");
            try
            {
                root.AddComponent<MeshFilter>().sharedMesh = mesh;
                MeshRenderer body = root.AddComponent<MeshRenderer>();
                body.sharedMaterial = bodyMat;
                body.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                body.receiveShadows = false;
                addAnimator(root, info, Clip, body);
                return PrefabUtility.SaveAsPrefabAsset(root, $"Assets/_Game/Prefabs/{characterId}_Sprite.prefab");
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);
            }
        }

        private static Texture2D ImportSpriteSheet(string path)
        {
            if (AssetImporter.GetAtPath(path) == null) AssetDatabase.ImportAsset(path);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            if (importer.maxTextureSize != 8192 || importer.mipmapEnabled || importer.npotScale != TextureImporterNPOTScale.None || !importer.alphaIsTransparency)
            {
                importer.textureType = TextureImporterType.Default;
                importer.alphaIsTransparency = true;
                importer.mipmapEnabled = false;
                importer.npotScale = TextureImporterNPOTScale.None;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.filterMode = FilterMode.Bilinear;
                importer.maxTextureSize = 8192;                   // the default of 2048 would shrink the sheet
                importer.textureCompression = TextureImporterCompression.CompressedHQ;
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        private static Material GetOrCreateSpriteMaterial(string matName, Shader shader, bool zWrite)
        {
            string path = $"{MaterialsPath}/{matName}.mat";
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(shader) { name = matName };
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.shader = shader;
            mat.SetFloat("_ZWrite", zWrite ? 1f : 0f);
            EditorUtility.SetDirty(mat);
            return mat;
        }

        private static GameObject BuildOrUpdateHero3DPrefab()
        {
            if (!File.Exists(HeroFbxPath)) return null;

            GameObject fbxRoot = AssetDatabase.LoadAssetAtPath<GameObject>(HeroFbxPath);
            if (fbxRoot == null)
            {
                AssetDatabase.ImportAsset(HeroFbxPath, ImportAssetOptions.ForceUpdate);
                fbxRoot = AssetDatabase.LoadAssetAtPath<GameObject>(HeroFbxPath);
            }
            if (fbxRoot == null) return null;

            ConfigureHeroFbxLoopSettings();

            var sumiPalette = new Dictionary<string, Material>(StringComparer.OrdinalIgnoreCase)
            {
                ["Mat_Hero_MaroonTorso"]  = GetOrCreateSumiMaterial("Mat_Hero_MaroonTorso",  new Color(0.494f, 0.149f, 0.169f), 0.0075f),
                ["Mat_Hero_NavySleeves"]  = GetOrCreateSumiMaterial("Mat_Hero_NavySleeves",  new Color(0.133f, 0.196f, 0.302f), 0.0075f),
                ["Mat_Hero_Skin"]         = GetOrCreateSumiMaterial("Mat_Hero_Skin",         new Color(0.792f, 0.588f, 0.459f), 0.0065f),
                ["Mat_Hero_DarkHair"]     = GetOrCreateSumiMaterial("Mat_Hero_DarkHair",     new Color(0.094f, 0.102f, 0.125f), 0.0065f),
                ["Mat_Hero_GlassesFrame"] = GetOrCreateSumiMaterial("Mat_Hero_GlassesFrame", new Color(0.071f, 0.078f, 0.094f), 0.0018f),
                ["Mat_Hero_GlassesLens"]  = GetOrCreateSumiMaterial("Mat_Hero_GlassesLens",  new Color(0.560f, 0.706f, 0.792f), 0.0010f),
                ["Mat_Hero_EyeSclera"]    = GetOrCreateSumiMaterial("Mat_Hero_EyeSclera",    new Color(0.894f, 0.910f, 0.925f), 0.0000f),
                ["Mat_Hero_Jeans"]        = GetOrCreateSumiMaterial("Mat_Hero_Jeans",        new Color(0.157f, 0.200f, 0.259f), 0.0075f),
                ["Mat_Hero_Boots"]        = GetOrCreateSumiMaterial("Mat_Hero_Boots",        new Color(0.235f, 0.176f, 0.141f), 0.0070f),
                ["Mat_Hero_BootSole"]     = GetOrCreateSumiMaterial("Mat_Hero_BootSole",     new Color(0.102f, 0.090f, 0.082f), 0.0050f),
                ["Mat_Sword_Steel"]       = GetOrCreateSumiMaterial("Mat_Sword_Steel",       new Color(0.776f, 0.816f, 0.855f), 0.0045f),
                ["Mat_Sword_Grip"]        = GetOrCreateSumiMaterial("Mat_Sword_Grip",        new Color(0.180f, 0.141f, 0.118f), 0.0045f),
            };

            AnimatorController controller = BuildHeroAnimatorController();

            GameObject tempRoot = new GameObject("Hero_Miscast_3D");
            try
            {
                GameObject modelInst = (GameObject)PrefabUtility.InstantiatePrefab(fbxRoot, tempRoot.transform);
                modelInst.name = "Model_HeroRig";
                modelInst.transform.localPosition = Vector3.zero;
                modelInst.transform.localRotation = Quaternion.identity;
                modelInst.transform.localScale = Vector3.one;

                foreach (Renderer r in modelInst.GetComponentsInChildren<Renderer>(true))
                {
                    Material[] mats = r.sharedMaterials;
                    for (int i = 0; i < mats.Length; i++)
                    {
                        string mName = mats[i] != null ? mats[i].name : string.Empty;
                        if (sumiPalette.TryGetValue(mName, out Material sumiMat))
                        {
                            mats[i] = sumiMat;
                        }
                    }
                    r.sharedMaterials = mats;
                }

                Animator anim = modelInst.GetComponent<Animator>();
                if (anim == null) anim = modelInst.AddComponent<Animator>();
                anim.runtimeAnimatorController = controller;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                tempRoot.AddComponent<HeroVisualAnimatorBridge>();

                GameObject savedPrefab = PrefabUtility.SaveAsPrefabAsset(tempRoot, HeroPrefabPath);
                return savedPrefab;
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(tempRoot);
            }
        }

        private static void ConfigureHeroFbxLoopSettings()
        {
            ModelImporter mi = AssetImporter.GetAtPath(HeroFbxPath) as ModelImporter;
            if (mi == null) return;

            ModelImporterClipAnimation[] clips = mi.clipAnimations;
            if (clips == null || clips.Length == 0) clips = mi.defaultClipAnimations;
            if (clips == null || clips.Length == 0) return;

            bool needsApply = mi.clipAnimations == null || mi.clipAnimations.Length == 0;
            for (int i = 0; i < clips.Length; i++)
            {
                bool loop = clips[i].name.IndexOf("Idle", StringComparison.OrdinalIgnoreCase) >= 0 ||
                            clips[i].name.IndexOf("Run", StringComparison.OrdinalIgnoreCase) >= 0;
                if (clips[i].loopTime != loop)
                {
                    clips[i].loopTime = loop;
                    needsApply = true;
                }
            }

            if (needsApply)
            {
                mi.clipAnimations = clips;
                mi.SaveAndReimport();
            }
        }

        private static AnimatorController BuildHeroAnimatorController()
        {
            AnimationClip idleClip = null;
            AnimationClip runClip = null;
            AnimationClip slashClip = null;
            AnimationClip dashClip = null;

            foreach (UnityEngine.Object sub in AssetDatabase.LoadAllAssetsAtPath(HeroFbxPath))
            {
                if (sub is AnimationClip c && !c.name.StartsWith("__preview__"))
                {
                    if (c.name.IndexOf("Idle", StringComparison.OrdinalIgnoreCase) >= 0) idleClip = c;
                    else if (c.name.IndexOf("Run", StringComparison.OrdinalIgnoreCase) >= 0) runClip = c;
                    else if (c.name.IndexOf("Slash", StringComparison.OrdinalIgnoreCase) >= 0) slashClip = c;
                    else if (c.name.IndexOf("Dash", StringComparison.OrdinalIgnoreCase) >= 0) dashClip = c;
                }
            }

            if (File.Exists(HeroControllerPath))
            {
                AssetDatabase.DeleteAsset(HeroControllerPath);
            }

            AnimatorController ctrl = AnimatorController.CreateAnimatorControllerAtPath(HeroControllerPath);
            ctrl.AddParameter("Speed", AnimatorControllerParameterType.Float);
            ctrl.AddParameter("IsDashing", AnimatorControllerParameterType.Bool);
            ctrl.AddParameter("Attack", AnimatorControllerParameterType.Trigger);

            AnimatorStateMachine sm = ctrl.layers[0].stateMachine;
            AnimatorState idle = sm.AddState("Idle");
            idle.motion = idleClip;
            sm.defaultState = idle;

            AnimatorState run = sm.AddState("Run");
            run.motion = runClip != null ? runClip : idleClip;

            AnimatorState slash = sm.AddState("Slash");
            slash.motion = slashClip != null ? slashClip : idleClip;

            AnimatorState dash = sm.AddState("Dash");
            dash.motion = dashClip != null ? dashClip : run.motion;

            AnimatorStateTransition idleToRun = idle.AddTransition(run);
            idleToRun.hasExitTime = false;
            idleToRun.duration = 0.08f;
            idleToRun.AddCondition(AnimatorConditionMode.Greater, 0.35f, "Speed");

            AnimatorStateTransition runToIdle = run.AddTransition(idle);
            runToIdle.hasExitTime = false;
            runToIdle.duration = 0.10f;
            runToIdle.AddCondition(AnimatorConditionMode.Less, 0.25f, "Speed");

            AnimatorStateTransition anyToDash = sm.AddAnyStateTransition(dash);
            anyToDash.hasExitTime = false;
            anyToDash.canTransitionToSelf = false;
            anyToDash.duration = 0.05f;
            anyToDash.AddCondition(AnimatorConditionMode.If, 0f, "IsDashing");

            AnimatorStateTransition dashToIdle = dash.AddTransition(idle);
            dashToIdle.hasExitTime = false;
            dashToIdle.duration = 0.08f;
            dashToIdle.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsDashing");

            AnimatorStateTransition anyToSlash = sm.AddAnyStateTransition(slash);
            anyToSlash.hasExitTime = false;
            anyToSlash.duration = 0.04f;
            anyToSlash.AddCondition(AnimatorConditionMode.If, 0f, "Attack");

            AnimatorStateTransition slashToIdle = slash.AddTransition(idle);
            slashToIdle.hasExitTime = true;
            slashToIdle.exitTime = 0.90f;
            slashToIdle.duration = 0.08f;

            EditorUtility.SetDirty(ctrl);
            return ctrl;
        }

        private static Material GetOrCreateSumiMaterial(string matName, Color baseColor, float outlineWidth)
        {
            string path = $"{SumiMaterialsPath}/{matName}.mat";
            Shader sumiShader = Shader.Find("MISCAST/URP/SumiInkCelOutline");
            if (sumiShader == null) sumiShader = Shader.Find("Universal Render Pipeline/Lit");
            if (sumiShader == null) sumiShader = Shader.Find("Standard");

            Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(sumiShader) { name = matName };
                ConfigureSumiMatProps(mat, sumiShader, baseColor, outlineWidth);
                AssetDatabase.CreateAsset(mat, path);
            }
            else
            {
                mat.shader = sumiShader;
                ConfigureSumiMatProps(mat, sumiShader, baseColor, outlineWidth);
                EditorUtility.SetDirty(mat);
            }
            return mat;
        }

        private static void ConfigureSumiMatProps(Material mat, Shader shader, Color baseColor, float outlineWidth)
        {
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", baseColor);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", baseColor);
            if (mat.HasProperty("_OutlineWidth")) mat.SetFloat("_OutlineWidth", outlineWidth);
            if (mat.HasProperty("_OutlineColor")) mat.SetColor("_OutlineColor", new Color(0.055f, 0.058f, 0.072f, 1f));
            if (mat.HasProperty("_ShadowTint")) mat.SetColor("_ShadowTint", new Color(0.34f, 0.32f, 0.42f, 1f));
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
