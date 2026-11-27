using System;
using System.Collections.Generic;
using UnityEngine;

namespace Miscast.Prototypes.M1
{
    public enum M1RunPhase
    {
        InCamp = 0,
        InCombatRoom = 1,
        ChooseDoor = 2,
        RunSummaryOverlay = 3
    }

    public enum DoorRewardKind
    {
        HealThirtyPercent = 0,
        SpiritDamageBoost = 1,
        ArcaneCoins = 2
    }

    /// <summary>
    /// Orchestrates Kemah Dasar Abyss (Meja Kafe + Gerbang Abyss), deterministic 5-room runs, waves, doors, and run/profile split.
    /// </summary>
    public class M1RunManager : MonoBehaviour
    {
        [SerializeField] private float arenaHalfExtent = 9.5f;
        [SerializeField] private int fixedSeedOverride = 0;

        private M1PlayerController _player;
        private M1InputReader _input;
        private M1IsometricCamera _isoCamera;

        private M1RunPhase _phase = M1RunPhase.InCamp;
        private int _currentRunSeed;
        private int _currentRoomIndex; // 0 = Camp, 1..5 = Combat rooms
        private int _currentWaveIndex;
        private int _totalWavesInRoom;

        // Run state (wiped on death per roguelike Step 3)
        public int RunCoins { get; private set; }

        // Profile state (persists across deaths per roguelike Step 3)
        public int ProfilePhotoShards { get; private set; }
        public int TotalRunsStarted { get; private set; }
        public int TotalDeaths { get; private set; }
        public int TotalClears { get; private set; }

        // Telemetry for M1 "done when: < 10s restart"
        private float _returnedToCampTimestamp = -1f;
        public float LastCampToRunSeconds { get; private set; }
        public string LastSummaryHeadline { get; private set; } = string.Empty;
        public string LastSummaryDetail { get; private set; } = string.Empty;
        private float _summaryAutoReturnTimer;

        // Environment objects
        private GameObject _environmentRoot;
        private Renderer _floorRenderer;
        private GameObject _campPropsRoot;
        private Transform _campGateTransform;
        private GameObject _doorsRoot;
        private readonly List<DoorPad> _activeDoors = new List<DoorPad>();
        private readonly List<M1EnemyAgent> _aliveEnemies = new List<M1EnemyAgent>();

        private struct DoorPad
        {
            public Transform Transform;
            public DoorRewardKind Reward;
            public string Label;
        }

        public M1RunPhase Phase => _phase;
        public int CurrentRunSeed => _currentRunSeed;
        public int CurrentRoomIndex => _currentRoomIndex;
        public int RoomsPerRun => _player != null ? _player.Config.roomsPerRun : 5;
        public int AliveEnemyCount => _aliveEnemies.Count;
        public int CurrentWaveIndex => _currentWaveIndex;
        public int TotalWavesInRoom => _totalWavesInRoom;
        public float ArenaHalfExtent => arenaHalfExtent;
        public M1PlayerController Player => _player;
        public IReadOnlyList<string> ActiveDoorLabels => GetDoorLabels();

        public event Action StateChanged;

        private void Start()
        {
            if (_player == null)
            {
                _player = FindAnyObjectByType<M1PlayerController>();
            }
            if (_isoCamera == null)
            {
                _isoCamera = FindAnyObjectByType<M1IsometricCamera>();
            }

            if (_player != null)
            {
                Bind(_player, _isoCamera);
                EnterCamp(isInitialBoot: true);
            }
        }

        public void Bind(M1PlayerController player, M1IsometricCamera isoCamera)
        {
            if (_player != null)
            {
                _player.PlayerDied -= OnPlayerDied;
            }

            _player = player;
            _input = player != null ? player.GetComponent<M1InputReader>() : null;
            _isoCamera = isoCamera;

            if (_player != null)
            {
                _player.SetArenaHalfExtent(arenaHalfExtent - 0.6f);
                _player.PlayerDied += OnPlayerDied;
                if (_isoCamera != null)
                {
                    _player.SetCameraReference(_isoCamera.GetComponent<Camera>());
                    _isoCamera.BindTarget(_player);
                }
            }

            EnsureEnvironmentBuilt();
        }

