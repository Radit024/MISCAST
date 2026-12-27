using System;
using System.Collections.Generic;
using UnityEngine;

namespace Miscast.Game
{
    public enum RunPhaseState
    {
        InCamp = 0,
        InCombatRoom = 1,
        InMerchantRoom = 2,
        SelectingBoon = 3,
        ChooseExitDoor = 4,
        RunSummaryOverlay = 5
    }

    public enum RoomRewardKind
    {
        BoonKarasu = 0,
        BoonRaiju = 1,
        BoonKomainu = 2,
        HealSpring = 3,
        ArcaneCoins = 4,
        MerchantShop = 5,
        BossChamber = 6
    }

    /// <summary>
    /// Orchestrates Kemah Dasar Abyss and the full 10-room Biome 1 (Hutan Peri yang Layu):
    /// Rooms 1..4 combat, Room 5 Mid-Boss, Rooms 6..8 combat + spore pools, Room 9 Merchant Shop, Room 10 Boss Titania (2 phases).
    /// </summary>
    public class BiomeRunDirector : MonoBehaviour
    {
        [SerializeField] private BiomeDefinitionSO biomeDefinition;
        [SerializeField] private GameEventBusSO eventBus;
        [SerializeField] private float arenaHalfExtent = 10.5f;
        [SerializeField] private int fixedSeedOverride = 0;

        private PlayerActor _player;
        private IsometricFollowCamera _isoCamera;

        private RunPhaseState _phase = RunPhaseState.InCamp;
        private RunPhaseState _phaseAfterBoonDraft = RunPhaseState.ChooseExitDoor;
        private int _currentRunSeed;
        private int _currentRoomNumber; // 0 = Camp, 1..10 = Biome 1 rooms
        private int _currentWaveIndex;
        private int _totalWavesInRoom;

        public int RunCoins { get; private set; }
        public int ProfilePhotoShards { get; private set; }
        public int TotalRunsStarted { get; private set; }
        public int TotalDeaths { get; private set; }
        public int TotalBiomeClears { get; private set; }
        public string LastSummaryTitle { get; private set; } = string.Empty;
        public string LastSummaryBody { get; private set; } = string.Empty;

        private float _summaryAutoReturnTimer;
        private readonly List<BoonDefinitionSO> _currentBoonOffer = new List<BoonDefinitionSO>(3);

        private GameObject _environmentRoot;
        // Widths in metres of the models behind the obstacle sprites
        private const float RuinModelWidth = 1.18f;
        private const float BriarModelWidth = 2.2f;
        private const float WallSegmentLength = 1.5f;
        private static readonly Color CampFloorTint = new Color(0.27f, 0.24f, 0.23f);

        private Renderer _floorRenderer;
        private GameObject _campPropsRoot;
        private Transform _campGateTransform;
        private GameObject _roomObstaclesRoot;
        private GameObject _doorsRoot;
        private MerchantShopStation _activeShop;
        private readonly List<DoorEntry> _activeDoors = new List<DoorEntry>();
        private readonly List<EnemyBrain> _aliveEnemies = new List<EnemyBrain>();

        private struct DoorEntry
        {
            public Transform Transform;
            public RoomRewardKind Reward;
            public string Label;
        }

        public BiomeDefinitionSO Biome => biomeDefinition;
        public RunPhaseState Phase => _phase;
        public int CurrentRunSeed => _currentRunSeed;
        public int CurrentRoomNumber => _currentRoomNumber;
        public int TotalRooms => biomeDefinition != null ? biomeDefinition.totalRooms : 10;
        public int AliveEnemyCount => _aliveEnemies.Count;
        public int CurrentWaveIndex => _currentWaveIndex;
        public int TotalWavesInRoom => _totalWavesInRoom;
        public float ArenaHalfExtent => arenaHalfExtent;
        public PlayerActor Player => _player;
        public MerchantShopStation ActiveShop => _activeShop;
        public IReadOnlyList<BoonDefinitionSO> CurrentBoonOffer => _currentBoonOffer;
        public IReadOnlyList<string> ActiveDoorLabels => BuildDoorLabels();

        private void Start()
        {
            if (_player == null) _player = FindAnyObjectByType<PlayerActor>();
            if (_isoCamera == null) _isoCamera = FindAnyObjectByType<IsometricFollowCamera>();

            if (_player != null)
            {
                Bind(_player, _isoCamera, biomeDefinition, eventBus);
                EnterCamp();
            }
        }

        public void Bind(
            PlayerActor player,
            IsometricFollowCamera isoCamera,
            BiomeDefinitionSO biome,
            GameEventBusSO bus)
        {
            if (eventBus != null)
            {
                eventBus.PlayerDied -= OnPlayerDied;
            }

            _player = player;
            _isoCamera = isoCamera;
            if (biome != null) biomeDefinition = biome;
            if (bus != null) eventBus = bus;

            if (eventBus != null && Application.isPlaying)
            {
                eventBus.PlayerDied += OnPlayerDied;
            }

            if (_player != null)
            {
                _player.SetArenaHalfExtent(arenaHalfExtent - 0.7f);
                if (_isoCamera != null)
                {
                    _player.ConfigureReferences(null, eventBus, _isoCamera.GetComponent<Camera>());
                    _isoCamera.Bind(_player, eventBus);
                }
            }

            EnsureEnvironmentBuilt(null);
        }

        private void OnDestroy()
        {
            if (eventBus != null)
            {
                eventBus.PlayerDied -= OnPlayerDied;
            }
        }

        private void Update()
        {
            if (_player == null || _player.Input == null) return;

            if (_player.Input.QuickRestartPressedThisFrame && _phase != RunPhaseState.InCamp)
            {
                EnterCamp();
                return;
            }

            switch (_phase)
            {
                case RunPhaseState.InCamp:
                    UpdateCampGateTrigger();
                    break;

                case RunPhaseState.InCombatRoom:
                    PruneDeadEnemies();
                    if (_aliveEnemies.Count == 0)
                    {
                        HandleWaveOrRoomCleared();
                    }
                    break;

                case RunPhaseState.SelectingBoon:
                    int slotKey = _player.Input.ChoiceSlotPressedThisFrame;
                    if (slotKey >= 1 && slotKey <= _currentBoonOffer.Count)
                    {
                        SelectOfferedBoon(slotKey - 1);
                    }
                    break;

                case RunPhaseState.InMerchantRoom:
                case RunPhaseState.ChooseExitDoor:
                    UpdateDoorTrigger();
                    break;

                case RunPhaseState.RunSummaryOverlay:
                    _summaryAutoReturnTimer -= Time.deltaTime;
                    if (_player.Input.InteractPressedThisFrame || _summaryAutoReturnTimer <= 0f)
                    {
                        EnterCamp();
                    }
                    break;
            }
        }

