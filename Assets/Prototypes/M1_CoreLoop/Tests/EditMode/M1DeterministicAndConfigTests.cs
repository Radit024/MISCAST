using System.Collections.Generic;
using NUnit.Framework;

namespace Miscast.Prototypes.M1.Tests
{
    public class M1DeterministicAndConfigTests
    {
        [Test]
        public void TuningDefaults_MatchGddDesignNumbers()
        {
            var cfg = new M1TuningConfig();

            Assert.That(cfg.playerMaxHp, Is.EqualTo(50));
            Assert.That(cfg.moveSpeed, Is.EqualTo(6.5f).Within(0.001f));
            Assert.That(cfg.dashDistance, Is.EqualTo(4.0f).Within(0.001f));
            Assert.That(cfg.dashDuration, Is.EqualTo(0.15f).Within(0.001f));
            Assert.That(cfg.dashIFrameDuration, Is.EqualTo(0.15f).Within(0.001f));
            Assert.That(cfg.comboHit1Damage, Is.EqualTo(15));
            Assert.That(cfg.comboHit2Damage, Is.EqualTo(15));
            Assert.That(cfg.comboHit3Damage, Is.EqualTo(25));
            Assert.That(cfg.stanceSwitchCooldown, Is.EqualTo(0.50f).Within(0.001f));
            Assert.That(cfg.kitsuneAttackSpeedMultiplier, Is.EqualTo(1.25f).Within(0.001f));
            Assert.That(cfg.kitsunebiMaxStacks, Is.EqualTo(3));
            Assert.That(cfg.koiDamageTakenMultiplier, Is.EqualTo(0.75f).Within(0.001f));
            Assert.That(cfg.koiKnockbackDistance, Is.EqualTo(2.0f).Within(0.001f));
            Assert.That(cfg.koiParryWindow, Is.EqualTo(0.20f).Within(0.001f));
            Assert.That(cfg.stanceBurstWindowAfterDash, Is.EqualTo(0.25f).Within(0.001f));
            Assert.That(cfg.stanceBurstDamage, Is.EqualTo(40));
            Assert.That(cfg.stanceBurstRadius, Is.EqualTo(3.0f).Within(0.001f));
            Assert.That(cfg.roomsPerRun, Is.EqualTo(5));
        }

        [Test]
        public void SubSeeds_SameRunSeed_ProducesIdenticalWavesAndDoorsAcross500Seeds()
        {
            for (int seed = 1000; seed < 1500; seed++)
            {
                for (int room = 1; room <= 5; room++)
                {
                    List<EnemyArchetype> waveA = M1RunManager.BuildDeterministicWaveRoster(seed, room, 1);
                    List<EnemyArchetype> waveB = M1RunManager.BuildDeterministicWaveRoster(seed, room, 1);

                    Assert.That(waveA, Is.Not.Empty, $"Room {room} on seed {seed} had empty wave");
                    CollectionAssert.AreEqual(waveA, waveB);

                    if (room < 5)
                    {
                        var doorsA = M1RunManager.BuildDeterministicDoorChoices(seed, room);
                        var doorsB = M1RunManager.BuildDeterministicDoorChoices(seed, room);
                        Assert.That(doorsA, Is.EqualTo(doorsB));
                        Assert.That(doorsA.right, Is.EqualTo(DoorRewardKind.HealThirtyPercent));
                    }
                }
            }
        }
    }
}
