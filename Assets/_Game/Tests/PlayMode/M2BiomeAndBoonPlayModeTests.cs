using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using System.Reflection;
using UnityEngine;
using UnityEngine.TestTools;

namespace Miscast.Game.Tests
{
    public class M2BiomeAndBoonPlayModeTests
    {
        private readonly List<Object> _spawnedObjects = new List<Object>();
        private CombatConfigSO _combatConfig;
        private GameEventBusSO _eventBus;
        private BiomeDefinitionSO _biome;
        private PlayerActor _player;
        private BiomeRunDirector _director;

        [TearDown]
        public void TearDown()
        {
            Time.captureDeltaTime = 0f;
            foreach (CombatProjectile proj in Object.FindObjectsByType<CombatProjectile>())
            {
                if (proj != null) Object.Destroy(proj.gameObject);
            }
            foreach (EnemyBrain enemy in Object.FindObjectsByType<EnemyBrain>())
            {
                if (enemy != null) Object.Destroy(enemy.gameObject);
            }

            for (int i = _spawnedObjects.Count - 1; i >= 0; i--)
            {
                if (_spawnedObjects[i] != null)
                {
                    Object.Destroy(_spawnedObjects[i]);
                }
            }
            _spawnedObjects.Clear();
        }

        private IEnumerator BuildTestRig()
        {
            _combatConfig = Track(ScriptableObject.CreateInstance<CombatConfigSO>());
            _eventBus = Track(ScriptableObject.CreateInstance<GameEventBusSO>());
            _biome = BuildTestBiomeDefinition();

            GameObject camGo = Track(new GameObject("TestMainCamera"));
            camGo.tag = "MainCamera";
            Camera cam = camGo.AddComponent<Camera>();
            IsometricFollowCamera isoCam = camGo.AddComponent<IsometricFollowCamera>();

            GameObject playerGo = Track(new GameObject("TestPlayer"));
            GameInputReader input = playerGo.AddComponent<GameInputReader>();
            input.SetTestMode(true);
            playerGo.AddComponent<PlayerBoonLoadout>();
            _player = playerGo.AddComponent<PlayerActor>();
            _player.ConfigureReferences(_combatConfig, _eventBus, cam);

            GameObject directorGo = Track(new GameObject("TestDirector"));
            _director = directorGo.AddComponent<BiomeRunDirector>();
            _director.Bind(_player, isoCam, _biome, _eventBus);

            GameObject uiGo = Track(new GameObject("TestUI", typeof(RectTransform)));
            M2GameUiController ui = uiGo.AddComponent<M2GameUiController>();
            ui.Bind(_player, _director, _eventBus);

            yield return null;
        }

        [UnityTest]
        public IEnumerator Room1Clear_OpensSpiritBoonDraft_AndChoiceKeyGrantsBoon()
        {
            yield return BuildTestRig();

            _director.StartNewRun(explicitSeed: 12345);
            Assert.AreEqual(1, _director.CurrentRoomNumber);
            Assert.AreEqual(RunPhaseState.InCombatRoom, _director.Phase);

            int safety = 0;
            while (_director.Phase == RunPhaseState.InCombatRoom && safety++ < 10)
            {
                foreach (EnemyHealth eh in Object.FindObjectsByType<EnemyHealth>())
                {
                    if (eh != null && !eh.IsDead)
                    {
                        eh.ApplyDamage(999, "TestRoomClear", Vector3.forward, 0f, ignoreFrontShield: true);
                    }
                }
                yield return null;
            }

            Assert.AreEqual(RunPhaseState.SelectingBoon, _director.Phase);
            Assert.AreEqual(3, _director.CurrentBoonOffer.Count);
            Assert.IsTrue(_player.IsInputLockedForOverlay);

            var uniqueIds = new HashSet<string>();
            for (int i = 0; i < _director.CurrentBoonOffer.Count; i++)
            {
                Assert.IsTrue(uniqueIds.Add(_director.CurrentBoonOffer[i].boonId));
            }

            _player.Input.InjectChoiceSlot(2);
            yield return null;

            Assert.AreEqual(RunPhaseState.ChooseExitDoor, _director.Phase);
            Assert.IsFalse(_player.IsInputLockedForOverlay);
            Assert.AreEqual(1, _player.BoonLoadout.ActiveBoons.Count);
        }

