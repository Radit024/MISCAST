using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Row of fox flames over an enemy, one per Kitsunebi stack. They turn white-hot when the next Kitsune hit explodes.
    /// </summary>
    public class KitsunebiMarks : MonoBehaviour
    {
        // These match paint_attack_fx.py
        public const int SheetFrames = 6;
        public const int SheetRows = 2;
        public const int Count = 3;
        private const float FlameSize = 0.5f;
        private const float Spacing = 0.36f;
        private const float FramesPerSecond = 9f;
        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");

        private readonly Renderer[] _marks = new Renderer[Count];
        private bool _painted;
        private MaterialPropertyBlock _mpb;
        private Camera _camera;

        public int VisibleCount { get; private set; }
        public bool IsWhiteHot => VisibleCount >= Count;

        /// <param name="flames">Painted flame sheet. Null: plain orange cubes.</param>
        public static KitsunebiMarks Create(Transform parent, float height, Material flames)
        {
            GameObject go = new GameObject("Visual_Kitsunebi");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(0f, height, 0f);
            KitsunebiMarks marks = go.AddComponent<KitsunebiMarks>();
            marks._painted = flames != null;
            for (int i = 0; i < Count; i++)
            {
                GameObject mark = GameObject.CreatePrimitive(marks._painted ? PrimitiveType.Quad : PrimitiveType.Cube);
                mark.name = $"Mark_{i + 1}";
                SafeMaterialUtil.RemoveColliderSafe(mark);
                mark.transform.SetParent(go.transform, false);
                mark.transform.localPosition = new Vector3((i - 1) * Spacing, 0f, 0f);
                mark.transform.localScale = Vector3.one * (marks._painted ? FlameSize : 0.17f);
                Renderer renderer = mark.GetComponent<Renderer>();
                if (marks._painted) renderer.sharedMaterial = flames;
                else renderer.material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.92f, 0.42f, 0.10f));
                renderer.enabled = false;
                marks._marks[i] = renderer;
            }
            return marks;
        }

        public void SetStacks(int stacks)
        {
            VisibleCount = Mathf.Clamp(stacks, 0, Count);
            for (int i = 0; i < Count; i++) _marks[i].enabled = i < VisibleCount;
        }

        private void LateUpdate()
        {
            if (VisibleCount == 0) return;
            if (_camera == null) _camera = Camera.main;
            if (_camera != null) transform.rotation = _camera.transform.rotation;   // stays level while the enemy turns
            if (!_painted) return;

            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            for (int i = 0; i < VisibleCount; i++)
            {
                int frame = (Mathf.FloorToInt(Time.time * FramesPerSecond) + i * 2) % SheetFrames;   // out of step with each other
                _mpb.SetVector(BaseMapStId, SpriteBillboard.CellSt(SheetFrames, frame, IsWhiteHot ? 1 : 0, SheetRows));
                _marks[i].SetPropertyBlock(_mpb);
            }
        }
    }
}
