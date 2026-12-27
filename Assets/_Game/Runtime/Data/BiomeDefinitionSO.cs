using System.Collections.Generic;
using UnityEngine;

namespace Miscast.Game
{
    public enum RoomObstacleTemplate
    {
        OpenRuins = 0,
        TwinMarblePillars = 1,
        FourElvenColumns = 2,
        SporePoolCross = 3,
        BriarChokepoint = 4,
        BossSanctuary = 5
    }

    [CreateAssetMenu(fileName = "BiomeDefinition", menuName = "MISCAST/Biomes/Biome Definition")]
    public class BiomeDefinitionSO : ScriptableObject
    {
        public string biomeId = "withered_fairy_forest";
        public string biomeDisplayName = "Hutan Peri yang Layu";
        public int totalRooms = 10;
        public int midBossRoomNumber = 5;
        public int merchantRoomNumber = 9;
        public int bossRoomNumber = 10;
        public float roomOneSafeGraceSeconds = 2.0f;
        public float healDoorFraction = 0.30f;

        [Header("Enemy Roster")]
        public EnemyDefinitionSO swarmEnemy;
        public EnemyDefinitionSO zonerEnemy;
        public EnemyDefinitionSO bruiserEnemy;
        public EnemyDefinitionSO midBossEnemy;
        public EnemyDefinitionSO biomeBossEnemy;

        [Header("M2 Spirit Boons & Shop Catalog")]
        public List<BoonDefinitionSO> boonPool = new List<BoonDefinitionSO>();
        public List<MerchantItemSO> merchantItems = new List<MerchantItemSO>();
        [Tooltip("Empty: a capsule stands in for the merchant.")]
        public GameObject merchantSpritePrefab;
        [Tooltip("Empty: a plain block stands in for the cart.")]
        public GameObject merchantCartPrefab;
        [Tooltip("Empty: a red pad and pillar stand in for the gate.")]
        public GameObject bossGatePrefab;
        [Tooltip("One state per reward. Empty: a coloured pad and pillar stand in.")]
        public GameObject rewardGatePrefab;

        [Header("Obstacles (empty: plain blocks)")]
        public GameObject pillarPrefab;
        public GameObject stumpPrefab;
        public GameObject briarPrefab;
        public Material sporePoolMaterial;
    }
}
