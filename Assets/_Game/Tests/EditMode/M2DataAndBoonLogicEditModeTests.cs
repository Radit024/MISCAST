using System.Collections.Generic;
using System.IO;
using Miscast.Game.Editor;
using NUnit.Framework;
using UnityEditor;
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
    }
}
