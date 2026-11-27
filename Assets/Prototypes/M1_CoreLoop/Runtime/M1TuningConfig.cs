using System;
using UnityEngine;

namespace Miscast.Prototypes.M1
{
    public enum StanceType
    {
        Kitsune = 0,
        Koi = 1
    }

    public enum EnemyArchetype
    {
        RootcrawlerSwarm = 0,
        SporeSpitterZoner = 1,
        BlightedSentinelElite = 2
    }

    [Serializable]
    public class M1TuningConfig
    {
        [Header("Player Combat (docs/features/player-combat/design.md)")]
        public int playerMaxHp = 50;
        public float moveSpeed = 6.5f;
        public float dashDistance = 4.0f;
        public float dashDuration = 0.15f;
        public float dashIFrameDuration = 0.15f;
        public int maxDashCharges = 1;
        public float dashChargeCooldown = 0.35f;
        public int comboHit1Damage = 15;
        public int comboHit2Damage = 15;
        public int comboHit3Damage = 25;
        public float attackWindup = 0.07f;
        public float attackRecovery = 0.15f;
        public float comboWindow = 0.40f;
        public float attackInputBuffer = 0.15f;
        public float meleeRange = 2.5f;
        public float meleeArcDegrees = 135f;
        public float specialCooldown = 3.0f;
        public float postHitIFrameDuration = 0.50f;

        [Header("Dual Stance (docs/features/dual-stance/design.md)")]
        public float stanceSwitchCooldown = 0.50f;
        public float kitsuneAttackSpeedMultiplier = 1.25f;
        public int kitsunebiMaxStacks = 3;
        public float kitsunebiStackDecaySeconds = 3.0f;
        public float kitsunebiBurnDps = 5.0f;
        public float kitsunebiBurnDuration = 3.0f;
        public int kitsuneSpecialDamage = 28;
        public float koiDamageTakenMultiplier = 0.75f;
        public float koiKnockbackDistance = 2.0f;
        public float koiParryWindow = 0.20f;
        public float koiProjectileReflectDamageMultiplier = 2.0f;
        public float stanceBurstWindowAfterDash = 0.25f;
        public int stanceBurstDamage = 40;
        public float stanceBurstRadius = 3.0f;
        public float stanceBurstCooldown = 4.0f;

        [Header("Run & Enemies (docs/features/run-structure & enemies)")]
        public int roomsPerRun = 5;
        public float roomOneSafeGraceSeconds = 2.0f;
        public float healDoorPercent = 0.30f;
        public float enemyReactionDelay = 0.30f;
        public float meleeTelegraphSeconds = 0.45f;
        public float projectileTelegraphSeconds = 0.60f;
        public float heavyTelegraphSeconds = 0.85f;
    }
}
