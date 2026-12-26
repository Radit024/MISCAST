using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Times the hero's clips to the real attack and dash, and draws the slash smear in the stance colour.
    /// </summary>
    public class HeroSpriteAnimator : SpriteBillboard, IHeroVisual
    {
        private const float RunStartSpeed = 0.35f;
        private const float SmearSeconds = 0.12f;
        private const float SmearHeight = 0.9f;
        private const int SmearSegments = 28;

        [SerializeField] private Clip idle;
        [SerializeField] private Clip run;
        [SerializeField] private Clip slash;
        [SerializeField] private Clip dash;
        [Tooltip("Slash frame, from 0, on which the blade connects.")]
        [SerializeField] private int slashContactFrame = 5;
        [Tooltip("Dash frames, from 0, held while the dash lasts.")]
        [SerializeField] private Vector2Int dashHoldFrames = new Vector2Int(3, 8);
        [SerializeField] private Material smearMaterial;

        // Vertex colours are not converted by Unity, so these are stored linear
        private static readonly Color SmearCore = new Color(1f, 0.96f, 0.86f).linear;
        private static readonly Color KitsuneSmear = new Color(1f, 0.42f, 0.10f).linear;
        private static readonly Color KoiSmear = new Color(0.10f, 0.66f, 0.95f).linear;

        private Vector3 _prevPos;
        private bool _hasPrevPos;
        private float _speed;
        private bool _slashing;
        private float _slashTime;
        private float _windup;
        private float _recovery;
        private float _reach;
        private float _arc;
        private float _dashOutTime = -1f;
        private StanceId _stance;
        private Color _flash = new Color(1f, 1f, 1f, 0f);

        private MeshRenderer _smear;
        private Mesh _smearMesh;
        private readonly Vector3[] _smearVerts = new Vector3[(SmearSegments + 1) * 6];
        private readonly Color[] _smearColors = new Color[(SmearSegments + 1) * 6];

        public bool DrawsSlash => true;
        public bool SmearVisible => _smear != null && _smear.enabled;

        public void Configure(Clip idleClip, Clip runClip, Clip slashClip, Clip dashClip, MeshRenderer bodyRenderer, Material smear)
        {
            idle = idleClip;
            run = runClip;
            slash = slashClip;
            dash = dashClip;
            body = bodyRenderer;
            smearMaterial = smear;
        }

        public void TriggerSlash(float windup, float recovery, float reach, float arcDegrees)
        {
            _slashing = true;
            _slashTime = 0f;
            _windup = windup;
            _recovery = recovery;
            _reach = reach;
            _arc = arcDegrees;
            _dashOutTime = -1f;
        }

        public void SyncVisualState(StanceId stance, bool isDashing, bool blinkHitIFrame)
        {
            float dt = Time.deltaTime;
            _stance = stance;
            _flash.a = blinkHitIFrame ? 0.65f : isDashing ? 0.03f : 0f;

            Vector3 pos = transform.parent != null ? transform.parent.position : transform.position;
            if (_hasPrevPos && dt > 0.0001f)
            {
                Vector3 delta = pos - _prevPos;
                delta.y = 0f;
                _speed = Mathf.Lerp(delta.magnitude / dt, _speed, Mathf.Exp(-dt / 0.04f));
            }
            _prevPos = pos;
            _hasPrevPos = true;

            if (isDashing)
            {
                _slashing = false;
                _dashOutTime = 0f;
                Play(dash, dt);
                _frame = Mathf.Min(dashHoldFrames.x - 1 + Mathf.FloorToInt(_clipTime * dash.fps), dashHoldFrames.y);
                return;
            }

            bool running = _speed > RunStartSpeed;
            if (_slashing)
            {
                _slashTime += dt;
                float sinceHit = _slashTime - _windup + 0.0001f;
                int frame = sinceHit < 0f
                    ? Mathf.Clamp(1 + Mathf.FloorToInt(_slashTime / _windup * (slashContactFrame - 1)), 1, slashContactFrame - 1)
                    : slashContactFrame + Mathf.FloorToInt(sinceHit * slash.fps);
                if (frame < slash.columns && !(running && sinceHit > _recovery))
                {
                    Play(slash, dt);
                    _frame = frame;
                    return;
                }
                _slashing = false;
            }

            if (_dashOutTime >= 0f && !running)          // rise out of the dash unless already running on
            {
                int frame = dashHoldFrames.y + 1 + Mathf.FloorToInt(_dashOutTime * dash.fps);
                _dashOutTime += dt;
                if (frame < dash.columns)
                {
                    Play(dash, dt);
                    _frame = frame;
                    return;
                }
            }
            _dashOutTime = -1f;

            Play(running ? run : idle, dt);
            _frame = Mathf.FloorToInt(_clipTime * _clip.fps) % _clip.columns;
        }

        private void LateUpdate()
        {
            Transform owner = transform.parent != null ? transform.parent : transform;
            if (_clip == null) Play(idle, 0f);
            if (Draw(owner.position, owner.forward, _flash)) DrawSmear(owner);
        }

        /// <summary>A crescent whose outer edge is the real reach of the attack, swept from the right in a few frames.</summary>
        private void DrawSmear(Transform owner)
        {
            float p = (_slashTime - _windup + 0.0001f) / SmearSeconds;
            bool show = _slashing && p >= 0f && p < 1f && smearMaterial != null;
            if (_smear == null)
            {
                if (!show) return;
                CreateSmear();
            }
            _smear.enabled = show;
            if (!show) return;

            _smear.transform.SetPositionAndRotation(owner.position + Vector3.up * SmearHeight, Quaternion.LookRotation(owner.forward));

            float half = _arc * 0.5f;
            float head = Mathf.Lerp(half, -half, Mathf.Clamp01(0.45f + p * 1.6f));
            float tail = Mathf.Lerp(half, -half, Mathf.Clamp01((p - 0.35f) / 0.65f));
            Color edge = _stance == StanceId.Kitsune ? KitsuneSmear : KoiSmear;
            for (int i = 0; i <= SmearSegments; i++)
            {
                float t = (float)i / SmearSegments;
                float a = Mathf.Lerp(tail, head, t) * Mathf.Deg2Rad;
                float width = _reach * 0.55f * Mathf.Sqrt(1f - p) * Mathf.Pow(Mathf.Max(0f, Mathf.Sin(Mathf.PI * Mathf.Pow(t, 1.6f))), 0.8f);
                Vector3 dir = new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a));
                Vector3 outer = dir * _reach;
                Vector3 coreOut = dir * (_reach - width * 0.10f);
                Vector3 coreIn = dir * (_reach - width * 0.62f);
                Vector3 inner = dir * (_reach - width);
                int v = i * 6;                           // three hard-edged bands: stance, white-hot, stance
                _smearVerts[v] = outer; _smearVerts[v + 1] = coreOut;
                _smearVerts[v + 2] = coreOut; _smearVerts[v + 3] = coreIn;
                _smearVerts[v + 4] = coreIn; _smearVerts[v + 5] = inner;
                _smearColors[v] = _smearColors[v + 1] = _smearColors[v + 4] = _smearColors[v + 5] = edge;
                _smearColors[v + 2] = _smearColors[v + 3] = SmearCore;
            }
            _smearMesh.vertices = _smearVerts;
            _smearMesh.colors = _smearColors;
            _smearMesh.RecalculateBounds();
        }

        private void CreateSmear()
        {
            var go = new GameObject("SlashSmear");
            go.transform.SetParent(transform, false);
            _smearMesh = new Mesh { name = "SlashSmear" };
            _smearMesh.MarkDynamic();
            var tris = new int[SmearSegments * 3 * 6];
            int k = 0;
            for (int i = 0; i < SmearSegments; i++)
            {
                for (int band = 0; band < 3; band++)
                {
                    int a = i * 6 + band * 2;
                    int b = a + 6;
                    tris[k++] = a; tris[k++] = b; tris[k++] = a + 1;
                    tris[k++] = a + 1; tris[k++] = b; tris[k++] = b + 1;
                }
            }
            _smearMesh.vertices = _smearVerts;
            _smearMesh.colors = _smearColors;
            _smearMesh.triangles = tris;
            go.AddComponent<MeshFilter>().sharedMesh = _smearMesh;
            _smear = go.AddComponent<MeshRenderer>();
            _smear.sharedMaterial = smearMaterial;
            _smear.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            _smear.receiveShadows = false;
        }

        private void OnDestroy()
        {
            if (_smearMesh != null) Destroy(_smearMesh);
        }
    }
}
