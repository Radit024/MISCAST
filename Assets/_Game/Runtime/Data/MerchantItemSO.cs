using UnityEngine;

namespace Miscast.Game
{
    public enum MerchantItemKind
    {
        WarmCampCoffeeHeal = 0,
        SpiritContractScroll = 1,
        FlashWhetstoneDamage = 2
    }

    [CreateAssetMenu(fileName = "MerchantItem", menuName = "MISCAST/Shop/Merchant Item")]
    public class MerchantItemSO : ScriptableObject
    {
        public string itemId = "shop_warm_coffee";
        public string displayName = "Kopi Hangat Kemah";
        [TextArea(2, 3)]
        public string description = "Memulihkan 40% HP maksimal secara instan.";
        public MerchantItemKind itemKind = MerchantItemKind.WarmCampCoffeeHeal;
        public int coinCost = 40;
        public float effectValue = 0.40f;
        [Tooltip("Display table with states stocked and sold out. Empty: a plain pedestal stands in.")]
        public GameObject tablePrefab;
    }
}