        public void EnterCamp()
        {
            ClearRoomActorsAndObstacles();
            _currentBoonOffer.Clear();
            _phase = RunPhaseState.InCamp;
            _currentRoomNumber = 0;
            _currentWaveIndex = 0;
            _totalWavesInRoom = 0;
            RunCoins = 0;

            EnsureEnvironmentBuilt(null);
            _campPropsRoot.SetActive(true);
            if (Application.isPlaying && _floorRenderer != null)
            {
                SafeMaterialUtil.SetColor(_floorRenderer.material, CampFloorTint);
            }

            _player.ResetForNewRun();
            _player.transform.position = new Vector3(0f, 0f, -0.5f);
            _player.transform.forward = Vector3.forward;
            if (_isoCamera != null) _isoCamera.SnapToTarget();

            eventBus?.BossEncounterEnded?.Invoke();
            eventBus?.BoonDraftClosed?.Invoke();
            eventBus?.RunStateChanged?.Invoke();
        }

        public void StartNewRun(int? explicitSeed = null)
        {
            ClearRoomActorsAndObstacles();
            _currentRunSeed = explicitSeed ?? (fixedSeedOverride != 0 ? fixedSeedOverride : Environment.TickCount & 0x7FFFFFFF);
            if (_currentRunSeed == 0) _currentRunSeed = 271828;

            TotalRunsStarted++;
            RunCoins = 0;
            _campPropsRoot.SetActive(false);
            _player.ResetForNewRun();

            EnterBiomeRoom(1, pendingArrivalReward: null);
        }

        public void EnterBiomeRoom(int roomNumber, RoomRewardKind? pendingArrivalReward)
        {
            ClearRoomActorsAndObstacles();
            _currentRoomNumber = roomNumber;
            // A Spirit Boon door pays out when this room (including the Mid-Boss room) is cleared
            _pendingRoomClearReward = pendingArrivalReward;
            _player.RefreshRoomWard();
            _player.transform.position = new Vector3(0f, 0f, -(arenaHalfExtent - 2.2f));
            _player.transform.forward = Vector3.forward;
            if (_isoCamera != null) _isoCamera.SnapToTarget();

            if (Application.isPlaying && _floorRenderer != null)
            {
                // Withered Fairy Forest mossy marble floor tone
                float shade = Mathf.Clamp01((roomNumber - 1f) / 10f) * 0.04f;
                SafeMaterialUtil.SetColor(_floorRenderer.material, new Color(0.24f - shade * 0.5f, 0.32f - shade * 0.4f, 0.26f));
            }

            // Apply non-boon arrival rewards immediately
            if (pendingArrivalReward.HasValue)
            {
                switch (pendingArrivalReward.Value)
                {
                    case RoomRewardKind.HealSpring:
                        float healFrac = biomeDefinition != null ? biomeDefinition.healDoorFraction : 0.30f;
                        if (!_player.HealFraction(healFrac))
                        {
                            RunCoins += 15;
                            _player.LogNotice("HP penuh: Mata Air memberi +15 Koin Gaib");
                        }
                        break;

                    case RoomRewardKind.ArcaneCoins:
                        RunCoins += 30;
                        _player.LogNotice("Peti Hutan: +30 Koin Gaib");
                        break;
                }
            }

            int shopRoom = biomeDefinition != null ? biomeDefinition.merchantRoomNumber : 9;
            int bossRoom = biomeDefinition != null ? biomeDefinition.bossRoomNumber : 10;
            int midBossRoom = biomeDefinition != null ? biomeDefinition.midBossRoomNumber : 5;

            if (roomNumber == shopRoom)
            {
                SetupMerchantRoom();
                return;
            }

            BuildRoomObstacles(roomNumber, isBossOrMidBoss: roomNumber == midBossRoom || roomNumber == bossRoom);

            if (roomNumber == bossRoom)
            {
                _phase = RunPhaseState.InCombatRoom;
                _totalWavesInRoom = 1;
                _currentWaveIndex = 1;
                SpawnBossTitania();
                eventBus?.RunStateChanged?.Invoke();
                return;
            }

            if (roomNumber == midBossRoom)
            {
                _phase = RunPhaseState.InCombatRoom;
                _totalWavesInRoom = 1;
                _currentWaveIndex = 1;
                SpawnMidBoss();
                eventBus?.RunStateChanged?.Invoke();
                return;
            }

            _phase = RunPhaseState.InCombatRoom;
            _totalWavesInRoom = WavesForRoom(roomNumber);
            _currentWaveIndex = 1;
            SpawnCombatWave(roomNumber, _currentWaveIndex);
            eventBus?.RunStateChanged?.Invoke();
        }

        private RoomRewardKind? _pendingRoomClearReward;

        private void SetupMerchantRoom()
        {
            _phase = RunPhaseState.InMerchantRoom;
            _totalWavesInRoom = 0;
            _currentWaveIndex = 0;

            GameObject shopGo = new GameObject("Room9_MerchantStation");
            shopGo.transform.SetParent(_roomObstaclesRoot.transform, false);
            shopGo.transform.position = new Vector3(0f, 0f, 1.5f);
            _activeShop = shopGo.AddComponent<MerchantShopStation>();
            _activeShop.Initialize(
                biomeDefinition != null ? biomeDefinition.merchantItems : null,
                _player,
                () => RunCoins,
                cost => { RunCoins = Mathf.Max(0, RunCoins - cost); eventBus?.RunStateChanged?.Invoke(); },
                () => OpenBoonDraft(PickDeterministicPatron(_currentRunSeed, _currentRoomNumber, 777), RunPhaseState.InMerchantRoom),
                biomeDefinition != null ? biomeDefinition.merchantSpritePrefab : null,
                biomeDefinition != null ? biomeDefinition.merchantCartPrefab : null);

            // Boss gate open immediately in Merchant room (merchant/design.md Rule 2)
            CreateDoorPad(new Vector3(0f, 0.05f, arenaHalfExtent - 1.5f), RoomRewardKind.BossChamber, "Gerbang Boss: Titania, Arch-Dryad yang Layu");
            eventBus?.RunStateChanged?.Invoke();
        }