        [UnityTest]
        public IEnumerator KomainuVsKoi_DistinctionD011_WardAndPassiveVsActiveReflect()
        {
            yield return BuildTestRig();

            BoonDefinitionSO gateWard = FindBoon(BoonEffectKind.KomainuGateWard);
            BoonDefinitionSO guardianFang = FindBoon(BoonEffectKind.KomainuGuardianFang);
            _player.OnBoonGranted(gateWard);
            _player.OnBoonGranted(guardianFang);

            _director.EnterBiomeRoom(2, null);
            foreach (EnemyHealth eh in Object.FindObjectsByType<EnemyHealth>())
            {
                if (eh != null) Object.Destroy(eh.gameObject);
            }
            yield return null;

            // 1. Komainu Gate Ward absorbs 1 full hit without losing HP
            Assert.AreEqual(1, _player.CurrentWardLayers);
            int fullHp = _player.CurrentHp;
            _player.ReceiveIncomingAttack(25, "TestStrike", null, out bool wasParried);
            Assert.IsFalse(wasParried);
            Assert.AreEqual(0, _player.CurrentWardLayers);
            Assert.AreEqual(fullHp, _player.CurrentHp);

            while (_player.IsInvulnerable)
            {
                yield return null;
            }

            // 2. Koi Active Parry reflects projectile at 200% damage (12 -> 24)
            _player.transform.position = Vector3.zero;
            _player.transform.forward = Vector3.forward;
            _player.Input.InjectSwitchStance();
            yield return null;
            Assert.AreEqual(StanceId.Koi, _player.CurrentStance);

            _player.Input.InjectSpecial();
            yield return null;
            Assert.IsTrue(_player.IsParrying);

            GameObject koiOrb = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            koiOrb.transform.position = _player.transform.position + new Vector3(0f, 0.9f, 0f);
            CombatProjectile koiProj = koiOrb.AddComponent<CombatProjectile>();
            koiProj.Initialize(Vector3.back, 0.1f, 12, 10.5f, null, Color.green);
            Physics.SyncTransforms(); // the player was just teleported and a FixedUpdate may not run before the next frame
            yield return null;

            Assert.IsTrue(koiProj.IsReflected);
            Assert.AreEqual(24, koiProj.CurrentDamage);
            Assert.AreEqual(CombatProjectile.Look.KoiReflected, koiProj.CurrentLook);
            Object.Destroy(koiOrb);

            while (_player.IsInvulnerable || _player.IsParrying)
            {
                yield return null;
            }

            // 3. Komainu Guardian Fang basic attack passively reflects projectile at 100% damage (12 -> 12)
            _player.Input.SetAimOverride(Vector3.forward);
            GameObject fangOrb = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            fangOrb.transform.position = _player.transform.position + new Vector3(0f, 0.9f, 1.4f);
            CombatProjectile fangProj = fangOrb.AddComponent<CombatProjectile>();
            fangProj.Initialize(Vector3.back, 0.05f, 12, 10.5f, null, Color.green);
            Physics.SyncTransforms();

            _player.Input.InjectAttack();
            float elapsed = 0f;
            while (!fangProj.IsReflected && elapsed < 0.35f)
            {
                elapsed += Mathf.Min(Time.deltaTime, 0.02f); // one slow frame must not use up the whole window
                yield return null;
            }

            Assert.IsTrue(fangProj.IsReflected);
            Assert.AreEqual(12, fangProj.CurrentDamage);
            Assert.AreEqual(CombatProjectile.Look.KomainuReflected, fangProj.CurrentLook);
            Object.Destroy(fangOrb);
        }

        [UnityTest]
        public IEnumerator Room9MerchantShop_RejectsCoffeeAtFullHp_AndPurchasesWhetstone()
        {
            yield return BuildTestRig();

            _director.StartNewRun(explicitSeed: 55555);
            EnemyDefinitionSO richEnemy = Track(ScriptableObject.CreateInstance<EnemyDefinitionSO>());
            richEnemy.enemyId = "coin_goblin";
            richEnemy.displayName = "Coin Carrier";
            richEnemy.maxHp = 10;
            richEnemy.coinReward = 100;
            EnemyBrain spawned = _director.SpawnEnemyInstance(richEnemy, new Vector3(0f, 0f, 2f), 1.0f);
            spawned.Health.ApplyDamage(50, "GainCoins", Vector3.forward, 0f, ignoreFrontShield: true);
            Assert.AreEqual(100, _director.RunCoins);

            _director.EnterBiomeRoom(9, null);
            yield return null;

            Assert.AreEqual(RunPhaseState.InMerchantRoom, _director.Phase);
            Assert.IsNotNull(_director.ActiveShop);
            Assert.AreEqual(3, _director.ActiveShop.SlotCount);

            // Reject coffee when HP is already full (50/50)
            Assert.IsFalse(_director.ActiveShop.TryPurchaseSlot(0));
            Assert.AreEqual(100, _director.RunCoins);

            // Take damage -> purchase coffee -> heals back to full and spends 40 coins
            _player.ReceiveIncomingAttack(20, "ShopTest", null, out _);
            Assert.Less(_player.CurrentHp, _player.MaxHp);
            Assert.IsTrue(_director.ActiveShop.TryPurchaseSlot(0));
            Assert.AreEqual(60, _director.RunCoins);
            Assert.AreEqual(_player.MaxHp, _player.CurrentHp);

            // Purchase Flash Whetstone (slot 2, 55 coins) -> increases damage multiplier
            Assert.IsTrue(_director.ActiveShop.TryPurchaseSlot(2));
            Assert.AreEqual(5, _director.RunCoins);
            Assert.Greater(_player.BonusDamageMultiplier, 1.19f);
        }

        [UnityTest]
        public IEnumerator Room10BossTitania_EntersPhase2AtHalfHp_SummonsAdds_AndCompletesBiome()
        {
            yield return BuildTestRig();

            _director.StartNewRun(explicitSeed: 77777);
            _director.EnterBiomeRoom(10, null);
            yield return null;

            Assert.AreEqual(RunPhaseState.InCombatRoom, _director.Phase);
            Assert.AreEqual(1, _director.AliveEnemyCount);

            EnemyBrain titania = Object.FindAnyObjectByType<EnemyBrain>();
            Assert.IsNotNull(titania);
            Assert.AreEqual(900, titania.Health.MaxHp);
            Assert.AreEqual(1, titania.CurrentBossPhase);

            // Deal 460 damage -> 440/900 HP (<= 50% threshold) triggers Phase 2 & summons 2 Rootcrawlers
            titania.Health.ApplyDamage(460, "TestPhaseTransition", Vector3.forward, 0f, ignoreFrontShield: true);
            Assert.AreEqual(2, titania.CurrentBossPhase);
            Assert.AreEqual(3, _director.AliveEnemyCount);

            foreach (EnemyHealth eh in Object.FindObjectsByType<EnemyHealth>())
            {
                if (eh != null && !eh.IsDead)
                {
                    eh.ApplyDamage(999, "FinishBoss", Vector3.forward, 0f, ignoreFrontShield: true);
                }
            }
            yield return null;

            Assert.AreEqual(1, _director.TotalBiomeClears);
            Assert.AreEqual(RunPhaseState.RunSummaryOverlay, _director.Phase);
        }