        private void OnDestroy()
        {
            if (_player != null)
            {
                _player.PlayerDied -= OnPlayerDied;
            }
        }

        private void Update()
        {
            if (_player == null || _input == null)
            {
                return;
            }

            if (_input.QuickRestartPressedThisFrame && _phase != M1RunPhase.InCamp)
            {
                EnterCamp(isInitialBoot: false);
                return;
            }

            switch (_phase)
            {
                case M1RunPhase.InCamp:
                    UpdateCampGateCheck();
                    break;

                case M1RunPhase.InCombatRoom:
                    PruneDestroyedEnemies();
                    if (_aliveEnemies.Count == 0)
                    {
                        OnWaveCleared();
                    }
                    break;

                case M1RunPhase.ChooseDoor:
                    UpdateDoorSelectionCheck();
                    break;

                case M1RunPhase.RunSummaryOverlay:
                    _summaryAutoReturnTimer -= Time.deltaTime;
                    if (_input.InteractPressedThisFrame || _summaryAutoReturnTimer <= 0f)
                    {
                        EnterCamp(isInitialBoot: false);
                    }
                    break;
            }
        }

        public void EnterCamp(bool isInitialBoot)
        {
            ClearAllEnemiesAndProjectiles();
            ClearDoors();

            _phase = M1RunPhase.InCamp;
            _currentRoomIndex = 0;
            _currentWaveIndex = 0;
            _totalWavesInRoom = 0;
            RunCoins = 0;

            EnsureEnvironmentBuilt();
            _campPropsRoot.SetActive(true);
            M1PlayerController.ApplyMaterialColor(_floorRenderer.material, new Color(0.16f, 0.14f, 0.13f));

            _player.ResetForNewRun();
            _player.transform.position = new Vector3(0f, 0f, -0.5f);
            _player.transform.forward = Vector3.forward;
            if (_isoCamera != null) _isoCamera.SnapToTarget();

            if (!isInitialBoot)
            {
                _returnedToCampTimestamp = Time.realtimeSinceStartup;
            }

            StateChanged?.Invoke();
        }

        public void StartNewRun(int? explicitSeed = null)
        {
            ClearAllEnemiesAndProjectiles();
            ClearDoors();

            if (_returnedToCampTimestamp > 0f)
            {
                LastCampToRunSeconds = Mathf.Max(0.01f, Time.realtimeSinceStartup - _returnedToCampTimestamp);
            }
            _returnedToCampTimestamp = -1f;

            _currentRunSeed = explicitSeed ?? (fixedSeedOverride != 0 ? fixedSeedOverride : Environment.TickCount & 0x7FFFFFFF);
            if (_currentRunSeed == 0) _currentRunSeed = 104729;

            TotalRunsStarted++;
            RunCoins = 0;
            _campPropsRoot.SetActive(false);
            _player.ResetForNewRun();

            EnterCombatRoom(1);
        }

        private void EnterCombatRoom(int roomIndex)
        {
            ClearAllEnemiesAndProjectiles();
            ClearDoors();

            _currentRoomIndex = roomIndex;
            _phase = M1RunPhase.InCombatRoom;
            _player.ResetRoomTelemetry();
            _player.transform.position = new Vector3(0f, 0f, -(arenaHalfExtent - 2.0f));
            _player.transform.forward = Vector3.forward;
            if (_isoCamera != null) _isoCamera.SnapToTarget();

            // Subtle shift in floor stone tone per room depth
            float depthTint = (roomIndex - 1) * 0.015f;
            M1PlayerController.ApplyMaterialColor(_floorRenderer.material, new Color(0.11f + depthTint, 0.14f, 0.13f + depthTint));

            _totalWavesInRoom = roomIndex == 5 ? 1 : 2;
            _currentWaveIndex = 1;
            SpawnWaveForCurrentRoom(_currentWaveIndex);
            StateChanged?.Invoke();
        }

