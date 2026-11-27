using UnityEngine;

namespace Miscast.Game
{
    [RequireComponent(typeof(Camera))]
    public class IsometricFollowCamera : MonoBehaviour
    {
        [SerializeField] private float pitchDegrees = 38f;
        [SerializeField] private float yawDegrees = 45f;
        [SerializeField] private float distance = 23f;
        [SerializeField] private float orthographicSize = 8.4f;
        [SerializeField] private float followRate = 8.5f;
        [SerializeField] private Vector2 deadzoneHalfExtents = new Vector2(0.55f, 0.55f);
        [SerializeField] private float lookAheadDistance = 0.75f;
        [SerializeField] private float traumaDecay = 1.8f;
        [SerializeField] private float maxShakeOffset = 0.42f;
        [SerializeField] private Transform initialTarget;
        [SerializeField] private GameEventBusSO eventBus;

        private Camera _camera;
        private Transform _target;
        private Vector3 _focusPoint;
        private Vector3 _lastTargetPos;
        private float _trauma;

        private void Awake()
        {
            _camera = GetComponent<Camera>();
            ConfigureCameraDefaults();
            if (_target == null && initialTarget != null)
            {
                _target = initialTarget;
                SnapToTarget();
            }
        }

        private void OnEnable()
        {
            if (eventBus != null) eventBus.ScreenShakeRequested += AddTrauma;
        }

        private void OnDisable()
        {
            if (eventBus != null) eventBus.ScreenShakeRequested -= AddTrauma;
        }

        public void ConfigureCameraDefaults()
        {
            if (_camera == null) _camera = GetComponent<Camera>();
            if (_camera == null) return;
            _camera.orthographic = true;
            _camera.orthographicSize = orthographicSize;
            _camera.clearFlags = CameraClearFlags.SolidColor;
            _camera.backgroundColor = new Color(0.071f, 0.071f, 0.078f); // #121212
            _camera.nearClipPlane = 0.3f;
            _camera.farClipPlane = 90f;
            transform.rotation = Quaternion.Euler(pitchDegrees, yawDegrees, 0f);
        }

        public void Bind(PlayerActor player, GameEventBusSO bus)
        {
            if (eventBus != null) eventBus.ScreenShakeRequested -= AddTrauma;
            eventBus = bus;
            if (eventBus != null && Application.isPlaying)
            {
                eventBus.ScreenShakeRequested += AddTrauma;
            }

            _target = player != null ? player.transform : null;
            initialTarget = _target;
            ConfigureCameraDefaults();
            SnapToTarget();
        }

        public void AddTrauma(float amount) => _trauma = Mathf.Clamp01(_trauma + amount);

        public void SnapToTarget()
        {
            if (_target == null && initialTarget != null) _target = initialTarget;
            if (_target == null) return;
            transform.rotation = Quaternion.Euler(pitchDegrees, yawDegrees, 0f);
            _focusPoint = _target.position + new Vector3(0f, 0.6f, 0f);
            _lastTargetPos = _target.position;
            transform.position = _focusPoint - transform.forward * distance;
        }

        private void LateUpdate()
        {
            if (_target == null)
            {
                if (initialTarget != null) _target = initialTarget;
                else return;
            }

            float dt = Time.deltaTime;
            if (dt <= 0f) return;

            Vector3 targetPos = _target.position;
            Vector3 vel = (targetPos - _lastTargetPos) / dt;
            _lastTargetPos = targetPos;

            Vector3 toTarget = targetPos - _focusPoint;
            Vector3 desired = _focusPoint;
            if (Mathf.Abs(toTarget.x) > deadzoneHalfExtents.x)
            {
                desired.x += (Mathf.Abs(toTarget.x) - deadzoneHalfExtents.x) * Mathf.Sign(toTarget.x);
            }
            if (Mathf.Abs(toTarget.z) > deadzoneHalfExtents.y)
            {
                desired.z += (Mathf.Abs(toTarget.z) - deadzoneHalfExtents.y) * Mathf.Sign(toTarget.z);
            }

            Vector3 planarVel = new Vector3(vel.x, 0f, vel.z);
            Vector3 lead = planarVel.sqrMagnitude > 0.25f ? planarVel.normalized * lookAheadDistance : Vector3.zero;
            Vector3 goal = desired + lead;
            goal.y = 0.6f;

            float t = 1f - Mathf.Exp(-followRate * dt);
            _focusPoint = Vector3.Lerp(_focusPoint, goal, t);

            Vector3 shakeOffset = Vector3.zero;
            if (_trauma > 0f)
            {
                float shake = _trauma * _trauma * maxShakeOffset;
                float sTime = Time.unscaledTime * 28f;
                float nx = (Mathf.PerlinNoise(sTime, 0.1f) - 0.5f) * 2f;
                float ny = (Mathf.PerlinNoise(0.1f, sTime) - 0.5f) * 2f;
                shakeOffset = (transform.right * nx + transform.up * ny) * shake;
                _trauma = Mathf.Max(0f, _trauma - traumaDecay * dt);
            }

            transform.rotation = Quaternion.Euler(pitchDegrees, yawDegrees, 0f);
            transform.position = (_focusPoint - transform.forward * distance) + shakeOffset;
        }
    }
}
