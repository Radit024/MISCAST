using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Flames that lick over an enemy while Kitsunebi burns it. They flare up when it ignites and shrink away when the burn ends.
    /// </summary>
    public class BurnFlames : MonoBehaviour
    {
        public const int SheetFrames = 6;                 // matches paint_attack_fx.py
        private const float FramesPerSecond = 11f;
        private const float FadeSeconds = 0.2f;
        private const float FlareSeconds = 0.25f;
        private const float TowardCamera = 0.6f;          // in front of the body sprite; invisible in an orthographic view
        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");

        // x: sideways in body radii, y: share of the enemy height, z: size
        private static readonly Vector3[] Spots =
        {
            new Vector3(-0.75f, 0.02f, 0.85f), new Vector3(0.70f, 0.05f, 0.95f), new Vector3(-0.10f, 0.30f, 0.75f)
        };

        private readonly Renderer[] _flames = new Renderer[Spots.Length];
        private MaterialPropertyBlock _mpb;
        private Camera _camera;
        private float _bodyRadius;
        private float _height;
        private float _level;
        private float _flare;
        private bool _burning;

        public bool Visible => _level > 0f;

        /// <returns>Null without a sheet: the enemy then only gets its burn tint.</returns>
        public static BurnFlames Create(Transform parent, float bodyRadius, float height, Material sheet)
        {
            if (sheet == null) return null;
            GameObject go = new GameObject("Visual_BurnFlames");
            go.transform.SetParent(parent, false);
            BurnFlames burn = go.AddComponent<BurnFlames>();
            burn._bodyRadius = bodyRadius;
            burn._height = height;
            for (int i = 0; i < Spots.Length; i++)
            {
                GameObject flame = GameObject.CreatePrimitive(PrimitiveType.Quad);
                flame.name = $"Flame_{i + 1}";
                SafeMaterialUtil.RemoveColliderSafe(flame);
                flame.transform.SetParent(go.transform, false);
                burn._flames[i] = flame.GetComponent<Renderer>();
                burn._flames[i].sharedMaterial = sheet;
                burn._flames[i].enabled = false;
            }
            return burn;
        }

        public void SetBurning(bool burning)
        {
            if (burning && !_burning) _flare = 1f;
            _burning = burning;
        }

        private void LateUpdate()
        {
            float dt = Time.deltaTime;
            _level = Mathf.MoveTowards(_level, _burning ? 1f : 0f, dt / FadeSeconds);
            _flare = Mathf.MoveTowards(_flare, 0f, dt / FlareSeconds);
            if (_camera == null) _camera = Camera.main;
            bool show = Visible && _camera != null;
            for (int i = 0; i < _flames.Length; i++) _flames[i].enabled = show;
            if (!show) return;

            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            Transform cam = _camera.transform;
            // Upright like the body sprite, or its top would sink behind the body; stretched to look undistorted from above
            Quaternion upright = Quaternion.Euler(0f, cam.eulerAngles.y, 0f);
            float tall = 1f / Mathf.Max(0.2f, Mathf.Cos(cam.eulerAngles.x * Mathf.Deg2Rad));
            float unit = Mathf.Clamp(_height * 0.40f, 0.5f, 1.1f) * _level * (1f + 0.5f * _flare);
            for (int i = 0; i < _flames.Length; i++)
            {
                float size = unit * Spots[i].z;
                Vector3 foot = transform.parent.position + cam.right * (Spots[i].x * _bodyRadius) + Vector3.up * (Spots[i].y * _height);
                Transform flame = _flames[i].transform;
                flame.SetPositionAndRotation(foot + Vector3.up * (size * tall * 0.45f) - cam.forward * TowardCamera, upright);
                flame.localScale = new Vector3(size, size * tall, 1f);
                int frame = (Mathf.FloorToInt(Time.time * FramesPerSecond) + i * 2) % SheetFrames;
                _mpb.SetVector(BaseMapStId, SpriteBillboard.CellSt(SheetFrames, frame, 0, rows: 1));
                _flames[i].SetPropertyBlock(_mpb);
            }
        }
    }
}
