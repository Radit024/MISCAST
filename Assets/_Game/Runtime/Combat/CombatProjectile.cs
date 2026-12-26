using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Enemy projectile supporting both Koi Active Parry (200% damage reflection) and Komainu Passive Attack/Dash Deflect (100% reflection).
    /// </summary>
    public class CombatProjectile : MonoBehaviour
    {
        public const float ObstacleRadius = 0.22f;

        private Vector3 _direction = Vector3.forward;
        private float _speed = 9.0f;
        private int _damage = 12;
        private float _lifetime = 4.2f;
        private float _arenaHalfExtent = 10.5f;
        private EnemyHealth _sourceEnemy;
        private Renderer _renderer;

        public bool IsReflected { get; private set; }
        public int CurrentDamage => _damage;

        public void Initialize(
            Vector3 direction,
            float speed,
            int damage,
            float arenaHalfExtent,
            EnemyHealth sourceEnemy,
            Color orbColor)
        {
            _direction = new Vector3(direction.x, 0f, direction.z).normalized;
            if (_direction.sqrMagnitude < 0.001f) _direction = Vector3.forward;
            _speed = speed;
            _damage = damage;
            _arenaHalfExtent = arenaHalfExtent;
            _sourceEnemy = sourceEnemy;
            IsReflected = false;

            SphereCollider col = GetComponent<SphereCollider>();
            if (col == null)
            {
                col = gameObject.AddComponent<SphereCollider>();
                col.isTrigger = true;
                col.radius = 0.28f;
            }

            _renderer = GetComponent<Renderer>();
            if (_renderer != null)
            {
                _renderer.material = SafeMaterialUtil.CreateRuntimeMaterial(orbColor);
            }
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            Vector3 previous = transform.position;
            transform.position += _direction * (_speed * dt);
            _lifetime -= dt;

            if (_lifetime <= 0f ||
                SolidObstacle.BlocksPath(previous, transform.position, ObstacleRadius) ||
                Mathf.Abs(transform.position.x) > _arenaHalfExtent + 1.5f ||
                Mathf.Abs(transform.position.z) > _arenaHalfExtent + 1.5f)
            {
                Destroy(gameObject);
                return;
            }

            CheckCollisions();
        }

        private void CheckCollisions()
        {
            Collider[] hits = Physics.OverlapSphere(transform.position, 0.36f);
            for (int i = 0; i < hits.Length; i++)
            {
                if (!IsReflected)
                {
                    PlayerActor player = hits[i].GetComponentInParent<PlayerActor>();
                    if (player == null || player.IsDead) continue;

                    // Priority 1 (D-011): Koi Active Parry reflects at 200% damage
                    bool hitLanded = player.ReceiveIncomingAttack(_damage, "Proyektil Spora", _sourceEnemy, out bool wasKoiParried);
                    if (wasKoiParried)
                    {
                        Reflect(player.Config.koiProjectileReflectMultiplier, new Color(0.12f, 0.80f, 0.88f));
                        return;
                    }

                    // Priority 2 (D-011): Komainu Sacred Step (passive dash deflect at 100% damage)
                    if (player.IsDashing && player.BoonLoadout != null && player.BoonLoadout.HasDashProjectileDeflect)
                    {
                        Reflect(1.0f, new Color(0.95f, 0.82f, 0.28f));
                        player.LogNotice("Langkah Suci Komainu memantulkan proyektil");
                        return;
                    }

                    if (hitLanded)
                    {
                        Destroy(gameObject);
                        return;
                    }
                }
                else
                {
                    EnemyHealth enemy = hits[i].GetComponentInParent<EnemyHealth>();
                    if (enemy == null || enemy.IsDead) continue;

                    enemy.ApplyDamage(_damage, "Pantulan Proyektil", _direction, 1.4f, ignoreFrontShield: true, canStagger: true);
                    Destroy(gameObject);
                    return;
                }
            }
        }

        public void Reflect(float damageMultiplier, Color reflectedColor)
        {
            if (IsReflected) return;
            IsReflected = true;
            _damage = Mathf.Max(1, Mathf.RoundToInt(_damage * damageMultiplier));
            _speed *= 1.35f;
            _lifetime = 3.5f;

            if (_sourceEnemy != null && !_sourceEnemy.IsDead)
            {
                Vector3 toSource = _sourceEnemy.transform.position - transform.position;
                toSource.y = 0f;
                _direction = toSource.sqrMagnitude > 0.01f ? toSource.normalized : -_direction;
            }
            else
            {
                _direction = -_direction;
            }

            if (_renderer != null)
            {
                SafeMaterialUtil.SetColor(_renderer.material, reflectedColor);
            }
        }
    }
}
