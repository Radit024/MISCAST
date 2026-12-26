using System;
using UnityEngine;

namespace Miscast.Game
{
    public class EnemyHealth : MonoBehaviour
    {
        public const string BurnSource = "Bakar Kitsunebi";

        private string _displayName = "Enemy";
        private int _maxHp = 35;
        private int _currentHp = 35;
        private int _coinReward = 6;
        private bool _frontShielded;
        private bool _isBossOrMidBoss;
        private float _arenaHalfExtent = 10.5f;

        private int _kitsunebiStacks;
        private float _kitsunebiDecayTimer;
        private float _burnRemainingSeconds;
        private float _burnDps;
        private float _burnAccumulator;

        public string DisplayName => _displayName;
        public int MaxHp => _maxHp;
        public int CurrentHp => _currentHp;
        public int CoinReward => _coinReward;
        public bool IsDead => _currentHp <= 0;
        public int KitsunebiStacks => _kitsunebiStacks;
        public bool IsBurning => _burnRemainingSeconds > 0f;
        public bool IsBossOrMidBoss => _isBossOrMidBoss;
        public float BodyRadius { get; private set; } = 0.5f;

        public event Action<EnemyHealth, int, string> Damaged;
        public event Action<EnemyHealth> Died;
        public event Action<float> StaggerRequested;

        public void InitializeFromDefinition(EnemyDefinitionSO def, float arenaHalfExtent)
        {
            _displayName = def != null ? def.displayName : "Enemy";
            _maxHp = def != null ? Mathf.Max(1, def.maxHp) : 35;
            _currentHp = _maxHp;
            _coinReward = def != null ? Mathf.Max(0, def.coinReward) : 6;
            _frontShielded = def != null && def.frontShielded;
            _isBossOrMidBoss = def != null && (def.role == EnemyRole.MidBoss || def.role == EnemyRole.BiomeBoss);
            _arenaHalfExtent = arenaHalfExtent;
            if (def != null) BodyRadius = Mathf.Max(def.bodyScale.x, def.bodyScale.z) * 0.5f;

            _kitsunebiStacks = 0;
            _kitsunebiDecayTimer = 0f;
            _burnRemainingSeconds = 0f;
            _burnAccumulator = 0f;
        }

        private void Update()
        {
            if (IsDead) return;
            float dt = Time.deltaTime;

            if (_kitsunebiStacks > 0)
            {
                _kitsunebiDecayTimer -= dt;
                if (_kitsunebiDecayTimer <= 0f) _kitsunebiStacks = 0;
            }

            if (_burnRemainingSeconds > 0f)
            {
                float step = Mathf.Min(dt, _burnRemainingSeconds);
                _burnRemainingSeconds -= step;
                _burnAccumulator += _burnDps * step;
                int whole = Mathf.FloorToInt(_burnAccumulator);
                if (whole >= 1)
                {
                    _burnAccumulator -= whole;
                    ApplyDamage(whole, BurnSource, Vector3.zero, 0f, ignoreFrontShield: true, canStagger: false);
                }
            }
        }

        public int ApplyDamage(
            int amount,
            string sourceLabel,
            Vector3 knockbackDir,
            float knockbackDist,
            bool ignoreFrontShield = false,
            bool canStagger = true)
        {
            if (IsDead || amount <= 0) return 0;

            int finalDamage = amount;
            bool blockedFront = false;
            if (_frontShielded && !ignoreFrontShield && knockbackDir.sqrMagnitude > 0.001f)
            {
                float dot = Vector3.Dot(transform.forward, -knockbackDir.normalized);
                blockedFront = dot > 0.35f;
                if (blockedFront)
                {
                    finalDamage = Mathf.Max(1, Mathf.RoundToInt(amount * 0.4f));
                }
            }

            _currentHp = Mathf.Max(0, _currentHp - finalDamage);

            if (knockbackDist > 0.001f && knockbackDir.sqrMagnitude > 0.001f && !blockedFront && !_isBossOrMidBoss)
            {
                Vector3 flat = new Vector3(knockbackDir.x, 0f, knockbackDir.z).normalized;
                transform.position = SolidObstacle.Move(transform.position, flat * knockbackDist, BodyRadius, _arenaHalfExtent);
            }

            // Bosses and front-shielded bruisers resist normal hit-stagger (enemies/design.md Rule 4)
            if (canStagger && !blockedFront && !_frontShielded && !_isBossOrMidBoss)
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

        public bool ApplyKitsunebiHit(int stacks, CombatConfigSO config)
        {
            if (IsDead || stacks <= 0 || config == null) return false;

            _kitsunebiDecayTimer = config.kitsunebiStackDecaySeconds;
            if (_kitsunebiStacks >= config.kitsunebiMaxStacks)
            {
                _kitsunebiStacks = 0;
                _burnDps = config.kitsunebiBurnDps;
                _burnRemainingSeconds = config.kitsunebiBurnDuration;
                ApplyDamage(12, "Ledakan Kitsunebi", Vector3.zero, 0f, ignoreFrontShield: true, canStagger: true);
                return true;
            }

            _kitsunebiStacks = Mathf.Min(config.kitsunebiMaxStacks, _kitsunebiStacks + stacks);
            return false;
        }
    }
}
