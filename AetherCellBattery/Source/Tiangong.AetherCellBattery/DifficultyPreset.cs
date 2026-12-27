namespace Tiangong.AetherCellBattery
{
    public enum DifficultyPreset
    {
        Easy,
        Standard,
        Hardcore,
        Custom
    }

    public readonly struct CostProfile
    {
        public readonly int Steel;
        public readonly int Industrial;
        public readonly int Advanced;
        public readonly int Work;
        public readonly int RefundPercent;

        public CostProfile(int steel, int industrial, int advanced, int work, int refundPercent)
        {
            Steel = steel;
            Industrial = industrial;
            Advanced = advanced;
            Work = work;
            RefundPercent = refundPercent;
        }
    }

    public static class DifficultyProfiles
    {
        public static readonly CostProfile Easy = new CostProfile(30, 4, 0, 600, 100);
        public static readonly CostProfile Standard = new CostProfile(80, 12, 0, 2400, 75);
        public static readonly CostProfile Hardcore = new CostProfile(180, 24, 6, 6000, 50);
    }
}