        [UnityTest]
        public IEnumerator MeleeTelegraphRing_MatchesRealHitArea(
            [Values(EnemyRole.Swarm, EnemyRole.Bruiser, EnemyRole.MidBoss, EnemyRole.BiomeBoss)] EnemyRole role,
            [Values(true, false)] bool standInsideRing)
        {
            yield return BuildTestRig();

            EnemyDefinitionSO def = Track(ScriptableObject.CreateInstance<EnemyDefinitionSO>());
            def.role = role;
            def.recoverSeconds = 5f;
            _player.transform.position = new Vector3(0f, 0f, -4.5f);
            EnemyBrain enemy = _director.SpawnEnemyInstance(def, new Vector3(0f, 0f, -6f), 0.3f);

            Transform ring = enemy.transform.Find("Visual_DangerRing");
            yield return WaitUntilOrTimeout(() => ring.gameObject.activeSelf, 2f);
            Assert.IsTrue(ring.gameObject.activeSelf, "Ring must show during the telegraph.");

            float radius = ring.lossyScale.x * 0.5f;
            Vector3 spot = ring.position + Vector3.forward * (radius + (standInsideRing ? -0.1f : 0.1f));
            _player.transform.position = new Vector3(spot.x, 0f, spot.z);

            yield return WaitUntilOrTimeout(() => !ring.gameObject.activeSelf, 2f);
            Assert.IsFalse(ring.gameObject.activeSelf);
            Assert.AreEqual(standInsideRing, _player.CurrentHp < _player.MaxHp);
        }

#if UNITY_EDITOR
        [UnityTest]
        public IEnumerator HeroSprite_SlashContactFrameAndSmear_AppearWhenDamageLands()
        {
            yield return BuildTestRig();
            HeroSpriteAnimator sprite = GiveHeroSprite();
            Time.captureDeltaTime = 1f / 60f;            // fixed steps, so the frame check cannot drift
            EnemyHealth dummy = SpawnDummy(new Vector3(0f, 0f, 1.5f), 500);
            _player.transform.position = Vector3.zero;
            yield return null;

            _player.Input.SetAimOverride(Vector3.forward);
            _player.Input.InjectAttack();
            int hpBefore = dummy.CurrentHp;
            float timeout = 1f;
            while (dummy.CurrentHp == hpBefore && timeout > 0f)
            {
                Assert.IsFalse(sprite.SmearVisible, "The slash must not show before the hit lands.");
                timeout -= Time.deltaTime;
                yield return null;
            }

            Assert.Less(dummy.CurrentHp, hpBefore);
            Assert.AreEqual("Slash", sprite.CurrentClipName);
            Assert.That(sprite.CurrentFrame, Is.InRange(5, 7));
            yield return null;                           // the smear is drawn in LateUpdate of the hit frame
            Assert.IsTrue(sprite.SmearVisible);

            yield return WaitUntilOrTimeout(() => sprite.CurrentClipName == "Idle", 2f);
            Assert.AreEqual("Idle", sprite.CurrentClipName);
        }

        [UnityTest]
        public IEnumerator HeroSprite_RunsAndDashesInMoveDirection()
        {
            yield return BuildTestRig();
            HeroSpriteAnimator sprite = GiveHeroSprite();
            _player.transform.position = Vector3.zero;
            yield return null;

            _player.Input.SetMoveOverride(Vector2.right);
            yield return WaitUntilOrTimeout(() => sprite.CurrentClipName == "Run", 1f);
            yield return null;
            Assert.AreEqual("Run", sprite.CurrentClipName);
            Assert.AreEqual(6, sprite.CurrentDirection, "Moving right on screen uses the east row.");

            _player.Input.InjectDash();
            yield return WaitUntilOrTimeout(() => _player.IsDashing, 0.5f);
            Assert.AreEqual("Dash", sprite.CurrentClipName);
        }

        private EnemyHealth SpawnDummy(Vector3 position, int hp)
        {
            var def = Track(ScriptableObject.CreateInstance<EnemyDefinitionSO>());
            def.enemyId = def.displayName = "dummy";
            def.role = EnemyRole.Swarm;
            def.maxHp = hp;
            GameObject go = Track(GameObject.CreatePrimitive(PrimitiveType.Capsule));
            go.transform.position = position;
            EnemyHealth health = go.AddComponent<EnemyHealth>();
            health.InitializeFromDefinition(def, 10.5f);
            return health;
        }

        [UnityTest]
        public IEnumerator EnemySprite_ContactFrameMatchesDamage_AndCorpseCleansUp(
            [Values("Enemy_Rootcrawler", "Enemy_BlightedSentinel")] string id)
        {
            yield return BuildTestRig();
            Time.captureDeltaTime = 1f / 60f;
            var def = UnityEditor.AssetDatabase.LoadAssetAtPath<EnemyDefinitionSO>($"Assets/_Game/Data/Enemies/{id}.asset");
            _player.transform.position = Vector3.zero;
            EnemyBrain enemy = _director.SpawnEnemyInstance(def, new Vector3(0f, 0f, 4f), 0.3f);
            var sprite = enemy.GetComponentInChildren<EnemySpriteAnimator>();
            Assert.IsNotNull(sprite);

            yield return WaitUntilOrTimeout(() => sprite.CurrentClipName == "Move", 2f);
            Assert.AreEqual("Move", sprite.CurrentClipName);
            yield return WaitUntilOrTimeout(() => sprite.CurrentClipName == "Telegraph", 4f);
            Assert.AreEqual("Telegraph", sprite.CurrentClipName);

            yield return WaitUntilOrTimeout(() => _player.CurrentHp < _player.MaxHp, 2f);
            Assert.Less(_player.CurrentHp, _player.MaxHp);
            Assert.AreEqual("Attack", sprite.CurrentClipName);
            Assert.That(sprite.CurrentFrame, Is.InRange(sprite.ContactFrame, sprite.ContactFrame + 1));

            enemy.Health.ApplyDamage(9999, "Test", Vector3.zero, 0f, ignoreFrontShield: true);
            Assert.IsTrue(sprite.IsDying);
            yield return WaitUntilOrTimeout(() => enemy == null, 1f);
            Assert.IsTrue(sprite != null, "The fall must outlive the enemy object.");
            Assert.AreEqual("Death", sprite.CurrentClipName);
            yield return WaitUntilOrTimeout(() => sprite == null, 3f);
            Assert.IsTrue(sprite == null, "The corpse must remove itself.");
        }

