using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Painted ring on the floor under the hero. It shows the stance, grows while a Stance Burst is ready, and marks the Koi parry window.
    /// </summary>
    public class StanceRing : MonoBehaviour
    {
        /// <summary>Cells of the sheet, from the left. Matches paint_attack_fx.py.</summary>
        public enum Look
        {
            Kitsune,
            Koi,
            Parry
        }

        public const int SheetColumns = 3;
        public const float RestDiameter = 1.7f;
        public const float BurstReadyDiameter = 2.4f;
        public const float ParryDiameter = 2.4f;
        private const float DegreesPerSecond = 40f;
        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");

        private Renderer _renderer;
        private MaterialPropertyBlock _mpb;
        private float _spin;

        public Look CurrentLook { get; private set; }
        public bool Visible => _renderer != null && _renderer.enabled;

        public static StanceRing Create(Transform parent, Material sheet)
        {
            GameObject quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
            quad.name = "Visual_StanceRing";
            SafeMaterialUtil.RemoveColliderSafe(quad);
            quad.transform.SetParent(parent, false);
            quad.transform.localPosition = new Vector3(0f, 0.06f, 0f);   // above the pools and danger rings
            StanceRing ring = quad.AddComponent<StanceRing>();
            ring._renderer = quad.GetComponent<Renderer>();
            ring._renderer.sharedMaterial = sheet;
            return ring;
        }

        public void Hide() => _renderer.enabled = false;

        public void Show(Look look, float diameter)
        {
            CurrentLook = look;
            _renderer.enabled = true;
            transform.localScale = Vector3.one * diameter;

            // The tails trail behind a clockwise turn, the koi swim the other way
            _spin += (look == Look.Kitsune ? 1f : -1f) * DegreesPerSecond * Time.deltaTime;
            transform.rotation = Quaternion.Euler(90f, _spin, 0f);

            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            _mpb.SetVector(BaseMapStId, SpriteBillboard.CellSt(SheetColumns, (int)look, 0, rows: 1));
            _renderer.SetPropertyBlock(_mpb);
        }
    }
}
