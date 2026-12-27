using System;
using UnityEngine;

namespace Miscast.Game
{
    public enum EnemyAnimPhase
    {
        Free,
        Telegraph,
        Recover,
        Staggered
    }

    /// <summary>
    /// Times an enemy's clips to its brain: the blow connects on the frame the damage is dealt, and the
    /// follow-through is held until the enemy can act again, so the opening for a counter is visible.
    /// </summary>
    public class EnemySpriteAnimator : SpriteBillboard
    {
        [Serializable]
        public class Strike
        {
            public Clip telegraph;
            public Clip attack;
            [Tooltip("Attack frame, from 0, on which the blow connects.")]
            public int contactFrame;
            [Tooltip("Attack frame, from 0, held until the enemy recovers.")]
            public int holdFrame;
        }

        private const float MoveStartSpeed = 0.35f;
        private const float ReturnSeconds = 0.35f;     // back to the stance at the end of the recovery
        private const int FlinchFrames = 4;            // the death clip opens with a flinch; a stagger plays only that
        private const float HitFlashSeconds = 0.07f;
        private const float HitFlashInterval = 0.34f;  // at most three flashes a second, for photosensitive players
        private const float CorpseSeconds = 0.35f;
        private const float FadeSeconds = 0.30f;
        private const float TurnMargin = 6f;

        [SerializeField] private Clip idle;
        [SerializeField] private Clip move;
        [SerializeField] private Strike strike;
        [Tooltip("Volley of a boss that alternates it with its blow. Empty sheets: the strike is used for both.")]
        [SerializeField] private Strike rangedStrike;
        [SerializeField] private Clip death;
        [Tooltip("Metres from the feet to the top of the idle pose.")]
        [SerializeField] private float height = 1.5f;

        private static readonly Color BurnTint = new Color(1f, 0.38f, 0.08f, 0.32f);
        private static readonly Color EnragedTint = new Color(0.25f, 0.75f, 0.42f, 0.16f);

        private EnemyAnimPhase _phase;
        private float _phaseTime;
        private float _phaseLength;
        private float _lastRemaining;
        private Color _flash;
        private float _hitFlash;
        private float _nextHitFlashTime;
        private Strike _current;
        private Vector3 _prevPos;
        private bool _hasPrevPos;
        private float _speed;
        private bool _dying;
        private float _deathTime;
        private Vector3 _deathPosition;
        private Vector3 _deathForward;

        public float Height => height;
        public int ContactFrame => (_current ?? strike).contactFrame;
        public bool IsDying => _dying;

        public void Configure(
            Clip idleClip, Clip moveClip, Clip deathClip,
            Strike mainStrike, Strike rangedVariant, float topHeight, MeshRenderer bodyRenderer)
        {
            idle = idleClip;
            move = moveClip;
            death = deathClip;
            strike = mainStrike;
            rangedStrike = rangedVariant;
            height = topHeight;
            body = bodyRenderer;
        }

        public void FlashHit()
        {
            if (Time.time < _nextHitFlashTime) return;
            _nextHitFlashTime = Time.time + HitFlashInterval;
            _hitFlash = HitFlashSeconds;
        }