        [UnityTest]
        public IEnumerator BossSprite_AlternatesBlowAndVolley_OnTheirContactFrames(
            [Values("MidBoss_ElderSentinel", "Boss_Titania")] string id)
        {
            yield return BuildTestRig();
            Time.captureDeltaTime = 1f / 60f;
            var def = UnityEditor.AssetDatabase.LoadAssetAtPath<EnemyDefinitionSO>($"Assets/_Game/Data/Enemies/{id}.asset");
            _player.transform.position = Vector3.zero;
            EnemyBrain boss = _director.SpawnEnemyInstance(def, new Vector3(0f, 0f, 3f), 0.3f);
            var sprite = boss.GetComponentInChildren<EnemySpriteAnimator>();
            Assert.IsNotNull(sprite);

            yield return WaitUntilOrTimeout(() => sprite.CurrentClipName == "Telegraph", 3f);
            yield return WaitUntilOrTimeout(() => _player.CurrentHp < _player.MaxHp, 2f);
            Assert.Less(_player.CurrentHp, _player.MaxHp);
            Assert.AreEqual("Attack", sprite.CurrentClipName);
            Assert.That(sprite.CurrentFrame, Is.InRange(sprite.ContactFrame, sprite.ContactFrame + 1));

            yield return WaitUntilOrTimeout(() => sprite.CurrentClipName == "Telegraph2", 3f);
            Assert.AreEqual("Telegraph2", sprite.CurrentClipName);
            yield return WaitUntilOrTimeout(() => Object.FindAnyObjectByType<CombatProjectile>() != null, 2f);
            Assert.AreEqual("Attack2", sprite.CurrentClipName);
            Assert.That(sprite.CurrentFrame, Is.InRange(sprite.ContactFrame, sprite.ContactFrame + 1));
        }

        [UnityTest]
        public IEnumerator MerchantSprite_WavesOnArrivalAndPurchase_AndFacesPlayer()
        {
            yield return BuildTestRig();
            _biome.merchantSpritePrefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Game/Prefabs/NPC_Merchant_Sprite.prefab");
            Assert.IsNotNull(_biome.merchantSpritePrefab);

            _director.StartNewRun(explicitSeed: 55555);
            _director.EnterBiomeRoom(9, null);
            yield return null;
            yield return null;

            NpcSpriteAnimator merchant = _director.ActiveShop.GetComponentInChildren<NpcSpriteAnimator>();
            Assert.IsNotNull(merchant);
            Assert.AreEqual("Wave", merchant.CurrentClipName);
            yield return WaitUntilOrTimeout(() => merchant.CurrentClipName == "Idle", 3f);
            Assert.AreEqual("Idle", merchant.CurrentClipName);

            foreach (Vector3 side in new[] { Vector3.back, Vector3.right, Vector3.left })
            {
                _player.transform.position = merchant.transform.parent.position + side * 3f;
                yield return null;
                yield return null;
                Vector3 toPlayer = _player.transform.position - merchant.transform.parent.position;
                Assert.AreEqual(SpriteBillboard.DirectionFor(toPlayer, Camera.main.transform.eulerAngles.y), merchant.CurrentDirection);
            }

            EnemyDefinitionSO rich = Track(ScriptableObject.CreateInstance<EnemyDefinitionSO>());
            rich.maxHp = 10;
            rich.coinReward = 100;
            _director.SpawnEnemyInstance(rich, new Vector3(0f, 0f, -5f), 1f).Health.ApplyDamage(50, "GainCoins", Vector3.forward, 0f, ignoreFrontShield: true);
            Assert.IsTrue(_director.ActiveShop.TryPurchaseSlot(2));
            yield return null;
            yield return null;
            Assert.AreEqual("Wave", merchant.CurrentClipName);
        }

        [UnityTest]
        public IEnumerator ShopTable_ShowsSoldOutAfterPurchase_AndBlocksDash()
        {
            yield return BuildTestRig();
            foreach (MerchantItemSO item in _biome.merchantItems)
            {
                item.tablePrefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Game/Prefabs/Prop_ShopWhetstone_Sprite.prefab");
                Assert.IsNotNull(item.tablePrefab);
            }
            _director.StartNewRun(explicitSeed: 55555);
            _director.EnterBiomeRoom(9, null);
            yield return null;

            PropSprite[] tables = _director.ActiveShop.GetComponentsInChildren<PropSprite>();
            Assert.AreEqual(3, tables.Length);
            Assert.IsFalse(_director.ActiveShop.TryPurchaseSlot(2));
            Assert.AreEqual(0, tables[2].State);

            EnemyDefinitionSO rich = Track(ScriptableObject.CreateInstance<EnemyDefinitionSO>());
            rich.maxHp = 10;
            rich.coinReward = 100;
            _director.SpawnEnemyInstance(rich, new Vector3(0f, 0f, -5f), 1f).Health.ApplyDamage(50, "GainCoins", Vector3.forward, 0f, ignoreFrontShield: true);
            Assert.IsTrue(_director.ActiveShop.TryPurchaseSlot(2));
            Assert.AreEqual(1, tables[2].State);
            Assert.AreEqual(0, tables[0].State);

            Vector3 table = tables[1].transform.parent.position;
            _player.transform.position = table + Vector3.back * 1.8f;
            _player.Input.SetAimOverride(Vector3.forward);
            _player.Input.InjectDash();
            yield return null;
            yield return WaitUntilOrTimeout(() => !_player.IsDashing, 1f);
            Assert.Less(_player.transform.position.z, table.z - 0.5f);
        }

