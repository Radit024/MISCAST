using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.UI;

namespace Miscast.Game
{
    /// <summary>
    /// Production M2 uGUI Controller: HUD, Boss Health Bar, 1-of-3 Spirit Contract Boon Selector, Merchant Shop readout, and Run Summary.
    /// Strict compliance with Masterbook dark tokens (#121212/#1E1E1E/#2E2E2E), 6px geometric status dots (no pastel badge pills),
    /// and concise Indonesian microcopy with zero em-dashes.
    /// </summary>
    public class M2GameUiController : MonoBehaviour
    {
        [SerializeField] private GameEventBusSO eventBus;

        private PlayerActor _player;
        private BiomeRunDirector _director;

        private static readonly Color CardSurface = new Color32(30, 30, 30, 236);       // #1E1E1E (1dp)
        private static readonly Color ElevatedSurface = new Color32(46, 46, 46, 248);   // #2E2E2E (8dp)
        private static readonly Color ButtonFillSurface = new Color32(56, 62, 74, 255);
        private static readonly Color HairlineBorder = new Color32(68, 74, 88, 255);
        private static readonly Color PrimaryInk = new Color32(224, 224, 224, 255);     // #E0E0E0
        private static readonly Color SecondaryInk = new Color32(160, 160, 160, 255);   // #A0A0A0
        private static readonly Color KitsuneSemantic = new Color32(224, 92, 74, 255);
        private static readonly Color KoiSemantic = new Color32(90, 168, 236, 255);
        private static readonly Color SafeSemantic = new Color32(55, 202, 80, 255);
        private static readonly Color WarningSemantic = new Color32(255, 184, 30, 255);
        private static readonly Color HpTrackColor = new Color32(48, 52, 60, 255);
        private static readonly Color HpFillColor = new Color32(208, 62, 54, 255);
        private static readonly Color BossFillColor = new Color32(182, 54, 76, 255);

        private Font _uiFont;
        private Image _hpFill;
        private Text _hpAndWardText;
        private Image _stanceDot;
        private Text _stanceText;
        private Text _cooldownsText;
        private Text _boonListText;
        private Text _noticeText;

        private GameObject _bossBarCard;
        private Text _bossNameText;
        private Image _bossHpFill;

        private Image _roomDot;
        private Text _roomHeaderText;
        private Text _economyAndSeedText;
        private Text _bottomHintText;

        private GameObject _boonModalCard;
        private Text _boonModalTitle;
        private readonly Button[] _boonOptionButtons = new Button[3];
        private readonly Text[] _boonOptionTitles = new Text[3];
        private readonly Text[] _boonOptionDescs = new Text[3];

        private GameObject _summaryModalCard;
        private Text _summaryTitleText;
        private Text _summaryBodyText;

        private string _latestNotice = "Siap di Kemah Dasar Abyss";

        private void Start()
        {
            if (_player == null) _player = FindAnyObjectByType<PlayerActor>();
            if (_director == null) _director = FindAnyObjectByType<BiomeRunDirector>();
            Bind(_player, _director, eventBus);
        }

        public void Bind(PlayerActor player, BiomeRunDirector director, GameEventBusSO bus)
        {
            Unsubscribe();
            _player = player;
            _director = director;
            if (bus != null) eventBus = bus;

            EnsureUiBuilt();
            WireBoonButtonClicks();

            if (eventBus != null && Application.isPlaying)
            {
                eventBus.PlayerHealthOrWardChanged += OnHealthOrWardChanged;
                eventBus.PlayerStanceChanged += OnStanceChanged;
                eventBus.BoonAcquired += OnBoonAcquired;
                eventBus.BoonDraftOpened += OnBoonDraftOpened;
                eventBus.BoonDraftClosed += OnBoonDraftClosed;
                eventBus.BossHealthChanged += OnBossHealthChanged;
                eventBus.BossEncounterEnded += OnBossEncounterEnded;
                eventBus.CombatNoticeLogged += OnCombatNotice;
                eventBus.RunStateChanged += RefreshRunPanels;
            }

            if (_player != null)
            {
                OnHealthOrWardChanged(_player.CurrentHp, _player.MaxHp, _player.CurrentWardLayers);
                OnStanceChanged(_player.CurrentStance, false);
                RefreshBoonList();
            }
            RefreshRunPanels();
        }

        private void OnDestroy()
        {
            Unsubscribe();
        }

