using UnityEngine;

namespace Miscast.Game
{
    public enum SpiritPatron
    {
        Karasu = 0,
        Raiju = 1,
        Komainu = 2
    }

    public enum BoonEffectKind
    {
        KarasuExtraDashCharge = 0,
        KarasuWindStep = 1,
        KarasuRazorFeathers = 2,
        RaijuChainClaw = 3,
        RaijuThunderRoar = 4,
        RaijuBoltWake = 5,
        KomainuGuardianFang = 6,
        KomainuSacredStep = 7,
        KomainuGateWard = 8
    }

    [CreateAssetMenu(fileName = "BoonDefinition", menuName = "MISCAST/Boons/Boon Definition")]
    public class BoonDefinitionSO : ScriptableObject
    {
        public string boonId = "karasu_extra_dash";
        public SpiritPatron patron = SpiritPatron.Karasu;
        public string displayName = "Sayap Ganda Tengu";
        [TextArea(2, 4)]
        public string description = "Menambah kapasitas maksimal Dash sebesar +1 charge.";
        public BoonEffectKind effectKind = BoonEffectKind.KarasuExtraDashCharge;
        public float primaryValue = 1f;
        public float secondaryValue = 0f;
    }
}
