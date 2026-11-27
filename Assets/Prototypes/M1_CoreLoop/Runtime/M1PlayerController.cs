using System;
using UnityEngine;

namespace Miscast.Prototypes.M1
{
    /// <summary>
    /// Greybox M1 Player Controller implementing docs/features/player-combat & dual-stance.
    /// Supports both pre-baked Edit-Mode scene hierarchy and dynamic runtime creation for tests.
    /// </summary>
    public class M1PlayerController : MonoBehaviour
    {
        [SerializeField] private M1TuningConfig config = new M1TuningConfig();

        private M1InputReader _input;
        private Camera _mainCamera;
        private Renderer _bodyRenderer;
        private Renderer _sleeveAccentRenderer;
        private Renderer _weaponSlashRenderer;
        private Renderer _auraRingRenderer;

        // Calibrated non-pure RGB colors (Masterbook 4.2)
        public static readonly Color KitsuneBodyColor = new Color(0.78f, 0.20f, 0.16f);
        public static readonly Color KoiBodyColor = new Color(0.14f, 0.35f, 0.65f);
        public static readonly Color NavySleeveColor = new Color(0.14f, 0.20f, 0.34f);
        public static readonly Color SteelBladeColor = new Color(0.76f, 0.79f, 0.84f);
        public static readonly Color SlashGoldColor = new Color(0.95f, 0.72f, 0.25f);
        private static readonly Color DashFlashColor = new Color(0.92f, 0.90f, 0.84f);
        public static readonly Color ParryRingColor = new Color(0.08f, 0.78f, 0.80f, 0.65f);
        public static readonly Color KitsuneRingColor = new Color(0.90f, 0.45f, 0.12f, 0.55f);

        private int _currentHp;
        private float _bonusDamageMultiplier = 1f;
        private float _arenaHalfExtent = 9.5f;
        private Vector3 _facingDirection = Vector3.forward;

        private int _dashCharges;
        private float _dashRechargeTimer;
        private bool _isDashing;
        private float _dashTimer;
        private Vector3 _dashDirection;
        private float _dashIFrameTimer;
        private float _postDashStanceBurstWindowTimer;

        private int _comboStep;
        private bool _isAttacking;
        private bool _attackHitDelivered;
        private float _attackPhaseTimer;
        private float _comboResetTimer;
        private float _bufferedAttackTimer;

        private StanceType _currentStance = StanceType.Kitsune;
        private float _stanceSwitchCooldownTimer;
        private float _stanceBurstCooldownTimer;
        private float _specialCooldownTimer;
        private float _koiParryWindowTimer;
        private float _postHitIFrameTimer;
        private float _slashVisualTimer;
        private float _burstVisualTimer;

        public int RoomStanceSwitches { get; private set; }
        public int RunStanceSwitches { get; private set; }
        public int RunStanceBursts { get; private set; }
        public int RunParrySuccesses { get; private set; }

        public M1TuningConfig Config => config;
        public int CurrentHp => _currentHp;
        public int MaxHp => config.playerMaxHp;
        public bool IsDead => _currentHp <= 0;
        public StanceType CurrentStance => _currentStance;
        public bool IsDashing => _isDashing;
        public bool HasDashIFrames => _dashIFrameTimer > 0f;
        public bool IsParrying => _koiParryWindowTimer > 0f;
        public bool IsInvulnerable => _dashIFrameTimer > 0f || _postHitIFrameTimer > 0f;
        public int DashCharges => _dashCharges;
        public float DashCooldownRemaining => _dashRechargeTimer;
        public float SpecialCooldownRemaining => _specialCooldownTimer;
        public float StanceSwitchCooldownRemaining => _stanceSwitchCooldownTimer;
        public float StanceBurstCooldownRemaining => _stanceBurstCooldownTimer;
        public bool IsStanceBurstWindowOpen => _postDashStanceBurstWindowTimer > 0f && _stanceBurstCooldownTimer <= 0f;
        public int CurrentComboStep => _comboStep;
        public Vector3 FacingDirection => _facingDirection;
        public float BonusDamageMultiplier => _bonusDamageMultiplier;

        public event Action<int, int> HealthChanged;
        public event Action<StanceType, bool> StanceChanged;
        public event Action<float> ScreenShakeRequested;
        public event Action<string> CombatEventLogged;
        public event Action<string> PlayerDied;

        private void Awake()
        {
            _input = GetComponent<M1InputReader>();
            if (_input == null)
            {
                _input = gameObject.AddComponent<M1InputReader>();
            }

            EnsureVisualsBuilt(null);
            ResetForNewRun();
        }

