namespace TiangongTech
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
        public readonly int MaterialPercent;
        public readonly int RefundPercent;

        public CostProfile(int materialPercent, int refundPercent)
        {
            MaterialPercent = materialPercent;
            RefundPercent = refundPercent;
        }
    }

    public static class DifficultyProfiles
    {
        public const int MinMaterialPercent = 10;
        public const int MaxMaterialPercent = 500;
        public const int MinRefundPercent = 0;
        public const int MaxRefundPercent = 100;

        public const int DefaultCustomMaterialPercent = 100;
        public const int DefaultCustomRefundPercent = 75;

        // Presets scale all Tiangong buildings (both alloy cost entries included) and use a fixed 75% deconstruction refund.
        public static readonly CostProfile Easy = new CostProfile(50, 75);
        public static readonly CostProfile Standard = new CostProfile(100, 75);
        public static readonly CostProfile Hardcore = new CostProfile(200, 75);

        public static CostProfile ForPreset(DifficultyPreset preset)
        {
            switch (preset)
            {
                case DifficultyPreset.Easy:
                    return Easy;
                case DifficultyPreset.Hardcore:
                    return Hardcore;
                default:
                    return Standard;
            }
        }
    }
}
