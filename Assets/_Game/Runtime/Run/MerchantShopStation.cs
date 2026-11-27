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
            public bool Purchased;
        }

        private readonly List<PedestalSlot> _slots = new List<PedestalSlot>();
        private PlayerActor _player;
        private Func<int> _getCoins;
        private Action<int> _spendCoins;
        private Action _openRandomSpiritBoonDraft;

        public int SlotCount => _slots.Count;

        public void Initialize(
            IReadOnlyList<MerchantItemSO> catalog,
            PlayerActor player,
            Func<int> getCoins,
            Action<int> spendCoins,
            Action openRandomSpiritBoonDraft)
        {
            _player = player;
            _getCoins = getCoins;
            _spendCoins = spendCoins;
            _openRandomSpiritBoonDraft = openRandomSpiritBoonDraft;
            _slots.Clear();

            // Merchant NPC stall backdrop + glowing golden camera artifact
            GameObject tent = GameObject.CreatePrimitive(PrimitiveType.Cube);
            tent.name = "Merchant_TentBackdrop";
            tent.transform.SetParent(transform, false);
            tent.transform.localPosition = new Vector3(0f, 1.1f, 3.2f);
            tent.transform.localScale = new Vector3(4.8f, 2.2f, 1.6f);
            tent.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.55f, 0.18f, 0.22f));

            GameObject npc = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            npc.name = "NPC_PedagangKamera";
            SafeMaterialUtil.RemoveColliderSafe(npc);
            npc.transform.SetParent(transform, false);
            npc.transform.localPosition = new Vector3(0f, 0.95f, 1.8f);
            npc.transform.localScale = new Vector3(0.85f, 0.95f, 0.85f);
            npc.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.20f, 0.22f, 0.25f));

            GameObject camArtifact = GameObject.CreatePrimitive(PrimitiveType.Cube);
            camArtifact.name = "ArtefakKameraEmas";
            SafeMaterialUtil.RemoveColliderSafe(camArtifact);
            camArtifact.transform.SetParent(npc.transform, false);
            camArtifact.transform.localPosition = new Vector3(0f, 0.25f, 0.58f);
            camArtifact.transform.localScale = new Vector3(0.45f, 0.32f, 0.30f);
            camArtifact.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.95f, 0.76f, 0.20f));

            if (catalog == null) return;

            int count = Mathf.Min(3, catalog.Count);
            for (int i = 0; i < count; i++)
            {
                MerchantItemSO item = catalog[i];
                if (item == null) continue;

                float x = (i - 1) * 3.0f;
                GameObject ped = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                ped.name = $"ShopPedestal_{i + 1}_{item.itemId}";
                SafeMaterialUtil.RemoveColliderSafe(ped);
                ped.transform.SetParent(transform, false);
                ped.transform.localPosition = new Vector3(x, 0.35f, -0.5f);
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

                _slots.Add(new PedestalSlot
                {
                    Item = item,
                    PedestalTransform = ped.transform,
                    ItemVisual = floating,
                    Purchased = false
                });
            }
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
            _slots[slotIndex] = slot;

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