        /// <summary>
        /// Deterministic sub-seed per floor/room and per purpose (roguelike Skill Step 4 & Gotcha #1).
        /// Playing Room 1 differently never shifts Room 2..5 generation or door rewards.
        /// </summary>
        public static int DeriveSubSeed(int runSeed, int roomIndex, int purposeSalt)
        {
            unchecked
            {
                uint h = (uint)runSeed;
                h ^= (uint)(roomIndex * 374761393);
                h = (h << 13) | (h >> 19);
                h = h * 5 + 0xE6546B64u;
                h ^= (uint)(purposeSalt * 668265263);
                h ^= h >> 16;
                h *= 0x85EBCA6Bu;
                h ^= h >> 13;
                return (int)(h & 0x7FFFFFFF);
            }
        }

        public static List<EnemyArchetype> BuildDeterministicWaveRoster(int runSeed, int roomIndex, int waveIndex)
        {
            var rng = new System.Random(DeriveSubSeed(runSeed, roomIndex, 100 + waveIndex));
            var list = new List<EnemyArchetype>();

            if (roomIndex == 1)
            {
                int count = waveIndex == 1 ? 2 : 3;
                for (int i = 0; i < count; i++) list.Add(EnemyArchetype.RootcrawlerSwarm);
                return list;
            }

            if (roomIndex >= 5)
            {
                list.Add(EnemyArchetype.BlightedSentinelElite);
                list.Add(EnemyArchetype.SporeSpitterZoner);
                list.Add(EnemyArchetype.RootcrawlerSwarm);
                return list;
            }

            // Rooms 2..4 mix Swarm Chasers and Projectile Zoners deterministically
            int swarmCount = 1 + (roomIndex / 2) + rng.Next(0, 2);
            int zonerCount = waveIndex == 1 ? 1 : (1 + (rng.Next(0, 2)));
            for (int i = 0; i < swarmCount; i++) list.Add(EnemyArchetype.RootcrawlerSwarm);
            for (int i = 0; i < zonerCount; i++) list.Add(EnemyArchetype.SporeSpitterZoner);
            return list;
        }

        public static (DoorRewardKind left, DoorRewardKind right) BuildDeterministicDoorChoices(int runSeed, int roomIndex)
        {
            var rng = new System.Random(DeriveSubSeed(runSeed, roomIndex, 900));
            DoorRewardKind left = rng.Next(0, 2) == 0 ? DoorRewardKind.SpiritDamageBoost : DoorRewardKind.ArcaneCoins;
            DoorRewardKind right = DoorRewardKind.HealThirtyPercent;
            return (left, right);
        }

        private void SpawnWaveForCurrentRoom(int waveIndex)
        {
            List<EnemyArchetype> roster = BuildDeterministicWaveRoster(_currentRunSeed, _currentRoomIndex, waveIndex);
            var posRng = new System.Random(DeriveSubSeed(_currentRunSeed, _currentRoomIndex, 300 + waveIndex));

            // Run Structure Rule 8: Room 1 first wave grants 2.0s safe arrival grace
            float grace = (_currentRoomIndex == 1 && waveIndex == 1)
                ? _player.Config.roomOneSafeGraceSeconds
                : _player.Config.enemyReactionDelay;

            for (int i = 0; i < roster.Count; i++)
            {
                float spreadX = Mathf.Lerp(-5.5f, 5.5f, roster.Count == 1 ? 0.5f : (float)i / (roster.Count - 1));
                float jitterX = ((float)posRng.NextDouble() - 0.5f) * 1.4f;
                float spawnZ = 2.0f + (float)posRng.NextDouble() * 4.5f;
                Vector3 spawnPos = new Vector3(
                    Mathf.Clamp(spreadX + jitterX, -(arenaHalfExtent - 1.5f), arenaHalfExtent - 1.5f),
                    0f,
                    Mathf.Clamp(spawnZ, -1f, arenaHalfExtent - 1.8f));

                SpawnSingleEnemy(roster[i], spawnPos, grace);
            }
        }

