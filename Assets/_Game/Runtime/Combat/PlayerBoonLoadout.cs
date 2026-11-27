using System.Collections.Generic;
using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Tracks active Spirit Contract Boons for the current run and computes derived combat modifiers.
    /// Cleared on death or run completion per docs/features/spirit-contracts/design.md Rule 5.
    /// </summary>
    public class PlayerBoonLoadout : MonoBehaviour
    {
        private readonly List<BoonDefinitionSO> _activeBoons = new List<BoonDefinitionSO>();
        private readonly HashSet<string> _ownedBoonIds = new HashSet<string>();

        public IReadOnlyList<BoonDefinitionSO> ActiveBoons => _activeBoons;

        public int ExtraDashCharges { get; private set; }
        public float MoveSpeedMultiplier { get; private set; } = 1f;
        public float DashCooldownMultiplier { get; private set; } = 1f;
        public int DashSlashDamage { get; private set; }
        public int ChainLightningDamage { get; private set; }
        public int ChainLightningTargets { get; private set; }
        public int BonusStanceBurstDamage { get; private set; }
        public float BonusStanceBurstRadius { get; private set; }
        public int SpecialLightningStrikeDamage { get; private set; }
        public bool HasAttackProjectileDeflect { get; private set; }
        public bool HasDashProjectileDeflect { get; private set; }
        public int GateWardLayersPerRoom { get; private set; }

        public void ClearForNewRun()
        {
            _activeBoons.Clear();
            _ownedBoonIds.Clear();
            RecomputeModifiers();
        }

        public bool HasBoon(BoonDefinitionSO boon)
        {
            return boon != null && _ownedBoonIds.Contains(boon.boonId);
        }

        public bool HasBoonEffect(BoonEffectKind kind)
        {
            for (int i = 0; i < _activeBoons.Count; i++)
            {
                if (_activeBoons[i] != null && _activeBoons[i].effectKind == kind)
                {
                    return true;
                }
            }
            return false;
        }

        public bool AddBoon(BoonDefinitionSO boon)
        {
            if (boon == null || _ownedBoonIds.Contains(boon.boonId))
            {
                return false;
            }

            _activeBoons.Add(boon);
            _ownedBoonIds.Add(boon.boonId);
            RecomputeModifiers();
            return true;
        }

        private void RecomputeModifiers()
        {
            ExtraDashCharges = 0;
            MoveSpeedMultiplier = 1f;
            DashCooldownMultiplier = 1f;
            DashSlashDamage = 0;
            ChainLightningDamage = 0;
            ChainLightningTargets = 0;
            BonusStanceBurstDamage = 0;
            BonusStanceBurstRadius = 0f;
            SpecialLightningStrikeDamage = 0;
            HasAttackProjectileDeflect = false;
            HasDashProjectileDeflect = false;
            GateWardLayersPerRoom = 0;

            for (int i = 0; i < _activeBoons.Count; i++)
            {
                BoonDefinitionSO b = _activeBoons[i];
                if (b == null) continue;

                switch (b.effectKind)
                {
                    case BoonEffectKind.KarasuExtraDashCharge:
                        ExtraDashCharges += Mathf.Max(1, Mathf.RoundToInt(b.primaryValue));
                        break;

                    case BoonEffectKind.KarasuWindStep:
                        MoveSpeedMultiplier += b.primaryValue > 0f ? b.primaryValue : 0.20f;
                        float cdCut = b.secondaryValue > 0f ? b.secondaryValue : 0.25f;
                        DashCooldownMultiplier *= Mathf.Clamp(1f - cdCut, 0.35f, 1f);
                        break;

                    case BoonEffectKind.KarasuRazorFeathers:
                        DashSlashDamage += Mathf.Max(1, Mathf.RoundToInt(b.primaryValue));
                        break;

                    case BoonEffectKind.RaijuChainClaw:
                        ChainLightningDamage += Mathf.Max(1, Mathf.RoundToInt(b.primaryValue));
                        ChainLightningTargets = Mathf.Max(ChainLightningTargets, Mathf.Max(1, Mathf.RoundToInt(b.secondaryValue > 0f ? b.secondaryValue : 2f)));
                        break;

                    case BoonEffectKind.RaijuThunderRoar:
                        BonusStanceBurstDamage += Mathf.Max(1, Mathf.RoundToInt(b.primaryValue));
                        BonusStanceBurstRadius += b.secondaryValue > 0f ? b.secondaryValue : 1.0f;
                        break;

                    case BoonEffectKind.RaijuBoltWake:
                        SpecialLightningStrikeDamage += Mathf.Max(1, Mathf.RoundToInt(b.primaryValue));
                        break;

                    case BoonEffectKind.KomainuGuardianFang:
                        HasAttackProjectileDeflect = true;
                        break;

                    case BoonEffectKind.KomainuSacredStep:
                        HasDashProjectileDeflect = true;
                        break;

                    case BoonEffectKind.KomainuGateWard:
                        GateWardLayersPerRoom = Mathf.Max(GateWardLayersPerRoom, Mathf.Max(1, Mathf.RoundToInt(b.primaryValue)));
                        break;
                }
            }
        }
    }
}
