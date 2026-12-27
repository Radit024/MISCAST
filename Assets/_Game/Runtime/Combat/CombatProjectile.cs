using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Enemy projectile supporting both Koi Active Parry (200% damage reflection) and Komainu Passive Attack/Dash Deflect (100% reflection).
    /// </summary>
    public class CombatProjectile : MonoBehaviour
    {
        /// <summary>Rows of the painted sheet, from the top.</summary>
        public enum Look
        {
            Spore,
            KoiReflected,
            KomainuReflected
        }

        public const float ObstacleRadius = 0.22f;

        // These match paint_attack_fx.py: frames per row, rows, and where the head sits (0 = centre, 1 = right edge)
        public const int SheetFrames = 6;
        public const int SheetRows = 3;
        private const float SheetHeadX = 0.42f;
        private const float SpriteSize = 1.5f;
        private const float FramesPerSecond = 14f;
        private static readonly int BaseMapStId = Shader.PropertyToID("_BaseMap_ST");

        private Vector3 _direction = Vector3.forward;
        private float _speed = 9.0f;
        private int _damage = 12;
        private float _lifetime = 4.2f;
        private float _arenaHalfExtent = 10.5f;
        private EnemyHealth _sourceEnemy;
        private Renderer _renderer;
        private Transform _sprite;
        private Renderer _spriteRenderer;
        private MaterialPropertyBlock _mpb;
        private Camera _camera;
        private float _age;

        public bool IsReflected { get; private set; }
        public int CurrentDamage => _damage;
        public Look CurrentLook { get; private set; }

        public void Initialize(
            Vector3 direction,
            float speed,
            int damage,
            float arenaHalfExtent,
            EnemyHealth sourceEnemy,
            Color orbColor,
            Material sheet = null)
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
            if (sheet != null) BuildSprite(sheet);
        }

        private void BuildSprite(Material sheet)
        {
            if (_renderer != null) _renderer.enabled = false;   // the sphere stays for its collider
            GameObject quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
            quad.name = "Visual_SporeBolt";
            SafeMaterialUtil.RemoveColliderSafe(quad);
            _sprite = quad.transform;
            _sprite.SetParent(transform, false);
            _sprite.localScale = Vector3.one * (SpriteSize / Mathf.Max(0.01f, transform.lossyScale.x));
            _spriteRenderer = quad.GetComponent<Renderer>();
            _spriteRenderer.sharedMaterial = sheet;
            DrawSprite();
        }

        private void DrawSprite()
        {
            if (_sprite == null) return;
            if (_camera == null) _camera = Camera.main;
            if (_camera != null)
            {
                Transform cam = _camera.transform;
                float angle = Mathf.Atan2(Vector3.Dot(_direction, cam.up), Vector3.Dot(_direction, cam.right)) * Mathf.Rad2Deg;
                Quaternion facing = cam.rotation * Quaternion.Euler(0f, 0f, angle);
                // The head, not the middle of the cell, marks where the projectile hits
                _sprite.SetPositionAndRotation(transform.position - facing * Vector3.right * (SheetHeadX * SpriteSize * 0.5f), facing);
            }
            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            int frame = Mathf.FloorToInt(_age * FramesPerSecond) % SheetFrames;
            _mpb.SetVector(BaseMapStId, SpriteBillboard.CellSt(SheetFrames, frame, (int)CurrentLook, SheetRows));
            _spriteRenderer.SetPropertyBlock(_mpb);
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            Vector3 previous = transform.position;
            transform.position += _direction * (_speed * dt);
            _lifetime -= dt;
            _age += dt;

            if (_lifetime <= 0f ||
                SolidObstacle.BlocksPath(previous, transform.position, ObstacleRadius) ||
                Mathf.Abs(transform.position.x) > _arenaHalfExtent + 1.5f ||
                Mathf.Abs(transform.position.z) > _arenaHalfExtent + 1.5f)
            {
                Destroy(gameObject);
                return;
            }

            CheckCollisions();
            DrawSprite();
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
                        Reflect(player.Config.koiProjectileReflectMultiplier, Look.KoiReflected);
                        return;
                    }

                    // Priority 2 (D-011): Komainu Sacred Step (passive dash deflect at 100% damage)
                    if (player.IsDashing && player.BoonLoadout != null && player.BoonLoadout.HasDashProjectileDeflect)
                    {
                        Reflect(1.0f, Look.KomainuReflected);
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

        public void Reflect(float damageMultiplier, Look look)
        {
            if (IsReflected) return;
            IsReflected = true;
            CurrentLook = look;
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
                SafeMaterialUtil.SetColor(_renderer.material, look == Look.KoiReflected
                    ? new Color(0.12f, 0.80f, 0.88f)
                    : new Color(0.95f, 0.82f, 0.28f));
            }
        }
    }
}
