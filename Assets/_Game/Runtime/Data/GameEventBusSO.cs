using System;
using System.Collections.Generic;
using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Decoupled ScriptableObject Event Bus. All listeners are [NonSerialized] and cleared on enable/playmode transitions
    /// so Play-mode state never leaks into serialized .asset files (unity-scriptableobjects Pattern 2).
    /// </summary>
    [CreateAssetMenu(fileName = "GameEventBus", menuName = "MISCAST/Events/Game Event Bus")]
    public class GameEventBusSO : ScriptableObject
    {
        [NonSerialized] public Action<int, int, int> PlayerHealthOrWardChanged; // currentHp, maxHp, wardLayers
        [NonSerialized] public Action<StanceId, bool> PlayerStanceChanged;      // stance, triggeredBurst
        [NonSerialized] public Action<BoonDefinitionSO> BoonAcquired;
        [NonSerialized] public Action<IReadOnlyList<BoonDefinitionSO>, SpiritPatron> BoonDraftOpened;
        [NonSerialized] public Action BoonDraftClosed;
        [NonSerialized] public Action<string, int, int, int> BossHealthChanged; // bossName, currentHp, maxHp, phase
        [NonSerialized] public Action BossEncounterEnded;
        [NonSerialized] public Action<float> ScreenShakeRequested;
        [NonSerialized] public Action<string> CombatNoticeLogged;
        [NonSerialized] public Action RunStateChanged;
        [NonSerialized] public Action<string> PlayerDied;

        private void OnEnable()
        {
            ClearAllListeners();
#if UNITY_EDITOR
            UnityEditor.EditorApplication.playModeStateChanged -= OnPlayModeStateChanged;
            UnityEditor.EditorApplication.playModeStateChanged += OnPlayModeStateChanged;
#endif
        }

#if UNITY_EDITOR
        private void OnDisable()
        {
            UnityEditor.EditorApplication.playModeStateChanged -= OnPlayModeStateChanged;
        }

        private void OnPlayModeStateChanged(UnityEditor.PlayModeStateChange change)
        {
            if (change == UnityEditor.PlayModeStateChange.ExitingPlayMode ||
                change == UnityEditor.PlayModeStateChange.ExitingEditMode)
            {
                ClearAllListeners();
            }
        }
#endif

        public void ClearAllListeners()
        {
            PlayerHealthOrWardChanged = null;
            PlayerStanceChanged = null;
            BoonAcquired = null;
            BoonDraftOpened = null;
            BoonDraftClosed = null;
            BossHealthChanged = null;
            BossEncounterEnded = null;
            ScreenShakeRequested = null;
            CombatNoticeLogged = null;
            RunStateChanged = null;
            PlayerDied = null;
        }
    }
}