        private void BuildRoomObstacles(int roomNumber, bool isBossOrMidBoss)
        {
            RoomObstacleTemplate template = isBossOrMidBoss
                ? RoomObstacleTemplate.BossSanctuary
                : (RoomObstacleTemplate)((DeriveSubSeed(_currentRunSeed, roomNumber, 50) % 4) + 1);

            Color pillarColor = new Color(0.58f, 0.60f, 0.54f);
            Color briarColor = new Color(0.24f, 0.30f, 0.20f);
            GameObject pillar = biomeDefinition != null ? biomeDefinition.pillarPrefab : null;
            GameObject stump = biomeDefinition != null ? biomeDefinition.stumpPrefab : null;
            GameObject briar = biomeDefinition != null ? biomeDefinition.briarPrefab : null;
            switch (template)
            {
                case RoomObstacleTemplate.TwinMarblePillars:
                    CreateObstaclePillar(new Vector3(-3.8f, 1.1f, 0.5f), new Vector3(1.3f, 2.2f, 1.3f), pillarColor, pillar, RuinModelWidth);
                    CreateObstaclePillar(new Vector3(3.8f, 1.1f, 0.5f), new Vector3(1.3f, 2.2f, 1.3f), pillarColor, pillar, RuinModelWidth);
                    break;

                case RoomObstacleTemplate.FourElvenColumns:
                    CreateObstaclePillar(new Vector3(-4.2f, 1.1f, -2.5f), new Vector3(1.1f, 2.2f, 1.1f), pillarColor, pillar, RuinModelWidth);
                    CreateObstaclePillar(new Vector3(4.2f, 1.1f, -2.5f), new Vector3(1.1f, 2.2f, 1.1f), pillarColor, stump, RuinModelWidth);
                    CreateObstaclePillar(new Vector3(-4.2f, 1.1f, 3.2f), new Vector3(1.1f, 2.2f, 1.1f), pillarColor, stump, RuinModelWidth);
                    CreateObstaclePillar(new Vector3(4.2f, 1.1f, 3.2f), new Vector3(1.1f, 2.2f, 1.1f), pillarColor, pillar, RuinModelWidth);
                    break;

                case RoomObstacleTemplate.SporePoolCross:
                    SpawnStaticSporePool(new Vector3(-3.2f, 0f, 1.2f), 1.65f);
                    SpawnStaticSporePool(new Vector3(3.2f, 0f, 1.2f), 1.65f);
                    break;

                case RoomObstacleTemplate.BriarChokepoint:
                    CreateObstaclePillar(new Vector3(-2.6f, 0.9f, 0.8f), new Vector3(2.2f, 1.8f, 0.9f), briarColor, briar, BriarModelWidth);
                    CreateObstaclePillar(new Vector3(2.6f, 0.9f, 0.8f), new Vector3(2.2f, 1.8f, 0.9f), briarColor, briar, BriarModelWidth);
                    if (roomNumber >= 6)
                    {
                        SpawnStaticSporePool(new Vector3(0f, 0f, 3.6f), 1.5f);
                    }
                    break;
            }
        }

        private void CreateObstaclePillar(Vector3 pos, Vector3 scale, Color color, GameObject spritePrefab, float modelWidth)
        {
            if (spritePrefab != null)
            {
                var ruin = new GameObject("ElvenRuinPillar");
                ruin.transform.SetParent(_roomObstaclesRoot.transform, false);
                ruin.transform.position = new Vector3(pos.x, 0f, pos.z);
                SolidObstacle.AddFootprint(ruin.transform, new Vector2(scale.x, scale.z));
                Instantiate(spritePrefab, ruin.transform).transform.localScale = Vector3.one * (scale.x / modelWidth);
                return;
            }

            GameObject p = GameObject.CreatePrimitive(PrimitiveType.Cube);
            p.name = "ElvenRuinPillar";
            p.transform.SetParent(_roomObstaclesRoot.transform, false);
            p.transform.position = pos;
            p.transform.localScale = scale;
            p.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(color);
            p.AddComponent<SolidObstacle>();
        }

        private void SpawnStaticSporePool(Vector3 pos, float radius)
        {
            GameObject go = new GameObject("ForestSporePool");
            go.transform.SetParent(_roomObstaclesRoot.transform, false);
            go.transform.position = pos;
            var hz = go.AddComponent<SporeHazardZone>();
            hz.Initialize(radius, tickDamage: 6, lifetimeSeconds: -1f,
                surface: biomeDefinition != null ? biomeDefinition.sporePoolMaterial : null);
        }

        private void SpawnCombatWave(int roomNumber, int waveIndex)
        {
            if (biomeDefinition == null) return;
            var rng = new System.Random(DeriveSubSeed(_currentRunSeed, roomNumber, 200 + waveIndex));
            float grace = (roomNumber == 1 && waveIndex == 1) ? biomeDefinition.roomOneSafeGraceSeconds : 0.35f;

            List<EnemyDefinitionSO> list = BuildWaveRoster(biomeDefinition, roomNumber, waveIndex, _totalWavesInRoom, rng);

            for (int i = 0; i < list.Count; i++)
            {
                float t = list.Count == 1 ? 0.5f : (float)i / (list.Count - 1);
                float x = Mathf.Lerp(-6.5f, 6.5f, t) + ((float)rng.NextDouble() - 0.5f) * 1.2f;
                float z = 2.2f + (float)rng.NextDouble() * 5.2f;
                SpawnEnemyInstance(list[i], new Vector3(x, 0f, z), grace);
            }
        }

        public static int WavesForRoom(int roomNumber) => roomNumber >= 6 ? 3 : 2;

        public static List<EnemyDefinitionSO> BuildWaveRoster(BiomeDefinitionSO biome, int roomNumber, int waveIndex, int totalWaves, System.Random rng)
        {
            var list = new List<EnemyDefinitionSO>();
            int swarmCount = 2 + (roomNumber / 3) + rng.Next(0, 2);
            for (int i = 0; i < swarmCount; i++)
            {
                if (biome.swarmEnemy != null) list.Add(biome.swarmEnemy);
            }

            if (roomNumber >= 2 && biome.zonerEnemy != null)
            {
                int zoners = roomNumber >= 6 ? 2 : 1;
                for (int i = 0; i < zoners; i++) list.Add(biome.zonerEnemy);
            }

            if (roomNumber >= 4 && waveIndex == totalWaves && biome.bruiserEnemy != null)
            {
                list.Add(biome.bruiserEnemy);
            }

            return list;
        }

