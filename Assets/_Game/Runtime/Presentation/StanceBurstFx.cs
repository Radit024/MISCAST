using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// One Stance Burst painted on the floor. It stays where the burst went off, with its edge on the real radius, and removes itself.
    /// </summary>
    public class StanceBurstFx : MonoBehaviour
    {
        // Both match paint_attack_fx.py: frames per row, and half cell / painted radius
        public const int SheetFrames = 8;
        public const float SheetMargin = 1.04f;
        private const float FramesPerSecond = 22f;
        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");

        private Renderer _renderer;
        private MaterialPropertyBlock _mpb;
        private StanceId _stance;
        private float _age;

        public static StanceBurstFx Spawn(Vector3 position, float radius, StanceId stance, Material sheet)
        {
            GameObject quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
            quad.name = "Fx_StanceBurst";
            SafeMaterialUtil.RemoveColliderSafe(quad);
            quad.transform.SetPositionAndRotation(new Vector3(position.x, 0.07f, position.z), Quaternion.Euler(90f, 0f, 0f));
            quad.transform.localScale = Vector3.one * (radius * 2f * SheetMargin);
            StanceBurstFx fx = quad.AddComponent<StanceBurstFx>();
            fx._renderer = quad.GetComponent<Renderer>();
            fx._renderer.sharedMaterial = sheet;
            fx._stance = stance;
            fx.Draw(0);
            return fx;
        }

        private void Draw(int frame)
        {
            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            _mpb.SetVector(BaseMapStId, SpriteBillboard.CellSt(SheetFrames, frame, _stance == StanceId.Kitsune ? 0 : 1, rows: 2));
            _renderer.SetPropertyBlock(_mpb);
        }

        private void Update()
        {
            _age += Time.deltaTime;
            int frame = Mathf.FloorToInt(_age * FramesPerSecond);
            if (frame >= SheetFrames) Destroy(gameObject);
            else Draw(frame);
        }
    }
}
