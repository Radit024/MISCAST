using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Floor warning for melee attacks. Its scale is the hit diameter, and the painted fill reaches the rim as the hit lands.
    /// </summary>
    public class MeleeDangerRing : MonoBehaviour
    {
        // Both match paint_attack_fx.py: frames in the strip, and half cell / painted radius
        public const int SheetFrames = 12;
        public const float SheetMargin = 1.06f;
        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");

        private Renderer _painted;
        private MaterialPropertyBlock _mpb;

        public int CurrentFrame { get; private set; }

        /// <param name="surface">Painted ring material. Null: a plain red disc.</param>
        public static MeleeDangerRing Create(Transform parent, Material surface)
        {
            GameObject go = new GameObject("Visual_DangerRing");
            go.transform.SetParent(parent, false);
            MeleeDangerRing ring = go.AddComponent<MeleeDangerRing>();

            GameObject visual = GameObject.CreatePrimitive(surface != null ? PrimitiveType.Quad : PrimitiveType.Cylinder);
            visual.name = "Surface";
            SafeMaterialUtil.RemoveColliderSafe(visual);
            visual.transform.SetParent(go.transform, false);
            Renderer renderer = visual.GetComponent<Renderer>();
            if (surface != null)
            {
                visual.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
                visual.transform.localScale = Vector3.one * SheetMargin;
                renderer.sharedMaterial = surface;
                ring._painted = renderer;
            }
            else
            {
                visual.transform.localScale = new Vector3(1f, 0.004f, 1f);
                renderer.material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.86f, 0.24f, 0.18f, 0.55f));
            }
            go.SetActive(false);
            return ring;
        }

        public void Place(Vector3 center, float hitRadius)
        {
            transform.position = new Vector3(center.x, 0.04f, center.z);
            transform.localScale = Vector3.one * (hitRadius * 2f);
        }

        /// <param name="progress">0 when the wind-up starts, 1 when the hit lands.</param>
        public void SetProgress(float progress)
        {
            CurrentFrame = Mathf.Clamp(Mathf.FloorToInt(progress * SheetFrames), 0, SheetFrames - 1);
            if (_painted == null) return;
            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            _mpb.SetVector(BaseMapStId, SpriteBillboard.CellSt(SheetFrames, CurrentFrame, 0, rows: 1));
            _painted.SetPropertyBlock(_mpb);
        }
    }
}