        private void SpawnMidBoss()
        {
            if (biomeDefinition == null || biomeDefinition.midBossEnemy == null) return;
            SpawnEnemyInstance(biomeDefinition.midBossEnemy, new Vector3(0f, 0f, 4.2f), 0.6f);
            if (biomeDefinition.swarmEnemy != null)
            {
                SpawnEnemyInstance(biomeDefinition.swarmEnemy, new Vector3(-4.5f, 0f, 3.5f), 0.6f);
                SpawnEnemyInstance(biomeDefinition.swarmEnemy, new Vector3(4.5f, 0f, 3.5f), 0.6f);
            }
        }

        private void SpawnBossTitania()
        {
            if (biomeDefinition == null || biomeDefinition.biomeBossEnemy == null) return;
            EnemyBrain titania = SpawnEnemyInstance(biomeDefinition.biomeBossEnemy, new Vector3(0f, 0f, 4.8f), 0.8f);
            titania.BossSummonAddsRequested += OnTitaniaPhaseTwoSummon;
        }

        private void OnTitaniaPhaseTwoSummon(Vector3 bossPos)
        {
            if (biomeDefinition == null || biomeDefinition.swarmEnemy == null) return;
            SpawnEnemyInstance(biomeDefinition.swarmEnemy, new Vector3(-5.0f, 0f, 3.0f), 0.4f);
            SpawnEnemyInstance(biomeDefinition.swarmEnemy, new Vector3(5.0f, 0f, 3.0f), 0.4f);
            eventBus?.RunStateChanged?.Invoke();
        }

        public EnemyBrain SpawnEnemyInstance(EnemyDefinitionSO def, Vector3 pos, float graceSeconds)
        {
            GameObject go = new GameObject($"Enemy_{def.enemyId}_{_aliveEnemies.Count + 1}");
            go.transform.position = new Vector3(
                Mathf.Clamp(pos.x, -(arenaHalfExtent - 1.4f), arenaHalfExtent - 1.4f),
                0f,
                Mathf.Clamp(pos.z, -(arenaHalfExtent - 1.4f), arenaHalfExtent - 1.4f));

            EnemyHealth health = go.AddComponent<EnemyHealth>();
            EnemyBrain brain = go.AddComponent<EnemyBrain>();
            brain.Initialize(def, _player, eventBus, arenaHalfExtent - 0.8f, graceSeconds);
            go.transform.position = SolidObstacle.Move(go.transform.position, Vector3.zero, health.BodyRadius, arenaHalfExtent - 0.8f);
            health.Died += OnEnemyDied;
            _aliveEnemies.Add(brain);
            return brain;
        }

        private void OnEnemyDied(EnemyHealth dead)
        {
            dead.Died -= OnEnemyDied;
            RunCoins += dead.CoinReward;
            PruneDeadEnemies();
            eventBus?.RunStateChanged?.Invoke();
        }

        private void PruneDeadEnemies()
        {
            for (int i = _aliveEnemies.Count - 1; i >= 0; i--)
            {
                if (_aliveEnemies[i] == null || _aliveEnemies[i].Health == null || _aliveEnemies[i].Health.IsDead)
                {
                    _aliveEnemies.RemoveAt(i);
                }
            }
        }

        private void HandleWaveOrRoomCleared()
        {
            if (_currentWaveIndex < _totalWavesInRoom)
            {
                _currentWaveIndex++;
                SpawnCombatWave(_currentRoomNumber, _currentWaveIndex);
                eventBus?.RunStateChanged?.Invoke();
                return;
            }

            ProfilePhotoShards += 1;

            int bossRoom = biomeDefinition != null ? biomeDefinition.bossRoomNumber : 10;
            int midBossRoom = biomeDefinition != null ? biomeDefinition.midBossRoomNumber : 5;

            if (_currentRoomNumber >= bossRoom)
            {
                TotalBiomeClears++;
                ProfilePhotoShards += 5;
                LastSummaryTitle = "Titania tumbang: Hutan Peri yang Layu selesai";
                LastSummaryBody = $"Seed {_currentRunSeed}  ·  Boon terkumpul: {_player.BoonLoadout.ActiveBoons.Count}  ·  Potongan Foto tersimpan: {ProfilePhotoShards}\nLedakan Stance: {_player.RunStanceBursts}  ·  Tangkisan Koi: {_player.RunParrySuccesses}";
                _phase = RunPhaseState.RunSummaryOverlay;
                _player.SetOverlayLock(true); // leftover projectiles must not turn a win into a death
                _summaryAutoReturnTimer = 3.2f;
                eventBus?.RunStateChanged?.Invoke();
                return;
            }

            // The spirit promised on the chosen door always wins over the seeded starter / Mid-Boss contract
            if (_pendingRoomClearReward.HasValue &&
                (_pendingRoomClearReward.Value == RoomRewardKind.BoonKarasu ||
                 _pendingRoomClearReward.Value == RoomRewardKind.BoonRaiju ||
                 _pendingRoomClearReward.Value == RoomRewardKind.BoonKomainu))
            {
                SpiritPatron patron = _pendingRoomClearReward.Value switch
                {
                    RoomRewardKind.BoonKarasu => SpiritPatron.Karasu,
                    RoomRewardKind.BoonRaiju => SpiritPatron.Raiju,
                    _ => SpiritPatron.Komainu
                };
                _pendingRoomClearReward = null;
                SpawnExitDoorsForNextRoom(_currentRoomNumber + 1);
                OpenBoonDraft(patron, RunPhaseState.ChooseExitDoor);
                return;
            }

            _pendingRoomClearReward = null;
            SpawnExitDoorsForNextRoom(_currentRoomNumber + 1);
            if (_currentRoomNumber == 1 || _currentRoomNumber == midBossRoom)
            {
                OpenBoonDraft(PickDeterministicPatron(_currentRunSeed, _currentRoomNumber, 501), RunPhaseState.ChooseExitDoor);
                return;
            }

            _phase = RunPhaseState.ChooseExitDoor;
            eventBus?.RunStateChanged?.Invoke();
        }