        public void SetCameraReference(Camera cam)
        {
            _mainCamera = cam;
        }

        public void SetArenaHalfExtent(float halfExtent)
        {
            _arenaHalfExtent = Mathf.Max(3f, halfExtent);
        }

        public void ResetRoomTelemetry()
        {
            RoomStanceSwitches = 0;
        }

        public void ResetForNewRun()
        {
            _currentHp = config.playerMaxHp;
            _bonusDamageMultiplier = 1f;
            _currentStance = StanceType.Kitsune;
            _dashCharges = config.maxDashCharges;
            _dashRechargeTimer = 0f;
            _isDashing = false;
            _dashTimer = 0f;
            _dashIFrameTimer = 0f;
            _postDashStanceBurstWindowTimer = 0f;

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

            RoomStanceSwitches = 0;
            RunStanceSwitches = 0;
            RunStanceBursts = 0;
            RunParrySuccesses = 0;

            if (Application.isPlaying)
            {
                RefreshVisualState();
            }
            HealthChanged?.Invoke(_currentHp, config.playerMaxHp);
            StanceChanged?.Invoke(_currentStance, false);
        }

        public void HealPercentage(float pct)
        {
            if (IsDead) return;
            int healAmount = Mathf.Max(1, Mathf.RoundToInt(config.playerMaxHp * pct));
            _currentHp = Mathf.Min(config.playerMaxHp, _currentHp + healAmount);
            HealthChanged?.Invoke(_currentHp, config.playerMaxHp);
            CombatEventLogged?.Invoke($"Pulih +{healAmount} HP");
        }

        public void GrantBonusDamage(float extraMultiplier)
        {
            _bonusDamageMultiplier += extraMultiplier;
            CombatEventLogged?.Invoke($"Kontrak Roh: kerusakan +{Mathf.RoundToInt((_bonusDamageMultiplier - 1f) * 100f)}%");
        }

        private void Update()
        {
            if (IsDead)
            {
                return;
            }

            if (_mainCamera == null)
            {
                _mainCamera = Camera.main;
            }

            float dt = Time.deltaTime;

            TickTimers(dt);
            HandleStanceSwitchInput();
            HandleDashInput();

            if (_isDashing)
            {
                StepDash(dt);
            }
            else
            {
                HandleSpecialInput();
                HandleAttackInputAndCombo(dt);
                StepMovement(dt);
            }

            RefreshVisualState();
        }

        private void TickTimers(float dt)
        {
            if (_dashCharges < config.maxDashCharges)
            {
                _dashRechargeTimer -= dt;
                if (_dashRechargeTimer <= 0f)
                {
                    _dashCharges++;
                    _dashRechargeTimer = _dashCharges < config.maxDashCharges ? config.dashChargeCooldown : 0f;
                }
            }

            if (_dashIFrameTimer > 0f) _dashIFrameTimer = Mathf.Max(0f, _dashIFrameTimer - dt);
            if (_postDashStanceBurstWindowTimer > 0f) _postDashStanceBurstWindowTimer = Mathf.Max(0f, _postDashStanceBurstWindowTimer - dt);
            if (_stanceSwitchCooldownTimer > 0f) _stanceSwitchCooldownTimer = Mathf.Max(0f, _stanceSwitchCooldownTimer - dt);
            if (_stanceBurstCooldownTimer > 0f) _stanceBurstCooldownTimer = Mathf.Max(0f, _stanceBurstCooldownTimer - dt);
            if (_specialCooldownTimer > 0f) _specialCooldownTimer = Mathf.Max(0f, _specialCooldownTimer - dt);
            if (_koiParryWindowTimer > 0f) _koiParryWindowTimer = Mathf.Max(0f, _koiParryWindowTimer - dt);
            if (_postHitIFrameTimer > 0f) _postHitIFrameTimer = Mathf.Max(0f, _postHitIFrameTimer - dt);
            if (_slashVisualTimer > 0f) _slashVisualTimer = Mathf.Max(0f, _slashVisualTimer - dt);
            if (_burstVisualTimer > 0f) _burstVisualTimer = Mathf.Max(0f, _burstVisualTimer - dt);

            if (_bufferedAttackTimer > 0f)
            {
                _bufferedAttackTimer = Mathf.Max(0f, _bufferedAttackTimer - dt);
            }

            if (!_isAttacking && _comboStep > 0)
            {
                _comboResetTimer -= dt;
                if (_comboResetTimer <= 0f)
                {
                    _comboStep = 0;
                }
            }
        }

