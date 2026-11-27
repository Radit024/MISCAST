using UnityEngine;

namespace Miscast.Game
{
    public enum StanceId
    {
        Kitsune = 0,
        Koi = 1
    }

    [CreateAssetMenu(fileName = "CombatConfig", menuName = "MISCAST/Config/Combat Config")]
    public class CombatConfigSO : ScriptableObject
    {
        [Header("Player Combat")]
        public int playerMaxHp = 50;
        public float moveSpeed = 6.5f;
        public float dashDistance = 4.0f;
        public float dashDuration = 0.15f;
        public float dashIFrameDuration = 0.15f;
        public int baseDashCharges = 1;
        public float dashChargeCooldown = 0.35f;
        public int comboHit1Damage = 15;
        public int comboHit2Damage = 15;
        public int comboHit3Damage = 25;
        public float attackWindup = 0.07f;
        public float attackRecovery = 0.15f;
        public float comboWindow = 0.40f;
        public float attackInputBuffer = 0.15f;
        public float meleeRange = 2.6f;
        public float meleeArcDegrees = 135f;
        public float specialCooldown = 3.0f;
        public float postHitIFrameDuration = 0.50f;

        [Header("Dual Stance (Kitsune & Koi)")]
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
        public float koiProjectileReflectMultiplier = 2.0f;
        public float stanceBurstWindowAfterDash = 0.25f;
        public int stanceBurstDamage = 40;
        public float stanceBurstRadius = 3.0f;
        public float stanceBurstCooldown = 4.0f;
    }
}