        public void OpenBoonDraft(SpiritPatron preferredPatron, RunPhaseState nextPhaseAfterPick)
        {
            _currentBoonOffer.Clear();
            List<BoonDefinitionSO> pool = biomeDefinition != null ? biomeDefinition.boonPool : null;

            if (pool != null)
            {
                var patronMatches = new List<BoonDefinitionSO>();
                var otherUnowned = new List<BoonDefinitionSO>();

                for (int i = 0; i < pool.Count; i++)
                {
                    BoonDefinitionSO b = pool[i];
                    if (b == null || _player.BoonLoadout.HasBoon(b)) continue;
                    if (b.patron == preferredPatron) patronMatches.Add(b);
                    else otherUnowned.Add(b);
                }

                var rng = new System.Random(DeriveSubSeed(_currentRunSeed, _currentRoomNumber, 880 + _player.BoonLoadout.ActiveBoons.Count));
                Shuffle(patronMatches, rng);
                Shuffle(otherUnowned, rng);

                for (int i = 0; i < patronMatches.Count && _currentBoonOffer.Count < 3; i++)
                {
                    _currentBoonOffer.Add(patronMatches[i]);
                }
                for (int i = 0; i < otherUnowned.Count && _currentBoonOffer.Count < 3; i++)
                {
                    _currentBoonOffer.Add(otherUnowned[i]);
                }
            }

            // Spirit Contracts Edge Case #1: if all boons in pool are already owned, award fallback compensation
            if (_currentBoonOffer.Count == 0)
            {
                _player.AddFlatHpAndCoinsCompensation(15);
                RunCoins += 30;
                _player.GrantDamageMultiplier(0.15f, "Berkah Roh Penuh");
                _phase = nextPhaseAfterPick;
                eventBus?.RunStateChanged?.Invoke();
                return;
            }

            _phaseAfterBoonDraft = nextPhaseAfterPick;
            _phase = RunPhaseState.SelectingBoon;
            _player.SetOverlayLock(true);
            eventBus?.BoonDraftOpened?.Invoke(_currentBoonOffer, preferredPatron);
            eventBus?.RunStateChanged?.Invoke();
        }

        public bool SelectOfferedBoon(int offerIndex)
        {
            if (_phase != RunPhaseState.SelectingBoon || offerIndex < 0 || offerIndex >= _currentBoonOffer.Count)
            {
                return false;
            }

            BoonDefinitionSO chosen = _currentBoonOffer[offerIndex];
            _currentBoonOffer.Clear();
            _player.SetOverlayLock(false);
            _player.OnBoonGranted(chosen);

            _phase = _phaseAfterBoonDraft;
            eventBus?.BoonDraftClosed?.Invoke();
            eventBus?.RunStateChanged?.Invoke();
            return true;
        }

        private void SpawnExitDoorsForNextRoom(int nextRoomNumber)
        {
            ClearDoors();
            int shopRoom = biomeDefinition != null ? biomeDefinition.merchantRoomNumber : 9;
            int bossRoom = biomeDefinition != null ? biomeDefinition.bossRoomNumber : 10;

            if (nextRoomNumber == shopRoom)
            {
                CreateDoorPad(new Vector3(0f, 0.05f, arenaHalfExtent - 1.5f), RoomRewardKind.MerchantShop, "Pintu Utara: Toko Keliling Pedagang");
                return;
            }

            if (nextRoomNumber == bossRoom)
            {
                CreateDoorPad(new Vector3(0f, 0.05f, arenaHalfExtent - 1.5f), RoomRewardKind.BossChamber, "Gerbang Boss: Titania, Arch-Dryad yang Layu");
                return;
            }

            var (left, right) = BuildDeterministicRoomDoors(_currentRunSeed, nextRoomNumber);
            CreateDoorPad(new Vector3(-3.5f, 0.05f, arenaHalfExtent - 1.5f), left, FormatDoorLabel("Pintu Kiri", left));
            CreateDoorPad(new Vector3(3.5f, 0.05f, arenaHalfExtent - 1.5f), right, FormatDoorLabel("Pintu Kanan", right));
        }

        public static (RoomRewardKind left, RoomRewardKind right) BuildDeterministicRoomDoors(int runSeed, int nextRoomNumber)
        {
            var rng = new System.Random(DeriveSubSeed(runSeed, nextRoomNumber, 910));
            RoomRewardKind boonDoor = (rng.Next(0, 3)) switch
            {
                0 => RoomRewardKind.BoonKarasu,
                1 => RoomRewardKind.BoonRaiju,
                _ => RoomRewardKind.BoonKomainu
            };
            RoomRewardKind utilityDoor = rng.Next(0, 2) == 0 ? RoomRewardKind.HealSpring : RoomRewardKind.ArcaneCoins;
            return (boonDoor, utilityDoor);
        }

        private static string FormatDoorLabel(string prefix, RoomRewardKind kind)
        {
            return kind switch
            {
                RoomRewardKind.BoonKarasu => $"{prefix}: Kontrak Karasu (Angin)",
                RoomRewardKind.BoonRaiju => $"{prefix}: Kontrak Raiju (Petir)",
                RoomRewardKind.BoonKomainu => $"{prefix}: Kontrak Komainu (Pelindung)",
                RoomRewardKind.HealSpring => $"{prefix}: Mata Air Hutan (+30% HP)",
                RoomRewardKind.ArcaneCoins => $"{prefix}: Peti Hutan (+30 Koin)",
                RoomRewardKind.MerchantShop => "Toko Keliling Pedagang",
                _ => "Gerbang Boss Titania"
            };
        }

