using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.UI;

namespace Miscast.Prototypes.M1
{
    /// <summary>
    /// Event-driven uGUI HUD for Prototype M1.
    /// Supports both Edit-Mode pre-baked Canvas hierarchy and dynamic runtime creation.
    /// </summary>
    public class M1PrototypeHud : MonoBehaviour
    {
        private M1PlayerController _player;
        private M1RunManager _runManager;

        private static readonly Color CardSurface = new Color32(30, 30, 30, 236);
        private static readonly Color ModalSurface = new Color32(46, 46, 46, 245);
        private static readonly Color HairlineBorder = new Color32(56, 62, 74, 255);
        private static readonly Color PrimaryInk = new Color32(224, 224, 224, 255);
        private static readonly Color SecondaryInk = new Color32(160, 160, 160, 255);
        private static readonly Color KitsuneSemantic = new Color32(224, 92, 74, 255);
        private static readonly Color KoiSemantic = new Color32(90, 168, 236, 255);
        private static readonly Color SafeSemantic = new Color32(55, 202, 80, 255);
        private static readonly Color WarningSemantic = new Color32(255, 184, 30, 255);
        private static readonly Color HpBarTrack = new Color32(48, 52, 60, 255);
        private static readonly Color HpBarFill = new Color32(208, 62, 54, 255);

        private Font _uiFont;
        private Image _hpFillImage;
        private Text _hpValueText;
        private Image _stanceDotImage;
        private Text _stanceLabelText;
        private Text _cooldownsText;
        private Text _combatLogText;

        private Image _phaseDotImage;
        private Text _phaseLabelText;
        private Text _telemetryText;
        private Text _controlsHintText;

        private GameObject _summaryOverlayCard;
        private Text _summaryTitleText;
        private Text _summaryBodyText;

        private string _latestCombatNote = "Siap di Kemah Dasar Abyss";

        private void Start()
        {
            if (_player == null) _player = FindAnyObjectByType<M1PlayerController>();
            if (_runManager == null) _runManager = FindAnyObjectByType<M1RunManager>();
            Bind(_player, _runManager);
        }

        public void Bind(M1PlayerController player, M1RunManager runManager)
        {
            Unsubscribe();
            _player = player;
            _runManager = runManager;

            EnsureHudBuilt();

            if (_player != null)
            {
                if (Application.isPlaying)
                {
                    _player.HealthChanged += OnHealthChanged;
                    _player.StanceChanged += OnStanceChanged;
                    _player.CombatEventLogged += OnCombatEventLogged;
                }
                OnHealthChanged(_player.MaxHp, _player.MaxHp);
                OnStanceChanged(_player.CurrentStance, false);
            }

            if (_runManager != null)
            {
                if (Application.isPlaying)
                {
                    _runManager.StateChanged += RefreshRunAndTelemetryPanel;
                }
                RefreshRunAndTelemetryPanel();
            }
        }

        private void OnDestroy()
        {
            Unsubscribe();
        }

        private void Unsubscribe()
        {
            if (_player != null)
            {
                _player.HealthChanged -= OnHealthChanged;
                _player.StanceChanged -= OnStanceChanged;
                _player.CombatEventLogged -= OnCombatEventLogged;
            }
            if (_runManager != null)
            {
                _runManager.StateChanged -= RefreshRunAndTelemetryPanel;
            }
        }

        private void Update()
        {
            if (_player == null || _cooldownsText == null) return;

            string dashStatus = _player.DashCharges > 0
                ? "Siap"
                : $"{_player.DashCooldownRemaining:0.0} dtk";
            string specialName = _player.CurrentStance == StanceType.Kitsune ? "Tebasan Api" : "Tangkisan Air";
            string specialStatus = _player.IsParrying
                ? "Menangkis aktif"
                : (_player.SpecialCooldownRemaining <= 0f ? "Siap" : $"{_player.SpecialCooldownRemaining:0.0} dtk");
            string burstStatus = _player.IsStanceBurstWindowOpen
                ? "Tekan Q sekarang"
                : (_player.StanceBurstCooldownRemaining <= 0f ? "Siap usai dash" : $"{_player.StanceBurstCooldownRemaining:0.0} dtk");

            _cooldownsText.text = $"Dash: {dashStatus}   ·   {specialName}: {specialStatus}\nLedakan Stance: {burstStatus}";
        }

