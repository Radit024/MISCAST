using System;
using System.Collections.Generic;
using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Production Player Actor for M2 consuming CombatConfigSO, PlayerBoonLoadout, GameInputReader, and GameEventBusSO.
    /// </summary>
    [RequireComponent(typeof(GameInputReader))]
    [RequireComponent(typeof(PlayerBoonLoadout))]
    public class PlayerActor : MonoBehaviour
    {
        [SerializeField] private CombatConfigSO config;
        [SerializeField] private GameEventBusSO eventBus;
        [Tooltip("Painted ring under the hero. Empty: a plain disc.")]
        [SerializeField] private Material stanceRingMaterial;
        [Tooltip("Painted Stance Burst. Empty: a plain disc.")]
        [SerializeField] private Material stanceBurstMaterial;

        private GameInputReader _input;
        private PlayerBoonLoadout _boonLoadout;
        private Camera _mainCamera;

        private Renderer _bodyRenderer;
        private Renderer _weaponSlashRenderer;
        private Renderer _auraRingRenderer;
        private Renderer _wardRingRenderer;
        private StanceRing _stanceRing;
        private IHeroVisual _heroVisual;

        public static readonly Color KitsuneBodyColor = new Color(0.78f, 0.20f, 0.16f);
        public static readonly Color KoiBodyColor = new Color(0.14f, 0.35f, 0.65f);
        public static readonly Color NavySleeveColor = new Color(0.14f, 0.20f, 0.34f);
        public static readonly Color SteelBladeColor = new Color(0.76f, 0.79f, 0.84f);
        public static readonly Color SlashGoldColor = new Color(0.95f, 0.72f, 0.25f);
        public static readonly Color ParryRingColor = new Color(0.08f, 0.78f, 0.80f, 0.65f);
        public static readonly Color KitsuneRingColor = new Color(0.90f, 0.45f, 0.12f, 0.55f);
        public static readonly Color WardGoldColor = new Color(0.95f, 0.80f, 0.24f, 0.70f);
        private const float BodyRadius = 0.42f;
        private static readonly Color DashFlashColor = new Color(0.92f, 0.90f, 0.84f);

        private int _currentHp;
        private int _currentWardLayers;
        private float _bonusDamageMultiplier = 1f;
        private float _arenaHalfExtent = 10.5f;
        private Vector3 _facingDirection = Vector3.forward;
        private bool _inputLockedForOverlay;

        private int _dashCharges;
        private float _dashRechargeTimer;
        private bool _isDashing;
        private float _dashTimer;
        private Vector3 _dashDirection;
        private float _dashIFrameTimer;
        private float _postDashBurstWindowTimer;
        private readonly HashSet<EnemyHealth> _dashStruckEnemies = new HashSet<EnemyHealth>();

        private int _comboStep;
        private bool _isAttacking;
        private bool _attackHitDelivered;
        private float _attackPhaseTimer;
        private float _comboResetTimer;
        private float _bufferedAttackTimer;

        private StanceId _currentStance = StanceId.Kitsune;
        private float _stanceSwitchCooldownTimer;
        private float _stanceBurstCooldownTimer;
        private float _specialCooldownTimer;
        private float _koiParryWindowTimer;
        private float _postHitIFrameTimer;
        private float _slashVisualTimer;
        private float _burstVisualTimer;

        public int RunStanceSwitches { get; private set; }
        public int RunStanceBursts { get; private set; }
        public int RunParrySuccesses { get; private set; }

        public CombatConfigSO Config => config;
        public GameEventBusSO EventBus => eventBus;
        public PlayerBoonLoadout BoonLoadout => _boonLoadout;
        public GameInputReader Input => _input;

        public int CurrentHp => _currentHp;
        public int MaxHp => config != null ? config.playerMaxHp : 50;
        public int CurrentWardLayers => _currentWardLayers;
        public bool IsDead => _currentHp <= 0;
        public StanceId CurrentStance => _currentStance;
        public bool IsDashing => _isDashing;
        public bool HasDashIFrames => _dashIFrameTimer > 0f;
        public bool IsParrying => _koiParryWindowTimer > 0f;
        public bool IsInvulnerable => _dashIFrameTimer > 0f || _postHitIFrameTimer > 0f;
        public int DashCharges => _dashCharges;
        public int MaxDashCharges => (config != null ? config.baseDashCharges : 1) + (_boonLoadout != null ? _boonLoadout.ExtraDashCharges : 0);
        public float DashCooldownRemaining => _dashRechargeTimer;
        public float SpecialCooldownRemaining => _specialCooldownTimer;
        public float StanceBurstCooldownRemaining => _stanceBurstCooldownTimer;
        public bool IsStanceBurstWindowOpen => _postDashBurstWindowTimer > 0f && _stanceBurstCooldownTimer <= 0f;
        public float EffectiveBurstRadius => (config != null ? config.stanceBurstRadius : 3f) + (_boonLoadout != null ? _boonLoadout.BonusStanceBurstRadius : 0f);
        public float BonusDamageMultiplier => _bonusDamageMultiplier;
        public bool IsInputLockedForOverlay => _inputLockedForOverlay;

        private void Awake()
        {
            _input = GetComponent<GameInputReader>();
            _boonLoadout = GetComponent<PlayerBoonLoadout>();
            if (config == null)
            {
                config = ScriptableObject.CreateInstance<CombatConfigSO>();
            }

            EnsureVisualsBuilt(null);
            ResetForNewRun();
        }

        public void ConfigureReferences(CombatConfigSO cfg, GameEventBusSO bus, Camera cam)
        {
            if (cfg != null) config = cfg;
            if (bus != null) eventBus = bus;
            if (cam != null) _mainCamera = cam;
        }

        public void SetStanceRingMaterial(Material sheet) => stanceRingMaterial = sheet;
        public void SetStanceBurstMaterial(Material sheet) => stanceBurstMaterial = sheet;
        public void SetArenaHalfExtent(float halfExtent) => _arenaHalfExtent = Mathf.Max(4f, halfExtent);
        public void SetOverlayLock(bool locked) => _inputLockedForOverlay = locked;

        public void ResetForNewRun()
        {
            if (_boonLoadout == null) _boonLoadout = GetComponent<PlayerBoonLoadout>();
            if (_boonLoadout != null) _boonLoadout.ClearForNewRun();

            _currentHp = MaxHp;
            _currentWardLayers = 0;
            _bonusDamageMultiplier = 1f;
            _currentStance = StanceId.Kitsune;
            _dashCharges = MaxDashCharges;
            _dashRechargeTimer = 0f;
            _isDashing = false;
            _dashTimer = 0f;
            _dashIFrameTimer = 0f;
            _postDashBurstWindowTimer = 0f;
            _dashStruckEnemies.Clear();

            _comboStep = 0;
            _isAttacking = false;
            _attackHitDelivered = false;
            _attackPhaseTimer = 0f;
            _comboResetTimer = 0f;
            _bufferedAttackTimer = 0f;

            _stanceSwitchCooldownTimer = 0f;
            _stanceBurstCooldownTimer = 0f;
            _specialCooldownTimer = 0f;
            _koiParryWindowTimer = 0f;
            _postHitIFrameTimer = 0f;
            _inputLockedForOverlay = false;

            RunStanceSwitches = 0;
            RunStanceBursts = 0;
            RunParrySuccesses = 0;

            if (Application.isPlaying) RefreshVisuals();
            NotifyHealthAndWard();
            eventBus?.PlayerStanceChanged?.Invoke(_currentStance, false);
        }

        public void OnBoonGranted(BoonDefinitionSO boon)
        {
            if (_boonLoadout == null || !_boonLoadout.AddBoon(boon)) return;

            if (boon.effectKind == BoonEffectKind.KarasuExtraDashCharge)
            {
                _dashCharges = Mathf.Min(MaxDashCharges, _dashCharges + 1);
            }
            else if (boon.effectKind == BoonEffectKind.KomainuGateWard)
            {
                RefreshRoomWard();
            }

            eventBus?.BoonAcquired?.Invoke(boon);
            LogNotice($"Kontrak {boon.patron}: {boon.displayName} aktif");
        }

        public void RefreshRoomWard()
        {
            if (_boonLoadout == null) return;
            _currentWardLayers = _boonLoadout.GateWardLayersPerRoom;
            NotifyHealthAndWard();
            if (Application.isPlaying) RefreshVisuals();
        }

        public bool HealFraction(float fraction)
        {
            if (IsDead || _currentHp >= MaxHp) return false;
            int amount = Mathf.Max(1, Mathf.RoundToInt(MaxHp * fraction));
            _currentHp = Mathf.Min(MaxHp, _currentHp + amount);
            NotifyHealthAndWard();
            LogNotice($"Pulih +{amount} HP");
            return true;
        }

        public void AddFlatHpAndCoinsCompensation(int healHp)
        {
            if (IsDead) return;
            _currentHp = Mathf.Min(MaxHp, _currentHp + Mathf.Max(0, healHp));
            NotifyHealthAndWard();
        }

        public void GrantDamageMultiplier(float bonusFraction, string sourceLabel)
        {
            _bonusDamageMultiplier += bonusFraction;
            LogNotice($"{sourceLabel}: kerusakan +{Mathf.RoundToInt((_bonusDamageMultiplier - 1f) * 100f)}%");
        }

        public void LogNotice(string msg)
        {
            eventBus?.CombatNoticeLogged?.Invoke(msg);
        }

        private void NotifyHealthAndWard()
        {
            eventBus?.PlayerHealthOrWardChanged?.Invoke(_currentHp, MaxHp, _currentWardLayers);
        }

        private void Update()
        {
            if (IsDead || _inputLockedForOverlay)
            {
                return;
            }

            if (_mainCamera == null) _mainCamera = Camera.main;
            float dt = Time.deltaTime;

            TickTimers(dt);
            HandleStanceSwitch();
            HandleDash();

            if (_isDashing)
            {
                StepDash(dt);
            }
            else
            {
                HandleSpecial();
                HandleComboAttack(dt);
                StepMovement(dt);
            }

            RefreshVisuals();
        }

        private void TickTimers(float dt)
        {
            int maxCharges = MaxDashCharges;
            if (_dashCharges < maxCharges)
            {
                _dashRechargeTimer -= dt;
                if (_dashRechargeTimer <= 0f)
                {
                    _dashCharges++;
                    float cd = config.dashChargeCooldown * (_boonLoadout != null ? _boonLoadout.DashCooldownMultiplier : 1f);
                    _dashRechargeTimer = _dashCharges < maxCharges ? cd : 0f;
                }
            }

            if (_dashIFrameTimer > 0f) _dashIFrameTimer = Mathf.Max(0f, _dashIFrameTimer - dt);
            if (_postDashBurstWindowTimer > 0f) _postDashBurstWindowTimer = Mathf.Max(0f, _postDashBurstWindowTimer - dt);
            if (_stanceSwitchCooldownTimer > 0f) _stanceSwitchCooldownTimer = Mathf.Max(0f, _stanceSwitchCooldownTimer - dt);
            if (_stanceBurstCooldownTimer > 0f) _stanceBurstCooldownTimer = Mathf.Max(0f, _stanceBurstCooldownTimer - dt);
            if (_specialCooldownTimer > 0f) _specialCooldownTimer = Mathf.Max(0f, _specialCooldownTimer - dt);
            if (_koiParryWindowTimer > 0f) _koiParryWindowTimer = Mathf.Max(0f, _koiParryWindowTimer - dt);
            if (_postHitIFrameTimer > 0f) _postHitIFrameTimer = Mathf.Max(0f, _postHitIFrameTimer - dt);
            if (_slashVisualTimer > 0f) _slashVisualTimer = Mathf.Max(0f, _slashVisualTimer - dt);
            if (_burstVisualTimer > 0f) _burstVisualTimer = Mathf.Max(0f, _burstVisualTimer - dt);
            if (_bufferedAttackTimer > 0f) _bufferedAttackTimer = Mathf.Max(0f, _bufferedAttackTimer - dt);

            if (!_isAttacking && _comboStep > 0)
            {
                _comboResetTimer -= dt;
                if (_comboResetTimer <= 0f) _comboStep = 0;
            }
        }

        private void HandleStanceSwitch()
        {
            if (!_input.SwitchStancePressedThisFrame || _stanceSwitchCooldownTimer > 0f) return;

            _currentStance = _currentStance == StanceId.Kitsune ? StanceId.Koi : StanceId.Kitsune;
            _stanceSwitchCooldownTimer = config.stanceSwitchCooldown;
            _isAttacking = false;
            _comboStep = 0;
            _comboResetTimer = 0f;
            _koiParryWindowTimer = 0f;
            RunStanceSwitches++;

            bool burst = false;
            if (_postDashBurstWindowTimer > 0f && _stanceBurstCooldownTimer <= 0f)
            {
                burst = true;
                _postDashBurstWindowTimer = 0f;
                _stanceBurstCooldownTimer = config.stanceBurstCooldown;
                ExecuteStanceBurst();
            }

            eventBus?.PlayerStanceChanged?.Invoke(_currentStance, burst);
        }

        private void ExecuteStanceBurst()
        {
            RunStanceBursts++;
            if (stanceBurstMaterial != null) StanceBurstFx.Spawn(transform.position, EffectiveBurstRadius, _currentStance, stanceBurstMaterial);
            else _burstVisualTimer = 0.28f;
            eventBus?.ScreenShakeRequested?.Invoke(0.45f);

            int baseBurst = config.stanceBurstDamage + (_boonLoadout != null ? _boonLoadout.BonusStanceBurstDamage : 0);
            int damage = Mathf.RoundToInt(baseBurst * _bonusDamageMultiplier);
            float radius = EffectiveBurstRadius;
            string burstLabel = _currentStance == StanceId.Kitsune ? "Ledakan Stance Kitsune" : "Ledakan Stance Koi";

            Collider[] hits = Physics.OverlapSphere(transform.position, radius);
            int count = 0;
            for (int i = 0; i < hits.Length; i++)
            {
                EnemyHealth enemy = hits[i].GetComponentInParent<EnemyHealth>();
                if (enemy == null || enemy.IsDead) continue;

                Vector3 away = enemy.transform.position - transform.position;
                away.y = 0f;
                if (away.sqrMagnitude < 0.001f) away = _facingDirection;

                float kb = _currentStance == StanceId.Koi ? 2.6f : 0.6f;
                enemy.ApplyDamage(damage, burstLabel, away.normalized, kb, ignoreFrontShield: true, canStagger: true);
                if (_currentStance == StanceId.Kitsune)
                {
                    enemy.ApplyKitsunebiHit(2, config);
                }
                count++;
            }

            LogNotice($"{burstLabel} ({count} target)");
        }

        private void HandleDash()
        {
            if (!_input.DashPressedThisFrame || _isDashing || _dashCharges <= 0) return;
            if (_isAttacking && !_attackHitDelivered) return;

            _isAttacking = false;
            _koiParryWindowTimer = 0f;
            _dashStruckEnemies.Clear();

            Vector3 moveWorld = GameInputReader.IsometricInputToWorld(_input.MoveInput, _mainCamera);
            _dashDirection = moveWorld.sqrMagnitude > 0.01f
                ? moveWorld.normalized
                : _input.ResolveAimDirection(transform.position, _mainCamera, _facingDirection);

            _facingDirection = _dashDirection;
            transform.forward = _facingDirection;

            _dashCharges--;
            if (_dashRechargeTimer <= 0f)
            {
                _dashRechargeTimer = config.dashChargeCooldown * (_boonLoadout != null ? _boonLoadout.DashCooldownMultiplier : 1f);
            }

            _isDashing = true;
            _dashTimer = config.dashDuration;
            _dashIFrameTimer = config.dashIFrameDuration;
        }

        private void StepDash(float dt)
        {
            float stepTime = Mathf.Min(dt, _dashTimer);
            float dashSpeed = config.dashDistance / Mathf.Max(0.01f, config.dashDuration);
            MoveClamped(_dashDirection * (dashSpeed * stepTime));

            // Karasu Boon: Bulu Silet (slash enemies along dash path)
            if (_boonLoadout != null && _boonLoadout.DashSlashDamage > 0)
            {
                int slashDmg = Mathf.RoundToInt(_boonLoadout.DashSlashDamage * _bonusDamageMultiplier);
                Collider[] hits = Physics.OverlapSphere(transform.position, 1.35f);
                for (int i = 0; i < hits.Length; i++)
                {
                    EnemyHealth eh = hits[i].GetComponentInParent<EnemyHealth>();
                    if (eh != null && !eh.IsDead && _dashStruckEnemies.Add(eh))
                    {
                        eh.ApplyDamage(slashDmg, "Bulu Silet Karasu", _dashDirection, 0.4f, ignoreFrontShield: true, canStagger: false);
                    }
                }
            }

            _dashTimer -= dt;
            if (_dashTimer <= 0f)
            {
                _isDashing = false;
                _postDashBurstWindowTimer = config.stanceBurstWindowAfterDash;
            }
        }

        private void HandleSpecial()
        {
            if (!_input.SpecialPressedThisFrame || _specialCooldownTimer > 0f) return;

            _specialCooldownTimer = config.specialCooldown;
            _isAttacking = false;
            _facingDirection = _input.ResolveAimDirection(transform.position, _mainCamera, _facingDirection);
            transform.forward = _facingDirection;

            if (_currentStance == StanceId.Koi)
            {
                _koiParryWindowTimer = config.koiParryWindow;
                LogNotice("Tangkisan Air siap");
            }
            else
            {
                _slashVisualTimer = 0.20f;
                _heroVisual?.TriggerSlash(0f, config.attackRecovery, config.meleeRange + 0.8f, 150f);
                MoveClamped(_facingDirection * 1.4f);
                int dmg = Mathf.RoundToInt(config.kitsuneSpecialDamage * _bonusDamageMultiplier);
                DeliverArcAttack(dmg, config.meleeRange + 0.8f, 150f, applyKitsunebiStacks: 2, knockback: 0.5f, triggerChainLightning: false, label: "Tebasan Api Kitsune");
                eventBus?.ScreenShakeRequested?.Invoke(0.22f);
            }

            // Raiju Boon: Jejak Halilintar (strike nearest enemy on Special)
            if (_boonLoadout != null && _boonLoadout.SpecialLightningStrikeDamage > 0)
            {
                TriggerNearestLightningBolt(Mathf.RoundToInt(_boonLoadout.SpecialLightningStrikeDamage * _bonusDamageMultiplier));
            }
        }

        private void TriggerNearestLightningBolt(int boltDamage)
        {
            Collider[] nearby = Physics.OverlapSphere(transform.position, 9.5f);
            EnemyHealth nearest = null;
            float bestDistSq = float.MaxValue;

            for (int i = 0; i < nearby.Length; i++)
            {
                EnemyHealth eh = nearby[i].GetComponentInParent<EnemyHealth>();
                if (eh == null || eh.IsDead) continue;
                float dSq = (eh.transform.position - transform.position).sqrMagnitude;
                if (dSq < bestDistSq)
                {
                    bestDistSq = dSq;
                    nearest = eh;
                }
            }

            if (nearest != null)
            {
                nearest.ApplyDamage(boltDamage, "Jejak Halilintar Raiju", Vector3.zero, 0f, ignoreFrontShield: true, canStagger: true);
                LogNotice($"Halilintar Raiju menyambar {nearest.DisplayName}");
            }
        }

        private void HandleComboAttack(float dt)
        {
            if (_input.AttackPressedThisFrame)
            {
                _bufferedAttackTimer = config.attackInputBuffer;
            }

            if (!_isAttacking && _bufferedAttackTimer > 0f && _koiParryWindowTimer <= 0f)
            {
                _bufferedAttackTimer = 0f;
                _comboStep = (_comboStep % 3) + 1;
                _isAttacking = true;
                _attackHitDelivered = false;
                _facingDirection = _input.ResolveAimDirection(transform.position, _mainCamera, _facingDirection);
                transform.forward = _facingDirection;

                float speedMult = _currentStance == StanceId.Kitsune ? config.kitsuneAttackSpeedMultiplier : 1f;
                _attackPhaseTimer = config.attackWindup / speedMult;
                _heroVisual?.TriggerSlash(_attackPhaseTimer, config.attackRecovery / speedMult, config.meleeRange, config.meleeArcDegrees);
            }

            if (!_isAttacking) return;

            _attackPhaseTimer -= dt;
            if (!_attackHitDelivered && _attackPhaseTimer <= 0f)
            {
                _attackHitDelivered = true;
                ExecuteComboHit(_comboStep);

                float speedMult = _currentStance == StanceId.Kitsune ? config.kitsuneAttackSpeedMultiplier : 1f;
                _attackPhaseTimer = config.attackRecovery / speedMult;
            }
            else if (_attackHitDelivered && _attackPhaseTimer <= 0f)
            {
                _isAttacking = false;
                _comboResetTimer = _comboStep >= 3 ? 0f : config.comboWindow;
                if (_comboStep >= 3) _comboStep = 0;
            }
        }

        private void ExecuteComboHit(int step)
        {
            int raw = step switch
            {
                1 => config.comboHit1Damage,
                2 => config.comboHit2Damage,
                _ => config.comboHit3Damage
            };

            int finalDamage = Mathf.RoundToInt(raw * _bonusDamageMultiplier);
            int kitsunebiStacks = _currentStance == StanceId.Kitsune ? 1 : 0;
            float knockback = _currentStance == StanceId.Koi ? config.koiKnockbackDistance : 0.25f;
            _slashVisualTimer = 0.14f;

            // Komainu Boon (D-011): Taring Penjaga passively deflects projectiles in front at 100% damage
            if (_boonLoadout != null && _boonLoadout.HasAttackProjectileDeflect)
            {
                DeflectProjectilesInFrontArc();
            }

            int hits = DeliverArcAttack(
                finalDamage,
                config.meleeRange,
                config.meleeArcDegrees,
                kitsunebiStacks,
                knockback,
                triggerChainLightning: true,
                label: $"Serangan Kombo {step}");

            if (hits > 0 && step == 3)
            {
                eventBus?.ScreenShakeRequested?.Invoke(0.25f);
            }
        }

        private void DeflectProjectilesInFrontArc()
        {
            float halfArcCos = Mathf.Cos(config.meleeArcDegrees * 0.5f * Mathf.Deg2Rad);
            Collider[] cols = Physics.OverlapSphere(transform.position, config.meleeRange + 0.4f);
            for (int i = 0; i < cols.Length; i++)
            {
                CombatProjectile proj = cols[i].GetComponentInParent<CombatProjectile>();
                if (proj == null || proj.IsReflected) continue;

                Vector3 toProj = proj.transform.position - transform.position;
                toProj.y = 0f;
                if (toProj.sqrMagnitude > 0.05f && Vector3.Dot(_facingDirection, toProj.normalized) < halfArcCos)
                {
                    continue;
                }

                proj.Reflect(1.0f, CombatProjectile.Look.KomainuReflected);
                LogNotice("Taring Penjaga Komainu memantulkan proyektil");
            }
        }

        private int DeliverArcAttack(
            int damage,
            float range,
            float arcDegrees,
            int applyKitsunebiStacks,
            float knockback,
            bool triggerChainLightning,
            string label)
        {
            float halfArcCos = Mathf.Cos(arcDegrees * 0.5f * Mathf.Deg2Rad);
            Collider[] colliders = Physics.OverlapSphere(transform.position, range);
            var struckThisSwing = new HashSet<EnemyHealth>();
            EnemyHealth firstStruck = null;

            for (int i = 0; i < colliders.Length; i++)
            {
                EnemyHealth enemy = colliders[i].GetComponentInParent<EnemyHealth>();
                if (enemy == null || enemy.IsDead || !struckThisSwing.Add(enemy)) continue;

                Vector3 toEnemy = enemy.transform.position - transform.position;
                toEnemy.y = 0f;
                float dist = toEnemy.magnitude;
                if (dist > 0.35f && Vector3.Dot(_facingDirection, toEnemy / dist) < halfArcCos)
                {
                    struckThisSwing.Remove(enemy);
                    continue;
                }

                Vector3 pushDir = dist > 0.01f ? (toEnemy / dist) : _facingDirection;
                enemy.ApplyDamage(damage, label, pushDir, knockback);
                if (applyKitsunebiStacks > 0)
                {
                    enemy.ApplyKitsunebiHit(applyKitsunebiStacks, config);
                }

                if (firstStruck == null) firstStruck = enemy;
            }

            // Raiju Boon: Cakar Kilat (chain lightning to up to N nearby enemies)
            if (triggerChainLightning && firstStruck != null && _boonLoadout != null && _boonLoadout.ChainLightningDamage > 0)
            {
                ApplyChainLightning(firstStruck, struckThisSwing);
            }

            return struckThisSwing.Count;
        }

        private void ApplyChainLightning(EnemyHealth origin, HashSet<EnemyHealth> exclude)
        {
            int chainDmg = Mathf.RoundToInt(_boonLoadout.ChainLightningDamage * _bonusDamageMultiplier);
            int maxBounces = _boonLoadout.ChainLightningTargets;
            int bounced = 0;

            Collider[] candidates = Physics.OverlapSphere(origin.transform.position, 6.5f);
            for (int i = 0; i < candidates.Length && bounced < maxBounces; i++)
            {
                EnemyHealth other = candidates[i].GetComponentInParent<EnemyHealth>();
                if (other == null || other.IsDead || other == origin || exclude.Contains(other)) continue;

                exclude.Add(other);
                other.ApplyDamage(chainDmg, "Cakar Kilat Raiju", Vector3.zero, 0f, ignoreFrontShield: true, canStagger: false);
                bounced++;
            }
        }

        private void StepMovement(float dt)
        {
            if (_isAttacking && !_attackHitDelivered) return;

            Vector3 moveWorld = GameInputReader.IsometricInputToWorld(_input.MoveInput, _mainCamera);
            if (moveWorld.sqrMagnitude < 0.001f) return;

            float boonMoveMult = _boonLoadout != null ? _boonLoadout.MoveSpeedMultiplier : 1f;
            float attackSlow = _isAttacking ? 0.45f : 1f;
            MoveClamped(moveWorld * (config.moveSpeed * boonMoveMult * attackSlow * dt));

            if (!_isAttacking)
            {
                _facingDirection = moveWorld.normalized;
                transform.forward = _facingDirection;
            }
        }

        private void MoveClamped(Vector3 delta)
        {
            transform.position = SolidObstacle.Move(transform.position, delta, BodyRadius, _arenaHalfExtent);
        }

        public bool ReceiveIncomingAttack(
            int rawDamage,
            string attackerName,
            EnemyHealth sourceEnemy,
            out bool wasParried)
        {
            wasParried = false;
            if (IsDead || rawDamage <= 0) return false;
            // Leftover projectiles and spore pools must not hurt a player who is locked in a menu
            if (_inputLockedForOverlay) return false;

            // Priority 1: Koi Active Parry (200% projectile reflect + stagger counter)
            if (_koiParryWindowTimer > 0f && _currentStance == StanceId.Koi)
            {
                wasParried = true;
                _koiParryWindowTimer = 0f;
                _postHitIFrameTimer = 0.25f;
                RunParrySuccesses++;
                eventBus?.ScreenShakeRequested?.Invoke(0.32f);

                if (sourceEnemy != null && !sourceEnemy.IsDead)
                {
                    Vector3 push = sourceEnemy.transform.position - transform.position;
                    push.y = 0f;
                    sourceEnemy.ApplyDamage(22, "Balasan Tangkisan Koi", push.normalized, 2.4f, ignoreFrontShield: true, canStagger: true);
                }

                LogNotice($"Tangkisan Koi menahan {attackerName}");
                return false;
            }

            if (IsInvulnerable) return false;

            // Priority 2: Komainu Perisai Gerbang (absorbs 1 full hit per room in any stance)
            if (_currentWardLayers > 0)
            {
                _currentWardLayers--;
                _postHitIFrameTimer = 0.35f;
                NotifyHealthAndWard();
                LogNotice($"Perisai Gerbang Komainu menahan serangan {attackerName}");
                return true;
            }

            int finalDamage = _currentStance == StanceId.Koi
                ? Mathf.Max(1, Mathf.RoundToInt(rawDamage * config.koiDamageTakenMultiplier))
                : rawDamage;

            _currentHp = Mathf.Max(0, _currentHp - finalDamage);
            _postHitIFrameTimer = config.postHitIFrameDuration;
            eventBus?.ScreenShakeRequested?.Invoke(0.28f);
            NotifyHealthAndWard();

            if (_currentHp <= 0)
            {
                eventBus?.PlayerDied?.Invoke(attackerName);
            }

            return true;
        }

        public void EnsureVisualsBuilt(Func<string, Color, Material> materialProvider)
        {
            CapsuleCollider col = GetComponent<CapsuleCollider>();
            if (col == null)
            {
                col = gameObject.AddComponent<CapsuleCollider>();
                col.height = 1.8f;
                col.radius = BodyRadius;
                col.center = new Vector3(0f, 0.9f, 0f);
            }

            Transform existingHero = transform.Find("Visual_HeroSprite");
            if (existingHero == null) existingHero = transform.Find("Visual_Hero3D");
            Transform existingBody = transform.Find("Visual_RaglanTorso");
            if (existingHero != null || existingBody != null)
            {
                _heroVisual = existingHero != null ? existingHero.GetComponent<IHeroVisual>() : null;
                _bodyRenderer = existingBody != null ? existingBody.GetComponent<Renderer>() : null;
                _weaponSlashRenderer = transform.Find("Visual_SlashArc")?.GetComponent<Renderer>();
                _auraRingRenderer = transform.Find("Visual_StanceAuraOrBurst")?.GetComponent<Renderer>();
                _wardRingRenderer = transform.Find("Visual_KomainuWardRing")?.GetComponent<Renderer>();

                if (_weaponSlashRenderer != null && _auraRingRenderer != null && _wardRingRenderer != null)
                {
                    return;
                }
            }

            Func<string, Color, Material> matFn = materialProvider ?? ((_, c) => SafeMaterialUtil.CreateRuntimeMaterial(c));

            if (existingHero == null && existingBody == null)
            {
                GameObject body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                body.name = "Visual_RaglanTorso";
                SafeMaterialUtil.RemoveColliderSafe(body);
                body.transform.SetParent(transform, false);
                body.transform.localPosition = new Vector3(0f, 0.9f, 0f);
                body.transform.localScale = new Vector3(0.85f, 0.9f, 0.85f);
                _bodyRenderer = body.GetComponent<Renderer>();
                _bodyRenderer.sharedMaterial = matFn("M2_PlayerMaroon", KitsuneBodyColor);

                GameObject shoulders = GameObject.CreatePrimitive(PrimitiveType.Cube);
                shoulders.name = "Visual_NavyRaglanSleeves";
                SafeMaterialUtil.RemoveColliderSafe(shoulders);
                shoulders.transform.SetParent(transform, false);
                shoulders.transform.localPosition = new Vector3(0f, 1.25f, 0.24f);
                shoulders.transform.localScale = new Vector3(0.95f, 0.28f, 0.55f);
                shoulders.GetComponent<Renderer>().sharedMaterial = matFn("M2_PlayerNavy", NavySleeveColor);

                GameObject sword = GameObject.CreatePrimitive(PrimitiveType.Cube);
                sword.name = "Visual_KnightSword";
                SafeMaterialUtil.RemoveColliderSafe(sword);
                sword.transform.SetParent(transform, false);
                sword.transform.localPosition = new Vector3(0.52f, 0.98f, 0.55f);
                sword.transform.localRotation = Quaternion.Euler(18f, -12f, 0f);
                sword.transform.localScale = new Vector3(0.08f, 0.12f, 1.35f);
                sword.GetComponent<Renderer>().sharedMaterial = matFn("M2_SteelBlade", SteelBladeColor);
            }

            GameObject slashArc = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            slashArc.name = "Visual_SlashArc";
            SafeMaterialUtil.RemoveColliderSafe(slashArc);
            slashArc.transform.SetParent(transform, false);
            slashArc.transform.localPosition = new Vector3(0f, 0.85f, 1.15f);
            slashArc.transform.localScale = new Vector3(2.2f, 0.04f, 1.6f);
            _weaponSlashRenderer = slashArc.GetComponent<Renderer>();
            _weaponSlashRenderer.sharedMaterial = matFn("M2_SlashGold", SlashGoldColor);
            slashArc.SetActive(false);

            GameObject auraRing = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            auraRing.name = "Visual_StanceAuraOrBurst";
            SafeMaterialUtil.RemoveColliderSafe(auraRing);
            auraRing.transform.SetParent(transform, false);
            auraRing.transform.localPosition = new Vector3(0f, 0.06f, 0f);
            auraRing.transform.localScale = new Vector3(1.5f, 0.02f, 1.5f);
            _auraRingRenderer = auraRing.GetComponent<Renderer>();
            _auraRingRenderer.sharedMaterial = matFn("M2_AuraKitsune", KitsuneRingColor);

            GameObject wardRing = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            wardRing.name = "Visual_KomainuWardRing";
            SafeMaterialUtil.RemoveColliderSafe(wardRing);
            wardRing.transform.SetParent(transform, false);
            wardRing.transform.localPosition = new Vector3(0f, 0.95f, 0f);
            wardRing.transform.localScale = new Vector3(1.65f, 0.03f, 1.65f);
            _wardRingRenderer = wardRing.GetComponent<Renderer>();
            _wardRingRenderer.sharedMaterial = matFn("M2_WardGold", WardGoldColor);
            wardRing.SetActive(false);
        }

        private void RefreshVisuals()
        {
            if (!Application.isPlaying) return;

            bool blinkIFrame = _postHitIFrameTimer > 0f && Mathf.FloorToInt(_postHitIFrameTimer * 20f) % 2 == 0;
            if (_heroVisual != null)
            {
                _heroVisual.SyncVisualState(_currentStance, _isDashing, blinkIFrame);
            }
            else if (_bodyRenderer != null)
            {
                Color c = _currentStance == StanceId.Kitsune ? KitsuneBodyColor : KoiBodyColor;
                if (_isDashing) c = DashFlashColor;
                else if (blinkIFrame)
                {
                    c = Color.Lerp(c, Color.white, 0.55f);
                }
                SafeMaterialUtil.SetColor(_bodyRenderer.material, c);
            }

            if (_weaponSlashRenderer != null)
            {
                _weaponSlashRenderer.gameObject.SetActive(_slashVisualTimer > 0f && (_heroVisual == null || !_heroVisual.DrawsSlash));
            }

            if (_wardRingRenderer != null)
            {
                _wardRingRenderer.gameObject.SetActive(_currentWardLayers > 0);
            }

            RefreshStanceRing();
            if (_auraRingRenderer != null && _auraRingRenderer.enabled)
            {
                if (_burstVisualTimer > 0f)
                {
                    float d = EffectiveBurstRadius * 2f;
                    _auraRingRenderer.transform.localScale = new Vector3(d, 0.03f, d);
                    SafeMaterialUtil.SetColor(_auraRingRenderer.material, _currentStance == StanceId.Kitsune ? KitsuneRingColor : ParryRingColor);
                }
                else if (_koiParryWindowTimer > 0f)
                {
                    _auraRingRenderer.transform.localScale = new Vector3(2.4f, 0.04f, 2.4f);
                    SafeMaterialUtil.SetColor(_auraRingRenderer.material, ParryRingColor);
                }
                else
                {
                    float s = IsStanceBurstWindowOpen ? 2.1f : 1.35f;
                    _auraRingRenderer.transform.localScale = new Vector3(s, 0.02f, s);
                    SafeMaterialUtil.SetColor(_auraRingRenderer.material, _currentStance == StanceId.Kitsune ? KitsuneRingColor : new Color(0.18f, 0.50f, 0.85f, 0.5f));
                }
            }
        }

        private void RefreshStanceRing()
        {
            if (stanceRingMaterial == null) return;
            if (_stanceRing == null) _stanceRing = StanceRing.Create(transform, stanceRingMaterial);

            // Only runs without a painted burst, which falls back to the plain disc
            bool bursting = _burstVisualTimer > 0f;
            if (_auraRingRenderer != null) _auraRingRenderer.enabled = bursting;

            if (bursting) _stanceRing.Hide();
            else if (IsParrying) _stanceRing.Show(StanceRing.Look.Parry, StanceRing.ParryDiameter);
            else _stanceRing.Show(
                _currentStance == StanceId.Kitsune ? StanceRing.Look.Kitsune : StanceRing.Look.Koi,
                IsStanceBurstWindowOpen ? StanceRing.BurstReadyDiameter : StanceRing.RestDiameter);
        }
    }
}