        /// <param name="remaining">Seconds left in the phase; unused while Free.</param>
        public void Sync(EnemyAnimPhase phase, float remaining, bool ranged, bool burning, bool enraged, Color accent)
        {
            _current = ranged && rangedStrike != null && rangedStrike.attack.sheet != null ? rangedStrike : strike;
            Clip telegraph = _current.telegraph;
            Clip attack = _current.attack;
            int contactFrame = _current.contactFrame;
            int holdFrame = _current.holdFrame;
            float dt = Time.deltaTime;
            Vector3 pos = transform.parent.position;
            if (_hasPrevPos && dt > 0.0001f)
            {
                _speed = Mathf.Lerp((pos - _prevPos).magnitude / dt, _speed, Mathf.Exp(-dt / 0.06f));
            }
            _prevPos = pos;
            _hasPrevPos = true;

            _phaseTime += dt;
            if (phase != _phase || remaining > _lastRemaining + 0.0001f)
            {
                _phase = phase;
                _phaseTime = 0f;
                _phaseLength = remaining;
            }
            _lastRemaining = remaining;

            switch (phase)
            {
                case EnemyAnimPhase.Telegraph:
                    float lead = contactFrame / attack.fps;
                    if (remaining < lead)
                    {
                        Play(attack, dt);
                        _frame = Mathf.Clamp(Mathf.FloorToInt((lead - remaining) * attack.fps), 0, contactFrame - 1);
                    }
                    else
                    {
                        float fps = Mathf.Max(telegraph.fps, telegraph.columns / Mathf.Max(0.05f, _phaseLength - lead));
                        Play(telegraph, dt);
                        _frame = Mathf.Min(Mathf.FloorToInt(_phaseTime * fps), telegraph.columns - 1);
                    }
                    break;

                case EnemyAnimPhase.Recover:
                    Play(attack, dt);
                    _frame = Mathf.Min(contactFrame + Mathf.FloorToInt(_phaseTime * attack.fps), holdFrame);
                    if (_frame == holdFrame && remaining < ReturnSeconds)
                    {
                        int returnFrames = attack.columns - 1 - holdFrame;
                        _frame = Mathf.Min(holdFrame + 1 + Mathf.FloorToInt((1f - remaining / ReturnSeconds) * returnFrames), attack.columns - 1);
                    }
                    break;

                case EnemyAnimPhase.Staggered:
                    Play(death, dt);
                    _frame = Mathf.Min(1 + Mathf.FloorToInt(_phaseTime * death.fps), FlinchFrames);
                    break;

                default:
                    Play(_speed > MoveStartSpeed ? move : idle, dt);
                    _frame = Mathf.FloorToInt(_clipTime * _clip.fps) % _clip.columns;
                    break;
            }

            _hitFlash -= dt;
            if (_hitFlash > 0f)
            {
                _flash = new Color(1f, 1f, 1f, 0.7f);
            }
            else if (phase == EnemyAnimPhase.Telegraph)
            {
                float p = 1f - Mathf.Clamp01(remaining / Mathf.Max(0.01f, _phaseLength));
                _flash = new Color(accent.r, accent.g, accent.b, 0.4f * p * p);     // glows up to the blow, never blinks
            }
            else
            {
                _flash = burning ? BurnTint : enraged ? EnragedTint : Color.clear;
            }
        }

        /// <summary>Leaves the enemy object, plays the fall, fades, and removes itself.</summary>
        public void PlayDeath()
        {
            if (_dying) return;
            _dying = true;
            _deathPosition = transform.parent.position;
            _deathForward = transform.parent.forward;
            transform.SetParent(null, true);
            Play(death, 0f);
            _frame = 0;
            _flash = new Color(1f, 1f, 1f, 0.7f);
        }

        private void Update()
        {
            if (!_dying) return;
            _deathTime += Time.deltaTime;
            _frame = Mathf.Min(Mathf.FloorToInt(_deathTime * death.fps), death.columns - 1);
            if (_deathTime > HitFlashSeconds) _flash = Color.clear;
            if (_deathTime > death.columns / death.fps + CorpseSeconds + FadeSeconds) Destroy(gameObject);
        }

        private void LateUpdate()
        {
            if (_dying)
            {
                float fade = (_deathTime - death.columns / death.fps - CorpseSeconds) / FadeSeconds;
                Draw(_deathPosition, _deathForward, _flash, 1f - Mathf.Clamp01(fade), TurnMargin);
                return;
            }
            if (_clip == null) Play(idle, 0f);
            Draw(transform.parent.position, transform.parent.forward, _flash, 1f, TurnMargin);
        }
    }
}