        private void OnHealthChanged(int current, int max)
        {
            if (_hpFillImage != null)
            {
                float ratio = max > 0 ? Mathf.Clamp01((float)current / max) : 0f;
                _hpFillImage.rectTransform.anchorMax = new Vector2(ratio, 1f);
            }
            if (_hpValueText != null)
            {
                _hpValueText.text = $"HP {current} / {max}";
            }
        }

        private void OnStanceChanged(StanceType stance, bool triggeredBurst)
        {
            if (_stanceDotImage != null)
            {
                _stanceDotImage.color = stance == StanceType.Kitsune ? KitsuneSemantic : KoiSemantic;
            }
            if (_stanceLabelText != null)
            {
                _stanceLabelText.color = stance == StanceType.Kitsune ? KitsuneSemantic : KoiSemantic;
                _stanceLabelText.text = stance == StanceType.Kitsune
                    ? "Stance Kitsune (Api, serang cepat + bakar)"
                    : "Stance Koi (Air, tahan 25% + dorong & tangkis)";
            }

            RefreshRunAndTelemetryPanel();
        }

        private void OnCombatEventLogged(string note)
        {
            _latestCombatNote = note;
            if (_combatLogText != null)
            {
                _combatLogText.text = _latestCombatNote;
            }
            RefreshRunAndTelemetryPanel();
        }

        private void RefreshRunAndTelemetryPanel()
        {
            if (_runManager == null || _phaseLabelText == null) return;

            switch (_runManager.Phase)
            {
                case M1RunPhase.InCamp:
                    _phaseDotImage.color = SafeSemantic;
                    _phaseLabelText.color = SafeSemantic;
                    _phaseLabelText.text = "Kemah Dasar Abyss (Meja Kafe)";
                    _controlsHintText.text = "Maju ke Gerbang Abyss sian di utara (atau tekan E di dekatnya) untuk mulai pendakian 5 ruangan";
                    break;

                case M1RunPhase.InCombatRoom:
                    _phaseDotImage.color = WarningSemantic;
                    _phaseLabelText.color = PrimaryInk;
                    _phaseLabelText.text = $"Ruangan {_runManager.CurrentRoomIndex} dari {_runManager.RoomsPerRun}  ·  Gelombang {_runManager.CurrentWaveIndex}/{_runManager.TotalWavesInRoom}";
                    _controlsHintText.text = "WASD gerak  ·  Spasi dash  ·  Q ganti stance (usai dash = Ledakan)  ·  Klik Kiri serang  ·  Klik Kanan skill/tangkis";
                    break;

                case M1RunPhase.ChooseDoor:
                    _phaseDotImage.color = SafeSemantic;
                    _phaseLabelText.color = SafeSemantic;
                    _phaseLabelText.text = $"Ruangan {_runManager.CurrentRoomIndex} bersih  ·  Pilih jalur hadiah";
                    IReadOnlyList<string> doors = _runManager.ActiveDoorLabels;
                    _controlsHintText.text = doors.Count >= 2 ? $"{doors[0]}   |   {doors[1]}" : "Masuki salah satu pintu hadiah di utara";
                    break;

                case M1RunPhase.RunSummaryOverlay:
                    _phaseDotImage.color = WarningSemantic;
                    _phaseLabelText.color = WarningSemantic;
                    _phaseLabelText.text = "Kembali ke Meja Kafe Kemah";
                    _controlsHintText.text = "Tekan E untuk langsung bangkit di Kemah Dasar Abyss";
                    break;
            }

            if (_telemetryText != null && _player != null)
            {
                var sb = new StringBuilder(256);
                sb.AppendLine($"Musuh aktif: {_runManager.AliveEnemyCount}   ·   Seed: {_runManager.CurrentRunSeed}");
                sb.AppendLine($"Koin run: {_runManager.RunCoins}   ·   Potongan Foto (tersimpan): {_runManager.ProfilePhotoShards}");
                sb.AppendLine($"Ganti stance ruangan ini: {_player.RoomStanceSwitches} (target >= 3)");
                sb.Append($"Ledakan Stance: {_player.RunStanceBursts}   ·   Tangkisan Koi: {_player.RunParrySuccesses}");
                if (_runManager.LastCampToRunSeconds > 0f)
                {
                    sb.AppendLine();
                    sb.Append($"Waktu mulai ulang terakhir: {_runManager.LastCampToRunSeconds:0.1} dtk (target < 10 dtk)");
                }
                _telemetryText.text = sb.ToString();
            }

            if (_summaryOverlayCard != null)
            {
                bool showOverlay = _runManager.Phase == M1RunPhase.RunSummaryOverlay;
                _summaryOverlayCard.SetActive(showOverlay);
                if (showOverlay)
                {
                    _summaryTitleText.text = _runManager.LastSummaryHeadline;
                    _summaryBodyText.text = _runManager.LastSummaryDetail + "\n\nTekan E untuk langsung duduk kembali di Meja Kafe dan mulai run baru.";
                }
            }
        }