        public M1EnemyAgent SpawnSingleEnemy(EnemyArchetype archetype, Vector3 position, float graceSeconds)
        {
            GameObject go = new GameObject($"Enemy_{archetype}_{_aliveEnemies.Count + 1}");
            go.transform.position = position;
            M1EnemyHealth health = go.AddComponent<M1EnemyHealth>();
            M1EnemyAgent agent = go.AddComponent<M1EnemyAgent>();
            agent.Initialize(archetype, _player.Config, _player, arenaHalfExtent - 0.8f, graceSeconds);
            health.Died += OnEnemyDied;
            _aliveEnemies.Add(agent);
            return agent;
        }

        private void OnEnemyDied(M1EnemyHealth deadHealth)
        {
            deadHealth.Died -= OnEnemyDied;
            RunCoins += 5;
            PruneDestroyedEnemies();
            StateChanged?.Invoke();
        }

        private void PruneDestroyedEnemies()
        {
            for (int i = _aliveEnemies.Count - 1; i >= 0; i--)
            {
                if (_aliveEnemies[i] == null || _aliveEnemies[i].Health == null || _aliveEnemies[i].Health.IsDead)
                {
                    _aliveEnemies.RemoveAt(i);
                }
            }
        }

        private void OnWaveCleared()
        {
            if (_currentWaveIndex < _totalWavesInRoom)
            {
                _currentWaveIndex++;
                SpawnWaveForCurrentRoom(_currentWaveIndex);
                StateChanged?.Invoke();
                return;
            }

            // Room finished! Award 1 persistent Photo Shard per room cleared
            ProfilePhotoShards += 1;

            if (_currentRoomIndex >= RoomsPerRun)
            {
                TotalClears++;
                ProfilePhotoShards += 2;
                LastSummaryHeadline = "Pendakian 5 ruangan selesai";
                LastSummaryDetail = $"Seed {_currentRunSeed} · Potongan Foto tersimpan: {ProfilePhotoShards} · Ledakan Stance: {_player.RunStanceBursts} · Tangkisan Koi: {_player.RunParrySuccesses}";
                _phase = M1RunPhase.RunSummaryOverlay;
                _summaryAutoReturnTimer = 2.4f;
                StateChanged?.Invoke();
                return;
            }

            SpawnRewardDoors();
            _phase = M1RunPhase.ChooseDoor;
            StateChanged?.Invoke();
        }

        private void OnPlayerDied(string killerName)
        {
            TotalDeaths++;
            ClearAllEnemiesAndProjectiles();
            ClearDoors();

            int lostCoins = RunCoins;
            RunCoins = 0; // Run state wiped; ProfilePhotoShards preserved!

            LastSummaryHeadline = $"Gugur di Ruangan {_currentRoomIndex} karena {killerName}";
            LastSummaryDetail = $"Seed {_currentRunSeed} · Koin hangus: {lostCoins} · Potongan Foto tetap utuh: {ProfilePhotoShards}";
            _phase = M1RunPhase.RunSummaryOverlay;
            _summaryAutoReturnTimer = 2.0f;
            StateChanged?.Invoke();
        }

        private void UpdateCampGateCheck()
        {
            if (_campGateTransform == null) return;
            float dist = Vector3.Distance(_player.transform.position, _campGateTransform.position);
            if (dist <= 1.85f || (dist <= 3.0f && _input.InteractPressedThisFrame))
            {
                StartNewRun();
            }
        }

        private void SpawnRewardDoors()
        {
            ClearDoors();
            var (leftReward, rightReward) = BuildDeterministicDoorChoices(_currentRunSeed, _currentRoomIndex);
            CreateDoorPad(new Vector3(-3.2f, 0.05f, arenaHalfExtent - 1.4f), leftReward);
            CreateDoorPad(new Vector3(3.2f, 0.05f, arenaHalfExtent - 1.4f), rightReward);
        }