        private void HandleStanceSwitchInput()
        {
            if (!_input.SwitchStancePressedThisFrame || _stanceSwitchCooldownTimer > 0f)
            {
                return;
            }

            _currentStance = _currentStance == StanceType.Kitsune ? StanceType.Koi : StanceType.Kitsune;
            _stanceSwitchCooldownTimer = config.stanceSwitchCooldown;

            _isAttacking = false;
            _comboStep = 0;
            _comboResetTimer = 0f;
            _koiParryWindowTimer = 0f;

            RoomStanceSwitches++;
            RunStanceSwitches++;

            bool triggeredBurst = false;
            if (_postDashStanceBurstWindowTimer > 0f && _stanceBurstCooldownTimer <= 0f)
            {
                triggeredBurst = true;
                _postDashStanceBurstWindowTimer = 0f;
                _stanceBurstCooldownTimer = config.stanceBurstCooldown;
                ExecuteStanceBurst();
            }

            StanceChanged?.Invoke(_currentStance, triggeredBurst);
        }

        private void ExecuteStanceBurst()
        {
            RunStanceBursts++;
            _burstVisualTimer = 0.28f;
            ScreenShakeRequested?.Invoke(0.45f);

            int scaledDamage = Mathf.RoundToInt(config.stanceBurstDamage * _bonusDamageMultiplier);
            string burstName = _currentStance == StanceType.Kitsune ? "Ledakan Stance Kitsune" : "Ledakan Stance Koi";

            Collider[] hits = Physics.OverlapSphere(transform.position, config.stanceBurstRadius);
            int hitCount = 0;
            for (int i = 0; i < hits.Length; i++)
            {
                M1EnemyHealth enemy = hits[i].GetComponentInParent<M1EnemyHealth>();
                if (enemy == null || enemy.IsDead) continue;

                Vector3 away = enemy.transform.position - transform.position;
                away.y = 0f;
                if (away.sqrMagnitude < 0.001f) away = _facingDirection;

                float knockback = _currentStance == StanceType.Koi ? 2.5f : 0.6f;
                enemy.ApplyDirectDamage(scaledDamage, burstName, away.normalized, knockback, ignoreFrontShield: true, canStagger: true);
                if (_currentStance == StanceType.Kitsune)
                {
                    enemy.ApplyKitsunebiHit(2, config);
                }
                hitCount++;
            }

            CombatEventLogged?.Invoke($"{burstName} ({hitCount} musuh terkena)");
        }