        public void EnsureHudBuilt()
        {
            if (_hpValueText != null) return;

            Transform existingHp = transform.Find("CombatCard/HpText");
            if (existingHp != null)
            {
                _hpValueText = existingHp.GetComponent<Text>();
                _hpFillImage = transform.Find("CombatCard/HpTrack/HpFill")?.GetComponent<Image>();
                _stanceDotImage = transform.Find("CombatCard/StanceDot")?.GetComponent<Image>();
                _stanceLabelText = transform.Find("CombatCard/StanceLabel")?.GetComponent<Text>();
                _cooldownsText = transform.Find("CombatCard/CooldownsText")?.GetComponent<Text>();
                _combatLogText = transform.Find("CombatCard/CombatLogText")?.GetComponent<Text>();

                _phaseDotImage = transform.Find("TelemetryCard/PhaseDot")?.GetComponent<Image>();
                _phaseLabelText = transform.Find("TelemetryCard/PhaseLabel")?.GetComponent<Text>();
                _telemetryText = transform.Find("TelemetryCard/TelemetryBody")?.GetComponent<Text>();
                _controlsHintText = transform.Find("ControlsHintBar/HintText")?.GetComponent<Text>();

                Transform summary = transform.Find("RunSummaryCard");
                if (summary != null)
                {
                    _summaryOverlayCard = summary.gameObject;
                    _summaryTitleText = summary.Find("SummaryTitle")?.GetComponent<Text>();
                    _summaryBodyText = summary.Find("SummaryBody")?.GetComponent<Text>();
                }
                return;
            }

            _uiFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (_uiFont == null)
            {
                _uiFont = Font.CreateDynamicFontFromOSFont("Arial", 16);
            }

            Canvas canvas = GetComponent<Canvas>();
            if (canvas == null) canvas = gameObject.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 10;

            CanvasScaler scaler = GetComponent<CanvasScaler>();
            if (scaler == null) scaler = gameObject.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 0.5f;

            if (GetComponent<GraphicRaycaster>() == null)
            {
                gameObject.AddComponent<GraphicRaycaster>();
            }

            RectTransform leftCard = CreateCard("CombatCard", new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(24f, -24f), new Vector2(520f, 176f), CardSurface);

            _hpValueText = CreateText("HpText", leftCard, new Vector2(16f, -16f), new Vector2(488f, 24f), 18, FontStyle.Bold, PrimaryInk);
            _hpValueText.text = "HP 50 / 50";
            RectTransform hpTrack = CreateRect("HpTrack", leftCard, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(16f, -46f), new Vector2(488f, 12f));
            hpTrack.gameObject.AddComponent<Image>().color = HpBarTrack;

            GameObject hpFillObj = new GameObject("HpFill", typeof(RectTransform), typeof(Image));
            hpFillObj.transform.SetParent(hpTrack, false);
            RectTransform fillRt = hpFillObj.GetComponent<RectTransform>();
            fillRt.anchorMin = Vector2.zero;
            fillRt.anchorMax = Vector2.one;
            fillRt.offsetMin = Vector2.zero;
            fillRt.offsetMax = Vector2.zero;
            _hpFillImage = hpFillObj.GetComponent<Image>();
            _hpFillImage.color = HpBarFill;

            _stanceDotImage = CreateDot("StanceDot", leftCard, new Vector2(16f, -74f), KitsuneSemantic);
            _stanceLabelText = CreateText("StanceLabel", leftCard, new Vector2(30f, -66f), new Vector2(474f, 24f), 16, FontStyle.Bold, KitsuneSemantic);
            _stanceLabelText.text = "Stance Kitsune (Api, serang cepat + bakar)";
            _cooldownsText = CreateText("CooldownsText", leftCard, new Vector2(16f, -96f), new Vector2(488f, 44f), 14, FontStyle.Normal, SecondaryInk);
            _cooldownsText.text = "Dash: Siap   ·   Tebasan Api: Siap\nLedakan Stance: Siap usai dash";
            _combatLogText = CreateText("CombatLogText", leftCard, new Vector2(16f, -144f), new Vector2(488f, 22f), 14, FontStyle.Normal, PrimaryInk);
            _combatLogText.text = _latestCombatNote;

            RectTransform rightCard = CreateCard("TelemetryCard", new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-24f, -24f), new Vector2(540f, 176f), CardSurface);
            _phaseDotImage = CreateDot("PhaseDot", rightCard, new Vector2(16f, -24f), SafeSemantic);
            _phaseLabelText = CreateText("PhaseLabel", rightCard, new Vector2(30f, -16f), new Vector2(494f, 24f), 17, FontStyle.Bold, SafeSemantic);
            _phaseLabelText.text = "Kemah Dasar Abyss (Meja Kafe)";
            _telemetryText = CreateText("TelemetryBody", rightCard, new Vector2(16f, -48f), new Vector2(508f, 112f), 14, FontStyle.Normal, SecondaryInk);
            _telemetryText.text = "Musuh aktif: 0   ·   Seed: -\nKoin run: 0   ·   Potongan Foto (tersimpan): 0\nGanti stance ruangan ini: 0 (target >= 3)\nLedakan Stance: 0   ·   Tangkisan Koi: 0";

