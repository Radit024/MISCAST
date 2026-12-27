using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Bridges PlayerActor combat/movement state to the rigged 3D Hero_Miscast Animator and Sumi-Ink stance rim shader
    /// without mutating shared costume materials (preserving maroon/navy raglan sweater, skin, hair, and glasses).
    /// </summary>
    public class HeroVisualAnimatorBridge : MonoBehaviour, IHeroVisual
    {
        private static readonly int SpeedHash = Animator.StringToHash("Speed");
        private static readonly int IsDashingHash = Animator.StringToHash("IsDashing");
        private static readonly int AttackTriggerHash = Animator.StringToHash("Attack");
        private static readonly int RimColorId = Shader.PropertyToID("_RimColor");

        private static readonly Color KitsuneRimAccent = new Color(0.95f, 0.40f, 0.12f, 0.85f);
        private static readonly Color KoiRimAccent = new Color(0.16f, 0.80f, 0.94f, 0.85f);
        private static readonly Color DashRimFlash = new Color(0.96f, 0.94f, 0.88f, 1.0f);
        private static readonly Color HitBlinkRim = new Color(1.0f, 1.0f, 1.0f, 1.0f);

        private Animator _animator;
        private Renderer[] _renderers;
        private MaterialPropertyBlock _mpb;
        private Vector3 _prevWorldPos;
        private bool _hasPrevPos;

        private void Awake()
        {
            CacheComponents();
        }

        private void CacheComponents()
        {
            if (_animator == null) _animator = GetComponentInChildren<Animator>();
            if (_renderers == null || _renderers.Length == 0) _renderers = GetComponentsInChildren<Renderer>(true);
            if (_mpb == null) _mpb = new MaterialPropertyBlock();
        }

        public bool DrawsSlash => false;

        public void TriggerSlash(float windup, float recovery, float reach, float arcDegrees)
        {
            CacheComponents();
            if (_animator != null && _animator.runtimeAnimatorController != null)
            {
                _animator.ResetTrigger(AttackTriggerHash);
                _animator.SetTrigger(AttackTriggerHash);
            }
        }

        public void SyncVisualState(StanceId stance, bool isDashing, bool blinkHitIFrame)
        {
            CacheComponents();

            float dt = Time.deltaTime;
            float planarSpeed = 0f;
            if (_hasPrevPos && dt > 0.0001f)
            {
                Vector3 delta = transform.position - _prevWorldPos;
                delta.y = 0f;
                planarSpeed = delta.magnitude / dt;
            }
            _prevWorldPos = transform.position;
            _hasPrevPos = true;

            if (_animator != null && _animator.runtimeAnimatorController != null)
            {
                _animator.SetFloat(SpeedHash, planarSpeed, 0.06f, Mathf.Max(0.001f, dt));
                _animator.SetBool(IsDashingHash, isDashing);
            }

            Color rim = stance == StanceId.Kitsune ? KitsuneRimAccent : KoiRimAccent;
            if (isDashing) rim = DashRimFlash;
            else if (blinkHitIFrame) rim = HitBlinkRim;

            if (_renderers == null) return;
            for (int i = 0; i < _renderers.Length; i++)
            {
                Renderer r = _renderers[i];
                if (r == null) continue;
                r.GetPropertyBlock(_mpb);
                _mpb.SetColor(RimColorId, rim);
                r.SetPropertyBlock(_mpb);
            }
        }
    }
}
