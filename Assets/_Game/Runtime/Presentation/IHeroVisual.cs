namespace Miscast.Game
{
    /// <summary>What PlayerActor needs from whatever draws the hero.</summary>
    public interface IHeroVisual
    {
        /// <summary>True when the visual draws its own slash effect, so the placeholder arc stays hidden.</summary>
        bool DrawsSlash { get; }

        /// <param name="windup">Seconds until the hit lands.</param>
        /// <param name="recovery">Seconds after the hit during which the hero is still committed.</param>
        void TriggerSlash(float windup, float recovery, float reach, float arcDegrees);

        void SyncVisualState(StanceId stance, bool isDashing, bool blinkHitIFrame);
    }
}