        private void Unsubscribe()
        {
            if (eventBus == null) return;
            eventBus.PlayerHealthOrWardChanged -= OnHealthOrWardChanged;
            eventBus.PlayerStanceChanged -= OnStanceChanged;
            eventBus.BoonAcquired -= OnBoonAcquired;
            eventBus.BoonDraftOpened -= OnBoonDraftOpened;
            eventBus.BoonDraftClosed -= OnBoonDraftClosed;
            eventBus.BossHealthChanged -= OnBossHealthChanged;
            eventBus.BossEncounterEnded -= OnBossEncounterEnded;
            eventBus.CombatNoticeLogged -= OnCombatNotice;
            eventBus.RunStateChanged -= RefreshRunPanels;
        }

        private void Update()
        {
            if (_player == null || _cooldownsText == null) return;

            string dashInfo = _player.DashCharges > 0
                ? $"Siap ({_player.DashCharges}/{_player.MaxDashCharges})"
                : $"{_player.DashCooldownRemaining:0.0} dtk (0/{_player.MaxDashCharges})";
            string specName = _player.CurrentStance == StanceId.Kitsune ? "Tebasan Api" : "Tangkisan Air";
            string specInfo = _player.IsParrying
                ? "Menangkis aktif"
                : (_player.SpecialCooldownRemaining <= 0f ? "Siap" : $"{_player.SpecialCooldownRemaining:0.0} dtk");
            string burstInfo = _player.IsStanceBurstWindowOpen
                ? "Tekan Q sekarang"
                : (_player.StanceBurstCooldownRemaining <= 0f ? "Siap usai dash" : $"{_player.StanceBurstCooldownRemaining:0.0} dtk");

            _cooldownsText.text = $"Dash: {dashInfo}   ·   {specName}: {specInfo}\nLedakan Stance: {burstInfo}";

            if (_director != null && _director.Phase == RunPhaseState.InMerchantRoom && _director.ActiveShop != null && _bottomHintText != null)
            {
                _bottomHintText.text = $"Dekati meja + tekan E (atau tombol 1/2/3):  {_director.ActiveShop.BuildShopSummaryLine()}";
            }
        }

        private void OnHealthOrWardChanged(int hp, int maxHp, int wardLayers)
        {
            if (_hpFill != null)
            {
                float r = maxHp > 0 ? Mathf.Clamp01((float)hp / maxHp) : 0f;
                _hpFill.rectTransform.anchorMax = new Vector2(r, 1f);
            }
            if (_hpAndWardText != null)
            {
                _hpAndWardText.text = wardLayers > 0
                    ? $"HP {hp} / {maxHp}   ·   Perisai Gerbang: {wardLayers}"
                    : $"HP {hp} / {maxHp}";
            }
        }

        private void OnStanceChanged(StanceId stance, bool burst)
        {
            Color c = stance == StanceId.Kitsune ? KitsuneSemantic : KoiSemantic;
            if (_stanceDot != null) _stanceDot.color = c;
            if (_stanceText != null)
            {
                _stanceText.color = c;
                _stanceText.text = stance == StanceId.Kitsune
                    ? "Stance Kitsune (Api: serang cepat + bakar)"
                    : "Stance Koi (Air: redam 25% + dorong & tangkis)";
            }
        }

        private void OnBoonAcquired(BoonDefinitionSO _)
        {
            RefreshBoonList();
            RefreshRunPanels();
        }

        private void RefreshBoonList()
        {
            if (_boonListText == null || _player == null || _player.BoonLoadout == null) return;
            IReadOnlyList<BoonDefinitionSO> boons = _player.BoonLoadout.ActiveBoons;
            if (boons.Count == 0)
            {
                _boonListText.text = "Kontrak Roh aktif: belum ada";
                return;
            }

            var names = new List<string>(boons.Count);
            for (int i = 0; i < boons.Count; i++)
            {
                if (boons[i] != null) names.Add(boons[i].displayName);
            }
            _boonListText.text = $"Kontrak Roh ({names.Count}): " + string.Join(", ", names);
        }

        private void OnBoonDraftOpened(IReadOnlyList<BoonDefinitionSO> offer, SpiritPatron patron)
        {
            if (_boonModalCard == null) return;
            _boonModalCard.SetActive(true);
            _boonModalTitle.text = $"Pilih 1 Kontrak Roh {patron} (klik kartu atau tekan 1, 2, 3)";

            for (int i = 0; i < _boonOptionButtons.Length; i++)
            {
                bool hasSlot = offer != null && i < offer.Count && offer[i] != null;
                _boonOptionButtons[i].gameObject.SetActive(hasSlot);
                if (hasSlot)
                {
                    BoonDefinitionSO b = offer[i];
                    _boonOptionTitles[i].text = $"[{i + 1}] {b.displayName} ({b.patron})";
                    _boonOptionDescs[i].text = b.description;
                }
            }
        }