        private void CreateDoorPad(Vector3 position, DoorRewardKind reward)
        {
            Color padColor = reward switch
            {
                DoorRewardKind.HealThirtyPercent => new Color(0.22f, 0.78f, 0.32f),
                DoorRewardKind.SpiritDamageBoost => new Color(0.88f, 0.45f, 0.14f),
                _ => new Color(0.92f, 0.74f, 0.18f)
            };

            string label = reward switch
            {
                DoorRewardKind.HealThirtyPercent => "Pintu Kanan: Mata Air (+30% HP)",
                DoorRewardKind.SpiritDamageBoost => "Pintu Kiri: Kontrak Roh (+20% Kerusakan)",
                _ => "Pintu Kiri: Koin Gaib (+25 Koin)"
            };

            GameObject pad = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            pad.name = $"Door_{reward}";
            Destroy(pad.GetComponent<Collider>());
            pad.transform.SetParent(_doorsRoot.transform, false);
            pad.transform.position = position;
            pad.transform.localScale = new Vector3(2.4f, 0.08f, 2.4f);
            pad.GetComponent<Renderer>().material = M1PlayerController.CreateSafeMaterial(padColor);

            GameObject pillar = GameObject.CreatePrimitive(PrimitiveType.Cube);
            pillar.name = "DoorMarker";
            Destroy(pillar.GetComponent<Collider>());
            pillar.transform.SetParent(pad.transform, false);
            pillar.transform.localPosition = new Vector3(0f, 8f, 0.35f);
            pillar.transform.localScale = new Vector3(0.75f, 14f, 0.18f);
            pillar.GetComponent<Renderer>().material = M1PlayerController.CreateSafeMaterial(padColor);

            _activeDoors.Add(new DoorPad
            {
                Transform = pad.transform,
                Reward = reward,
                Label = label
            });
        }

        private void UpdateDoorSelectionCheck()
        {
            for (int i = 0; i < _activeDoors.Count; i++)
            {
                DoorPad door = _activeDoors[i];
                if (door.Transform == null) continue;
                float dist = Vector3.Distance(_player.transform.position, door.Transform.position);
                if (dist <= 1.55f || (dist <= 2.5f && _input.InteractPressedThisFrame))
                {
                    ChooseDoor(i);
                    return;
                }
            }
        }

        public void ChooseDoor(int doorIndex)
        {
            if (_phase != M1RunPhase.ChooseDoor || doorIndex < 0 || doorIndex >= _activeDoors.Count)
            {
                return;
            }

            DoorRewardKind reward = _activeDoors[doorIndex].Reward;
            switch (reward)
            {
                case DoorRewardKind.HealThirtyPercent:
                    _player.HealPercentage(_player.Config.healDoorPercent);
                    break;
                case DoorRewardKind.SpiritDamageBoost:
                    _player.GrantBonusDamage(0.20f);
                    break;
                case DoorRewardKind.ArcaneCoins:
                    RunCoins += 25;
                    break;
            }

            EnterCombatRoom(_currentRoomIndex + 1);
        }

        private List<string> GetDoorLabels()
        {
            var labels = new List<string>(_activeDoors.Count);
            for (int i = 0; i < _activeDoors.Count; i++) labels.Add(_activeDoors[i].Label);
            return labels;
        }

        private void ClearDoors()
        {
            _activeDoors.Clear();
            if (_doorsRoot == null) return;
            for (int i = _doorsRoot.transform.childCount - 1; i >= 0; i--)
            {
                Destroy(_doorsRoot.transform.GetChild(i).gameObject);
            }
        }

        private void ClearAllEnemiesAndProjectiles()
        {
            for (int i = _aliveEnemies.Count - 1; i >= 0; i--)
            {
                if (_aliveEnemies[i] != null)
                {
                    Destroy(_aliveEnemies[i].gameObject);
                }
            }
            _aliveEnemies.Clear();

            M1EnemyProjectile[] projectiles = FindObjectsByType<M1EnemyProjectile>();
            for (int i = 0; i < projectiles.Length; i++)
            {
                if (projectiles[i] != null) Destroy(projectiles[i].gameObject);
            }
        }