        private void CreateDoorPad(Vector3 position, RoomRewardKind reward, string label)
        {
            Color col = reward switch
            {
                RoomRewardKind.BoonKarasu => new Color(0.18f, 0.80f, 0.56f),
                RoomRewardKind.BoonRaiju => new Color(0.95f, 0.78f, 0.18f),
                RoomRewardKind.BoonKomainu => new Color(0.88f, 0.74f, 0.42f),
                RoomRewardKind.HealSpring => new Color(0.24f, 0.78f, 0.32f),
                RoomRewardKind.MerchantShop => new Color(0.75f, 0.34f, 0.42f),
                RoomRewardKind.BossChamber => new Color(0.82f, 0.22f, 0.24f),
                _ => new Color(0.90f, 0.66f, 0.16f)
            };

            bool isBoss = reward == RoomRewardKind.BossChamber;
            GameObject gatePrefab = biomeDefinition == null ? null
                : isBoss ? biomeDefinition.bossGatePrefab : biomeDefinition.rewardGatePrefab;
            if (gatePrefab != null)
            {
                var gate = new GameObject($"ExitDoor_{reward}");
                gate.transform.SetParent(_doorsRoot.transform, false);
                gate.transform.position = new Vector3(position.x, 0f, position.z);
                PropSprite sprite = Instantiate(gatePrefab, gate.transform).GetComponent<PropSprite>();
                if (!isBoss) sprite.SetState(RewardGateState(reward));
                _activeDoors.Add(new DoorEntry { Transform = gate.transform, Reward = reward, Label = label });
                return;
            }

            GameObject pad = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            pad.name = $"ExitDoor_{reward}";
            SafeMaterialUtil.RemoveColliderSafe(pad);
            pad.transform.SetParent(_doorsRoot.transform, false);
            pad.transform.position = position;
            pad.transform.localScale = new Vector3(2.5f, 0.08f, 2.5f);
            pad.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(col);

            GameObject arch = GameObject.CreatePrimitive(PrimitiveType.Cube);
            arch.name = "DoorPillar";
            SafeMaterialUtil.RemoveColliderSafe(arch);
            arch.transform.SetParent(pad.transform, false);
            arch.transform.localPosition = new Vector3(0f, 8f, 0.35f);
            arch.transform.localScale = new Vector3(0.75f, 14f, 0.18f);
            arch.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(col);

            _activeDoors.Add(new DoorEntry
            {
                Transform = pad.transform,
                Reward = reward,
                Label = label
            });
        }

        // Column order of the Prop_RewardGate sheet, see reward_gate() in render_props.py
        private static int RewardGateState(RoomRewardKind reward) => reward switch
        {
            RoomRewardKind.BoonKarasu => 0,
            RoomRewardKind.BoonRaiju => 1,
            RoomRewardKind.BoonKomainu => 2,
            RoomRewardKind.HealSpring => 3,
            RoomRewardKind.MerchantShop => 5,
            _ => 4
        };

        private void UpdateCampGateTrigger()
        {
            if (_campGateTransform == null) return;
            float d = Vector3.Distance(_player.transform.position, _campGateTransform.position);
            if (d <= 1.9f || (d <= 3.1f && _player.Input.InteractPressedThisFrame))
            {
                StartNewRun();
            }
        }

        private void UpdateDoorTrigger()
        {
            for (int i = 0; i < _activeDoors.Count; i++)
            {
                Transform t = _activeDoors[i].Transform;
                if (t == null) continue;
                float d = Vector3.Distance(_player.transform.position, t.position);
                if (d <= 1.6f || (d <= 2.6f && _player.Input.InteractPressedThisFrame))
                {
                    ChooseDoor(i);
                    return;
                }
            }
        }

        public void ChooseDoor(int doorIndex)
        {
            if ((_phase != RunPhaseState.ChooseExitDoor && _phase != RunPhaseState.InMerchantRoom) ||
                doorIndex < 0 || doorIndex >= _activeDoors.Count)
            {
                return;
            }

            RoomRewardKind reward = _activeDoors[doorIndex].Reward;
            EnterBiomeRoom(_currentRoomNumber + 1, reward);
        }

        private void OnPlayerDied(string killerName)
        {
            TotalDeaths++;
            ClearRoomActorsAndObstacles();

            int lostCoins = RunCoins;
            RunCoins = 0;
            _player.SetOverlayLock(false);

            LastSummaryTitle = $"Gugur di Ruangan {_currentRoomNumber} oleh {killerName}";
            LastSummaryBody = $"Seed {_currentRunSeed}  ·  Koin hangus: {lostCoins}  ·  Potongan Foto tetap tersimpan: {ProfilePhotoShards}";
            _phase = RunPhaseState.RunSummaryOverlay;
            _summaryAutoReturnTimer = 2.4f;
            eventBus?.BossEncounterEnded?.Invoke();
            eventBus?.RunStateChanged?.Invoke();
        }

        public static int DeriveSubSeed(int runSeed, int roomNumber, int purposeSalt)
        {
            unchecked
            {
                uint h = (uint)runSeed;
                h ^= (uint)(roomNumber * 374761393);
                h = (h << 13) | (h >> 19);
                h = h * 5 + 0xE6546B64u;
                h ^= (uint)(purposeSalt * 668265263);
                h ^= h >> 16;
                h *= 0x85EBCA6Bu;
                h ^= h >> 13;
                return (int)(h & 0x7FFFFFFF);
            }
        }

        public static SpiritPatron PickDeterministicPatron(int runSeed, int roomNumber, int salt)
        {
            int idx = DeriveSubSeed(runSeed, roomNumber, salt) % 3;
            return (SpiritPatron)idx;
        }

        private static void Shuffle<T>(List<T> list, System.Random rng)
        {
            for (int i = list.Count - 1; i > 0; i--)
            {
                int j = rng.Next(0, i + 1);
                (list[i], list[j]) = (list[j], list[i]);
            }
        }

        private List<string> BuildDoorLabels()
        {
            var res = new List<string>(_activeDoors.Count);
            for (int i = 0; i < _activeDoors.Count; i++) res.Add(_activeDoors[i].Label);
            return res;
        }

        private void ClearDoors()
        {
            _activeDoors.Clear();
            if (_doorsRoot == null) return;
            for (int i = _doorsRoot.transform.childCount - 1; i >= 0; i--)
            {
                GameObject c = _doorsRoot.transform.GetChild(i).gameObject;
                if (Application.isPlaying) Destroy(c);
                else DestroyImmediate(c);
            }
        }

