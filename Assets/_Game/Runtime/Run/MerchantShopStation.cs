using System;
using System.Collections.Generic;
using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Interactive Merchant stall for Room 9 (selfie-taker friend's traveling shop before Boss Titania).
    /// Implements docs/features/merchant/design.md Rules 1..4 & Edge Cases.
    /// </summary>
    public class MerchantShopStation : MonoBehaviour
    {
        private struct PedestalSlot
        {
            public MerchantItemSO Item;
            public Transform PedestalTransform;
            public GameObject ItemVisual;
            public PropSprite Table;
            public bool Purchased;
        }

        private const float TableZ = -0.5f;
        private static readonly Vector3 CartPosition = new Vector3(0f, 0f, 3.2f);
        private static readonly Vector2 CartFootprint = new Vector2(2.6f, 1.1f);
        private static readonly Vector2 TableFootprint = new Vector2(1f, 1f);

        private readonly List<PedestalSlot> _slots = new List<PedestalSlot>();
        private PlayerActor _player;
        private Func<int> _getCoins;
        private Action<int> _spendCoins;
        private Action _openRandomSpiritBoonDraft;
        private NpcSpriteAnimator _merchant;

        public int SlotCount => _slots.Count;

        public void Initialize(
            IReadOnlyList<MerchantItemSO> catalog,
            PlayerActor player,
            Func<int> getCoins,
            Action<int> spendCoins,
            Action openRandomSpiritBoonDraft,
            GameObject merchantSpritePrefab = null,
            GameObject cartPrefab = null)
        {
            _player = player;
            _getCoins = getCoins;
            _spendCoins = spendCoins;
            _openRandomSpiritBoonDraft = openRandomSpiritBoonDraft;
            _slots.Clear();

            CreateCart(cartPrefab);
            CreateMerchant(merchantSpritePrefab);

            if (catalog == null) return;

            int count = Mathf.Min(3, catalog.Count);
            for (int i = 0; i < count; i++)
            {
                MerchantItemSO item = catalog[i];
                if (item == null) continue;

                float x = (i - 1) * 3.0f;
                PedestalSlot slot = item.tablePrefab != null ? CreateTable(item, i, x) : CreatePedestal(item, i, x);
                _slots.Add(slot);
            }
        }

        private PropSprite CreateSolidProp(string propName, GameObject prefab, Vector3 localPosition, Vector2 footprint)
        {
            var prop = new GameObject(propName);
            prop.transform.SetParent(transform, false);
            prop.transform.localPosition = localPosition;

            var solid = new GameObject("Footprint");             // SolidObstacle reads its size from the scale
            solid.transform.SetParent(prop.transform, false);
            solid.transform.localScale = new Vector3(footprint.x, 1f, footprint.y);
            solid.AddComponent<SolidObstacle>();

            return Instantiate(prefab, prop.transform).GetComponent<PropSprite>();
        }

        private void CreateCart(GameObject cartPrefab)
        {
            if (cartPrefab != null)
            {
                CreateSolidProp("Merchant_Cart", cartPrefab, CartPosition, CartFootprint);
                return;
            }

            GameObject tent = GameObject.CreatePrimitive(PrimitiveType.Cube);
            tent.name = "Merchant_TentBackdrop";
            tent.transform.SetParent(transform, false);
            tent.transform.localPosition = new Vector3(0f, 1.1f, 3.2f);
            tent.transform.localScale = new Vector3(4.8f, 2.2f, 1.6f);
            tent.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.55f, 0.18f, 0.22f));
        }

        private PedestalSlot CreateTable(MerchantItemSO item, int index, float localX)
        {
            PropSprite table = CreateSolidProp(
                $"ShopTable_{index + 1}_{item.itemId}", item.tablePrefab, new Vector3(localX, 0f, TableZ), TableFootprint);
            table.SetState(0);
            return new PedestalSlot { Item = item, PedestalTransform = table.transform.parent, Table = table };
        }

        private PedestalSlot CreatePedestal(MerchantItemSO item, int index, float localX)
        {
            GameObject ped = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            ped.name = $"ShopPedestal_{index + 1}_{item.itemId}";
            SafeMaterialUtil.RemoveColliderSafe(ped);
            ped.transform.SetParent(transform, false);
            ped.transform.localPosition = new Vector3(localX, 0.35f, TableZ);
            ped.transform.localScale = new Vector3(1.3f, 0.35f, 1.3f);
            ped.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.28f, 0.30f, 0.35f));

            Color itemCol = item.itemKind switch
            {
                MerchantItemKind.WarmCampCoffeeHeal => new Color(0.22f, 0.78f, 0.34f),
                MerchantItemKind.SpiritContractScroll => new Color(0.24f, 0.72f, 0.92f),
                _ => new Color(0.92f, 0.56f, 0.16f)
            };

            GameObject floating = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floating.name = "ItemDisplay";
            SafeMaterialUtil.RemoveColliderSafe(floating);
            floating.transform.SetParent(ped.transform, false);
            floating.transform.localPosition = new Vector3(0f, 1.8f, 0f);
            floating.transform.localScale = new Vector3(0.45f, 0.9f, 0.45f);
            floating.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(itemCol);

            return new PedestalSlot { Item = item, PedestalTransform = ped.transform, ItemVisual = floating };
        }

        private void CreateMerchant(GameObject spritePrefab)
        {
            GameObject npc;
            if (spritePrefab != null)
            {
                npc = new GameObject("NPC_PedagangKamera");
                npc.transform.SetParent(transform, false);
                npc.transform.localPosition = new Vector3(0f, 0f, 1.6f);
                npc.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
                _merchant = Instantiate(spritePrefab, npc.transform).GetComponent<NpcSpriteAnimator>();
                _merchant.LookAt(_player != null ? _player.transform : null);
                _merchant.Greet();
                return;
            }

            // Without sprite sheets a plain capsule stands in
            npc = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            npc.name = "NPC_PedagangKamera";
            SafeMaterialUtil.RemoveColliderSafe(npc);
            npc.transform.SetParent(transform, false);
            npc.transform.localPosition = new Vector3(0f, 0.95f, 1.8f);
            npc.transform.localScale = new Vector3(0.85f, 0.95f, 0.85f);
            npc.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.20f, 0.22f, 0.25f));
        }

        private void Update()
        {
            if (_player == null || _player.IsDead || _player.IsInputLockedForOverlay) return;

            // Support quick slot keys 1/2/3 OR pressing E near a pedestal
            int quickKey = _player.Input.ChoiceSlotPressedThisFrame;
            if (quickKey >= 1 && quickKey <= _slots.Count)
            {
                TryPurchaseSlot(quickKey - 1);
                return;
            }

            if (_player.Input.InteractPressedThisFrame)
            {
                int nearest = FindNearestUnpurchasedSlot(2.4f);
                if (nearest >= 0)
                {
                    TryPurchaseSlot(nearest);
                }
            }
        }

        private int FindNearestUnpurchasedSlot(float maxDistance)
        {
            int best = -1;
            float bestDist = maxDistance;
            for (int i = 0; i < _slots.Count; i++)
            {
                if (_slots[i].Purchased || _slots[i].PedestalTransform == null) continue;
                float d = Vector3.Distance(_player.transform.position, _slots[i].PedestalTransform.position);
                if (d <= bestDist)
                {
                    bestDist = d;
                    best = i;
                }
            }
            return best;
        }

        public bool TryPurchaseSlot(int slotIndex)
        {
            if (slotIndex < 0 || slotIndex >= _slots.Count) return false;
            PedestalSlot slot = _slots[slotIndex];
            if (slot.Purchased || slot.Item == null)
            {
                _player.LogNotice("Barang di meja ini sudah terjual");
                return false;
            }

            int currentCoins = _getCoins != null ? _getCoins() : 0;
            if (currentCoins < slot.Item.coinCost)
            {
                int shortBy = slot.Item.coinCost - currentCoins;
                _player.LogNotice($"Koin Gaib kurang {shortBy} untuk membeli {slot.Item.displayName}");
                return false;
            }

            // Merchant Edge Case #1: do not waste coins on coffee if HP is already full
            if (slot.Item.itemKind == MerchantItemKind.WarmCampCoffeeHeal && _player.CurrentHp >= _player.MaxHp)
            {
                _player.LogNotice("HP sudah penuh, Kopi Hangat tidak perlu dibeli");
                return false;
            }

            _spendCoins?.Invoke(slot.Item.coinCost);
            slot.Purchased = true;
            if (slot.ItemVisual != null) slot.ItemVisual.SetActive(false);
            if (slot.Table != null) slot.Table.SetState(1);
            _slots[slotIndex] = slot;
            if (_merchant != null) _merchant.Greet();

            switch (slot.Item.itemKind)
            {
                case MerchantItemKind.WarmCampCoffeeHeal:
                    _player.HealFraction(slot.Item.effectValue > 0f ? slot.Item.effectValue : 0.40f);
                    break;

                case MerchantItemKind.SpiritContractScroll:
                    _openRandomSpiritBoonDraft?.Invoke();
                    break;

                case MerchantItemKind.FlashWhetstoneDamage:
                    _player.GrantDamageMultiplier(slot.Item.effectValue > 0f ? slot.Item.effectValue : 0.20f, slot.Item.displayName);
                    break;
            }

            return true;
        }

        public string BuildShopSummaryLine()
        {
            var parts = new List<string>(_slots.Count);
            for (int i = 0; i < _slots.Count; i++)
            {
                var s = _slots[i];
                if (s.Item == null) continue;
                parts.Add(s.Purchased
                    ? $"[{i + 1}] {s.Item.displayName} (Terjual)"
                    : $"[{i + 1}] {s.Item.displayName} ({s.Item.coinCost} Koin)");
            }
            return string.Join("   ·   ", parts);
        }
    }
}