        private void HandleDashInput()
        {
            if (!_input.DashPressedThisFrame || _isDashing || _dashCharges <= 0)
            {
                return;
            }

            if (_isAttacking && !_attackHitDelivered)
            {
                return;
            }

            _isAttacking = false;
            _koiParryWindowTimer = 0f;

            Vector3 moveWorld = M1InputReader.IsometricInputToWorld(_input.MoveInput, _mainCamera);
            _dashDirection = moveWorld.sqrMagnitude > 0.01f
                ? moveWorld.normalized
                : _input.ResolveAimDirection(transform.position, _mainCamera, _facingDirection);

            _facingDirection = _dashDirection;
            transform.forward = _facingDirection;

            _dashCharges--;
            if (_dashRechargeTimer <= 0f)
            {
                _dashRechargeTimer = config.dashChargeCooldown;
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

            _dashTimer -= dt;
            if (_dashTimer <= 0f)
            {
                _isDashing = false;
                _postDashStanceBurstWindowTimer = config.stanceBurstWindowAfterDash;
            }
        }

        private void HandleSpecialInput()
        {
            if (!_input.SpecialPressedThisFrame || _specialCooldownTimer > 0f)
            {
                return;
            }

            _specialCooldownTimer = config.specialCooldown;
            _isAttacking = false;
            _facingDirection = _input.ResolveAimDirection(transform.position, _mainCamera, _facingDirection);
            transform.forward = _facingDirection;

            if (_currentStance == StanceType.Koi)
            {
                _koiParryWindowTimer = config.koiParryWindow;
                CombatEventLogged?.Invoke("Tangkisan Air siap");
            }
            else
            {
                _slashVisualTimer = 0.20f;
                MoveClamped(_facingDirection * 1.4f);
                int dmg = Mathf.RoundToInt(config.kitsuneSpecialDamage * _bonusDamageMultiplier);
                DeliverArcAttack(dmg, config.meleeRange + 0.8f, 150f, applyKitsunebiStacks: 2, knockback: 0.5f, label: "Tebasan Api Kitsune");
                ScreenShakeRequested?.Invoke(0.22f);
            }
        }

        private void HandleAttackInputAndCombo(float dt)
        {
            if (_input.AttackPressedThisFrame)
            {
                _bufferedAttackTimer = config.attackInputBuffer;
            }

            if (!_isAttacking && _bufferedAttackTimer > 0f && _koiParryWindowTimer <= 0f)
            {
                _bufferedAttackTimer = 0f;
                StartNextComboHit();
            }

            if (!_isAttacking)
            {
                return;
            }

            _attackPhaseTimer -= dt;
            if (!_attackHitDelivered && _attackPhaseTimer <= 0f)
            {
                _attackHitDelivered = true;
                ExecuteComboHitDamage(_comboStep);

                float speedMult = _currentStance == StanceType.Kitsune ? config.kitsuneAttackSpeedMultiplier : 1f;
                _attackPhaseTimer = config.attackRecovery / speedMult;
            }
            else if (_attackHitDelivered && _attackPhaseTimer <= 0f)
            {
                _isAttacking = false;
                _comboResetTimer = _comboStep >= 3 ? 0f : config.comboWindow;
                if (_comboStep >= 3)
                {
                    _comboStep = 0;
                }
            }
        }

        private void StartNextComboHit()
        {
            _comboStep = (_comboStep % 3) + 1;
            _isAttacking = true;
            _attackHitDelivered = false;

            _facingDirection = _input.ResolveAimDirection(transform.position, _mainCamera, _facingDirection);
            transform.forward = _facingDirection;

            float speedMult = _currentStance == StanceType.Kitsune ? config.kitsuneAttackSpeedMultiplier : 1f;
            _attackPhaseTimer = config.attackWindup / speedMult;
        }

        private void ExecuteComboHitDamage(int step)
        {
            int baseDamage = step switch
            {
                1 => config.comboHit1Damage,
                2 => config.comboHit2Damage,
                _ => config.comboHit3Damage
            };

            int finalDamage = Mathf.RoundToInt(baseDamage * _bonusDamageMultiplier);
            int kitsunebiStacks = _currentStance == StanceType.Kitsune ? 1 : 0;
            float knockback = _currentStance == StanceType.Koi ? config.koiKnockbackDistance : 0.25f;
            _slashVisualTimer = 0.14f;

            int hits = DeliverArcAttack(
                finalDamage,
                config.meleeRange,
                config.meleeArcDegrees,
                kitsunebiStacks,
                knockback,
                $"Serangan Kombo {step}");

            if (hits > 0 && step == 3)
            {
                ScreenShakeRequested?.Invoke(0.25f);
            }
        }

        private int DeliverArcAttack(
            int damage,
            float range,
            float arcDegrees,
            int applyKitsunebiStacks,
            float knockback,
            string label)
        {
            float halfArcCos = Mathf.Cos(arcDegrees * 0.5f * Mathf.Deg2Rad);
            Collider[] colliders = Physics.OverlapSphere(transform.position, range);
            int hitCount = 0;

            for (int i = 0; i < colliders.Length; i++)
            {
                M1EnemyHealth enemy = colliders[i].GetComponentInParent<M1EnemyHealth>();
                if (enemy == null || enemy.IsDead) continue;

                Vector3 toEnemy = enemy.transform.position - transform.position;
                toEnemy.y = 0f;
                float dist = toEnemy.magnitude;
                if (dist > 0.35f)
                {
                    float dot = Vector3.Dot(_facingDirection, toEnemy / dist);
                    if (dot < halfArcCos) continue;
                }

                Vector3 pushDir = dist > 0.01f ? (toEnemy / dist) : _facingDirection;
                enemy.ApplyDirectDamage(damage, label, pushDir, knockback);
                if (applyKitsunebiStacks > 0)
                {
                    enemy.ApplyKitsunebiHit(applyKitsunebiStacks, config);
                }
                hitCount++;
            }

            return hitCount;
        }

        private void StepMovement(float dt)
        {
            if (_isAttacking && !_attackHitDelivered) return;

            Vector3 moveWorld = M1InputReader.IsometricInputToWorld(_input.MoveInput, _mainCamera);
            if (moveWorld.sqrMagnitude < 0.001f) return;

            float speedFactor = _isAttacking ? 0.45f : 1f;
            MoveClamped(moveWorld * (config.moveSpeed * speedFactor * dt));

            if (!_isAttacking)
            {
                _facingDirection = moveWorld.normalized;
                transform.forward = _facingDirection;
            }
        }

        private void MoveClamped(Vector3 delta)
        {
            Vector3 next = transform.position + new Vector3(delta.x, 0f, delta.z);
            next.x = Mathf.Clamp(next.x, -_arenaHalfExtent, _arenaHalfExtent);
            next.z = Mathf.Clamp(next.z, -_arenaHalfExtent, _arenaHalfExtent);
            transform.position = next;
        }

        public bool ReceiveIncomingAttack(
            int rawDamage,
            string attackerName,
            M1EnemyHealth sourceEnemy,
            out bool wasParried)
        {
            wasParried = false;
            if (IsDead || rawDamage <= 0) return false;

            if (_koiParryWindowTimer > 0f && _currentStance == StanceType.Koi)
            {
                wasParried = true;
                _koiParryWindowTimer = 0f;
                _postHitIFrameTimer = 0.25f;
                RunParrySuccesses++;
                ScreenShakeRequested?.Invoke(0.32f);

                if (sourceEnemy != null && !sourceEnemy.IsDead)
                {
                    Vector3 push = sourceEnemy.transform.position - transform.position;
                    push.y = 0f;
                    sourceEnemy.ApplyDirectDamage(20, "Balasan Tangkisan Koi", push.normalized, 2.5f, ignoreFrontShield: true, canStagger: true);
                }

                CombatEventLogged?.Invoke($"Tangkisan Koi berhasil terhadap {attackerName}");
                return false;
            }

            if (IsInvulnerable) return false;

            int finalDamage = _currentStance == StanceType.Koi
                ? Mathf.Max(1, Mathf.RoundToInt(rawDamage * config.koiDamageTakenMultiplier))
                : rawDamage;

            _currentHp = Mathf.Max(0, _currentHp - finalDamage);
            _postHitIFrameTimer = config.postHitIFrameDuration;
            ScreenShakeRequested?.Invoke(0.28f);
            HealthChanged?.Invoke(_currentHp, config.playerMaxHp);

            if (_currentHp <= 0)
            {
                PlayerDied?.Invoke(attackerName);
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
                col.radius = 0.42f;
                col.center = new Vector3(0f, 0.9f, 0f);
            }

            Transform existingBody = transform.Find("Visual_RaglanTorso");
            if (existingBody != null)
            {
                _bodyRenderer = existingBody.GetComponent<Renderer>();
                Transform sleeves = transform.Find("Visual_NavyRaglanSleevesAndFacing");
                if (sleeves != null) _sleeveAccentRenderer = sleeves.GetComponent<Renderer>();
                Transform slash = transform.Find("Visual_SlashArc");
                if (slash != null) _weaponSlashRenderer = slash.GetComponent<Renderer>();
                Transform aura = transform.Find("Visual_StanceAuraOrBurst");
                if (aura != null) _auraRingRenderer = aura.GetComponent<Renderer>();
                return;
            }

            Func<string, Color, Material> matFn = materialProvider ?? ((_, c) => CreateSafeMaterial(c));

            GameObject body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            body.name = "Visual_RaglanTorso";
            RemoveColliderSafe(body);
            body.transform.SetParent(transform, false);
            body.transform.localPosition = new Vector3(0f, 0.9f, 0f);
            body.transform.localScale = new Vector3(0.85f, 0.9f, 0.85f);
            _bodyRenderer = body.GetComponent<Renderer>();
            _bodyRenderer.sharedMaterial = matFn("Mat_PlayerMaroon", KitsuneBodyColor);

            GameObject shoulders = GameObject.CreatePrimitive(PrimitiveType.Cube);
            shoulders.name = "Visual_NavyRaglanSleevesAndFacing";
            RemoveColliderSafe(shoulders);
            shoulders.transform.SetParent(transform, false);
            shoulders.transform.localPosition = new Vector3(0f, 1.25f, 0.24f);
            shoulders.transform.localScale = new Vector3(0.95f, 0.28f, 0.55f);
            _sleeveAccentRenderer = shoulders.GetComponent<Renderer>();
            _sleeveAccentRenderer.sharedMaterial = matFn("Mat_PlayerNavy", NavySleeveColor);

            GameObject sword = GameObject.CreatePrimitive(PrimitiveType.Cube);
            sword.name = "Visual_KnightSword";
            RemoveColliderSafe(sword);
            sword.transform.SetParent(transform, false);
            sword.transform.localPosition = new Vector3(0.52f, 0.98f, 0.55f);
            sword.transform.localRotation = Quaternion.Euler(18f, -12f, 0f);
            sword.transform.localScale = new Vector3(0.08f, 0.12f, 1.35f);
            sword.GetComponent<Renderer>().sharedMaterial = matFn("Mat_SteelBlade", SteelBladeColor);

            GameObject slashArc = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            slashArc.name = "Visual_SlashArc";
            RemoveColliderSafe(slashArc);
            slashArc.transform.SetParent(transform, false);
            slashArc.transform.localPosition = new Vector3(0f, 0.85f, 1.15f);
            slashArc.transform.localScale = new Vector3(2.2f, 0.04f, 1.6f);
            _weaponSlashRenderer = slashArc.GetComponent<Renderer>();
            _weaponSlashRenderer.sharedMaterial = matFn("Mat_SlashGold", SlashGoldColor);
            slashArc.SetActive(false);

            GameObject auraRing = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            auraRing.name = "Visual_StanceAuraOrBurst";
            RemoveColliderSafe(auraRing);
            auraRing.transform.SetParent(transform, false);
            auraRing.transform.localPosition = new Vector3(0f, 0.06f, 0f);
            auraRing.transform.localScale = new Vector3(1.5f, 0.02f, 1.5f);
            _auraRingRenderer = auraRing.GetComponent<Renderer>();
            _auraRingRenderer.sharedMaterial = matFn("Mat_AuraKitsune", KitsuneRingColor);
        }

        private void RefreshVisualState()
        {
            if (!Application.isPlaying) return;

            if (_bodyRenderer != null)
            {
                Color baseCol = _currentStance == StanceType.Kitsune ? KitsuneBodyColor : KoiBodyColor;
                if (_isDashing)
                {
                    baseCol = DashFlashColor;
                }
                else if (_postHitIFrameTimer > 0f && Mathf.FloorToInt(_postHitIFrameTimer * 20f) % 2 == 0)
                {
                    baseCol = Color.Lerp(baseCol, Color.white, 0.55f);
                }

                ApplyMaterialColor(_bodyRenderer.material, baseCol);
            }

            if (_weaponSlashRenderer != null)
            {
                _weaponSlashRenderer.gameObject.SetActive(_slashVisualTimer > 0f);
                if (_slashVisualTimer > 0f)
                {
                    Color slashCol = _currentStance == StanceType.Kitsune
                        ? new Color(0.92f, 0.45f, 0.14f)
                        : new Color(0.20f, 0.72f, 0.88f);
                    ApplyMaterialColor(_weaponSlashRenderer.material, slashCol);
                }
            }

            if (_auraRingRenderer != null)
            {
                if (_burstVisualTimer > 0f)
                {
                    float d = config.stanceBurstRadius * 2f;
                    _auraRingRenderer.transform.localScale = new Vector3(d, 0.03f, d);
                    ApplyMaterialColor(_auraRingRenderer.material, _currentStance == StanceType.Kitsune ? KitsuneRingColor : ParryRingColor);
                }
                else if (_koiParryWindowTimer > 0f)
                {
                    _auraRingRenderer.transform.localScale = new Vector3(2.4f, 0.04f, 2.4f);
                    ApplyMaterialColor(_auraRingRenderer.material, ParryRingColor);
                }
                else
                {
                    float ringScale = IsStanceBurstWindowOpen ? 2.1f : 1.35f;
                    _auraRingRenderer.transform.localScale = new Vector3(ringScale, 0.02f, ringScale);
                    ApplyMaterialColor(_auraRingRenderer.material, _currentStance == StanceType.Kitsune ? KitsuneRingColor : new Color(0.18f, 0.50f, 0.85f, 0.5f));
                }
            }
        }

        public static void RemoveColliderSafe(GameObject go)
        {
            Collider c = go.GetComponent<Collider>();
            if (c == null) return;
            if (Application.isPlaying) Destroy(c);
            else DestroyImmediate(c);
        }

        public static Material CreateSafeMaterial(Color color)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) shader = Shader.Find("Sprites/Default");

            Material mat = new Material(shader);
            ApplyMaterialColor(mat, color);
            return mat;
        }

        public static void ApplyMaterialColor(Material mat, Color color)
        {
            if (mat == null) return;
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
        }
    }
}
