using System;
using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Shows one cell of the 8-direction sheets baked from Blender (GDD D-007, ArtSource/Blender/render_sprites.py).
    /// The mesh stands upright above the feet and lies on the floor below them. Under the orthographic
    /// camera that looks exactly like a flat sprite, but it sorts correctly against 3D props and other sprites.
    /// </summary>
    public abstract class SpriteBillboard : MonoBehaviour
    {
        [Serializable]
        public class Clip
        {
            public string name;
            public Texture2D sheet;
            public int columns = 1;
            public float fps = 30f;
        }

        public const int DirectionCount = 8;
        private const float TowardCamera = 0.3f;     // invisible in an orthographic view; keeps feet above floor decals

        [SerializeField] protected MeshRenderer body;

        private static readonly int BaseMapId = Shader.PropertyToID("_BaseMap");
        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");
        private static readonly int FlashId = Shader.PropertyToID("_Flash");
        private static readonly int OpacityId = Shader.PropertyToID("_Opacity");

        protected Clip _clip;
        protected float _clipTime;
        protected int _frame;
        private MaterialPropertyBlock _mpb;
        private Camera _camera;

        public string CurrentClipName => _clip != null ? _clip.name : string.Empty;
        public int CurrentFrame => _frame;
        public int CurrentDirection { get; private set; }

        /// <summary>Row in the sheet: 0 faces the camera, then clockwise seen from above (S, SW, W, NW, N, NE, E, SE).</summary>
        public static int DirectionFor(Vector3 forward, float cameraYaw)
        {
            float yaw = Mathf.Atan2(forward.x, forward.z) * Mathf.Rad2Deg - cameraYaw - 180f;
            return ((Mathf.RoundToInt(yaw / 45f) % DirectionCount) + DirectionCount) % DirectionCount;
        }

        protected void Play(Clip next, float dt)
        {
            if (_clip != next)
            {
                _clip = next;
                _clipTime = 0f;
                return;
            }
            _clipTime += dt;
        }

        /// <param name="turnMargin">Extra degrees past the halfway point before the row changes, so a wobbling facing does not flicker.</param>
        /// <returns>False when there is no camera or sheet to draw with.</returns>
        protected bool Draw(Vector3 position, Vector3 forward, Color flash, float opacity = 1f, float turnMargin = 0f)
        {
            if (_camera == null) _camera = Camera.main;
            if (_camera == null || body == null || _clip == null || _clip.sheet == null) return false;

            float cameraYaw = _camera.transform.eulerAngles.y;
            float yaw = Mathf.Atan2(forward.x, forward.z) * Mathf.Rad2Deg - cameraYaw - 180f;
            if (Mathf.Abs(Mathf.DeltaAngle(yaw, CurrentDirection * 45f)) > 22.5f + turnMargin)
            {
                CurrentDirection = DirectionFor(forward, cameraYaw);
            }
            transform.SetPositionAndRotation(
                position - _camera.transform.forward * TowardCamera,
                Quaternion.Euler(0f, cameraYaw, 0f));

            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            _mpb.SetTexture(BaseMapId, _clip.sheet);
            _mpb.SetVector(BaseMapStId, CellSt(_clip.columns, Mathf.Min(_frame, _clip.columns - 1), CurrentDirection));
            _mpb.SetColor(FlashId, flash);
            _mpb.SetFloat(OpacityId, opacity);
            body.SetPropertyBlock(_mpb);
            return true;
        }

        public static Vector4 CellSt(int columns, int frame, int direction, int rows = DirectionCount)
        {
            return new Vector4(1f / columns, 1f / rows, (float)frame / columns, 1f - (direction + 1f) / rows);
        }

        /// <summary>Upright above the feet, flat on the floor below them. Local -Z points at the camera.</summary>
        public static Mesh BuildFoldedQuad(int cell, float pixelsPerUnit, Vector2 pivot, float pitchDegrees)
        {
            float size = cell / pixelsPerUnit;
            float left = -pivot.x * size;
            float right = left + size;
            float top = (1f - pivot.y) * size / Mathf.Cos(pitchDegrees * Mathf.Deg2Rad);
            float near = -pivot.y * size / Mathf.Sin(pitchDegrees * Mathf.Deg2Rad);
            var mesh = new Mesh
            {
                name = "SpriteFoldedQuad",
                vertices = new[]
                {
                    new Vector3(left, 0f, near), new Vector3(right, 0f, near),
                    new Vector3(left, 0f, 0f), new Vector3(right, 0f, 0f),
                    new Vector3(left, top, 0f), new Vector3(right, top, 0f)
                },
                uv = new[]
                {
                    new Vector2(0f, 0f), new Vector2(1f, 0f),
                    new Vector2(0f, pivot.y), new Vector2(1f, pivot.y),
                    new Vector2(0f, 1f), new Vector2(1f, 1f)
                },
                colors = new[] { Color.white, Color.white, Color.white, Color.white, Color.white, Color.white },
                triangles = new[] { 0, 2, 1, 1, 2, 3, 2, 4, 3, 3, 4, 5 }
            };
            mesh.RecalculateBounds();
            return mesh;
        }
    }
}