        [UnityTest]
        public IEnumerator RewardGates_ShowTheirOwnReward()
        {
            yield return BuildTestRig();
            _biome.rewardGatePrefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Game/Prefabs/Prop_RewardGate_Sprite.prefab");
            Assert.IsNotNull(_biome.rewardGatePrefab);
            MethodInfo createDoor = typeof(BiomeRunDirector).GetMethod("CreateDoorPad", BindingFlags.Instance | BindingFlags.NonPublic);
            _director.StartNewRun(explicitSeed: 55555);

            // The sheet columns follow the enum order
            for (var reward = RoomRewardKind.BoonKarasu; reward < RoomRewardKind.BossChamber; reward++)
            {
                createDoor.Invoke(_director, new object[] { new Vector3(0f, 0.05f, 9f), reward, "test" });
                GameObject gate = GameObject.Find($"ExitDoor_{reward}");
                Assert.IsNotNull(gate, reward.ToString());
                Assert.AreEqual((int)reward, gate.GetComponentInChildren<PropSprite>().State);
            }
        }

        [UnityTest]
        public IEnumerator SporePool_PaintedRimMatchesDamageRadius_AndHurtsAfterWarmup()
        {
            yield return BuildTestRig();
            Material surface = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>("Assets/_Game/Materials/Hazard_SporePool.mat");
            Assert.IsNotNull(surface);
            _player.transform.position = Vector3.zero;
            SporeHazardZone pool = Track(new GameObject("TestPool")).AddComponent<SporeHazardZone>();
            pool.Initialize(1.9f, 7, surface: surface);

            Transform visual = pool.transform.Find("Visual_SporePool");
            Assert.AreEqual(1.9f, visual.lossyScale.x * 0.5f / SporeHazardZone.SheetMargin, 0.001f);

            yield return new WaitForSeconds(0.3f);
            Assert.AreEqual(_player.MaxHp, _player.CurrentHp, "No damage while the pool is still forming.");
            yield return WaitUntilOrTimeout(() => _player.CurrentHp < _player.MaxHp, 1.5f);
            Assert.AreEqual(_player.MaxHp - 7, _player.CurrentHp);
        }

        [UnityTest]
        public IEnumerator PaintedDangerRing_RimMatchesHitRadius_AndFillsUntilTheHit()
        {
            yield return BuildTestRig();
            Time.captureDeltaTime = 1f / 60f;
            EnemyDefinitionSO def = Track(ScriptableObject.CreateInstance<EnemyDefinitionSO>());
            def.role = EnemyRole.Bruiser;
            def.recoverSeconds = 5f;
            def.dangerRingMaterial = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>("Assets/_Game/Materials/Hazard_DangerRing.mat");
            Assert.IsNotNull(def.dangerRingMaterial);
            _player.transform.position = new Vector3(0f, 0f, -4.5f);
            EnemyBrain enemy = _director.SpawnEnemyInstance(def, new Vector3(0f, 0f, -6f), 0.3f);
            MeleeDangerRing ring = enemy.GetComponentInChildren<MeleeDangerRing>(true);

            yield return WaitUntilOrTimeout(() => ring.gameObject.activeSelf, 2f);
            Assert.LessOrEqual(ring.CurrentFrame, 1);
            Assert.AreEqual(2.7f, ring.transform.Find("Surface").lossyScale.x * 0.5f / MeleeDangerRing.SheetMargin, 0.001f);
            yield return WaitUntilOrTimeout(() => !ring.gameObject.activeSelf, 2f);
            Assert.AreEqual(MeleeDangerRing.SheetFrames - 1, ring.CurrentFrame, "The fill must reach the rim by the time the hit lands.");
            Assert.Less(_player.CurrentHp, _player.MaxHp);
        }

        [UnityTest]
        public IEnumerator StanceRing_ShowsStanceParryAndBurstWindow()
        {
            yield return BuildTestRig();
            Time.captureDeltaTime = 1f / 60f;
            var sheet = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>("Assets/_Game/Materials/Hero_StanceRing.mat");
            Assert.IsNotNull(sheet);
            _player.SetStanceRingMaterial(sheet);
            Renderer disc = _player.transform.Find("Visual_StanceAuraOrBurst").GetComponent<Renderer>();
            yield return null;
            StanceRing ring = _player.GetComponentInChildren<StanceRing>();
            Assert.AreEqual(StanceRing.Look.Kitsune, ring.CurrentLook);
            Assert.AreEqual(StanceRing.RestDiameter, ring.transform.lossyScale.x, 0.001f);
            Assert.IsFalse(disc.enabled, "The plain disc must not show under the painted ring.");

            _player.Input.InjectSwitchStance();
            yield return null;
            yield return null;
            Assert.AreEqual(StanceRing.Look.Koi, ring.CurrentLook);

            _player.Input.InjectSpecial();
            yield return null;
            Assert.IsTrue(_player.IsParrying);
            Assert.AreEqual(StanceRing.Look.Parry, ring.CurrentLook);
            yield return WaitUntilOrTimeout(() => !_player.IsParrying, 2f);
            yield return null;
            Assert.AreEqual(StanceRing.Look.Koi, ring.CurrentLook);

            yield return new WaitForSeconds(0.6f);       // stance switch cooldown
            _player.Input.InjectDash();
            yield return WaitUntilOrTimeout(() => _player.IsStanceBurstWindowOpen, 2f);
            yield return null;
            Assert.AreEqual(StanceRing.BurstReadyDiameter, ring.transform.lossyScale.x, 0.001f);

            _player.Input.InjectSwitchStance();
            yield return null;
            yield return null;
            Assert.IsTrue(disc.enabled, "Without a painted burst the disc shows the area.");
            Assert.IsFalse(ring.Visible);
        }