        private void EnsureEnvironmentBuilt()
        {
            if (_environmentRoot != null)
            {
                return;
            }

            _environmentRoot = new GameObject("M1_GreyboxArena");

            GameObject floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.name = "ArenaFloor";
            floor.transform.SetParent(_environmentRoot.transform, false);
            float size = arenaHalfExtent * 2f;
            floor.transform.position = new Vector3(0f, -0.25f, 0f);
            floor.transform.localScale = new Vector3(size, 0.5f, size);
            _floorRenderer = floor.GetComponent<Renderer>();
            _floorRenderer.material = M1PlayerController.CreateSafeMaterial(new Color(0.16f, 0.14f, 0.13f));

            // 4 low perimeter walls
            Color wallCol = new Color(0.22f, 0.25f, 0.30f);
            CreateWall("Wall_North", new Vector3(0f, 0.75f, arenaHalfExtent + 0.3f), new Vector3(size + 1.2f, 1.5f, 0.6f), wallCol);
            CreateWall("Wall_South", new Vector3(0f, 0.75f, -arenaHalfExtent - 0.3f), new Vector3(size + 1.2f, 1.5f, 0.6f), wallCol);
            CreateWall("Wall_East", new Vector3(arenaHalfExtent + 0.3f, 0.75f, 0f), new Vector3(0.6f, 1.5f, size), wallCol);
            CreateWall("Wall_West", new Vector3(-arenaHalfExtent - 0.3f, 0.75f, 0f), new Vector3(0.6f, 1.5f, size), wallCol);

            // Camp props (Meja Kafe Kayu + Bangku + Lentera + Gerbang Abyss)
            _campPropsRoot = new GameObject("CampProps_MejaKafeDanGerbang");
            _campPropsRoot.transform.SetParent(_environmentRoot.transform, false);

            GameObject cafeTable = GameObject.CreatePrimitive(PrimitiveType.Cube);
            cafeTable.name = "MejaKafeKayu";
            cafeTable.transform.SetParent(_campPropsRoot.transform, false);
            cafeTable.transform.position = new Vector3(-2.4f, 0.45f, -1.8f);
            cafeTable.transform.localScale = new Vector3(2.2f, 0.9f, 1.3f);
            cafeTable.GetComponent<Renderer>().material = M1PlayerController.CreateSafeMaterial(new Color(0.46f, 0.31f, 0.19f));

            GameObject soulLantern = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            soulLantern.name = "JangkarJiwaMeja";
            Destroy(soulLantern.GetComponent<Collider>());
            soulLantern.transform.SetParent(_campPropsRoot.transform, false);
            soulLantern.transform.position = new Vector3(-2.4f, 1.08f, -1.8f);
            soulLantern.transform.localScale = new Vector3(0.28f, 0.22f, 0.28f);
            soulLantern.GetComponent<Renderer>().material = M1PlayerController.CreateSafeMaterial(new Color(0.92f, 0.64f, 0.16f));

            GameObject gatePad = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            gatePad.name = "GerbangAbyss_MulaiRun";
            Destroy(gatePad.GetComponent<Collider>());
            gatePad.transform.SetParent(_campPropsRoot.transform, false);
            gatePad.transform.position = new Vector3(0f, 0.06f, arenaHalfExtent - 2.2f);
            gatePad.transform.localScale = new Vector3(3.0f, 0.08f, 3.0f);
            gatePad.GetComponent<Renderer>().material = M1PlayerController.CreateSafeMaterial(new Color(0.10f, 0.72f, 0.76f));
            _campGateTransform = gatePad.transform;

            _doorsRoot = new GameObject("RewardDoors");
            _doorsRoot.transform.SetParent(_environmentRoot.transform, false);
        }

        private void CreateWall(string wallName, Vector3 pos, Vector3 scale, Color color)
        {
            GameObject w = GameObject.CreatePrimitive(PrimitiveType.Cube);
            w.name = wallName;
            w.transform.SetParent(_environmentRoot.transform, false);
            w.transform.position = pos;
            w.transform.localScale = scale;
            w.GetComponent<Renderer>().material = M1PlayerController.CreateSafeMaterial(color);
        }
    }
}