        private void ClearRoomActorsAndObstacles()
        {
            _activeShop = null;
            for (int i = _aliveEnemies.Count - 1; i >= 0; i--)
            {
                if (_aliveEnemies[i] != null)
                {
                    if (Application.isPlaying) Destroy(_aliveEnemies[i].gameObject);
                    else DestroyImmediate(_aliveEnemies[i].gameObject);
                }
            }
            _aliveEnemies.Clear();

            ClearDoors();

            if (_roomObstaclesRoot != null)
            {
                for (int i = _roomObstaclesRoot.transform.childCount - 1; i >= 0; i--)
                {
                    GameObject c = _roomObstaclesRoot.transform.GetChild(i).gameObject;
                    c.SetActive(false); // Destroy is deferred; stop blocking the next room's spawns now
                    if (Application.isPlaying) Destroy(c);
                    else DestroyImmediate(c);
                }
            }

            if (!Application.isPlaying) return;

            CombatProjectile[] projs = FindObjectsByType<CombatProjectile>();
            for (int i = 0; i < projs.Length; i++)
            {
                if (projs[i] != null) Destroy(projs[i].gameObject);
            }

            SporeHazardZone[] strayPools = FindObjectsByType<SporeHazardZone>();
            for (int i = 0; i < strayPools.Length; i++)
            {
                if (strayPools[i] != null) Destroy(strayPools[i].gameObject);
            }
        }

        /// <param name="propSpawner">Places a prop sprite by id under a parent. Without it, plain blocks stand in.</param>
        public void EnsureEnvironmentBuilt(
            Func<string, Color, Material> materialProvider,
            Func<string, Transform, GameObject> propSpawner = null)
        {
            if (_environmentRoot == null)
            {
                _environmentRoot = GameObject.Find("M2_BiomeArena");
            }

            if (_environmentRoot != null)
            {
                _floorRenderer = _environmentRoot.transform.Find("ArenaFloor")?.GetComponent<Renderer>();
                _campPropsRoot = _environmentRoot.transform.Find("CampProps_MejaKafe")?.gameObject;
                _campGateTransform = _campPropsRoot != null ? _campPropsRoot.transform.Find("GerbangAbyss_Biome1") : null;
                _roomObstaclesRoot = _environmentRoot.transform.Find("RoomObstacles")?.gameObject;
                _doorsRoot = _environmentRoot.transform.Find("RewardDoors")?.gameObject;

                if (_floorRenderer != null && _campPropsRoot != null && _campGateTransform != null &&
                    _roomObstaclesRoot != null && _doorsRoot != null)
                {
                    return;
                }
            }

            Func<string, Color, Material> matFn = materialProvider ?? ((_, c) => SafeMaterialUtil.CreateRuntimeMaterial(c));

            _environmentRoot = new GameObject("M2_BiomeArena");
            Material floorMat = matFn("M2_ArenaFloor", CampFloorTint);
            Material wallMat = matFn("M2_ElvenWall", new Color(0.32f, 0.36f, 0.34f));
            Material woodMat = matFn("M2_CafeWood", new Color(0.46f, 0.31f, 0.19f));
            Material lanternMat = matFn("M2_SoulLantern", new Color(0.92f, 0.64f, 0.16f));
            Material gateMat = matFn("M2_ForestGate", new Color(0.16f, 0.78f, 0.56f));
            Material tentMat = matFn("M2_MerchantTent", new Color(0.55f, 0.18f, 0.22f));
            Material runeMat = matFn("M2_RuneCyan", new Color(0.16f, 0.78f, 0.88f));

            float size = arenaHalfExtent * 2f;
            CreateBlock("ArenaFloor", _environmentRoot.transform, new Vector3(0f, -0.25f, 0f), new Vector3(size, 0.5f, size), floorMat, true);
            _floorRenderer = _environmentRoot.transform.Find("ArenaFloor").GetComponent<Renderer>();

            CreateBlock("Wall_North", _environmentRoot.transform, new Vector3(0f, 0.8f, arenaHalfExtent + 0.3f), new Vector3(size + 1.2f, 1.6f, 0.6f), wallMat, true);
            CreateBlock("Wall_South", _environmentRoot.transform, new Vector3(0f, 0.8f, -arenaHalfExtent - 0.3f), new Vector3(size + 1.2f, 1.6f, 0.6f), wallMat, true);
            CreateBlock("Wall_East", _environmentRoot.transform, new Vector3(arenaHalfExtent + 0.3f, 0.8f, 0f), new Vector3(0.6f, 1.6f, size), wallMat, true);
            CreateBlock("Wall_West", _environmentRoot.transform, new Vector3(-arenaHalfExtent - 0.3f, 0.8f, 0f), new Vector3(0.6f, 1.6f, size), wallMat, true);

            BuildWallSprites(propSpawner);

            _campPropsRoot = new GameObject("CampProps_MejaKafe");
            _campPropsRoot.transform.SetParent(_environmentRoot.transform, false);

            if (!TryCreateCampProp("MejaKafe", "Prop_CafeTable", new Vector3(-2.4f, 0f, -2.0f), new Vector2(2.3f, 2.2f), propSpawner))
            {
                CreateBlock("MejaKafeKayu", _campPropsRoot.transform, new Vector3(-2.4f, 0.45f, -2.0f), new Vector3(2.4f, 0.9f, 1.3f), woodMat, true);
                CreateBlock("BangkuKafe_1", _campPropsRoot.transform, new Vector3(-2.4f, 0.25f, -1.05f), new Vector3(2.2f, 0.5f, 0.45f), woodMat, false);
                CreateBlock("BangkuKafe_2", _campPropsRoot.transform, new Vector3(-2.4f, 0.25f, -2.95f), new Vector3(2.2f, 0.5f, 0.45f), woodMat, false);

                GameObject lantern = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                lantern.name = "JangkarJiwaMeja";
                SafeMaterialUtil.RemoveColliderSafe(lantern);
                lantern.transform.SetParent(_campPropsRoot.transform, false);
                lantern.transform.position = new Vector3(-2.4f, 1.12f, -2.0f);
                lantern.transform.localScale = new Vector3(0.32f, 0.24f, 0.32f);
                lantern.GetComponent<Renderer>().sharedMaterial = lanternMat;
            }

            GameObject campLight = new GameObject("CampLanternLight");
            campLight.transform.SetParent(_campPropsRoot.transform, false);
            campLight.transform.position = new Vector3(-2.4f, 2.8f, -2.0f);
            Light pt = campLight.AddComponent<Light>();
            pt.type = LightType.Point;
            pt.color = new Color(1.0f, 0.72f, 0.32f);
            pt.range = 15f;
            pt.intensity = 2.2f;

            CreateCampPost("Pos_Pedagang", "Prop_MerchantCart", new Vector2(2.6f, 1.1f), new Vector3(-6.8f, 1.1f, 2.6f), new Vector3(2.8f, 2.2f, 2.5f), tentMat, propSpawner);
            CreateCampPost("Pos_PandaiBesi", "Prop_CampForge", new Vector2(2.0f, 1.2f), new Vector3(-6.2f, 0.7f, -5.5f), new Vector3(1.8f, 1.4f, 1.6f), lanternMat, propSpawner);
            CreateCampPost("Pos_AhliRune", "Prop_CampRune", new Vector2(1.3f, 1.2f), new Vector3(5.2f, 0.8f, 2.4f), new Vector3(1.2f, 1.6f, 1.2f), runeMat, propSpawner);
            CreateCampPost("Pos_Necromancer", "Prop_CampAltar", new Vector2(1.9f, 1.0f), new Vector3(6.6f, 0.65f, -1.4f), new Vector3(1.8f, 1.3f, 1.1f), wallMat, propSpawner);
            CreateCampPost("Pos_Koki", "Prop_CampKitchen", new Vector2(1.7f, 1.3f), new Vector3(4.0f, 0.45f, -5.5f), new Vector3(1.5f, 0.9f, 1.5f), lanternMat, propSpawner);

            if (!TryCreateCampProp("GerbangAbyss_Biome1", "Prop_CampGate", new Vector3(0f, 0f, arenaHalfExtent - 2.3f), null, propSpawner))
            {
                GameObject gatePad = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                gatePad.name = "GerbangAbyss_Biome1";
                SafeMaterialUtil.RemoveColliderSafe(gatePad);
                gatePad.transform.SetParent(_campPropsRoot.transform, false);
                gatePad.transform.position = new Vector3(0f, 0.06f, arenaHalfExtent - 2.3f);
                gatePad.transform.localScale = new Vector3(3.4f, 0.08f, 3.4f);
                gatePad.GetComponent<Renderer>().sharedMaterial = gateMat;

                CreateBlock("GerbangPilar_Kiri", _campPropsRoot.transform, new Vector3(-1.9f, 1.6f, arenaHalfExtent - 1.7f), new Vector3(0.55f, 3.2f, 0.55f), gateMat, false);
                CreateBlock("GerbangPilar_Kanan", _campPropsRoot.transform, new Vector3(1.9f, 1.6f, arenaHalfExtent - 1.7f), new Vector3(0.55f, 3.2f, 0.55f), gateMat, false);
                CreateBlock("GerbangAmbang_Atas", _campPropsRoot.transform, new Vector3(0f, 3.3f, arenaHalfExtent - 1.7f), new Vector3(4.5f, 0.45f, 0.65f), gateMat, false);
            }
            _campGateTransform = _campPropsRoot.transform.Find("GerbangAbyss_Biome1");

            _roomObstaclesRoot = new GameObject("RoomObstacles");
            _roomObstaclesRoot.transform.SetParent(_environmentRoot.transform, false);

            _doorsRoot = new GameObject("RewardDoors");
            _doorsRoot.transform.SetParent(_environmentRoot.transform, false);
        }

