using UnityEngine;
using UnityEngine.InputSystem;

namespace Miscast.Prototypes.M1
{
    /// <summary>
    /// Self-contained Input System reader for Prototype M1 (Keyboard+Mouse, Gamepad, and programmatic test injection).
    /// Runs before gameplay scripts so Interact/QuickRestart still work when the player is dead on the summary overlay.
    /// </summary>
    [DefaultExecutionOrder(-100)]
    public class M1InputReader : MonoBehaviour
    {
        private InputAction _moveAction;
        private InputAction _aimStickAction;
        private InputAction _attackAction;
        private InputAction _specialAction;
        private InputAction _dashAction;
        private InputAction _switchStanceAction;
        private InputAction _interactAction;
        private InputAction _quickRestartAction;

        private bool _useTestOverride;
        private Vector2 _overrideMove;
        private Vector3 _overrideAimWorldDirection = Vector3.forward;
        private bool _hasOverrideAim;
        private bool _queuedAttack;
        private bool _queuedSpecial;
        private bool _queuedDash;
        private bool _queuedSwitchStance;
        private bool _queuedInteract;
        private bool _queuedQuickRestart;

        public Vector2 MoveInput { get; private set; }
        public bool AttackPressedThisFrame { get; private set; }
        public bool SpecialPressedThisFrame { get; private set; }
        public bool DashPressedThisFrame { get; private set; }
        public bool SwitchStancePressedThisFrame { get; private set; }
        public bool InteractPressedThisFrame { get; private set; }
        public bool QuickRestartPressedThisFrame { get; private set; }

        private void Awake()
        {
            BuildActions();
        }

        private void Update()
        {
            PollInput();
        }

        private void OnEnable()
        {
            if (_moveAction == null)
            {
                BuildActions();
            }

            _moveAction.Enable();
            _aimStickAction.Enable();
            _attackAction.Enable();
            _specialAction.Enable();
            _dashAction.Enable();
            _switchStanceAction.Enable();
            _interactAction.Enable();
            _quickRestartAction.Enable();
        }

        private void OnDisable()
        {
            _moveAction?.Disable();
            _aimStickAction?.Disable();
            _attackAction?.Disable();
            _specialAction?.Disable();
            _dashAction?.Disable();
            _switchStanceAction?.Disable();
            _interactAction?.Disable();
            _quickRestartAction?.Disable();
        }

        private void OnDestroy()
        {
            _moveAction?.Dispose();
            _aimStickAction?.Dispose();
            _attackAction?.Dispose();
            _specialAction?.Dispose();
            _dashAction?.Dispose();
            _switchStanceAction?.Dispose();
            _interactAction?.Dispose();
            _quickRestartAction?.Dispose();
        }

        private void BuildActions()
        {
            _moveAction = new InputAction("Move", InputActionType.Value);
            var wasd = _moveAction.AddCompositeBinding("2DVector");
            wasd.With("Up", "<Keyboard>/w");
            wasd.With("Down", "<Keyboard>/s");
            wasd.With("Left", "<Keyboard>/a");
            wasd.With("Right", "<Keyboard>/d");
            var arrows = _moveAction.AddCompositeBinding("2DVector");
            arrows.With("Up", "<Keyboard>/upArrow");
            arrows.With("Down", "<Keyboard>/downArrow");
            arrows.With("Left", "<Keyboard>/leftArrow");
            arrows.With("Right", "<Keyboard>/rightArrow");
            _moveAction.AddBinding("<Gamepad>/leftStick");

            _aimStickAction = new InputAction("AimStick", InputActionType.Value, "<Gamepad>/rightStick");

            _attackAction = new InputAction("Attack", InputActionType.Button);
            _attackAction.AddBinding("<Mouse>/leftButton");
            _attackAction.AddBinding("<Keyboard>/j");
            _attackAction.AddBinding("<Gamepad>/buttonWest");

            _specialAction = new InputAction("Special", InputActionType.Button);
            _specialAction.AddBinding("<Mouse>/rightButton");
            _specialAction.AddBinding("<Keyboard>/k");
            _specialAction.AddBinding("<Gamepad>/buttonEast");

            _dashAction = new InputAction("Dash", InputActionType.Button);
            _dashAction.AddBinding("<Keyboard>/space");
            _dashAction.AddBinding("<Keyboard>/leftShift");
            _dashAction.AddBinding("<Gamepad>/buttonSouth");

            _switchStanceAction = new InputAction("SwitchStance", InputActionType.Button);
            _switchStanceAction.AddBinding("<Keyboard>/q");
            _switchStanceAction.AddBinding("<Keyboard>/tab");
            _switchStanceAction.AddBinding("<Gamepad>/rightShoulder");

            _interactAction = new InputAction("Interact", InputActionType.Button);
            _interactAction.AddBinding("<Keyboard>/e");
            _interactAction.AddBinding("<Keyboard>/enter");
            _interactAction.AddBinding("<Gamepad>/buttonNorth");

            _quickRestartAction = new InputAction("QuickRestart", InputActionType.Button);
            _quickRestartAction.AddBinding("<Keyboard>/r");
            _quickRestartAction.AddBinding("<Gamepad>/select");
        }