        private void OnBoonDraftClosed()
        {
            if (_boonModalCard != null) _boonModalCard.SetActive(false);
        }

        private void OnBossHealthChanged(string bossName, int currentHp, int maxHp, int phase)
        {
            if (_bossBarCard == null) return;
            _bossBarCard.SetActive(currentHp > 0);
            _bossNameText.text = $"{bossName}   ·   Fase {phase} ({currentHp} / {maxHp})";
            float r = maxHp > 0 ? Mathf.Clamp01((float)currentHp / maxHp) : 0f;
            _bossHpFill.rectTransform.anchorMax = new Vector2(r, 1f);
        }

        private void OnBossEncounterEnded()
        {
            if (_bossBarCard != null) _bossBarCard.SetActive(false);
        }

        private void OnCombatNotice(string msg)
        {
            _latestNotice = msg;
            if (_noticeText != null) _noticeText.text = _latestNotice;
        }

        private void RefreshRunPanels()
        {
            if (_director == null || _roomHeaderText == null) return;

            string biomeTitle = _director.Biome != null ? _director.Biome.biomeDisplayName : "Hutan Peri yang Layu";
            switch (_director.Phase)
            {
                case RunPhaseState.InCamp:
                    _roomDot.color = SafeSemantic;
                    _roomHeaderText.color = SafeSemantic;
                    _roomHeaderText.text = "Kemah Dasar Abyss (Meja Kafe)";
                    _bottomHintText.text = $"Maju ke Gerbang Hutan hijau di utara untuk memulai pendakian {biomeTitle} (10 ruangan)";
                    break;

                case RunPhaseState.InCombatRoom:
                    _roomDot.color = WarningSemantic;
                    _roomHeaderText.color = PrimaryInk;
                    _roomHeaderText.text = $"Ruangan {_director.CurrentRoomNumber}/{_director.TotalRooms}  ·  {biomeTitle}";
                    _bottomHintText.text = "WASD gerak  ·  Spasi dash  ·  Q ganti stance (usai dash = Ledakan)  ·  Klik Kiri kombo  ·  Klik Kanan skill/tangkis";
                    break;

                case RunPhaseState.InMerchantRoom:
                    _roomDot.color = SafeSemantic;
                    _roomHeaderText.color = SafeSemantic;
                    _roomHeaderText.text = $"Ruangan {_director.CurrentRoomNumber}/{_director.TotalRooms}  ·  Toko Keliling Pedagang";
                    break;

                case RunPhaseState.SelectingBoon:
                    _roomDot.color = SafeSemantic;
                    _roomHeaderText.color = SafeSemantic;
                    _roomHeaderText.text = $"Ruangan {_director.CurrentRoomNumber}/{_director.TotalRooms}  ·  Memilih Kontrak Roh";
                    _bottomHintText.text = "Klik salah satu dari 3 pilihan Kontrak Roh di tengah layar, atau tekan angka 1 / 2 / 3";
                    break;

                case RunPhaseState.ChooseExitDoor:
                    _roomDot.color = SafeSemantic;
                    _roomHeaderText.color = SafeSemantic;
                    _roomHeaderText.text = $"Ruangan {_director.CurrentRoomNumber} bersih  ·  Pilih pintu berikutnya";
                    IReadOnlyList<string> doors = _director.ActiveDoorLabels;
                    _bottomHintText.text = string.Join("   |   ", doors);
                    break;

                case RunPhaseState.RunSummaryOverlay:
                    _roomDot.color = WarningSemantic;
                    _roomHeaderText.color = WarningSemantic;
                    _roomHeaderText.text = "Kembali ke Meja Kafe Kemah";
                    _bottomHintText.text = "Tekan E untuk langsung bangkit di Kemah Dasar Abyss";
                    break;
            }

            if (_economyAndSeedText != null)
            {
                var sb = new StringBuilder(200);
                sb.AppendLine($"Gelombang: {_director.CurrentWaveIndex}/{_director.TotalWavesInRoom}   ·   Musuh aktif: {_director.AliveEnemyCount}");
                sb.AppendLine($"Koin Gaib: {_director.RunCoins}   ·   Potongan Foto: {_director.ProfilePhotoShards}");
                sb.Append($"Seed: {_director.CurrentRunSeed}   ·   Tamat Biome 1: {_director.TotalBiomeClears}");
                _economyAndSeedText.text = sb.ToString();
            }

            if (_summaryModalCard != null)
            {
                bool show = _director.Phase == RunPhaseState.RunSummaryOverlay;
                _summaryModalCard.SetActive(show);
                if (show)
                {
                    _summaryTitleText.text = _director.LastSummaryTitle;
                    _summaryBodyText.text = _director.LastSummaryBody + "\n\nTekan E untuk duduk kembali di Meja Kafe dan memulai pendakian berikutnya.";
                }
            }
        }

