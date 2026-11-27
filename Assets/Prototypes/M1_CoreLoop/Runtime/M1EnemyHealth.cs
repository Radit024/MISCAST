using System;
using UnityEngine;

namespace Miscast.Prototypes.M1
{
    /// <summary>
    /// Shared health, Kitsunebi stack/burn tracker, and knockback receiver for enemies in Prototype M1.
    /// </summary>
    public class M1EnemyHealth : MonoBehaviour
    {
        private int _maxHp = 35;
        private int _currentHp = 35;
        private int _kitsunebiStacks;
        private float _kitsunebiDecayTimer;
        private float _burnRemainingSeconds;
        private float _burnDps;
        private float _burnDamageAccumulator;
        private bool _isFrontShielded;
        private float _arenaHalfExtent = 9.5f;

        public int MaxHp => _maxHp;
        public int CurrentHp => _currentHp;
        public bool IsDead => _currentHp <= 0;
        public int KitsunebiStacks => _kitsunebiStacks;
        public bool IsBurning => _burnRemainingSeconds > 0f;
        public bool IsFrontShielded => _isFrontShielded;

        public event Action<M1EnemyHealth, int, string> Damaged;
        public event Action<M1EnemyHealth> Died;
        public event Action<float> StaggerRequested;

        public void Initialize(int maxHp, float arenaHalfExtent, bool frontShielded = false)
        {
            _maxHp = Mathf.Max(1, maxHp);
            _currentHp = _maxHp;
            _arenaHalfExtent = arenaHalfExtent;
            _isFrontShielded = frontShielded;
            _kitsunebiStacks = 0;
            _kitsunebiDecayTimer = 0f;
            _burnRemainingSeconds = 0f;
            _burnDamageAccumulator = 0f;
        }

        private void Update()
        {
            if (IsDead)
            {
                return;
            }

            float dt = Time.deltaTime;
            if (_kitsunebiStacks > 0)
            {
                _kitsunebiDecayTimer -= dt;
                if (_kitsunebiDecayTimer <= 0f)
                {
                    _kitsunebiStacks = 0;
                }
            }

            if (_burnRemainingSeconds > 0f)
            {
                float step = Mathf.Min(dt, _burnRemainingSeconds);
                _burnRemainingSeconds -= step;
                _burnDamageAccumulator += _burnDps * step;
                int wholeBurn = Mathf.FloorToInt(_burnDamageAccumulator);
                if (wholeBurn >= 1)
                {
                    _burnDamageAccumulator -= wholeBurn;
                    ApplyDirectDamage(wholeBurn, "Bakar Kitsunebi", Vector3.zero, 0f, ignoreFrontShield: true, canStagger: false);
                }
            }
        }

        public int ApplyDirectDamage(
            int amount,
            string sourceLabel,
            Vector3 knockbackDirection,
            float knockbackDistance,
            bool ignoreFrontShield = false,
            bool canStagger = true)
        {
            if (IsDead || amount <= 0)
            {
                return 0;
            }

            int finalDamage = amount;
            bool hitFromFront = false;
            if (_isFrontShielded && !ignoreFrontShield && knockbackDirection.sqrMagnitude > 0.001f)
            {
                // Attack traveling in knockbackDirection hits the front if opposite to enemy's forward
                float facingDot = Vector3.Dot(transform.forward, -knockbackDirection.normalized);
                hitFromFront = facingDot > 0.35f;
                if (hitFromFront)
                {
                    finalDamage = Mathf.Max(1, Mathf.RoundToInt(amount * 0.4f));
                }
            }

            _currentHp = Mathf.Max(0, _currentHp - finalDamage);

            if (knockbackDistance > 0.001f && knockbackDirection.sqrMagnitude > 0.001f && !hitFromFront)
            {
                Vector3 flatDir = new Vector3(knockbackDirection.x, 0f, knockbackDirection.z).normalized;
                Vector3 targetPos = transform.position + flatDir * knockbackDistance;
                targetPos.x = Mathf.Clamp(targetPos.x, -_arenaHalfExtent, _arenaHalfExtent);
                targetPos.z = Mathf.Clamp(targetPos.z, -_arenaHalfExtent, _arenaHalfExtent);
                transform.position = targetPos;
            }

            if (canStagger && !hitFromFront && !_isFrontShielded)
            {
                StaggerRequested?.Invoke(0.22f);
            }

            Damaged?.Invoke(this, finalDamage, sourceLabel);

            if (_currentHp <= 0)
            {
                Died?.Invoke(this);
            }

            return finalDamage;
        }

        /// <summary>
        /// Implements Dual Stance Rule 3: each Kitsune hit adds 1 Kitsunebi stack;
        /// hitting a target already at max stacks ignites Kitsunebi burn and resets stacks.
        /// </summary>
        public bool ApplyKitsunebiHit(int stacksToAdd, M1TuningConfig config)
        {
            if (IsDead || stacksToAdd <= 0)
            {
                return false;
            }

            _kitsunebiDecayTimer = config.kitsunebiStackDecaySeconds;

            if (_kitsunebiStacks >= config.kitsunebiMaxStacks)
            {
                _kitsunebiStacks = 0;
                _burnDps = config.kitsunebiBurnDps;
                _burnRemainingSeconds = config.kitsunebiBurnDuration;
                ApplyDirectDamage(10, "Ledakan Kitsunebi", Vector3.zero, 0f, ignoreFrontShield: true, canStagger: true);
                return true;
            }

            _kitsunebiStacks = Mathf.Min(config.kitsunebiMaxStacks, _kitsunebiStacks + stacksToAdd);
            return false;
        }
    }
}
