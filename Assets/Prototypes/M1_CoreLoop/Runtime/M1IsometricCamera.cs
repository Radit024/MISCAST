using UnityEngine;

namespace Miscast.Prototypes.M1
{
    /// <summary>
    /// Frame-rate-independent three-quarter isometric follow camera with deadzone, look-ahead, snap-on-teleport, and trauma shake.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class M1IsometricCamera : MonoBehaviour
    {
        [SerializeField] private float pitchDegrees = 38f;
        [SerializeField] private float yawDegrees = 45f;
        [SerializeField] private float distance = 22f;
        [SerializeField] private float orthographicSize = 7.8f;
        [SerializeField] private float followRate = 8.5f;
        [SerializeField] private Vector2 deadzoneHalfExtents = new Vector2(0.55f, 0.55f);
        [SerializeField] private float lookAheadDistance = 0.75f;
        [SerializeField] private float traumaDecay = 1.8f;
        [SerializeField] private float maxShakeOffset = 0.42f;

        [SerializeField] private Transform initialTarget;

        private Camera _camera;
        private Transform _target;
        private M1PlayerController _boundPlayer;
        private Vector3 _focusPoint;
        private Vector3 _lastTargetPosition;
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

        public void ConfigureCameraDefaults()
        {
            if (_camera == null) _camera = GetComponent<Camera>();
            if (_camera == null) return;
            _camera.orthographic = true;
            _camera.orthographicSize = orthographicSize;
            _camera.clearFlags = CameraClearFlags.SolidColor;
            _camera.backgroundColor = new Color(0.071f, 0.071f, 0.078f);
            _camera.nearClipPlane = 0.3f;
            _camera.farClipPlane = 80f;
            transform.rotation = Quaternion.Euler(pitchDegrees, yawDegrees, 0f);
        }

        public void BindTarget(M1PlayerController player)
        {
            if (_boundPlayer != null)
            {
                _boundPlayer.ScreenShakeRequested -= AddTrauma;
            }

            _boundPlayer = player;
            _target = player != null ? player.transform : null;
            initialTarget = _target;

            ConfigureCameraDefaults();
            if (_boundPlayer != null)
            {
                if (Application.isPlaying)
                {
                    _boundPlayer.ScreenShakeRequested += AddTrauma;
                }
                SnapToTarget();
            }
        }

        private void OnDestroy()
        {
            if (_boundPlayer != null)
            {
                _boundPlayer.ScreenShakeRequested -= AddTrauma;
            }
        }

        public void AddTrauma(float amount)
        {
            _trauma = Mathf.Clamp01(_trauma + amount);
        }

        public void SnapToTarget()
        {
            if (_target == null && initialTarget != null) _target = initialTarget;
            if (_target == null) return;
            transform.rotation = Quaternion.Euler(pitchDegrees, yawDegrees, 0f);
            _focusPoint = _target.position + new Vector3(0f, 0.6f, 0f);
            _lastTargetPosition = _target.position;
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
            Vector3 approxVel = (targetPos - _lastTargetPosition) / dt;
            _lastTargetPosition = targetPos;

            Vector3 toTarget = targetPos - _focusPoint;
            Vector3 desiredFocus = _focusPoint;
            if (Mathf.Abs(toTarget.x) > deadzoneHalfExtents.x)
            {
                desiredFocus.x += (Mathf.Abs(toTarget.x) - deadzoneHalfExtents.x) * Mathf.Sign(toTarget.x);
            }
            if (Mathf.Abs(toTarget.z) > deadzoneHalfExtents.y)
            {
                desiredFocus.z += (Mathf.Abs(toTarget.z) - deadzoneHalfExtents.y) * Mathf.Sign(toTarget.z);
            }

            Vector3 planarVel = new Vector3(approxVel.x, 0f, approxVel.z);
            Vector3 lead = planarVel.sqrMagnitude > 0.25f ? planarVel.normalized * lookAheadDistance : Vector3.zero;
            Vector3 goalFocus = desiredFocus + lead;
            goalFocus.y = 0.6f;

            float t = 1f - Mathf.Exp(-followRate * dt);
            _focusPoint = Vector3.Lerp(_focusPoint, goalFocus, t);

            Vector3 shakeOffset = Vector3.zero;
            if (_trauma > 0f)
            {
                float shake = _trauma * _trauma * maxShakeOffset;
                float seedTime = Time.unscaledTime * 28f;
                float nx = (Mathf.PerlinNoise(seedTime, 0.1f) - 0.5f) * 2f;
                float ny = (Mathf.PerlinNoise(0.1f, seedTime) - 0.5f) * 2f;
                shakeOffset = (transform.right * nx + transform.up * ny) * shake;
                _trauma = Mathf.Max(0f, _trauma - traumaDecay * dt);
            }

            transform.rotation = Quaternion.Euler(pitchDegrees, yawDegrees, 0f);
            transform.position = (_focusPoint - transform.forward * distance) + shakeOffset;
        }
    }
}
