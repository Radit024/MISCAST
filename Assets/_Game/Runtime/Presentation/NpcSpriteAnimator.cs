using UnityEngine;

namespace Miscast.Game
{
    /// <summary>A friendly character that stands in place, turns to the player, and waves when greeted.</summary>
    public class NpcSpriteAnimator : SpriteBillboard
    {
        private const float TurnMargin = 6f;

        [SerializeField] private Clip idle;
        [SerializeField] private Clip wave;

        private Transform _lookAt;
        private bool _waving;

        public void Configure(Clip idleClip, Clip waveClip, MeshRenderer bodyRenderer)
        {
            idle = idleClip;
            wave = waveClip;
            body = bodyRenderer;
        }

        public void LookAt(Transform target)
        {
            _lookAt = target;
        }

        public void Greet()
        {
            _waving = true;
            _clip = null;                                // a second greeting starts the wave again
        }

        private void LateUpdate()
        {
            Play(_waving ? wave : idle, Time.deltaTime);
            int frame = Mathf.FloorToInt(_clipTime * _clip.fps);
            if (_waving && frame >= wave.columns)
            {
                _waving = false;
                Play(idle, 0f);
                frame = 0;
            }
            _frame = frame % _clip.columns;

            Transform owner = transform.parent != null ? transform.parent : transform;
            Vector3 forward = _lookAt != null ? _lookAt.position - owner.position : owner.forward;
            forward.y = 0f;
            if (forward.sqrMagnitude < 0.01f) forward = owner.forward;
            Draw(owner.position, forward, Color.clear, 1f, TurnMargin);
        }
    }
}
