using UnityEngine;

namespace Miscast.Game
{
    public enum EnemyRole
    {
        Swarm = 0,
        Zoner = 1,
        Bruiser = 2,
        MidBoss = 3,
        BiomeBoss = 4
    }

    [CreateAssetMenu(fileName = "EnemyDefinition", menuName = "MISCAST/Enemies/Enemy Definition")]
    public class EnemyDefinitionSO : ScriptableObject
    {
        public string enemyId = "rootcrawler";
        public string displayName = "Rootcrawler";
        public EnemyRole role = EnemyRole.Swarm;
        public int maxHp = 35;
        public float moveSpeed = 4.6f;
        public float attackRange = 1.8f;
        public float preferredMinRange = 0f;
        public float telegraphSeconds = 0.45f;
        public float recoverSeconds = 0.55f;
        public int attackDamage = 10;
        public float projectileSpeed = 9.0f;
        public int coinReward = 6;
        public bool frontShielded = false;
        public bool isTwoPhaseBoss = false;
        public float phase2HpThreshold = 0.50f;
        [Tooltip("Animated 8-direction sprite. Empty: placeholder shapes.")]
        public GameObject spritePrefab;
        [Tooltip("Surface of the spore pools this enemy leaves. Empty: a plain disc.")]
        public Material sporePoolMaterial;
        [Tooltip("Painted floor warning of melee attacks. Empty: a plain disc.")]
        public Material dangerRingMaterial;
        [Tooltip("Painted projectile sheet. Empty: a plain sphere.")]
        public Material projectileMaterial;
        [Tooltip("Painted flames for Kitsunebi stacks. Empty: plain cubes.")]
        public Material kitsunebiMaterial;
        [Tooltip("Painted flames while Kitsunebi burns this enemy. Empty: only a tint.")]
        public Material burnMaterial;
        public Vector3 bodyScale = new Vector3(0.85f, 0.65f, 1.15f);
        public Color primaryColor = new Color(0.24f, 0.34f, 0.22f);
        public Color accentColor = new Color(0.72f, 0.88f, 0.32f);
    }
}