            RectTransform bottomCard = CreateCard("ControlsHintBar", new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 24f), new Vector2(1120f, 44f), CardSurface);
            _controlsHintText = CreateText("HintText", bottomCard, new Vector2(16f, -10f), new Vector2(1088f, 24f), 15, FontStyle.Normal, SecondaryInk);
            _controlsHintText.alignment = TextAnchor.MiddleCenter;
            _controlsHintText.text = "Maju ke Gerbang Abyss sian di utara (atau tekan E di dekatnya) untuk mulai pendakian 5 ruangan";

            RectTransform summaryRt = CreateCard("RunSummaryCard", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(680f, 184f), ModalSurface);
            _summaryTitleText = CreateText("SummaryTitle", summaryRt, new Vector2(24f, -24f), new Vector2(632f, 32f), 22, FontStyle.Bold, PrimaryInk);
            _summaryBodyText = CreateText("SummaryBody", summaryRt, new Vector2(24f, -64f), new Vector2(632f, 96f), 16, FontStyle.Normal, SecondaryInk);
            _summaryOverlayCard = summaryRt.gameObject;
            _summaryOverlayCard.SetActive(false);
        }

        private RectTransform CreateCard(
            string cardName,
            Vector2 anchorMin,
            Vector2 anchorMax,
            Vector2 pivot,
            Vector2 anchoredPos,
            Vector2 size,
            Color bgColor)
        {
            RectTransform rt = CreateRect(cardName, transform, anchorMin, anchorMax, pivot, anchoredPos, size);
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
            Color color)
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
            return txt;
        }
    }
}
