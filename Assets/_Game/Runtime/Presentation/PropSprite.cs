using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// A prop baked from the one angle the game camera sees (ArtSource/Blender/render_props.py).
    /// Each column of the sheet is a state, such as stocked and sold out.
    /// </summary>
    public class PropSprite : MonoBehaviour
    {
        // Less than the characters' offset, so their feet win where both lie flat on the floor
        private const float TowardCamera = 0.2f;

        [SerializeField] private MeshRenderer body;
        [SerializeField] private int states = 1;

        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");
        private MaterialPropertyBlock _mpb;
        private Camera _camera;

        public int State { get; private set; }

        public void Configure(int stateCount, MeshRenderer bodyRenderer)
        {
            states = stateCount;
            body = bodyRenderer;
        }

        public void SetState(int state)
        {
            State = Mathf.Clamp(state, 0, states - 1);
            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            _mpb.SetVector(BaseMapStId, SpriteBillboard.CellSt(states, State, 0, rows: 1));
            body.SetPropertyBlock(_mpb);
        }

        private void LateUpdate()
        {
            if (_camera == null) _camera = Camera.main;
            if (_camera == null || transform.parent == null) return;
            transform.SetPositionAndRotation(
                transform.parent.position - _camera.transform.forward * TowardCamera,
                Quaternion.Euler(0f, _camera.transform.eulerAngles.y, 0f));
        }
    }
}
