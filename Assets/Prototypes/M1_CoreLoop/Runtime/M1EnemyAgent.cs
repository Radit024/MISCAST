using UnityEngine;

namespace Miscast.Prototypes.M1
{
    /// <summary>
    /// Hierarchical FSM enemy agent for Prototype M1 (Perception Blackboard @ 8Hz -> Decide -> Steer -> Telegraph -> Attack).
    /// </summary>
    [RequireComponent(typeof(M1EnemyHealth))]
    public class M1EnemyAgent : MonoBehaviour
    {
        private enum AiState
        {
            SpawnGrace,
            ChaseOrPosition,
            Telegraph,
            Recover,
            Staggered,
            Dead
        }

        private EnemyArchetype _archetype;
        private M1TuningConfig _config;
        private M1PlayerController _targetPlayer;
        private M1EnemyHealth _health;
        private float _arenaHalfExtent = 9.5f;

        // Blackboard perception updated at 8 Hz (0.125s) per enemies/design.md Rule 3
        private float _perceptionTimer;
        private Vector3 _perceivedTargetPos;
        private float _perceivedDistance;

        private AiState _state = AiState.SpawnGrace;
        private float _stateTimer;
        private Vector3 _committedAttackDirection = Vector3.forward;

        // Archetype stats
        private float _moveSpeed = 4.2f;
        private float _attackRange = 1.7f;
        private float _preferredMinRange;
        private float _telegraphDuration = 0.45f;
        private float _recoverDuration = 0.55f;
        private int _attackDamage = 10;

        // Greybox visuals
        private Renderer _bodyRenderer;
        private Renderer _telegraphCoreRenderer;
        private Renderer _groundDangerRingRenderer;
        private readonly GameObject[] _kitsunebiPips = new GameObject[3];
        private Color _baseBodyColor;

        public EnemyArchetype Archetype => _archetype;
        public M1EnemyHealth Health => _health;
        public bool IsTelegraphing => _state == AiState.Telegraph;

        public void Initialize(
            EnemyArchetype archetype,
            M1TuningConfig config,
            M1PlayerController targetPlayer,
            float arenaHalfExtent,
            float initialGraceSeconds)
        {
            _archetype = archetype;
            _config = config;
            _targetPlayer = targetPlayer;
            _arenaHalfExtent = arenaHalfExtent;
            _health = GetComponent<M1EnemyHealth>();

            ConfigureArchetypeStats();
            BuildGreyboxVisuals();

            _health.StaggerRequested += OnStaggerRequested;
            _health.Died += OnDied;

            _perceivedTargetPos = targetPlayer != null ? targetPlayer.transform.position : Vector3.zero;
            _state = AiState.SpawnGrace;
            _stateTimer = Mathf.Max(config.enemyReactionDelay, initialGraceSeconds);
        }

        private void OnDestroy()
        {
            if (_health != null)
            {
                _health.StaggerRequested -= OnStaggerRequested;
                _health.Died -= OnDied;
            }
        }

        private void ConfigureArchetypeStats()
        {
            switch (_archetype)
            {
                case EnemyArchetype.RootcrawlerSwarm:
                    _health.Initialize(35, _arenaHalfExtent, frontShielded: false);
                    _moveSpeed = 4.6f;
                    _attackRange = 1.75f;
                    _preferredMinRange = 0f;
                    _telegraphDuration = _config.meleeTelegraphSeconds; // 0.45s
                    _recoverDuration = 0.55f;
                    _attackDamage = 10;
                    _baseBodyColor = new Color(0.24f, 0.34f, 0.22f);
                    break;

                case EnemyArchetype.SporeSpitterZoner:
                    _health.Initialize(50, _arenaHalfExtent, frontShielded: false);
                    _moveSpeed = 3.0f;
                    _attackRange = 8.5f;
                    _preferredMinRange = 4.2f;
                    _telegraphDuration = _config.projectileTelegraphSeconds; // 0.60s
                    _recoverDuration = 1.05f;
                    _attackDamage = 12;
                    _baseBodyColor = new Color(0.36f, 0.32f, 0.20f);
                    break;

                case EnemyArchetype.BlightedSentinelElite:
                    _health.Initialize(120, _arenaHalfExtent, frontShielded: true);
                    _moveSpeed = 2.8f;
                    _attackRange = 2.6f;
                    _preferredMinRange = 0f;
                    _telegraphDuration = _config.heavyTelegraphSeconds; // 0.85s
                    _recoverDuration = 0.90f;
                    _attackDamage = 18;
                    _baseBodyColor = new Color(0.62f, 0.64f, 0.58f);
                    break;
            }
        }