        [UnityTest]
        public IEnumerator StanceBurst_PaintsTheRealRadius_AndStaysWhereItWentOff()
        {
            yield return BuildTestRig();
            Time.captureDeltaTime = 1f / 60f;
            var sheet = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>("Assets/_Game/Materials/Fx_StanceBurst.mat");
            Assert.IsNotNull(sheet);
            _player.SetStanceBurstMaterial(sheet);
            _player.Input.InjectDash();
            yield return WaitUntilOrTimeout(() => _player.IsStanceBurstWindowOpen, 2f);
            _player.Input.InjectSwitchStance();
            yield return WaitUntilOrTimeout(() => _player.RunStanceBursts == 1, 1f);

            StanceBurstFx fx = Object.FindAnyObjectByType<StanceBurstFx>();
            Assert.IsNotNull(fx);
            Assert.AreEqual(_player.EffectiveBurstRadius, fx.transform.lossyScale.x * 0.5f / StanceBurstFx.SheetMargin, 0.001f);
            Vector3 origin = fx.transform.position;
            _player.transform.position += Vector3.right * 2f;
            yield return null;
            Assert.AreEqual(origin, fx.transform.position);
            yield return WaitUntilOrTimeout(() => fx == null, 1f);
            Assert.IsTrue(fx == null, "The burst must remove itself.");
        }

        [UnityTest]
        public IEnumerator BurnFlames_ShowOnlyWhileTheEnemyBurns()
        {
            yield return BuildTestRig();
            Time.captureDeltaTime = 1f / 30f;
            EnemyDefinitionSO def = Track(ScriptableObject.CreateInstance<EnemyDefinitionSO>());
            def.maxHp = 500;
            def.burnMaterial = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>("Assets/_Game/Materials/Fx_Burn.mat");
            Assert.IsNotNull(def.burnMaterial);
            EnemyBrain enemy = _director.SpawnEnemyInstance(def, new Vector3(0f, 0f, 6f), 30f);
            BurnFlames flames = enemy.GetComponentInChildren<BurnFlames>();
            enemy.Health.ApplyKitsunebiHit(3, _player.Config);
            yield return null;
            yield return null;
            Assert.IsFalse(flames.Visible, "Stacks alone do not burn.");

            enemy.Health.ApplyKitsunebiHit(1, _player.Config);
            yield return null;
            yield return null;
            Assert.IsTrue(enemy.Health.IsBurning);
            Assert.IsTrue(flames.Visible);
            yield return WaitUntilOrTimeout(() => !enemy.Health.IsBurning, 5f);
            yield return new WaitForSeconds(0.4f);
            Assert.IsFalse(flames.Visible);
        }

        [UnityTest]
        public IEnumerator KitsunebiMarks_FollowStacks_AndStayLevelWhileTheEnemyTurns()
        {
            yield return BuildTestRig();
            EnemyDefinitionSO def = Track(ScriptableObject.CreateInstance<EnemyDefinitionSO>());
            def.maxHp = 500;
            def.kitsunebiMaterial = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>("Assets/_Game/Materials/Fx_Kitsunebi.mat");
            Assert.IsNotNull(def.kitsunebiMaterial);
            EnemyBrain enemy = _director.SpawnEnemyInstance(def, new Vector3(0f, 0f, 6f), 30f);
            KitsunebiMarks marks = enemy.GetComponentInChildren<KitsunebiMarks>();
            yield return null;
            Assert.AreEqual(0, marks.VisibleCount);

            enemy.Health.ApplyKitsunebiHit(2, _player.Config);
            enemy.transform.forward = Vector3.right;
            yield return null;
            yield return null;
            Assert.AreEqual(2, marks.VisibleCount);
            Assert.IsFalse(marks.IsWhiteHot);
            Assert.Less(Quaternion.Angle(marks.transform.rotation, Camera.main.transform.rotation), 0.5f);

            enemy.Health.ApplyKitsunebiHit(1, _player.Config);
            yield return null;
            yield return null;
            Assert.IsTrue(marks.IsWhiteHot, "Full stacks must warn that the next hit explodes.");

            enemy.Health.ApplyKitsunebiHit(1, _player.Config);
            yield return null;
            yield return null;
            Assert.AreEqual(0, marks.VisibleCount);
        }

        [UnityTest]
        public IEnumerator SporeBolt_HeadMarksTheHitPoint_AndPointsAlongItsFlight()
        {
            yield return BuildTestRig();
            Material sheet = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>("Assets/_Game/Materials/Proj_SporeBolt.mat");
            Assert.IsNotNull(sheet);
            GameObject orb = Track(GameObject.CreatePrimitive(PrimitiveType.Sphere));
            orb.transform.position = new Vector3(6f, 0.95f, 6f);
            orb.transform.localScale = Vector3.one * 0.44f;
            CombatProjectile proj = orb.AddComponent<CombatProjectile>();
            proj.Initialize(Vector3.left, 2f, 12, 10.5f, null, Color.green, sheet);
            yield return null;

            Assert.IsFalse(orb.GetComponent<Renderer>().enabled);
            Transform sprite = orb.transform.Find("Visual_SporeBolt");
            Assert.AreEqual(1.5f, sprite.lossyScale.x, 0.001f);
            Camera cam = Camera.main;
            Vector2 OnScreen(Vector3 v) => new Vector2(Vector3.Dot(v, cam.transform.right), Vector3.Dot(v, cam.transform.up)).normalized;
            Assert.Greater(Vector2.Dot(OnScreen(sprite.right), OnScreen(Vector3.left)), 0.999f);
            Assert.AreEqual(0.42f * 0.75f, Vector3.Dot(orb.transform.position - sprite.position, sprite.right), 0.001f);
        }

        [UnityTest]
        public IEnumerator RoomPillarSprites_KeepTheirFootprint()
        {
            yield return BuildTestRig();
            GameObject Load(string id) => UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/_Game/Prefabs/{id}_Sprite.prefab");
            _biome.pillarPrefab = Load("Prop_ArenaPillar_A");
            _biome.stumpPrefab = Load("Prop_ArenaPillar_B");
            _biome.briarPrefab = Load("Prop_BriarHedge");
            _director.StartNewRun(explicitSeed: 12345);

            GameObject ruin = null;
            for (int room = 1; room <= 4 && ruin == null; room++)
            {
                _director.EnterBiomeRoom(room, null);
                yield return null;
                ruin = GameObject.Find("ElvenRuinPillar");
            }
            Assert.IsNotNull(ruin, "No room with pillars in the first four rooms of this seed.");
            Assert.IsNotNull(ruin.GetComponentInChildren<PropSprite>());

            Vector3 footprint = ruin.GetComponentInChildren<SolidObstacle>().transform.lossyScale;
            Vector3 start = ruin.transform.position + Vector3.back * 1.7f;
            Vector3 end = SolidObstacle.Move(start, Vector3.forward * 1.5f, 0.3f, 10.5f);
            Assert.Less(end.z, ruin.transform.position.z - footprint.z * 0.5f);
        }