        private void WireBoonButtonClicks()
        {
            for (int i = 0; i < _boonOptionButtons.Length; i++)
            {
                if (_boonOptionButtons[i] == null) continue;
                int capturedIndex = i;
                _boonOptionButtons[i].onClick.RemoveAllListeners();
                _boonOptionButtons[i].onClick.AddListener(() =>
                {
                    if (_director != null) _director.SelectOfferedBoon(capturedIndex);
                });
            }
        }

        public void EnsureUiBuilt()
        {
            if (_hpAndWardText != null) return;

            Transform existingHp = transform.Find("CombatCard/HpWardText");
            if (existingHp != null)
            {
                _hpAndWardText = existingHp.GetComponent<Text>();
                _hpFill = transform.Find("CombatCard/HpTrack/HpFill")?.GetComponent<Image>();
                _stanceDot = transform.Find("CombatCard/StanceDot")?.GetComponent<Image>();
                _stanceText = transform.Find("CombatCard/StanceText")?.GetComponent<Text>();
                _cooldownsText = transform.Find("CombatCard/CooldownsText")?.GetComponent<Text>();
                _boonListText = transform.Find("CombatCard/BoonListText")?.GetComponent<Text>();
                _noticeText = transform.Find("CombatCard/NoticeText")?.GetComponent<Text>();

                Transform existingBossCard = transform.Find("BossHealthCard");
                if (existingBossCard != null)
                {
                    _bossBarCard = existingBossCard.gameObject;
                    _bossNameText = existingBossCard.Find("BossNameText")?.GetComponent<Text>();
                    _bossHpFill = existingBossCard.Find("BossHpTrack/BossHpFill")?.GetComponent<Image>();
                }

                _roomDot = transform.Find("RunCard/RoomDot")?.GetComponent<Image>();
                _roomHeaderText = transform.Find("RunCard/RoomHeaderText")?.GetComponent<Text>();
                _economyAndSeedText = transform.Find("RunCard/EconomySeedText")?.GetComponent<Text>();
                _bottomHintText = transform.Find("BottomHintBar/HintText")?.GetComponent<Text>();

                Transform existingBoonModal = transform.Find("BoonDraftModal");
                if (existingBoonModal != null)
                {
                    _boonModalCard = existingBoonModal.gameObject;
                    _boonModalTitle = existingBoonModal.Find("ModalTitle")?.GetComponent<Text>();
                    for (int i = 0; i < 3; i++)
                    {
                        Transform opt = existingBoonModal.Find($"BoonOption_{i + 1}");
                        if (opt != null)
                        {
                            _boonOptionButtons[i] = opt.GetComponent<Button>();
                            _boonOptionTitles[i] = opt.Find("OptionTitle")?.GetComponent<Text>();
                            _boonOptionDescs[i] = opt.Find("OptionDesc")?.GetComponent<Text>();
                        }
                    }
                }

                Transform existingSumModal = transform.Find("RunSummaryModal");
                if (existingSumModal != null)
                {
                    _summaryModalCard = existingSumModal.gameObject;
                    _summaryTitleText = existingSumModal.Find("SummaryTitle")?.GetComponent<Text>();
                    _summaryBodyText = existingSumModal.Find("SummaryBody")?.GetComponent<Text>();
                }
                return;
            }

            _uiFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (_uiFont == null) _uiFont = Font.CreateDynamicFontFromOSFont("Arial", 16);

            Canvas canvas = GetComponent<Canvas>();
            if (canvas == null) canvas = gameObject.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 10;

            CanvasScaler scaler = GetComponent<CanvasScaler>();
            if (scaler == null) scaler = gameObject.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 0.5f;

            if (GetComponent<GraphicRaycaster>() == null) gameObject.AddComponent<GraphicRaycaster>();

            // 1. Top-Left Combat & Boon Card
            RectTransform leftCard = CreateCard("CombatCard", new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(24f, -24f), new Vector2(548f, 212f), CardSurface);
            _hpAndWardText = CreateText("HpWardText", leftCard, new Vector2(16f, -16f), new Vector2(516f, 24f), 18, FontStyle.Bold, PrimaryInk, "HP 50 / 50");
            RectTransform hpTrack = CreateRect("HpTrack", leftCard, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(16f, -46f), new Vector2(516f, 12f));
            hpTrack.gameObject.AddComponent<Image>().color = HpTrackColor;
            _hpFill = CreateFillBar("HpFill", hpTrack, HpFillColor);

            _stanceDot = CreateDot("StanceDot", leftCard, new Vector2(16f, -74f), KitsuneSemantic);
            _stanceText = CreateText("StanceText", leftCard, new Vector2(30f, -66f), new Vector2(502f, 24f), 16, FontStyle.Bold, KitsuneSemantic, "Stance Kitsune (Api: serang cepat + bakar)");
            _cooldownsText = CreateText("CooldownsText", leftCard, new Vector2(16f, -96f), new Vector2(516f, 42f), 14, FontStyle.Normal, SecondaryInk, "Dash: Siap (1/1)   ·   Tebasan Api: Siap\nLedakan Stance: Siap usai dash");
            _boonListText = CreateText("BoonListText", leftCard, new Vector2(16f, -144f), new Vector2(516f, 36f), 13, FontStyle.Normal, SecondaryInk, "Kontrak Roh aktif: belum ada");
            _noticeText = CreateText("NoticeText", leftCard, new Vector2(16f, -182f), new Vector2(516f, 22f), 14, FontStyle.Normal, PrimaryInk, _latestNotice);

            // 2. Top-Center Boss Health Bar
            RectTransform bossCard = CreateCard("BossHealthCard", new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -24f), new Vector2(640f, 76f), ElevatedSurface);
            _bossNameText = CreateText("BossNameText", bossCard, new Vector2(20f, -14f), new Vector2(600f, 24f), 17, FontStyle.Bold, PrimaryInk, "Titania, Arch-Dryad yang Layu");
            _bossNameText.alignment = TextAnchor.UpperCenter;
            RectTransform bossTrack = CreateRect("BossHpTrack", bossCard, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(20f, -46f), new Vector2(600f, 14f));
            bossTrack.gameObject.AddComponent<Image>().color = HpTrackColor;
            _bossHpFill = CreateFillBar("BossHpFill", bossTrack, BossFillColor);
            _bossBarCard = bossCard.gameObject;
            _bossBarCard.SetActive(false);