        private void Update()
        {
            if (_state == AiState.Dead || _health == null || _health.IsDead)
            {
                return;
            }

            float dt = Time.deltaTime;
            UpdatePerceptionBlackboard(dt);
            StepStateMachine(dt);
            UpdateVisualIndicators();
        }

        private void UpdatePerceptionBlackboard(float dt)
        {
            _perceptionTimer -= dt;
            if (_perceptionTimer > 0f)
            {
                return;
            }

            _perceptionTimer = 0.125f; // 8 Hz perception sensor
            if (_targetPlayer != null && !_targetPlayer.IsDead)
            {
                _perceivedTargetPos = _targetPlayer.transform.position;
                Vector3 delta = _perceivedTargetPos - transform.position;
                delta.y = 0f;
                _perceivedDistance = delta.magnitude;
            }
            else
            {
                _perceivedDistance = 999f;
            }
        }

        private void StepStateMachine(float dt)
        {
            _stateTimer -= dt;

            switch (_state)
            {
                case AiState.SpawnGrace:
                    if (_stateTimer <= 0f)
                    {
                        _state = AiState.ChaseOrPosition;
                    }
                    break;

                case AiState.ChaseOrPosition:
                    if (_targetPlayer == null || _targetPlayer.IsDead)
                    {
                        return;
                    }

                    Vector3 toPlayer = _perceivedTargetPos - transform.position;
                    toPlayer.y = 0f;
                    float liveDist = toPlayer.magnitude;
                    if (liveDist > 0.01f)
                    {
                        transform.forward = toPlayer / liveDist;
                    }

                    if (liveDist <= _attackRange && liveDist >= _preferredMinRange * 0.7f)
                    {
                        BeginTelegraph(toPlayer);
                        return;
                    }

                    if (_preferredMinRange > 0f && liveDist < _preferredMinRange * 0.7f)
                    {
                        // Zoner backs away slightly before firing, unless cornered
                        MoveWithinArena((-transform.forward) * (_moveSpeed * 0.75f * dt));
                        if (_stateTimer <= -0.6f)
                        {
                            BeginTelegraph(toPlayer);
                        }
                    }
                    else
                    {
                        MoveWithinArena(transform.forward * (_moveSpeed * dt));
                    }
                    break;

                case AiState.Telegraph:
                    if (_stateTimer <= 0f)
                    {
                        ExecuteCommittedAttack();
                        _state = AiState.Recover;
                        _stateTimer = _recoverDuration;
                    }
                    break;

                case AiState.Recover:
                case AiState.Staggered:
                    if (_stateTimer <= 0f)
                    {
                        _state = AiState.ChaseOrPosition;
                        _stateTimer = 0f;
                    }
                    break;
            }
        }

        private void BeginTelegraph(Vector3 toPlayer)
        {
            _committedAttackDirection = toPlayer.sqrMagnitude > 0.001f ? toPlayer.normalized : transform.forward;
            transform.forward = _committedAttackDirection;
            _state = AiState.Telegraph;
            _stateTimer = _telegraphDuration;
        }

