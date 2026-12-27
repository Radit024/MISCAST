using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// A prop baked from the one angle the game camera sees (ArtSource/Blender/render_props.py).
    /// Each column of the sheet is a state, such as stocked and sold out.
    /// </summary>
    public class PropSprite : MonoBehaviour
    {
        [SerializeField] private MeshRenderer body;
        [SerializeField] private int states = 1;
        [SerializeField] private int state;
        [Tooltip("Less than the characters' offset, so their feet win where both lie flat on the floor.")]
        [SerializeField] private float towardCamera = 0.2f;

        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");
        private MaterialPropertyBlock _mpb;
        private Camera _camera;

        public int State => state;

        /// <summary>Raise it for props that always stand in front of the characters.</summary>
        public float TowardCamera { get => towardCamera; set => towardCamera = value; }

        public void Configure(int stateCount, MeshRenderer bodyRenderer)
        {
            states = stateCount;
            body = bodyRenderer;
        }

        private void OnEnable()
        {
            if (body != null) SetState(state);
        }

        public void SetState(int newState)
        {
            state = Mathf.Clamp(newState, 0, states - 1);
            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            _mpb.SetVector(BaseMapStId, SpriteBillboard.CellSt(states, state, 0, rows: 1));
            body.SetPropertyBlock(_mpb);
        }

        private void LateUpdate()
        {
            if (_camera == null) _camera = Camera.main;
            if (_camera == null || transform.parent == null) return;
            transform.SetPositionAndRotation(
                transform.parent.position - _camera.transform.forward * towardCamera,
                Quaternion.Euler(0f, _camera.transform.eulerAngles.y, 0f));
        }
    }
}
