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
        private Renderer _discRenderer;

        public void Initialize(float radius, int tickDamage, float lifetimeSeconds = -1f)
        {
            _radius = Mathf.Max(0.8f, radius);
            _tickDamage = Mathf.Max(1, tickDamage);
            _lifetime = lifetimeSeconds;
            _armWarmupSeconds = 0.65f;
            _damageCooldown = 0f;

            GameObject disc = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            disc.name = "Visual_SporePool";
            SafeMaterialUtil.RemoveColliderSafe(disc);
            disc.transform.SetParent(transform, false);
            disc.transform.localPosition = new Vector3(0f, 0.03f, 0f);
            disc.transform.localScale = new Vector3(_radius * 2f, 0.02f, _radius * 2f);
            _discRenderer = disc.GetComponent<Renderer>();
            _discRenderer.material = SafeMaterialUtil.CreateRuntimeMaterial(new Color(0.45f, 0.72f, 0.16f, 0.65f));
        }

        private void Update()
        {
            float dt = Time.deltaTime;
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
