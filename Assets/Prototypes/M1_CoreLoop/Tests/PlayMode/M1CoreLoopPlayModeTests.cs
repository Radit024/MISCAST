using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace Miscast.Prototypes.M1.Tests
{
    public class M1CoreLoopPlayModeTests
    {
        private readonly List<GameObject> _spawned = new List<GameObject>();

        [TearDown]
        public void TearDown()
        {
            for (int i = 0; i < _spawned.Count; i++)
            {
                if (_spawned[i] != null)
                {
                    Object.Destroy(_spawned[i]);
                }
            }
            _spawned.Clear();

            foreach (var extra in Object.FindObjectsByType<M1EnemyProjectile>())
            {
                if (extra != null) Object.Destroy(extra.gameObject);
            }
            foreach (var enemy in Object.FindObjectsByType<M1EnemyAgent>())
            {
                if (enemy != null) Object.Destroy(enemy.gameObject);
            }
            GameObject env = GameObject.Find("M1_GreyboxArena");
            if (env != null) Object.Destroy(env);
        }

        private (M1PlayerController player, M1InputReader input) CreateTestPlayer(Vector3 pos)
        {
            GameObject go = new GameObject("TestPlayer");
            go.transform.position = pos;
            var input = go.AddComponent<M1InputReader>();
            input.SetTestMode(true);
            var player = go.AddComponent<M1PlayerController>();
            player.SetArenaHalfExtent(9.0f);
            _spawned.Add(go);
            return (player, input);
        }

        private M1EnemyHealth CreateDummyEnemy(Vector3 pos, int hp = 200)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "DummyEnemy";
            go.transform.position = pos;
            var health = go.AddComponent<M1EnemyHealth>();
            health.Initialize(hp, 9.0f, frontShielded: false);
            _spawned.Add(go);
            return health;
        }

        [UnityTest]
        public IEnumerator DashThenSwitchStance_TriggersStanceBurstAndClampsArenaBounds()
        {
            var (player, input) = CreateTestPlayer(new Vector3(0f, 0f, 0f));
            input.SetAimOverride(Vector3.forward);
            M1EnemyHealth enemy = CreateDummyEnemy(new Vector3(0f, 0f, 5.2f), hp: 200);

            yield return null;

            // Dash forward (~4.0m toward z=4.0, bringing enemy at z=5.2 within 3.0m burst radius)
            input.InjectDash();
            yield return new WaitForSeconds(0.18f);

            Assert.That(player.transform.position.z, Is.GreaterThan(3.4f));
            Assert.That(player.IsStanceBurstWindowOpen, Is.True, "Stance burst window should be open right after dash");

            // Switch stance inside the 0.25s post-dash window -> triggers 40-damage Stance Burst
            input.InjectSwitchStance();
            yield return null;

            Assert.That(player.CurrentStance, Is.EqualTo(StanceType.Koi));
            Assert.That(player.RunStanceBursts, Is.EqualTo(1));
            Assert.That(enemy.CurrentHp, Is.EqualTo(160), "Stance Burst must deal 40 damage");

            // Verify arena edge clamp on dash
            player.transform.position = new Vector3(0f, 0f, 8.2f);
            yield return new WaitForSeconds(0.40f);
            input.InjectDash();
            yield return new WaitForSeconds(0.20f);
            Assert.That(player.transform.position.z, Is.LessThanOrEqualTo(9.001f));
        }

        [UnityTest]
        public IEnumerator KitsuneAttacks_StackKitsunebiAndIgniteBurnOnFourthHit()
        {
            var (player, input) = CreateTestPlayer(Vector3.zero);
            input.SetAimOverride(Vector3.forward);
            M1EnemyHealth enemy = CreateDummyEnemy(new Vector3(0f, 0f, 1.5f), hp: 300);

            yield return null;
            Assert.That(player.CurrentStance, Is.EqualTo(StanceType.Kitsune));

            // 3 Kitsune hits -> 3 Kitsunebi stacks
            for (int hit = 1; hit <= 3; hit++)
            {
                input.InjectAttack();
                yield return new WaitForSeconds(0.22f);
            }

            Assert.That(enemy.KitsunebiStacks, Is.EqualTo(3));
            Assert.That(enemy.IsBurning, Is.False);
            int hpBeforeIgnition = enemy.CurrentHp;

            // 4th Kitsune hit -> ignites Kitsunebi burn & resets stacks
            input.InjectAttack();
            yield return new WaitForSeconds(0.12f);

            Assert.That(enemy.IsBurning, Is.True);
            Assert.That(enemy.KitsunebiStacks, Is.EqualTo(0));

            int hpRightAfterIgnition = enemy.CurrentHp;
            Assert.That(hpRightAfterIgnition, Is.LessThan(hpBeforeIgnition));

            // Wait 1.1s for burn DoT (5 dmg/s) to tick further
            yield return new WaitForSeconds(1.1f);
            Assert.That(enemy.CurrentHp, Is.LessThan(hpRightAfterIgnition));
        }

        [UnityTest]
        public IEnumerator KoiStance_ReducesDamageBy25Percent_AndParryReflectsProjectileAt200Percent()
        {
            var (player, input) = CreateTestPlayer(Vector3.zero);
            input.SetAimOverride(Vector3.forward);
            M1EnemyHealth enemy = CreateDummyEnemy(new Vector3(0f, 0f, 3.0f), hp: 100);

            yield return null;

            // Switch to Koi stance
            input.InjectSwitchStance();
            yield return null;
            Assert.That(player.CurrentStance, Is.EqualTo(StanceType.Koi));

            // Raw 20 hit -> reduced by 25% to 15 damage (50 -> 35 HP)
            bool tookHit = player.ReceiveIncomingAttack(20, "TestMelee", enemy, out bool wasParried);
            Assert.That(tookHit, Is.True);
            Assert.That(wasParried, Is.False);
            Assert.That(player.CurrentHp, Is.EqualTo(35));

            // Wait out post-hit i-frames
            yield return new WaitForSeconds(0.55f);

            // Activate Koi Special (0.20s Parry Window) right as a 12-damage projectile hits
            input.InjectSpecial();
            yield return null;
            Assert.That(player.IsParrying, Is.True);

            GameObject orb = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            orb.transform.position = new Vector3(0f, 0.5f, 0.25f);
            var proj = orb.AddComponent<M1EnemyProjectile>();
            proj.Initialize(Vector3.back, 8f, 12, 9f, enemy);
            _spawned.Add(orb);

            yield return null;
            yield return null;

            Assert.That(player.CurrentHp, Is.EqualTo(35), "Parried projectile must deal 0 damage to player");
            Assert.That(player.RunParrySuccesses, Is.EqualTo(1));
            Assert.That(proj.IsReflected, Is.True);
            Assert.That(proj.CurrentDamage, Is.EqualTo(24), "Reflected projectile must scale to 200% damage");

            // Wait for reflected projectile to travel back and hit source enemy at z=3.0
            yield return new WaitForSeconds(0.45f);
            Assert.That(enemy.CurrentHp, Is.LessThan(80), "Reflected projectile + parry counter must damage enemy");
        }

        [UnityTest]
        public IEnumerator FullM1Loop_StartRunClearRoomDieAndRestartFromCampUnderTenSeconds()
        {
            var (player, input) = CreateTestPlayer(Vector3.zero);
            GameObject camGo = new GameObject("TestIsoCam");
            camGo.AddComponent<Camera>();
            var isoCam = camGo.AddComponent<M1IsometricCamera>();
            _spawned.Add(camGo);

            GameObject runGo = new GameObject("TestRunManager");
            var runManager = runGo.AddComponent<M1RunManager>();
            _spawned.Add(runGo);

            GameObject hudGo = new GameObject("TestHud");
            var hud = hudGo.AddComponent<M1PrototypeHud>();
            _spawned.Add(hudGo);

            runManager.Bind(player, isoCam);
            hud.Bind(player, runManager);
            runManager.EnterCamp(isInitialBoot: true);
            yield return null;

            Assert.That(runManager.Phase, Is.EqualTo(M1RunPhase.InCamp));

            // Walk into Gerbang Abyss at (0, 0, arenaHalfExtent - 2.2) to start Run #1
            player.transform.position = new Vector3(0f, 0f, runManager.ArenaHalfExtent - 2.2f);
            yield return null;
            yield return null;

            Assert.That(runManager.Phase, Is.EqualTo(M1RunPhase.InCombatRoom));
            Assert.That(runManager.CurrentRoomIndex, Is.EqualTo(1));
            Assert.That(runManager.TotalRunsStarted, Is.EqualTo(1));

            // Defeat Wave 1 & Wave 2 of Room 1
            for (int safety = 0; safety < 10 && runManager.Phase == M1RunPhase.InCombatRoom; safety++)
            {
                foreach (var agent in Object.FindObjectsByType<M1EnemyAgent>())
                {
                    if (agent != null && agent.Health != null && !agent.Health.IsDead)
                    {
                        agent.Health.ApplyDirectDamage(999, "TestClear", Vector3.forward, 0f, ignoreFrontShield: true);
                    }
                }
                yield return null;
                yield return null;
            }

            Assert.That(runManager.Phase, Is.EqualTo(M1RunPhase.ChooseDoor));
            Assert.That(runManager.ProfilePhotoShards, Is.EqualTo(1));
            Assert.That(runManager.RunCoins, Is.GreaterThan(0));

            // Choose left door to advance to Room 2
            runManager.ChooseDoor(0);
            yield return null;
            Assert.That(runManager.CurrentRoomIndex, Is.EqualTo(2));
            Assert.That(runManager.Phase, Is.EqualTo(M1RunPhase.InCombatRoom));

            // Die in Room 2 -> wipes RunCoins, preserves ProfilePhotoShards
            player.ReceiveIncomingAttack(999, "TestFatalHit", null, out _);
            yield return null;

            Assert.That(runManager.Phase, Is.EqualTo(M1RunPhase.RunSummaryOverlay));
            Assert.That(runManager.RunCoins, Is.EqualTo(0), "Run coins must reset on death");
            Assert.That(runManager.ProfilePhotoShards, Is.EqualTo(1), "Profile Photo Shards must persist on death");

            // Press Interact (E) to wake up at Kemah Meja Kafe and immediately walk into Gerbang Abyss
            input.InjectInteract();
            yield return null;
            Assert.That(runManager.Phase, Is.EqualTo(M1RunPhase.InCamp));
            Assert.That(player.CurrentHp, Is.EqualTo(50));

            player.transform.position = new Vector3(0f, 0f, runManager.ArenaHalfExtent - 2.2f);
            yield return null;
            yield return null;

            Assert.That(runManager.Phase, Is.EqualTo(M1RunPhase.InCombatRoom));
            Assert.That(runManager.TotalRunsStarted, Is.EqualTo(2));
            Assert.That(runManager.LastCampToRunSeconds, Is.GreaterThan(0f).And.LessThan(10.0f),
                "GDD M1 done-when criterion: player must be able to restart a new run in under 10 seconds");
        }
    }
}
