using UnityEngine;

namespace Miscast.Prototypes.M1
{
    /// <summary>
    /// Slow readable projectile fired by Spore-Spitter Zoner. Can be parried & reflected at 200% damage in Koi stance.
    /// </summary>
    public class M1EnemyProjectile : MonoBehaviour
    {
        private Vector3 _direction = Vector3.forward;
        private float _speed = 9.0f;
        private int _damage = 12;
        private float _lifetime = 4.0f;
        private float _arenaHalfExtent = 9.5f;
        private M1EnemyHealth _sourceEnemy;
        private Renderer _renderer;

        public bool IsReflected { get; private set; }
        public int CurrentDamage => _damage;

        public void Initialize(
            Vector3 direction,
            float speed,
            int damage,
            float arenaHalfExtent,
            M1EnemyHealth sourceEnemy)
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
                _renderer.material = M1PlayerController.CreateSafeMaterial(new Color(0.68f, 0.88f, 0.22f));
            }
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            transform.position += _direction * (_speed * dt);
            _lifetime -= dt;

            if (_lifetime <= 0f ||
                Mathf.Abs(transform.position.x) > _arenaHalfExtent + 1.2f ||
                Mathf.Abs(transform.position.z) > _arenaHalfExtent + 1.2f)
            {
                Destroy(gameObject);
                return;
            }

            CheckCollisions();
        }

        private void CheckCollisions()
        {
            Collider[] hits = Physics.OverlapSphere(transform.position, 0.35f);
            for (int i = 0; i < hits.Length; i++)
            {
                if (!IsReflected)
                {
                    M1PlayerController player = hits[i].GetComponentInParent<M1PlayerController>();
                    if (player == null || player.IsDead)
                    {
                        continue;
                    }

                    bool damaged = player.ReceiveIncomingAttack(_damage, "Spore-Spitter", _sourceEnemy, out bool wasParried);
                    if (wasParried)
                    {
                        ReflectTowardEnemy(player.Config.koiProjectileReflectDamageMultiplier);
                        return;
                    }

                    if (damaged)
                    {
                        Destroy(gameObject);
                        return;
                    }
                    // If player has dash i-frames, projectile passes harmlessly through without vanishing
                }
                else
                {
                    M1EnemyHealth enemy = hits[i].GetComponentInParent<M1EnemyHealth>();
                    if (enemy == null || enemy.IsDead)
                    {
                        continue;
                    }

                    enemy.ApplyDirectDamage(_damage, "Pantulan Proyektil Koi", _direction, 1.5f, ignoreFrontShield: true, canStagger: true);
                    Destroy(gameObject);
                    return;
                }
            }
        }

        private void ReflectTowardEnemy(float damageMultiplier)
        {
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
                M1PlayerController.ApplyMaterialColor(_renderer.material, new Color(0.12f, 0.80f, 0.86f));
            }
        }
    }
}