        [UnityTest]
        public IEnumerator BossGate_ShowsSpriteAndLeadsToBossRoom()
        {
            yield return BuildTestRig();
            _biome.bossGatePrefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Game/Prefabs/Prop_BossGate_Sprite.prefab");
            Assert.IsNotNull(_biome.bossGatePrefab);
            _director.StartNewRun(explicitSeed: 55555);
            _director.EnterBiomeRoom(9, null);
            yield return null;

            GameObject gate = GameObject.Find("ExitDoor_BossChamber");
            Assert.IsNotNull(gate);
            Assert.IsNotNull(gate.GetComponentInChildren<PropSprite>());

            _player.transform.position = gate.transform.position + Vector3.back * 1.2f;
            yield return null;
            yield return null;
            Assert.AreEqual(10, _director.CurrentRoomNumber);
        }

        [UnityTest]
        public IEnumerator CampProps_TableBlocksDash_AndGateStartsRun()
        {
            var arena = new GameObject("CampPropsRig");
            Track(arena);
            BiomeRunDirector director = arena.AddComponent<BiomeRunDirector>();
            GameObject previous = GameObject.Find("M2_BiomeArena");
            if (previous != null) Object.DestroyImmediate(previous);
            director.EnsureEnvironmentBuilt(null, (id, parent) => Object.Instantiate(
                UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/_Game/Prefabs/{id}_Sprite.prefab"), parent));
            director.enabled = false;
            Track(GameObject.Find("M2_BiomeArena"));

            yield return BuildTestRig();
            Transform camp = GameObject.Find("CampProps_MejaKafe").transform;
            Vector3 table = camp.Find("MejaKafe").position;
            _player.transform.position = table + Vector3.forward * 2.2f;
            _player.Input.SetAimOverride(Vector3.back);
            _player.Input.InjectDash();
            yield return null;
            yield return WaitUntilOrTimeout(() => !_player.IsDashing, 1f);
            Assert.Greater(_player.transform.position.z, table.z + 1.1f);

            _player.transform.position = camp.Find("GerbangAbyss_Biome1").position + Vector3.back * 1.5f;
            yield return null;
            yield return null;
            Assert.AreEqual(1, _director.CurrentRoomNumber);
        }

        private HeroSpriteAnimator GiveHeroSprite()
        {
            var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Game/Prefabs/Hero_Miscast_Sprite.prefab");
            Assert.IsNotNull(prefab);
            GameObject go = Object.Instantiate(prefab, _player.transform);
            go.name = "Visual_HeroSprite";
            _player.EnsureVisualsBuilt(null);
            return go.GetComponent<HeroSpriteAnimator>();
        }
#endif

        [UnityTest]
        public IEnumerator Pillar_StopsPlayerDashAndProjectile()
        {
            yield return BuildTestRig();
            SpawnPillar(new Vector3(0f, 1f, 2f), new Vector3(3f, 2f, 0.9f));

            _player.transform.position = Vector3.zero;
            _player.Input.SetAimOverride(Vector3.forward);
            _player.Input.InjectDash();
            yield return null;
            yield return WaitUntilOrTimeout(() => !_player.IsDashing, 1f);
            Assert.Greater(_player.transform.position.z, 0.5f);
            Assert.Less(_player.transform.position.z, 1.55f);

            GameObject orb = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            orb.transform.position = new Vector3(0f, 0.95f, 5f);
            orb.AddComponent<CombatProjectile>().Initialize(Vector3.back, 12f, 12, 10.5f, null, Color.green);
            yield return WaitUntilOrTimeout(() => orb == null, 2f);
            Assert.IsTrue(orb == null, "Projectile must be destroyed by the pillar.");
            Assert.AreEqual(_player.MaxHp, _player.CurrentHp);
        }

        [UnityTest]
        public IEnumerator Enemy_WalksAroundPillarToReachPlayer()
        {
            yield return BuildTestRig();
            SpawnPillar(new Vector3(0f, 1f, 0f), new Vector3(2.2f, 2f, 1.3f));
            _player.transform.position = new Vector3(0f, 0f, -4f);

            EnemyBrain enemy = _director.SpawnEnemyInstance(_biome.swarmEnemy, new Vector3(0f, 0f, 3f), 0.3f);
            bool overlapped = false;
            yield return WaitUntilOrTimeout(() =>
            {
                Vector3 p = enemy.transform.position;
                overlapped |= Mathf.Abs(p.x) < 1.1f && Mathf.Abs(p.z) < 0.65f;
                return _player.CurrentHp < _player.MaxHp;
            }, 6f);

            Assert.IsFalse(overlapped, "Enemy must not pass through the pillar.");
            Assert.Less(_player.CurrentHp, _player.MaxHp, "Enemy must not get stuck behind the pillar.");
        }

        [UnityTest]
        public IEnumerator MidBossRoom_BoonDoorGrantsPromisedSpirit_AndMenuBlocksDamage(
            [Values(RoomRewardKind.BoonKarasu, RoomRewardKind.BoonRaiju, RoomRewardKind.BoonKomainu)] RoomRewardKind door)
        {
            yield return BuildTestRig();
            _director.StartNewRun(explicitSeed: 12345);
            _director.EnterBiomeRoom(5, door);
            foreach (EnemyHealth eh in Object.FindObjectsByType<EnemyHealth>())
            {
                if (!eh.IsDead) eh.ApplyDamage(9999, "TestRoomClear", Vector3.forward, 0f, ignoreFrontShield: true);
            }
            yield return null;

            Assert.AreEqual(RunPhaseState.SelectingBoon, _director.Phase);
            foreach (BoonDefinitionSO b in _director.CurrentBoonOffer)
            {
                Assert.AreEqual((SpiritPatron)(int)door, b.patron);
            }

            Assert.IsFalse(_player.ReceiveIncomingAttack(20, "LeftoverProjectile", null, out _));
            Assert.AreEqual(_player.MaxHp, _player.CurrentHp);
        }

        [UnityTest]
        public IEnumerator ReturningToCamp_ClearsBoonListOnHud()
        {
            yield return BuildTestRig();
            var boonText = Object.FindAnyObjectByType<M2GameUiController>().transform
                .Find("CombatCard/BoonListText").GetComponent<UnityEngine.UI.Text>();
            string empty = boonText.text;

            _director.StartNewRun(explicitSeed: 12345);
            _player.OnBoonGranted(_biome.boonPool[0]);
            Assert.AreNotEqual(empty, boonText.text);

            _director.EnterCamp();
            Assert.AreEqual(empty, boonText.text);
        }

        private void SpawnPillar(Vector3 position, Vector3 scale)
        {
            GameObject pillar = Track(new GameObject("TestPillar"));
            pillar.transform.position = position;
            pillar.transform.localScale = scale;
            pillar.AddComponent<SolidObstacle>();
        }

        private static IEnumerator WaitUntilOrTimeout(System.Func<bool> done, float seconds)
        {
            float elapsed = 0f;
            while (!done() && elapsed < seconds)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }
        }

        private BoonDefinitionSO FindBoon(BoonEffectKind kind)
        {
            for (int i = 0; i < _biome.boonPool.Count; i++)
            {
                if (_biome.boonPool[i].effectKind == kind) return _biome.boonPool[i];
            }
            return null;
        }

        private BiomeDefinitionSO BuildTestBiomeDefinition()
        {
            BiomeDefinitionSO b = Track(ScriptableObject.CreateInstance<BiomeDefinitionSO>());
            b.totalRooms = 10;
            b.midBossRoomNumber = 5;
            b.merchantRoomNumber = 9;
            b.bossRoomNumber = 10;

            EnemyDefinitionSO MakeEnemy(string id, EnemyRole role, int hp, int coins, bool twoPhase = false)
            {
                var e = Track(ScriptableObject.CreateInstance<EnemyDefinitionSO>());
                e.enemyId = id;
                e.displayName = id;
                e.role = role;
                e.maxHp = hp;
                e.coinReward = coins;
                e.isTwoPhaseBoss = twoPhase;
                e.phase2HpThreshold = 0.50f;
                return e;
            }

            b.swarmEnemy = MakeEnemy("rootcrawler", EnemyRole.Swarm, 35, 6);
            b.zonerEnemy = MakeEnemy("spore_spitter", EnemyRole.Zoner, 50, 7);
            b.bruiserEnemy = MakeEnemy("blighted_sentinel", EnemyRole.Bruiser, 120, 14);
            b.midBossEnemy = MakeEnemy("midboss_sentinel", EnemyRole.MidBoss, 340, 30);
            b.biomeBossEnemy = MakeEnemy("boss_titania", EnemyRole.BiomeBoss, 900, 60, twoPhase: true);

            BoonDefinitionSO MakeBoon(string id, SpiritPatron patron, BoonEffectKind kind, float p, float s = 0f)
            {
                var boon = Track(ScriptableObject.CreateInstance<BoonDefinitionSO>());
                boon.boonId = id;
                boon.patron = patron;
                boon.displayName = id;
                boon.effectKind = kind;
                boon.primaryValue = p;
                boon.secondaryValue = s;
                return boon;
            }

            b.boonPool = new List<BoonDefinitionSO>
            {
                MakeBoon("karasu_1", SpiritPatron.Karasu, BoonEffectKind.KarasuExtraDashCharge, 1f),
                MakeBoon("karasu_2", SpiritPatron.Karasu, BoonEffectKind.KarasuWindStep, 0.20f, 0.25f),
                MakeBoon("karasu_3", SpiritPatron.Karasu, BoonEffectKind.KarasuRazorFeathers, 18f),
                MakeBoon("raiju_1", SpiritPatron.Raiju, BoonEffectKind.RaijuChainClaw, 12f, 2f),
                MakeBoon("raiju_2", SpiritPatron.Raiju, BoonEffectKind.RaijuThunderRoar, 25f, 1f),
                MakeBoon("raiju_3", SpiritPatron.Raiju, BoonEffectKind.RaijuBoltWake, 30f),
                MakeBoon("komainu_1", SpiritPatron.Komainu, BoonEffectKind.KomainuGuardianFang, 1f),
                MakeBoon("komainu_2", SpiritPatron.Komainu, BoonEffectKind.KomainuSacredStep, 1f),
                MakeBoon("komainu_3", SpiritPatron.Komainu, BoonEffectKind.KomainuGateWard, 1f)
            };

            MerchantItemSO MakeShop(string id, MerchantItemKind kind, int cost, float val)
            {
                var item = Track(ScriptableObject.CreateInstance<MerchantItemSO>());
                item.itemId = id;
                item.displayName = id;
                item.itemKind = kind;
                item.coinCost = cost;
                item.effectValue = val;
                return item;
            }

            b.merchantItems = new List<MerchantItemSO>
            {
                MakeShop("coffee", MerchantItemKind.WarmCampCoffeeHeal, 40, 0.40f),
                MakeShop("scroll", MerchantItemKind.SpiritContractScroll, 65, 1f),
                MakeShop("whetstone", MerchantItemKind.FlashWhetstoneDamage, 55, 0.20f)
            };

            return b;
        }

        private T Track<T>(T obj) where T : Object
        {
            _spawnedObjects.Add(obj);
            return obj;
        }
    }
}
