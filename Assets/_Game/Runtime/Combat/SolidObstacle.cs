using System.Collections.Generic;
using UnityEngine;

namespace Miscast.Game
{
    /// <summary>
    /// Axis-aligned room obstacle that blocks actors and projectiles on the XZ plane.
    /// Actors move by setting transform.position, so physics colliders alone never stop them.
    /// </summary>
    public class SolidObstacle : MonoBehaviour
    {
        private const float MaxMoveStep = 0.2f; // shorter than the thinnest pillar, so a dash cannot tunnel
        private const float CornerClearance = 0.1f;
        private const float ContactTolerance = 0.02f;

        private static readonly List<SolidObstacle> Active = new List<SolidObstacle>();
        private static readonly Vector2[] Corners = new Vector2[4];

        private void OnEnable() => Active.Add(this);
        private void OnDisable() => Active.Remove(this);

        /// <summary>Invisible blocker of the given width and depth, for props whose visual is a flat sprite.</summary>
        public static void AddFootprint(Transform prop, Vector2 size)
        {
            var solid = new GameObject("Footprint");
            solid.transform.SetParent(prop, false);
            solid.transform.localScale = new Vector3(size.x, 1f, size.y);
            solid.AddComponent<SolidObstacle>();
        }

        private Rect Footprint(float inflate)
        {
            Vector3 p = transform.position;
            Vector3 s = transform.lossyScale;
            float w = Mathf.Abs(s.x) + inflate * 2f;
            float d = Mathf.Abs(s.z) + inflate * 2f;
            return new Rect(p.x - w * 0.5f, p.z - d * 0.5f, w, d);
        }

        /// <summary>Moves a circular body, sliding along obstacles and staying inside the arena.</summary>
        public static Vector3 Move(Vector3 from, Vector3 delta, float radius, float arenaHalfExtent)
        {
            delta.y = 0f;
            int steps = Mathf.Max(1, Mathf.CeilToInt(delta.magnitude / MaxMoveStep));
            Vector3 step = delta / steps;
            Vector3 p = from;
            for (int i = 0; i < steps; i++)
            {
                p = PushOut(p + step, radius);
                p.x = Mathf.Clamp(p.x, -arenaHalfExtent, arenaHalfExtent);
                p.z = Mathf.Clamp(p.z, -arenaHalfExtent, arenaHalfExtent);
            }
            return p;
        }

        public static bool BlocksPath(Vector3 from, Vector3 to, float radius)
        {
            return FindFirstBlocker(ToPlane(from), ToPlane(to), radius) != null;
        }

        /// <summary>Unit direction toward the target, detouring around the corners of the first obstacle in the way.</summary>
        public static Vector3 SteerToward(Vector3 from, Vector3 to, float radius)
        {
            Vector2 a = ToPlane(from);
            Vector2 b = ToPlane(to);
            Vector2 goal = b;

            SolidObstacle blocker = FindFirstBlocker(a, b, radius);
            if (blocker != null)
            {
                Rect solid = blocker.Footprint(radius - ContactTolerance);
                Rect route = blocker.Footprint(radius + CornerClearance);
                Corners[0] = new Vector2(route.xMin, route.yMin);
                Corners[1] = new Vector2(route.xMax, route.yMin);
                Corners[2] = new Vector2(route.xMax, route.yMax);
                Corners[3] = new Vector2(route.xMin, route.yMax);

                float bestCost = float.MaxValue;
                for (int i = 0; i < 4; i++)
                {
                    float leg = Vector2.Distance(a, Corners[i]);
                    if (leg < CornerClearance || SegmentHits(solid, a, Corners[i], out _)) continue;

                    float cost = leg + CostFromCorner(i, b, solid);
                    if (cost < bestCost)
                    {
                        bestCost = cost;
                        goal = Corners[i];
                    }
                }
            }

            Vector2 dir = goal - a;
            return dir.sqrMagnitude > 0.0001f ? new Vector3(dir.x, 0f, dir.y).normalized : Vector3.zero;
        }

        private static float CostFromCorner(int corner, Vector2 target, Rect solid)
        {
            if (!SegmentHits(solid, Corners[corner], target, out _)) return Vector2.Distance(Corners[corner], target);

            Vector2 next = Corners[(corner + 1) % 4];
            Vector2 prev = Corners[(corner + 3) % 4];
            return Mathf.Min(
                Vector2.Distance(Corners[corner], next) + Vector2.Distance(next, target),
                Vector2.Distance(Corners[corner], prev) + Vector2.Distance(prev, target));
        }

        private static SolidObstacle FindFirstBlocker(Vector2 a, Vector2 b, float radius)
        {
            SolidObstacle first = null;
            float firstEntry = float.MaxValue;
            for (int i = 0; i < Active.Count; i++)
            {
                if (SegmentHits(Active[i].Footprint(radius - ContactTolerance), a, b, out float entry) && entry < firstEntry)
                {
                    firstEntry = entry;
                    first = Active[i];
                }
            }
            return first;
        }

        private static Vector3 PushOut(Vector3 p, float radius)
        {
            for (int i = 0; i < Active.Count; i++)
            {
                Rect box = Active[i].Footprint(0f);
                float nearX = Mathf.Clamp(p.x, box.xMin, box.xMax);
                float nearZ = Mathf.Clamp(p.z, box.yMin, box.yMax);
                Vector2 away = new Vector2(p.x - nearX, p.z - nearZ);
                float dist = away.magnitude;
                if (dist >= radius) continue;

                if (dist > 0.0001f)
                {
                    p.x = nearX + away.x / dist * radius;
                    p.z = nearZ + away.y / dist * radius;
                    continue;
                }

                // Centre is inside the box: leave through the nearest face
                float left = p.x - box.xMin;
                float right = box.xMax - p.x;
                float down = p.z - box.yMin;
                float up = box.yMax - p.z;
                float min = Mathf.Min(Mathf.Min(left, right), Mathf.Min(down, up));
                if (min == left) p.x = box.xMin - radius;
                else if (min == right) p.x = box.xMax + radius;
                else if (min == down) p.z = box.yMin - radius;
                else p.z = box.yMax + radius;
            }
            return p;
        }

        private static bool SegmentHits(Rect box, Vector2 a, Vector2 b, out float entry)
        {
            entry = 0f;
            float exit = 1f;
            Vector2 d = b - a;
            for (int axis = 0; axis < 2; axis++)
            {
                float min = axis == 0 ? box.xMin : box.yMin;
                float max = axis == 0 ? box.xMax : box.yMax;
                if (Mathf.Abs(d[axis]) < 0.00001f)
                {
                    if (a[axis] <= min || a[axis] >= max) return false;
                    continue;
                }

                float t1 = (min - a[axis]) / d[axis];
                float t2 = (max - a[axis]) / d[axis];
                entry = Mathf.Max(entry, Mathf.Min(t1, t2));
                exit = Mathf.Min(exit, Mathf.Max(t1, t2));
                if (entry >= exit) return false;
            }
            return true;
        }

        private static Vector2 ToPlane(Vector3 v) => new Vector2(v.x, v.z);
    }
}