        private void ExecuteCommittedAttack()
        {
            if (_targetPlayer == null || _targetPlayer.IsDead)
            {
                return;
            }

            if (_archetype == EnemyArchetype.SporeSpitterZoner)
            {
                SpawnProjectile();
                return;
            }

            float hitRadius = _archetype == EnemyArchetype.BlightedSentinelElite ? 2.8f : 1.9f;
            Vector3 attackCenter = _archetype == EnemyArchetype.BlightedSentinelElite
                ? transform.position + _committedAttackDirection * 1.1f
                : transform.position + _committedAttackDirection * 0.9f;

            if (_archetype == EnemyArchetype.RootcrawlerSwarm)
            {
                MoveWithinArena(_committedAttackDirection * 0.85f);
            }

            Vector3 toPlayer = _targetPlayer.transform.position - attackCenter;
            toPlayer.y = 0f;
            if (toPlayer.magnitude <= hitRadius)
            {
                string attackerLabel = _archetype == EnemyArchetype.BlightedSentinelElite
                    ? "Blighted Sentinel"
                    : "Rootcrawler";
                _targetPlayer.ReceiveIncomingAttack(_attackDamage, attackerLabel, _health, out _);
            }
        }

        private void SpawnProjectile()
        {
            GameObject orb = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            orb.name = "SporeProjectile";
            orb.transform.position = transform.position + new Vector3(0f, 0.9f, 0f) + _committedAttackDirection * 0.65f;
            orb.transform.localScale = Vector3.one * 0.45f;

            M1EnemyProjectile proj = orb.AddComponent<M1EnemyProjectile>();
            proj.Initialize(_committedAttackDirection, 9.0f, _attackDamage, _arenaHalfExtent, _health);
        }

        private void MoveWithinArena(Vector3 delta)
        {
            Vector3 pos = transform.position + new Vector3(delta.x, 0f, delta.z);
            pos.x = Mathf.Clamp(pos.x, -_arenaHalfExtent, _arenaHalfExtent);
            pos.z = Mathf.Clamp(pos.z, -_arenaHalfExtent, _arenaHalfExtent);
            transform.position = pos;
        }

        private void OnStaggerRequested(float duration)
        {
            if (_state == AiState.Dead) return;
            _state = AiState.Staggered;
            _stateTimer = duration;
        }

        private void OnDied(M1EnemyHealth _)
        {
            _state = AiState.Dead;
            Destroy(gameObject, 0.05f);
        }

