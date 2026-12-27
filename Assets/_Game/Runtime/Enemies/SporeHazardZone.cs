using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Withered Fairy Forest environmental hazard pool (and Titania Phase 2 root-spore eruption).
    /// Pulses a readable warning before ticking poison damage unless the player dashes over it.
    /// </summary>
    public class SporeHazardZone : MonoBehaviour
    {
        private float _radius = 1.8f;
        private int _tickDamage = 6;
        private float _tickInterval = 0.75f;
        private float _lifetime = -1f; // < 0 means permanent for the room
        private float _armWarmupSeconds = 0.65f;
        private float _damageCooldown;

        // Both match paint_spore_pool.py: frames in the strip, and half cell / painted radius
        public const int SheetFrames = 8;
        public const float SheetMargin = 1.12f;
        private const float WarmupSeconds = 0.65f;
        private const float FramesPerSecond = 5f;
        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");
        private static readonly int OpacityId = Shader.PropertyToID("_Opacity");
        private Renderer _surface;
        private MaterialPropertyBlock _mpb;
        private float _age;

        /// <param name="surface">Animated pool material. Null: a plain green disc.</param>
        public void Initialize(float radius, int tickDamage, float lifetimeSeconds = -1f, Material surface = null)
        {
            _radius = Mathf.Max(0.8f, radius);
            _tickDamage = Mathf.Max(1, tickDamage);
            _lifetime = lifetimeSeconds;
            _armWarmupSeconds = WarmupSeconds;
            _damageCooldown = 0f;

            if (surface != null)
            {
                BuildSurface(surface);
                return;
            }

            GameObject disc = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            disc.name = "Visual_SporePool";
            SafeMaterialUtil.RemoveColliderSafe(disc);
            disc.transform.SetParent(transform, false);
            disc.transform.localPosition = new Vector3(0f, 0.03f, 0f);
            disc.transform.localScale = new Vector3(_radius * 2f, 0.02f, _radius * 2f);
            disc.GetComponent<Renderer>().material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.45f, 0.72f, 0.16f, 0.65f));
        }

        private void BuildSurface(Material surface)
        {
            GameObject quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
            quad.name = "Visual_SporePool";
            SafeMaterialUtil.RemoveColliderSafe(quad);
            quad.transform.SetParent(transform, false);
            quad.transform.localPosition = new Vector3(0f, 0.02f, 0f);   // below the stance and danger rings
            // Pools in one room should not look or bubble alike
            float variety = Mathf.Repeat(transform.position.x * 0.37f + transform.position.z * 0.61f, 1f);
            quad.transform.localRotation = Quaternion.Euler(90f, variety * 360f, 0f);
            quad.transform.localScale = Vector3.one * (_radius * 2f * SheetMargin);
            _surface = quad.GetComponent<Renderer>();
            _surface.sharedMaterial = surface;
            _age = variety * SheetFrames / FramesPerSecond;
            DrawSurface();
        }

        private void DrawSurface()
        {
            if (_surface == null) return;
            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            int frame = Mathf.FloorToInt(_age * FramesPerSecond) % SheetFrames;
            _mpb.SetVector(BaseMapStId, SpriteBillboard.CellSt(SheetFrames, frame, 0, rows: 1));
            // Faint until it can hurt
            _mpb.SetFloat(OpacityId, _armWarmupSeconds > 0f ? Mathf.Lerp(0.55f, 0.25f, _armWarmupSeconds / WarmupSeconds) : 1f);
            _surface.SetPropertyBlock(_mpb);
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            _age += dt;
            DrawSurface();
            if (_lifetime > 0f)
            {
                _lifetime -= dt;
                if (_lifetime <= 0f)
                {
                    Destroy(gameObject);
                    return;
                }
            }

            if (_armWarmupSeconds > 0f)
            {
                _armWarmupSeconds -= dt;
                return;
            }

            if (_damageCooldown > 0f)
            {
                _damageCooldown -= dt;
                return;
            }

            Collider[] hits = Physics.OverlapSphere(transform.position, _radius);
            for (int i = 0; i < hits.Length; i++)
            {
                PlayerActor player = hits[i].GetComponentInParent<PlayerActor>();
                if (player == null || player.IsDead || player.HasDashIFrames) continue;

                player.ReceiveIncomingAttack(_tickDamage, "Kolam Spora Layu", null, out _);
                _damageCooldown = _tickInterval;
                break;
            }
        }
    }
}
