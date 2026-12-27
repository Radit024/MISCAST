using System.Collections.Generic;
using System.IO;
using Miscast.Game.Editor;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Miscast.Game.Tests
{
    public class M2DataAndBoonLogicEditModeTests
    {
        [Test]
        public void PlayerBoonLoadout_ComputesAllNineM2BoonsAndClearsOnReset()
        {
            var go = new GameObject("TestBoonLoadout");
            var createdAssets = new List<BoonDefinitionSO>();

            try
            {
                PlayerBoonLoadout loadout = go.AddComponent<PlayerBoonLoadout>();

                BoonDefinitionSO MakeBoon(string id, SpiritPatron patron, BoonEffectKind kind, float p, float s = 0f)
                {
                    var b = ScriptableObject.CreateInstance<BoonDefinitionSO>();
                    b.boonId = id;
                    b.patron = patron;
                    b.displayName = id;
                    b.effectKind = kind;
                    b.primaryValue = p;
                    b.secondaryValue = s;
                    createdAssets.Add(b);
                    return b;
                }

                BoonDefinitionSO karasuDash = MakeBoon("karasu_extra_dash", SpiritPatron.Karasu, BoonEffectKind.KarasuExtraDashCharge, 1f);
                Assert.IsTrue(loadout.AddBoon(karasuDash));
                Assert.IsFalse(loadout.AddBoon(karasuDash), "Duplicate boonId should be rejected.");

                Assert.IsTrue(loadout.AddBoon(MakeBoon("karasu_wind_step", SpiritPatron.Karasu, BoonEffectKind.KarasuWindStep, 0.20f, 0.25f)));
                Assert.IsTrue(loadout.AddBoon(MakeBoon("karasu_razor_feathers", SpiritPatron.Karasu, BoonEffectKind.KarasuRazorFeathers, 18f)));

                Assert.IsTrue(loadout.AddBoon(MakeBoon("raiju_chain_claw", SpiritPatron.Raiju, BoonEffectKind.RaijuChainClaw, 12f, 2f)));
                Assert.IsTrue(loadout.AddBoon(MakeBoon("raiju_thunder_roar", SpiritPatron.Raiju, BoonEffectKind.RaijuThunderRoar, 25f, 1.0f)));
                Assert.IsTrue(loadout.AddBoon(MakeBoon("raiju_bolt_wake", SpiritPatron.Raiju, BoonEffectKind.RaijuBoltWake, 30f)));

                Assert.IsTrue(loadout.AddBoon(MakeBoon("komainu_guardian_fang", SpiritPatron.Komainu, BoonEffectKind.KomainuGuardianFang, 1f)));
                Assert.IsTrue(loadout.AddBoon(MakeBoon("komainu_sacred_step", SpiritPatron.Komainu, BoonEffectKind.KomainuSacredStep, 1f)));
                Assert.IsTrue(loadout.AddBoon(MakeBoon("komainu_gate_ward", SpiritPatron.Komainu, BoonEffectKind.KomainuGateWard, 1f)));

                Assert.AreEqual(9, loadout.ActiveBoons.Count);
                Assert.AreEqual(1, loadout.ExtraDashCharges);
                Assert.AreEqual(1.20f, loadout.MoveSpeedMultiplier, 0.001f);
                Assert.AreEqual(0.75f, loadout.DashCooldownMultiplier, 0.001f);
                Assert.AreEqual(18, loadout.DashSlashDamage);
                Assert.AreEqual(12, loadout.ChainLightningDamage);
                Assert.AreEqual(2, loadout.ChainLightningTargets);
                Assert.AreEqual(25, loadout.BonusStanceBurstDamage);
                Assert.AreEqual(1.0f, loadout.BonusStanceBurstRadius, 0.001f);
                Assert.AreEqual(30, loadout.SpecialLightningStrikeDamage);
                Assert.IsTrue(loadout.HasAttackProjectileDeflect);
                Assert.IsTrue(loadout.HasDashProjectileDeflect);
                Assert.AreEqual(1, loadout.GateWardLayersPerRoom);

                loadout.ClearForNewRun();
                Assert.AreEqual(0, loadout.ActiveBoons.Count);
                Assert.AreEqual(0, loadout.ExtraDashCharges);
                Assert.AreEqual(1.0f, loadout.MoveSpeedMultiplier, 0.001f);
                Assert.IsFalse(loadout.HasAttackProjectileDeflect);
                Assert.IsFalse(loadout.HasDashProjectileDeflect);
                Assert.AreEqual(0, loadout.GateWardLayersPerRoom);
            }
            finally
            {
                for (int i = 0; i < createdAssets.Count; i++)
                {
                    Object.DestroyImmediate(createdAssets[i]);
                }
                Object.DestroyImmediate(go);
            }
        }

        [Test]
        public void BiomeRunDirector_DeterministicSubSeedsAndDoors_AreReproducible()
        {
            var first = BiomeRunDirector.BuildDeterministicRoomDoors(424242, 3);
            var second = BiomeRunDirector.BuildDeterministicRoomDoors(424242, 3);

            Assert.AreEqual(first.left, second.left);
            Assert.AreEqual(first.right, second.right);

            Assert.That(first.left, Is.EqualTo(RoomRewardKind.BoonKarasu)
                .Or.EqualTo(RoomRewardKind.BoonRaiju)
                .Or.EqualTo(RoomRewardKind.BoonKomainu));
            Assert.That(first.right, Is.EqualTo(RoomRewardKind.HealSpring)
                .Or.EqualTo(RoomRewardKind.ArcaneCoins));

            SpiritPatron p1 = BiomeRunDirector.PickDeterministicPatron(424242, 1, 501);
            SpiritPatron p2 = BiomeRunDirector.PickDeterministicPatron(424242, 1, 501);
            Assert.AreEqual(p1, p2);
        }

        [Test]
        public void M2GeneratedBiome1Assets_MatchGddMilestone2Spec()
        {
            const string biomeAssetPath = "Assets/_Game/Data/Biome1_WitheredForest.asset";
            BiomeDefinitionSO biome = AssetDatabase.LoadAssetAtPath<BiomeDefinitionSO>(biomeAssetPath);
            if (biome == null)
            {
                M2AssetAndSceneBuilder.BuildAllBatch();
                biome = AssetDatabase.LoadAssetAtPath<BiomeDefinitionSO>(biomeAssetPath);
            }

            Assert.IsNotNull(biome, "Biome1_WitheredForest.asset must exist.");
            Assert.AreEqual(10, biome.totalRooms);
            Assert.AreEqual(5, biome.midBossRoomNumber);
            Assert.AreEqual(9, biome.merchantRoomNumber);
            Assert.AreEqual(10, biome.bossRoomNumber);
            Assert.AreEqual(9, biome.boonPool.Count);
            Assert.AreEqual(3, biome.merchantItems.Count);
            Assert.IsNotNull(biome.biomeBossEnemy);
            Assert.AreEqual(900, biome.biomeBossEnemy.maxHp);
            Assert.IsTrue(biome.biomeBossEnemy.isTwoPhaseBoss);
            Assert.AreEqual(0.50f, biome.biomeBossEnemy.phase2HpThreshold, 0.001f);
            Assert.IsTrue(File.Exists(M2AssetAndSceneBuilder.SceneAssetPath));
        }

        [Test]
        public void EnemyCoinsBeforeShop_StayInsideMerchantDesignRange()
        {
            var biome = AssetDatabase.LoadAssetAtPath<BiomeDefinitionSO>("Assets/_Game/Data/Biome1_WitheredForest.asset");
            Assert.IsNotNull(biome);

            for (int seed = 1; seed <= 200; seed++)
            {
                int coins = biome.midBossEnemy.coinReward + 2 * biome.swarmEnemy.coinReward;
                for (int room = 1; room < biome.merchantRoomNumber; room++)
                {
                    if (room == biome.midBossRoomNumber) continue;
                    int waves = BiomeRunDirector.WavesForRoom(room);
                    for (int wave = 1; wave <= waves; wave++)
                    {
                        var rng = new System.Random(BiomeRunDirector.DeriveSubSeed(seed, room, 200 + wave));
                        foreach (EnemyDefinitionSO e in BiomeRunDirector.BuildWaveRoster(biome, room, wave, waves, rng))
                        {
                            coins += e.coinReward;
                        }
                    }
                }
                Assert.That(coins, Is.InRange(90, 130), $"seed {seed}");
            }
        }

        [TestCase(-1f, -1f, 0)]
        [TestCase(-1f, 0f, 1)]
        [TestCase(-1f, 1f, 2)]
        [TestCase(0f, 1f, 3)]
        [TestCase(1f, 1f, 4)]
        [TestCase(1f, 0f, 5)]
        [TestCase(1f, -1f, 6)]
        [TestCase(0f, -1f, 7)]
        public void HeroSprite_FacingPicksSheetRow_ForIsometricCamera(float x, float z, int row)
        {
            Assert.AreEqual(row, HeroSpriteAnimator.DirectionFor(new Vector3(x, 0f, z), 45f));
        }

        [Test]
        public void HeroSprite_SheetsKeepFullResolution_AndSceneUsesSpriteHero()
        {
            foreach ((string clip, int columns) in new[] { ("Idle", 18), ("Run", 20), ("Slash", 18), ("Dash", 12) })
            {
                var sheet = AssetDatabase.LoadAssetAtPath<Texture2D>($"{M2AssetAndSceneBuilder.HeroSpritesPath}/Hero_Miscast_{clip}.png");
                Assert.IsNotNull(sheet, clip);
                Assert.AreEqual(columns * 320, sheet.width, clip);
                Assert.AreEqual(8 * 320, sheet.height, clip);
            }

            Assert.IsTrue(Shader.Find("MISCAST/URP/SpriteBillboard").isSupported);
            string scene = File.ReadAllText(M2AssetAndSceneBuilder.SceneAssetPath);
            StringAssert.Contains(AssetDatabase.AssetPathToGUID(M2AssetAndSceneBuilder.HeroSpritePrefabPath), scene);
            StringAssert.Contains(AssetDatabase.AssetPathToGUID("Assets/_Game/Materials/Hero_StanceRing.mat"), scene);
            StringAssert.Contains(AssetDatabase.AssetPathToGUID("Assets/_Game/Materials/Fx_StanceBurst.mat"), scene);
            StringAssert.DoesNotContain(AssetDatabase.AssetPathToGUID(M2AssetAndSceneBuilder.HeroPrefabPath), scene);
        }

        [TestCase("Enemy_Rootcrawler", 240)]
        [TestCase("Enemy_SporeSpitter", 256)]
        [TestCase("Enemy_BlightedSentinel", 400)]
        [TestCase("MidBoss_ElderSentinel", 384, true)]
        [TestCase("Boss_Titania", 384, true)]
        public void EnemySprite_DefinitionUsesFullResolutionSheets(string id, int cell, bool hasVolley = false)
        {
            var def = AssetDatabase.LoadAssetAtPath<EnemyDefinitionSO>($"{M2AssetAndSceneBuilder.EnemiesPath}/{id}.asset");
            Assert.IsNotNull(def.spritePrefab);
            var clips = new SerializedObject(def.spritePrefab.GetComponent<EnemySpriteAnimator>());
            var names = new List<string> { "idle", "move", "death", "strike.telegraph", "strike.attack" };
            if (hasVolley) names.AddRange(new[] { "rangedStrike.telegraph", "rangedStrike.attack" });
            foreach (string clip in names)
            {
                var sheet = (Texture2D)clips.FindProperty(clip + ".sheet").objectReferenceValue;
                Assert.IsNotNull(sheet, clip);
                Assert.AreEqual(clips.FindProperty(clip + ".columns").intValue * cell, sheet.width, clip);
                Assert.AreEqual(8 * cell, sheet.height, clip);
            }
        }

        [Test]
        public void MerchantSprite_BiomeUsesFullResolutionSheets()
        {
            var biome = AssetDatabase.LoadAssetAtPath<BiomeDefinitionSO>($"{M2AssetAndSceneBuilder.DataPath}/Biome1_WitheredForest.asset");
            Assert.IsNotNull(biome.merchantSpritePrefab);
            var clips = new SerializedObject(biome.merchantSpritePrefab.GetComponent<NpcSpriteAnimator>());
            foreach (string clip in new[] { "idle", "wave" })
            {
                var sheet = (Texture2D)clips.FindProperty(clip + ".sheet").objectReferenceValue;
                Assert.IsNotNull(sheet, clip);
                Assert.AreEqual(clips.FindProperty(clip + ".columns").intValue * 256, sheet.width, clip);
                Assert.AreEqual(8 * 256, sheet.height, clip);
            }
        }

        [Test]
        public void ArenaScene_WallPiecesKeepTheirStates_AndFloorIsTextured()
        {
            var scene = EditorSceneManager.OpenScene(M2AssetAndSceneBuilder.SceneAssetPath, OpenSceneMode.Additive);
            try
            {
                Transform arena = null;
                foreach (GameObject root in scene.GetRootGameObjects())
                {
                    if (root.name == "M2_BiomeArena") arena = root.transform;
                }
                Assert.IsNotNull(arena);
                Assert.IsNotNull(arena.Find("ArenaFloor").GetComponent<Renderer>().sharedMaterial.GetTexture("_BaseMap"));
                Assert.IsFalse(arena.Find("Wall_North").GetComponent<Renderer>().enabled);

                PropSprite[] pieces = arena.Find("ArenaWalls").GetComponentsInChildren<PropSprite>();
                Assert.AreEqual(4 * 14 + 4, pieces.Length);
                foreach (PropSprite piece in pieces)
                {
                    Vector3 p = piece.transform.parent.position;
                    bool sideRun = Mathf.Abs(p.x) > 10.6f;
                    bool endRun = Mathf.Abs(p.z) > 10.6f;
                    int kind = sideRun && endRun ? 2 : sideRun ? 1 : 0;
                    Assert.AreEqual(kind, piece.State / 3, $"{p} state {piece.State}");
                }
            }
            finally
            {
                EditorSceneManager.CloseScene(scene, removeScene: true);
            }
        }

        [Test]
        public void CampScene_PropsAreSpritesAndOnlyTheGateIsPassable()
        {
            var scene = EditorSceneManager.OpenScene(M2AssetAndSceneBuilder.SceneAssetPath, OpenSceneMode.Additive);
            try
            {
                Transform camp = null;
                foreach (GameObject root in scene.GetRootGameObjects())
                {
                    if (root.name == "M2_BiomeArena") camp = root.transform.Find("CampProps_MejaKafe");
                }
                Assert.IsNotNull(camp);
                foreach (string post in new[] { "Pos_Pedagang", "Pos_PandaiBesi", "Pos_AhliRune", "Pos_Necromancer", "Pos_Koki", "MejaKafe" })
                {
                    Transform t = camp.Find(post);
                    Assert.IsNotNull(t, post);
                    Assert.IsNotNull(t.GetComponentInChildren<PropSprite>(), post);
                    Assert.IsNotNull(t.GetComponentInChildren<SolidObstacle>(), post);
                }
                Transform gate = camp.Find("GerbangAbyss_Biome1");
                Assert.IsNotNull(gate.GetComponentInChildren<PropSprite>());
                Assert.IsNull(gate.GetComponentInChildren<SolidObstacle>());
            }
            finally
            {
                EditorSceneManager.CloseScene(scene, removeScene: true);
            }
        }

        [Test]
        public void ShopProps_UseFullResolutionSheets()
        {
            var biome = AssetDatabase.LoadAssetAtPath<BiomeDefinitionSO>($"{M2AssetAndSceneBuilder.DataPath}/Biome1_WitheredForest.asset");
            Vector2Int SheetSize(GameObject prefab)
            {
                Texture sheet = prefab.GetComponent<MeshRenderer>().sharedMaterial.GetTexture("_BaseMap");
                return new Vector2Int(sheet.width, sheet.height);
            }
            Assert.AreEqual(new Vector2Int(608, 608), SheetSize(biome.merchantCartPrefab));
            Assert.AreEqual(new Vector2Int(704, 704), SheetSize(biome.bossGatePrefab));
            Assert.AreEqual(new Vector2Int(576 * 6, 576), SheetSize(biome.rewardGatePrefab));
            Assert.AreEqual(new Vector2Int(416, 416), SheetSize(biome.pillarPrefab));
            Assert.AreEqual(new Vector2Int(416, 416), SheetSize(biome.stumpPrefab));
            Assert.AreEqual(new Vector2Int(448, 448), SheetSize(biome.briarPrefab));
            Texture pool = biome.sporePoolMaterial.GetTexture("_BaseMap");
            Assert.AreEqual(new Vector2Int(448 * SporeHazardZone.SheetFrames, 448), new Vector2Int(pool.width, pool.height));
            Assert.AreSame(biome.sporePoolMaterial, biome.biomeBossEnemy.sporePoolMaterial);
            Texture ring = biome.biomeBossEnemy.dangerRingMaterial.GetTexture("_BaseMap");
            Assert.AreEqual(new Vector2Int(448 * MeleeDangerRing.SheetFrames, 448), new Vector2Int(ring.width, ring.height));
            Texture bolt = biome.biomeBossEnemy.projectileMaterial.GetTexture("_BaseMap");
            Assert.AreEqual(new Vector2Int(192 * CombatProjectile.SheetFrames, 192 * CombatProjectile.SheetRows), new Vector2Int(bolt.width, bolt.height));
            Texture flames = biome.biomeBossEnemy.kitsunebiMaterial.GetTexture("_BaseMap");
            Assert.AreEqual(new Vector2Int(96 * KitsunebiMarks.SheetFrames, 96 * KitsunebiMarks.SheetRows), new Vector2Int(flames.width, flames.height));
            Texture burn = biome.biomeBossEnemy.burnMaterial.GetTexture("_BaseMap");
            Assert.AreEqual(new Vector2Int(128 * BurnFlames.SheetFrames, 128), new Vector2Int(burn.width, burn.height));
            foreach (MerchantItemSO item in biome.merchantItems)
            {
                Assert.AreEqual(new Vector2Int(640, 320), SheetSize(item.tablePrefab), item.itemId);
            }
        }

        [Test]
        public void Hero3DAndSpriteBaker_GeneratesTransparentSliced8DirSheets()
        {
            GameObject heroPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(M2AssetAndSceneBuilder.HeroPrefabPath);
            if (heroPrefab == null)
            {
                M2AssetAndSceneBuilder.BuildAllBatch();
                heroPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(M2AssetAndSceneBuilder.HeroPrefabPath);
            }

            Assert.IsNotNull(Shader.Find("MISCAST/URP/SumiInkCelOutline"), "Sumi-Ink URP shader must compile.");
            Assert.IsNotNull(heroPrefab, "Hero_Miscast_3D.prefab must be built from Hero_Miscast.fbx.");

            SpriteBakeManifest manifest = SpriteBaker8DirWindow.BakeCharacterToSpriteSheets(
                heroPrefab,
                "Hero_Miscast",
                "Assets/_Game/Art/BakedSprites",
                cellSize: 128,
                fps: 12,
                pitchDegrees: 38f);

            Assert.IsNotNull(manifest);
            Assert.GreaterOrEqual(manifest.sheets.Count, 1);

            string firstSheetPath = manifest.sheets[0].assetPath;
            Assert.IsTrue(File.Exists(firstSheetPath));

            var importer = AssetImporter.GetAtPath(firstSheetPath) as TextureImporter;
            Assert.IsNotNull(importer);
            Assert.AreEqual(TextureImporterType.Sprite, importer.textureType);
            Assert.AreEqual(SpriteImportMode.Multiple, importer.spriteImportMode);
            Assert.IsFalse(importer.mipmapEnabled);

            byte[] rawPng = File.ReadAllBytes(firstSheetPath);
            var verifyTex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            try
            {
                Assert.IsTrue(verifyTex.LoadImage(rawPng));
                Color cornerPixel = verifyTex.GetPixel(1, 1);
                Assert.AreEqual(0f, cornerPixel.a, 0.01f, "Corner pixel must have true transparent alpha (0).");
            }
            finally
            {
                Object.DestroyImmediate(verifyTex);
            }
        }
    }
}
