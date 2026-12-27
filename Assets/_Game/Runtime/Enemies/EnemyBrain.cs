using System;
using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Data-driven Hierarchical FSM for Biome 1 enemies, Room 5 Mid-Boss, and 2-Phase Biome Boss Titania.
    /// </summary>
    [RequireComponent(typeof(EnemyHealth))]
    public class EnemyBrain : MonoBehaviour
    {
        private enum State
        {
            SpawnGrace,
            ChaseOrPosition,
            Telegraph,
            Recover,
            Staggered,
            Dead
        }

        private EnemyDefinitionSO _def;
        private PlayerActor _targetPlayer;
        private GameEventBusSO _eventBus;
        private EnemyHealth _health;
        private float _arenaHalfExtent = 10.5f;

        private float _perceptionTimer;
        private Vector3 _perceivedPlayerPos;

        private State _state = State.SpawnGrace;
        private float _stateTimer;
        private Vector3 _committedDirection = Vector3.forward;
        private int _attackCycleCounter;
        private bool _attackIsRanged;
        private int _currentBossPhase = 1;

        private EnemySpriteAnimator _sprite;
        private Renderer _bodyRenderer;
        private Renderer _telegraphCoreRenderer;
        private Renderer _groundDangerRingRenderer;
        private readonly GameObject[] _kitsunebiPips = new GameObject[3];

        public EnemyDefinitionSO Definition => _def;
        public EnemyHealth Health => _health;
        public int CurrentBossPhase => _currentBossPhase;

        private bool NextAttackIsRanged =>
            _def.role == EnemyRole.Zoner ||
            ((_def.role == EnemyRole.BiomeBoss || _def.role == EnemyRole.MidBoss) && _attackCycleCounter % 2 == 1);

        // Shared by the hit check and the floor telegraph so the warning always matches the real hit area
        private (float lunge, float forwardOffset, float hitRadius) MeleeShape => _def.role switch
        {
            EnemyRole.Swarm => (0.85f, 0.9f, 1.85f),
            EnemyRole.Bruiser => (0f, 0.9f, 2.7f),
            EnemyRole.MidBoss => (0f, 1.0f, 3.1f),
            EnemyRole.BiomeBoss => (1.4f, 1.25f, 3.4f),
            _ => (0f, 0.9f, 1.85f)
        };

        public event Action<Vector3> BossSummonAddsRequested;

        public void Initialize(
            EnemyDefinitionSO definition,
            PlayerActor targetPlayer,
            GameEventBusSO eventBus,
            float arenaHalfExtent,
            float initialGraceSeconds)
        {
            _def = definition;
            _targetPlayer = targetPlayer;
            _eventBus = eventBus;
            _arenaHalfExtent = arenaHalfExtent;
            _currentBossPhase = 1;
            _attackCycleCounter = 0;

            _health = GetComponent<EnemyHealth>();
            _health.InitializeFromDefinition(_def, arenaHalfExtent);
            _health.Damaged += OnDamaged;
            _health.StaggerRequested += OnStaggerRequested;
            _health.Died += OnDied;

            BuildVisuals();

            _perceivedPlayerPos = _targetPlayer != null ? _targetPlayer.transform.position : Vector3.zero;
            _state = State.SpawnGrace;
            _stateTimer = Mathf.Max(0.30f, initialGraceSeconds);

            if (_health.IsBossOrMidBoss)
            {
                _eventBus?.BossHealthChanged?.Invoke(_def.displayName, _health.CurrentHp, _health.MaxHp, _currentBossPhase);
            }
        }

        private void OnDestroy()
        {
            if (_health != null)
            {
                _health.Damaged -= OnDamaged;
                _health.StaggerRequested -= OnStaggerRequested;
                _health.Died -= OnDied;
            }
        }

        private void OnDamaged(EnemyHealth h, int dmg, string src)
        {
            if (_sprite != null && src != EnemyHealth.BurnSource) _sprite.FlashHit();     // burn ticks would strobe

            if (_def != null && _def.isTwoPhaseBoss && _currentBossPhase == 1)
            {
                float ratio = (float)h.CurrentHp / Mathf.Max(1, h.MaxHp);
                if (ratio <= _def.phase2HpThreshold && !h.IsDead)
                {
                    EnterBossPhaseTwo();
                }
            }

            if (_health.IsBossOrMidBoss && _def != null)
            {
                _eventBus?.BossHealthChanged?.Invoke(_def.displayName, h.CurrentHp, h.MaxHp, _currentBossPhase);
            }
        }

        private void EnterBossPhaseTwo()
        {
            _currentBossPhase = 2;
            _eventBus?.ScreenShakeRequested?.Invoke(0.55f);
            _eventBus?.CombatNoticeLogged?.Invoke($"{_def.displayName} memasuki Fase 2: akar beracun bangkit");
            BossSummonAddsRequested?.Invoke(transform.position);
        }

        private void Update()
        {
            if (_state == State.Dead || _health == null || _health.IsDead) return;
            if (_targetPlayer != null && _targetPlayer.IsInputLockedForOverlay) return;

            float dt = Time.deltaTime;
            UpdatePerception(dt);
            StepState(dt);
            RefreshIndicators();
            if (_sprite != null) _sprite.Sync(AnimPhase, _stateTimer, _attackIsRanged, _health.IsBurning, _currentBossPhase >= 2, _def.accentColor);
        }

        private EnemyAnimPhase AnimPhase => _state switch
        {
            State.Telegraph => EnemyAnimPhase.Telegraph,
            State.Recover => EnemyAnimPhase.Recover,
            State.Staggered => EnemyAnimPhase.Staggered,
            _ => EnemyAnimPhase.Free
        };

        private void UpdatePerception(float dt)
        {
            _perceptionTimer -= dt;
            if (_perceptionTimer > 0f) return;
            _perceptionTimer = 0.125f; // 8 Hz Blackboard perception

            if (_targetPlayer != null && !_targetPlayer.IsDead)
            {
                _perceivedPlayerPos = _targetPlayer.transform.position;
            }
        }

        private void StepState(float dt)
        {
            _stateTimer -= dt;

            switch (_state)
            {
                case State.SpawnGrace:
                    if (_stateTimer <= 0f) _state = State.ChaseOrPosition;
                    break;

                case State.ChaseOrPosition:
                    if (_targetPlayer == null || _targetPlayer.IsDead) return;

                    Vector3 toPlayer = _perceivedPlayerPos - transform.position;
                    toPlayer.y = 0f;
                    float dist = toPlayer.magnitude;
                    if (dist > 0.01f) transform.forward = toPlayer / dist;

                    bool ranged = NextAttackIsRanged;
                    float effectiveRange = ranged && _def.role != EnemyRole.Zoner ? 9.5f : _def.attackRange;
                    bool hasShot = !ranged || !SolidObstacle.BlocksPath(transform.position, _perceivedPlayerPos, CombatProjectile.ObstacleRadius);

                    if (hasShot && dist <= effectiveRange && dist >= _def.preferredMinRange * 0.7f)
                    {
                        BeginTelegraph(toPlayer);
                        return;
                    }

                    float speedMult = _currentBossPhase == 2 ? 1.25f : 1f;
                    if (_def.preferredMinRange > 0f && dist < _def.preferredMinRange * 0.7f)
                    {
                        MoveClamped((-transform.forward) * (_def.moveSpeed * 0.75f * speedMult * dt));
                        if (_stateTimer <= -0.6f) BeginTelegraph(toPlayer);
                    }
                    else
                    {
                        Vector3 moveDir = SolidObstacle.SteerToward(transform.position, _perceivedPlayerPos, _health.BodyRadius);
                        if (moveDir.sqrMagnitude > 0.001f) transform.forward = moveDir;
                        MoveClamped(moveDir * (_def.moveSpeed * speedMult * dt));
                    }
                    break;

                case State.Telegraph:
                    if (_stateTimer <= 0f)
                    {
                        ExecuteAttack();
                        _attackCycleCounter++;
                        _state = State.Recover;
                        float recMult = _currentBossPhase == 2 ? 0.68f : 1f;
                        _stateTimer = _def.recoverSeconds * recMult;
                    }
                    break;

                case State.Recover:
                case State.Staggered:
                    if (_stateTimer <= 0f)
                    {
                        _state = State.ChaseOrPosition;
                        _stateTimer = 0f;
                    }
                    break;
            }
        }

        private void BeginTelegraph(Vector3 toPlayer)
        {
            _committedDirection = toPlayer.sqrMagnitude > 0.001f ? toPlayer.normalized : transform.forward;
            transform.forward = _committedDirection;
            _state = State.Telegraph;
            _stateTimer = _def.telegraphSeconds;
            _attackIsRanged = NextAttackIsRanged;     // kept through the recovery, after the counter moves on
            PlaceDangerRing();
        }

        private void PlaceDangerRing()
        {
            if (_groundDangerRingRenderer == null || NextAttackIsRanged) return;

            var shape = MeleeShape;
            Vector3 lungeEnd = SolidObstacle.Move(transform.position, _committedDirection * shape.lunge, _health.BodyRadius, _arenaHalfExtent);
            Vector3 center = lungeEnd + _committedDirection * shape.forwardOffset;
            Transform ring = _groundDangerRingRenderer.transform;
            ring.position = new Vector3(center.x, 0.04f, center.z);
            ring.localScale = new Vector3(shape.hitRadius * 2f, 0.02f, shape.hitRadius * 2f);
        }

        private void ExecuteAttack()
        {
            if (_targetPlayer == null || _targetPlayer.IsDead) return;

            switch (_def.role)
            {
                case EnemyRole.Zoner:
                    FireProjectileSpread(1, 0f);
                    break;

                case EnemyRole.MidBoss:
                    if (_attackCycleCounter % 2 == 1)
                    {
                        FireProjectileSpread(3, 24f);
                    }
                    else
                    {
                        ExecuteMeleeAttack();
                    }
                    break;

                case EnemyRole.BiomeBoss:
                    // Titania: alternates Hooked Thorn-Scythe Sweep and Spore-Bolt Fan (+ Spore Pool in Phase 2)
                    if (_attackCycleCounter % 2 == 1)
                    {
                        int bolts = _currentBossPhase >= 2 ? 5 : 3;
                        float stepAngle = _currentBossPhase >= 2 ? 18f : 22f;
                        FireProjectileSpread(bolts, stepAngle);

                        if (_currentBossPhase >= 2)
                        {
                            SpawnTemporarySporePool(_perceivedPlayerPos);
                        }
                    }
                    else
                    {
                        ExecuteMeleeAttack();
                    }
                    break;

                default:
                    ExecuteMeleeAttack();
                    break;
            }
        }

        private void ExecuteMeleeAttack()
        {
            var shape = MeleeShape;
            MoveClamped(_committedDirection * shape.lunge);
            Vector3 center = transform.position + _committedDirection * shape.forwardOffset;
            Vector3 toPlayer = _targetPlayer.transform.position - center;
            toPlayer.y = 0f;
            if (toPlayer.magnitude <= shape.hitRadius)
            {
                _targetPlayer.ReceiveIncomingAttack(_def.attackDamage, _def.displayName, _health, out _);
            }
        }

        private void FireProjectileSpread(int count, float stepDegrees)
        {
            float startAngle = -stepDegrees * (count - 1) * 0.5f;
            for (int i = 0; i < count; i++)
            {
                float yaw = startAngle + stepDegrees * i;
                Vector3 dir = Quaternion.Euler(0f, yaw, 0f) * _committedDirection;

                GameObject orb = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                orb.name = $"Proj_{_def.enemyId}";
                orb.transform.position = transform.position + new Vector3(0f, 0.95f, 0f) + dir * 0.7f;
                orb.transform.localScale = Vector3.one * 0.44f;

                CombatProjectile proj = orb.AddComponent<CombatProjectile>();
                proj.Initialize(dir, _def.projectileSpeed, _def.attackDamage, _arenaHalfExtent, _health, _def.accentColor);
            }
        }

        private void SpawnTemporarySporePool(Vector3 targetPos)
        {
            GameObject poolGo = new GameObject("Titania_SporePool");
            poolGo.transform.position = new Vector3(
                Mathf.Clamp(targetPos.x, -_arenaHalfExtent + 1.5f, _arenaHalfExtent - 1.5f),
                0f,
                Mathf.Clamp(targetPos.z, -_arenaHalfExtent + 1.5f, _arenaHalfExtent - 1.5f));
            SporeHazardZone hazard = poolGo.AddComponent<SporeHazardZone>();
            hazard.Initialize(radius: 1.9f, tickDamage: 7, lifetimeSeconds: 5.5f, surface: _def.sporePoolMaterial);
        }

        private void MoveClamped(Vector3 delta)
        {
            transform.position = SolidObstacle.Move(transform.position, delta, _health.BodyRadius, _arenaHalfExtent);
        }

        private void OnStaggerRequested(float duration)
        {
            if (_state == State.Dead) return;
            _state = State.Staggered;
            _stateTimer = duration;
        }

        private void OnDied(EnemyHealth _)
        {
            _state = State.Dead;
            if (_health.IsBossOrMidBoss)
            {
                _eventBus?.BossEncounterEnded?.Invoke();
            }
            if (_sprite != null) _sprite.PlayDeath();
            Destroy(gameObject, 0.05f);
        }

        private void BuildVisuals()
        {
            Vector3 scale = _def != null ? _def.bodyScale : Vector3.one;
            Color primary = _def != null ? _def.primaryColor : new Color(0.3f, 0.4f, 0.3f);
            Color accent = _def != null ? _def.accentColor : new Color(0.8f, 0.9f, 0.3f);

            BoxCollider col = GetComponent<BoxCollider>();
            if (col == null) col = gameObject.AddComponent<BoxCollider>();
            col.size = new Vector3(scale.x, Mathf.Max(1.2f, scale.y), scale.z);
            col.center = new Vector3(0f, col.size.y * 0.5f, 0f);

            float topHeight = scale.y + 0.55f;
            if (_def != null && _def.spritePrefab != null)
            {
                _sprite = Instantiate(_def.spritePrefab, transform).GetComponent<EnemySpriteAnimator>();
                _sprite.name = "Visual_EnemySprite";
                topHeight = _sprite.Height;
            }
            else
            {
                BuildPlaceholderBody(scale, primary, accent);
            }
            BuildIndicators(topHeight);
        }

        private void BuildPlaceholderBody(Vector3 scale, Color primary, Color accent)
        {
            PrimitiveType prim = (_def != null && (_def.role == EnemyRole.Zoner || _def.role == EnemyRole.BiomeBoss))
                ? PrimitiveType.Cylinder
                : PrimitiveType.Cube;

            GameObject body = GameObject.CreatePrimitive(prim);
            body.name = "Visual_EnemyBody";
            SafeMaterialUtil.RemoveColliderSafe(body);
            body.transform.SetParent(transform, false);
            body.transform.localPosition = new Vector3(0f, scale.y * 0.5f, 0f);
            body.transform.localScale = scale;
            _bodyRenderer = body.GetComponent<Renderer>();
            _bodyRenderer.material = SafeMaterialUtil.CreateRuntimeMaterial(primary);

            if (_def != null && _def.frontShielded)
            {
                GameObject shield = GameObject.CreatePrimitive(PrimitiveType.Cube);
                shield.name = "Visual_FrontShield";
                SafeMaterialUtil.RemoveColliderSafe(shield);
                shield.transform.SetParent(transform, false);
                shield.transform.localPosition = new Vector3(0f, scale.y * 0.52f, scale.z * 0.58f);
                shield.transform.localScale = new Vector3(scale.x * 1.08f, scale.y * 0.8f, 0.16f);
                shield.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(accent);
            }

            if (_def != null && _def.role == EnemyRole.BiomeBoss)
            {
                // Titania's corrupted moth-wings & antler crown silhouette
                GameObject wings = GameObject.CreatePrimitive(PrimitiveType.Cube);
                wings.name = "Visual_TitaniaWings";
                SafeMaterialUtil.RemoveColliderSafe(wings);
                wings.transform.SetParent(transform, false);
                wings.transform.localPosition = new Vector3(0f, scale.y * 0.65f, -0.25f);
                wings.transform.localScale = new Vector3(scale.x * 2.6f, scale.y * 0.7f, 0.12f);
                wings.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(accent);
            }

            GameObject core = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            core.name = "Visual_TelegraphCore";
            SafeMaterialUtil.RemoveColliderSafe(core);
            core.transform.SetParent(transform, false);
            core.transform.localPosition = new Vector3(0f, scale.y + 0.4f, 0.2f);
            core.transform.localScale = Vector3.one * 0.4f;
            _telegraphCoreRenderer = core.GetComponent<Renderer>();
            _telegraphCoreRenderer.material = SafeMaterialUtil.CreateRuntimeMaterial(accent);
            core.SetActive(false);
        }

        private void BuildIndicators(float topHeight)
        {
            GameObject ring = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            ring.name = "Visual_DangerRing";
            SafeMaterialUtil.RemoveColliderSafe(ring);
            ring.transform.SetParent(transform, false);
            _groundDangerRingRenderer = ring.GetComponent<Renderer>();
            _groundDangerRingRenderer.material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.86f, 0.24f, 0.18f, 0.55f));
            ring.SetActive(false);

            for (int i = 0; i < 3; i++)
            {
                GameObject pip = GameObject.CreatePrimitive(PrimitiveType.Cube);
                pip.name = $"Visual_KitsunebiPip_{i + 1}";
                SafeMaterialUtil.RemoveColliderSafe(pip);
                pip.transform.SetParent(transform, false);
                pip.transform.localPosition = new Vector3((i - 1) * 0.30f, topHeight + 0.25f, 0f);
                pip.transform.localScale = Vector3.one * 0.17f;
                pip.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.92f, 0.42f, 0.10f));
                pip.SetActive(false);
                _kitsunebiPips[i] = pip;
            }
        }

        private void RefreshIndicators()
        {
            bool tel = _state == State.Telegraph;
            if (_telegraphCoreRenderer != null)
            {
                _telegraphCoreRenderer.gameObject.SetActive(tel);
            }

            if (_groundDangerRingRenderer != null)
            {
                bool showRing = tel && !NextAttackIsRanged;
                _groundDangerRingRenderer.gameObject.SetActive(showRing);
            }

            if (_bodyRenderer != null && _def != null)
            {
                Color c = _currentBossPhase >= 2
                    ? Color.Lerp(_def.primaryColor, new Color(0.25f, 0.75f, 0.42f), 0.35f)
                    : _def.primaryColor;

                if (_health.IsBurning)
                {
                    c = Color.Lerp(c, new Color(0.88f, 0.35f, 0.12f), 0.55f);
                }
                else if (_state == State.Staggered)
                {
                    c = Color.Lerp(c, Color.white, 0.45f);
                }
                SafeMaterialUtil.SetColor(_bodyRenderer.material, c);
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