            // 3. Top-Right Biome & Economy Card
            RectTransform rightCard = CreateCard("RunCard", new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-24f, -24f), new Vector2(500f, 136f), CardSurface);
            _roomDot = CreateDot("RoomDot", rightCard, new Vector2(16f, -24f), SafeSemantic);
            _roomHeaderText = CreateText("RoomHeaderText", rightCard, new Vector2(30f, -16f), new Vector2(454f, 24f), 17, FontStyle.Bold, SafeSemantic, "Kemah Dasar Abyss (Meja Kafe)");
            _economyAndSeedText = CreateText("EconomySeedText", rightCard, new Vector2(16f, -48f), new Vector2(468f, 72f), 14, FontStyle.Normal, SecondaryInk, "Gelombang: 0/0   ·   Musuh aktif: 0\nKoin Gaib: 0   ·   Potongan Foto: 0\nSeed: -");

            // 4. Bottom Contextual Hint Bar
            RectTransform bottomBar = CreateCard("BottomHintBar", new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 24f), new Vector2(1240f, 44f), CardSurface);
            _bottomHintText = CreateText("HintText", bottomBar, new Vector2(16f, -10f), new Vector2(1208f, 24f), 15, FontStyle.Normal, SecondaryInk, "Maju ke Gerbang Hutan hijau di utara untuk memulai pendakian Hutan Peri yang Layu (10 ruangan)");
            _bottomHintText.alignment = TextAnchor.MiddleCenter;

            // 5. Center 1-of-3 Boon Selection Modal (3 interactive cards, min height >= 88px > 48px accessible target)
            RectTransform boonModal = CreateCard("BoonDraftModal", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(820f, 396f), ElevatedSurface);
            _boonModalTitle = CreateText("ModalTitle", boonModal, new Vector2(24f, -20f), new Vector2(772f, 28f), 20, FontStyle.Bold, PrimaryInk, "Pilih 1 Kontrak Roh");
            for (int i = 0; i < 3; i++)
            {
                float topY = -64f - i * 104f;
                RectTransform btnRt = CreateCard($"BoonOption_{i + 1}", new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(24f, topY), new Vector2(772f, 92f), ButtonFillSurface, boonModal);
                Button btn = btnRt.gameObject.AddComponent<Button>();
                btn.targetGraphic = btnRt.GetComponent<Image>();
                _boonOptionButtons[i] = btn;
                _boonOptionTitles[i] = CreateText("OptionTitle", btnRt, new Vector2(16f, -14f), new Vector2(740f, 24f), 17, FontStyle.Bold, PrimaryInk, $"[{i + 1}] Pilihan Kontrak");
                _boonOptionDescs[i] = CreateText("OptionDesc", btnRt, new Vector2(16f, -44f), new Vector2(740f, 38f), 14, FontStyle.Normal, SecondaryInk, "Deskripsi efek boon.");
            }
            _boonModalCard = boonModal.gameObject;
            _boonModalCard.SetActive(false);

            // 6. Center Run Summary Modal
            RectTransform sumModal = CreateCard("RunSummaryModal", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(720f, 196f), ElevatedSurface);
            _summaryTitleText = CreateText("SummaryTitle", sumModal, new Vector2(24f, -24f), new Vector2(672f, 32f), 22, FontStyle.Bold, PrimaryInk, "Ringkasan Pendakian");
            _summaryBodyText = CreateText("SummaryBody", sumModal, new Vector2(24f, -64f), new Vector2(672f, 108f), 15, FontStyle.Normal, SecondaryInk, string.Empty);
            _summaryModalCard = sumModal.gameObject;
            _summaryModalCard.SetActive(false);
        }

        private static Image CreateFillBar(string fillName, RectTransform track, Color color)
        {
            GameObject go = new GameObject(fillName, typeof(RectTransform), typeof(Image));
            go.transform.SetParent(track, false);
            RectTransform rt = go.GetComponent<RectTransform>();
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
            Image img = go.GetComponent<Image>();
            img.color = color;
            return img;
        }

        private RectTransform CreateCard(
            string cardName,
            Vector2 anchorMin,
            Vector2 anchorMax,
            Vector2 pivot,
            Vector2 anchoredPos,
            Vector2 size,
            Color bgColor,
            Transform customParent = null)
        {
            RectTransform rt = CreateRect(cardName, customParent != null ? customParent : transform, anchorMin, anchorMax, pivot, anchoredPos, size);
            Image bg = rt.gameObject.AddComponent<Image>();
            bg.color = bgColor;
            Outline border = rt.gameObject.AddComponent<Outline>();
            border.effectColor = HairlineBorder;
            border.effectDistance = new Vector2(1f, -1f);
            return rt;
        }

        private static RectTransform CreateRect(
            string objName,
            Transform parent,
            Vector2 anchorMin,
            Vector2 anchorMax,
            Vector2 pivot,
            Vector2 anchoredPos,
            Vector2 size)
        {
            GameObject go = new GameObject(objName, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            RectTransform rt = go.GetComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.pivot = pivot;
            rt.anchoredPosition = anchoredPos;
            rt.sizeDelta = size;
            return rt;
        }

        private static Image CreateDot(string dotName, Transform parent, Vector2 topLeftOffset, Color color)
        {
            RectTransform rt = CreateRect(dotName, parent, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), topLeftOffset, new Vector2(6f, 6f));
            Image img = rt.gameObject.AddComponent<Image>();
            img.color = color;
            return img;
        }

        private Text CreateText(
            string textName,
            Transform parent,
            Vector2 topLeftOffset,
            Vector2 size,
            int fontSize,
            FontStyle style,
            Color color,
            string initialValue)
        {
            RectTransform rt = CreateRect(textName, parent, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), topLeftOffset, size);
            Text txt = rt.gameObject.AddComponent<Text>();
            txt.font = _uiFont;
            txt.fontSize = fontSize;
            txt.fontStyle = style;
            txt.color = color;
            txt.alignment = TextAnchor.UpperLeft;
            txt.horizontalOverflow = HorizontalWrapMode.Wrap;
            txt.verticalOverflow = VerticalWrapMode.Overflow;
            txt.text = initialValue;
            return txt;
        }
    }
}