        public void PollInput()
        {
            if (_useTestOverride)
            {
                MoveInput = Vector2.ClampMagnitude(_overrideMove, 1f);
            }
            else
            {
                MoveInput = Vector2.ClampMagnitude(_moveAction.ReadValue<Vector2>(), 1f);
            }

            AttackPressedThisFrame = _queuedAttack || (!_useTestOverride && _attackAction.WasPressedThisFrame());
            SpecialPressedThisFrame = _queuedSpecial || (!_useTestOverride && _specialAction.WasPressedThisFrame());
            DashPressedThisFrame = _queuedDash || (!_useTestOverride && _dashAction.WasPressedThisFrame());
            SwitchStancePressedThisFrame = _queuedSwitchStance || (!_useTestOverride && _switchStanceAction.WasPressedThisFrame());
            InteractPressedThisFrame = _queuedInteract || (!_useTestOverride && _interactAction.WasPressedThisFrame());
            QuickRestartPressedThisFrame = _queuedQuickRestart || (!_useTestOverride && _quickRestartAction.WasPressedThisFrame());

            _queuedAttack = false;
            _queuedSpecial = false;
            _queuedDash = false;
            _queuedSwitchStance = false;
            _queuedInteract = false;
            _queuedQuickRestart = false;
        }

        public Vector3 ResolveAimDirection(Vector3 playerWorldPos, Camera activeCamera, Vector3 fallbackForward)
        {
            if (_hasOverrideAim && _overrideAimWorldDirection.sqrMagnitude > 0.001f)
            {
                Vector3 flat = new Vector3(_overrideAimWorldDirection.x, 0f, _overrideAimWorldDirection.z);
                return flat.sqrMagnitude > 0.001f ? flat.normalized : fallbackForward;
            }

            if (_aimStickAction != null)
            {
                Vector2 stick = _aimStickAction.ReadValue<Vector2>();
                if (stick.sqrMagnitude > 0.08f)
                {
                    return IsometricInputToWorld(stick, activeCamera);
                }
            }

            if (!_useTestOverride && Mouse.current != null && activeCamera != null)
            {
                Vector2 mousePos = Mouse.current.position.ReadValue();
                Ray ray = activeCamera.ScreenPointToRay(mousePos);
                Plane groundPlane = new Plane(Vector3.up, new Vector3(0f, playerWorldPos.y, 0f));
                if (groundPlane.Raycast(ray, out float enter))
                {
                    Vector3 hit = ray.GetPoint(enter);
                    Vector3 toHit = new Vector3(hit.x - playerWorldPos.x, 0f, hit.z - playerWorldPos.z);
                    if (toHit.sqrMagnitude > 0.02f)
                    {
                        return toHit.normalized;
                    }
                }
            }

            return fallbackForward;
        }

        public static Vector3 IsometricInputToWorld(Vector2 input, Camera activeCamera)
        {
            if (input.sqrMagnitude < 0.0001f)
            {
                return Vector3.zero;
            }

            Vector3 forward;
            Vector3 right;
            if (activeCamera != null)
            {
                forward = Vector3.ProjectOnPlane(activeCamera.transform.forward, Vector3.up).normalized;
                right = Vector3.ProjectOnPlane(activeCamera.transform.right, Vector3.up).normalized;
            }
            else
            {
                // Default 45-degree isometric basis when running headless without a camera
                forward = new Vector3(1f, 0f, 1f).normalized;
                right = new Vector3(1f, 0f, -1f).normalized;
            }

            Vector3 world = right * input.x + forward * input.y;
            return world.sqrMagnitude > 1f ? world.normalized : world;
        }

        // Programmatic test controls
        public void SetTestMode(bool enabled) => _useTestOverride = enabled;
        public void SetMoveOverride(Vector2 move) { _useTestOverride = true; _overrideMove = move; }
        public void SetAimOverride(Vector3 worldDirection) { _hasOverrideAim = true; _overrideAimWorldDirection = worldDirection; }
        public void ClearAimOverride() => _hasOverrideAim = false;
        public void InjectAttack() => _queuedAttack = true;
        public void InjectSpecial() => _queuedSpecial = true;
        public void InjectDash() => _queuedDash = true;
        public void InjectSwitchStance() => _queuedSwitchStance = true;
        public void InjectInteract() => _queuedInteract = true;
        public void InjectQuickRestart() => _queuedQuickRestart = true;
    }
}