        /// <summary>Ruined masonry over the plain wall blocks, low on the two sides nearest the camera.</summary>
        private void BuildWallSprites(Func<string, Transform, GameObject> propSpawner)
        {
            if (propSpawner == null) return;

            var root = new GameObject("ArenaWalls");
            root.transform.SetParent(_environmentRoot.transform, false);
            float edge = arenaHalfExtent + 0.3f;
            int count = Mathf.RoundToInt(arenaHalfExtent * 2f / WallSegmentLength);

            bool Place(bool tall, float x, float z, int state)
            {
                var piece = new GameObject("WallPiece");
                piece.transform.SetParent(root.transform, false);
                piece.transform.position = new Vector3(x, 0f, z);
                GameObject sprite = propSpawner(tall ? "Prop_WallTall" : "Prop_WallLow", piece.transform);
                if (sprite == null) return false;
                PropSprite prop = sprite.GetComponent<PropSprite>();
                prop.SetState(state);
                if (!tall) prop.TowardCamera = 1f;           // the near walls always stand in front of the fighters
                return true;
            }

            // Sheet columns: 0-2 run along X, 3-5 along Z, 6 is the corner post
            if (!Place(true, edge, edge, 6))
            {
                DestroyImmediate(root);
                return;
            }
            Place(true, -edge, edge, 6);
            Place(true, edge, -edge, 6);
            Place(false, -edge, -edge, 6);
            for (int i = 0; i < count; i++)
            {
                float along = -arenaHalfExtent + (i + 0.5f) * WallSegmentLength;
                Place(true, along, edge, i * 2 % 3);
                Place(false, along, -edge, (i * 2 + 1) % 3);
                Place(true, edge, along, 3 + (i * 2 + 2) % 3);
                Place(false, -edge, along, 3 + i * 2 % 3);
            }

            foreach (string side in new[] { "Wall_North", "Wall_South", "Wall_East", "Wall_West" })
            {
                _environmentRoot.transform.Find(side).GetComponent<Renderer>().enabled = false;
            }
        }

        private void CreateCampPost(
            string postName,
            string propId,
            Vector2 footprint,
            Vector3 blockPosition,
            Vector3 blockScale,
            Material blockMat,
            Func<string, Transform, GameObject> propSpawner)
        {
            var ground = new Vector3(blockPosition.x, 0f, blockPosition.z);
            if (TryCreateCampProp(postName, propId, ground, footprint, propSpawner)) return;
            CreateBlock(postName, _campPropsRoot.transform, blockPosition, blockScale, blockMat, true);
        }

        private bool TryCreateCampProp(
            string propName,
            string propId,
            Vector3 position,
            Vector2? footprint,
            Func<string, Transform, GameObject> propSpawner)
        {
            if (propSpawner == null) return false;

            var prop = new GameObject(propName);
            prop.transform.SetParent(_campPropsRoot.transform, false);
            prop.transform.position = position;
            if (propSpawner(propId, prop.transform) == null)
            {
                DestroyImmediate(prop);
                return false;
            }
            if (footprint.HasValue) SolidObstacle.AddFootprint(prop.transform, footprint.Value);
            return true;
        }

        private static void CreateBlock(
            string blockName,
            Transform parent,
            Vector3 pos,
            Vector3 scale,
            Material sharedMat,
            bool keepCollider)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = blockName;
            if (!keepCollider) SafeMaterialUtil.RemoveColliderSafe(go);
            go.transform.SetParent(parent, false);
            go.transform.position = pos;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = sharedMat;
        }
    }
}