        private void BuildGreyboxVisuals()
        {
            BoxCollider col = GetComponent<BoxCollider>();
            if (col == null)
            {
                col = gameObject.AddComponent<BoxCollider>();
            }

            PrimitiveType prim = _archetype switch
            {
                EnemyArchetype.SporeSpitterZoner => PrimitiveType.Cylinder,
                _ => PrimitiveType.Cube
            };

            Vector3 bodyScale = _archetype switch
            {
                EnemyArchetype.RootcrawlerSwarm => new Vector3(0.85f, 0.65f, 1.15f),
                EnemyArchetype.SporeSpitterZoner => new Vector3(0.75f, 0.85f, 0.75f),
                _ => new Vector3(1.35f, 1.95f, 1.25f)
            };

            col.size = new Vector3(bodyScale.x, Mathf.Max(1.2f, bodyScale.y), bodyScale.z);
            col.center = new Vector3(0f, col.size.y * 0.5f, 0f);

            GameObject body = GameObject.CreatePrimitive(prim);
            body.name = "Visual_Body";
            Destroy(body.GetComponent<Collider>());
            body.transform.SetParent(transform, false);
            body.transform.localPosition = new Vector3(0f, bodyScale.y * 0.5f, 0f);
            body.transform.localScale = bodyScale;
            _bodyRenderer = body.GetComponent<Renderer>();
            _bodyRenderer.material = M1PlayerController.CreateSafeMaterial(_baseBodyColor);

            if (_archetype == EnemyArchetype.BlightedSentinelElite)
            {
                GameObject shield = GameObject.CreatePrimitive(PrimitiveType.Cube);
                shield.name = "Visual_FrontShield";
                Destroy(shield.GetComponent<Collider>());
                shield.transform.SetParent(transform, false);
                shield.transform.localPosition = new Vector3(0f, 1.0f, 0.72f);
                shield.transform.localScale = new Vector3(1.45f, 1.55f, 0.16f);
                shield.GetComponent<Renderer>().material = M1PlayerController.CreateSafeMaterial(new Color(0.82f, 0.76f, 0.52f));
            }

            GameObject core = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            core.name = "Visual_TelegraphCore";
            Destroy(core.GetComponent<Collider>());
            core.transform.SetParent(transform, false);
            core.transform.localPosition = new Vector3(0f, bodyScale.y + 0.35f, 0.2f);
            core.transform.localScale = Vector3.one * 0.35f;
            _telegraphCoreRenderer = core.GetComponent<Renderer>();
            _telegraphCoreRenderer.material = M1PlayerController.CreateSafeMaterial(new Color(0.95f, 0.68f, 0.12f));
            core.SetActive(false);

            GameObject ring = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            ring.name = "Visual_TelegraphRing";
            Destroy(ring.GetComponent<Collider>());
            ring.transform.SetParent(transform, false);
            ring.transform.localPosition = new Vector3(0f, 0.04f, 0.9f);
            float ringSize = _archetype == EnemyArchetype.BlightedSentinelElite ? 5.2f : 3.2f;
            ring.transform.localScale = new Vector3(ringSize, 0.02f, ringSize);
            _groundDangerRingRenderer = ring.GetComponent<Renderer>();
            _groundDangerRingRenderer.material = M1PlayerController.CreateSafeMaterial(new Color(0.86f, 0.24f, 0.18f, 0.55f));
            ring.SetActive(false);

            // 3 Kitsunebi stack pips above head
            for (int i = 0; i < 3; i++)
            {
                GameObject pip = GameObject.CreatePrimitive(PrimitiveType.Cube);
                pip.name = $"Visual_KitsunebiPip_{i + 1}";
                Destroy(pip.GetComponent<Collider>());
                pip.transform.SetParent(transform, false);
                pip.transform.localPosition = new Vector3((i - 1) * 0.28f, bodyScale.y + 0.72f, 0f);
                pip.transform.localScale = Vector3.one * 0.16f;
                pip.GetComponent<Renderer>().material = M1PlayerController.CreateSafeMaterial(new Color(0.92f, 0.42f, 0.10f));
                pip.SetActive(false);
                _kitsunebiPips[i] = pip;
            }
        }

        private void UpdateVisualIndicators()
        {
            bool telegraphing = _state == AiState.Telegraph;
            if (_telegraphCoreRenderer != null)
            {
                _telegraphCoreRenderer.gameObject.SetActive(telegraphing);
                if (telegraphing)
                {
                    float pulse = 0.35f + 0.22f * (1f - Mathf.Clamp01(_stateTimer / Mathf.Max(0.1f, _telegraphDuration)));
                    _telegraphCoreRenderer.transform.localScale = Vector3.one * pulse;
                }
            }

            if (_groundDangerRingRenderer != null)
            {
                bool showFloorRing = telegraphing && _archetype != EnemyArchetype.SporeSpitterZoner;
                _groundDangerRingRenderer.gameObject.SetActive(showFloorRing);
            }

            if (_bodyRenderer != null)
            {
                Color c = _baseBodyColor;
                if (_health.IsBurning)
                {
                    c = Color.Lerp(_baseBodyColor, new Color(0.88f, 0.35f, 0.12f), 0.55f);
                }
                else if (_state == AiState.Staggered)
                {
                    c = Color.Lerp(_baseBodyColor, Color.white, 0.45f);
                }
                M1PlayerController.ApplyMaterialColor(_bodyRenderer.material, c);
            }

            for (int i = 0; i < _kitsunebiPips.Length; i++)
            {
                if (_kitsunebiPips[i] != null)
                {
                    _kitsunebiPips[i].SetActive(_health.KitsunebiStacks > i);
                }
            }
        }
    }
}
