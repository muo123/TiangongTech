using System;
using Verse;

namespace TiangongTech
{
    public sealed class TiangongModSettings : ModSettings
    {
        public DifficultyPreset Preset = DifficultyPreset.Standard;
        public int CustomMaterialPercent = DifficultyProfiles.DefaultCustomMaterialPercent;
        public int CustomRefundPercent = DifficultyProfiles.DefaultCustomRefundPercent;

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Values.Look(ref Preset, "difficultyPreset", DifficultyPreset.Standard);
            Scribe_Values.Look(ref CustomMaterialPercent, "customMaterialPercent", DifficultyProfiles.DefaultCustomMaterialPercent);
            Scribe_Values.Look(ref CustomRefundPercent, "customRefundPercent", DifficultyProfiles.DefaultCustomRefundPercent);

            if (Scribe.mode == LoadSaveMode.PostLoadInit)
            {
                ClampValues();
            }
        }

        public CostProfile CurrentProfile
        {
            get
            {
                switch (Preset)
                {
                    case DifficultyPreset.Easy:
                        return DifficultyProfiles.Easy;
                    case DifficultyPreset.Hardcore:
                        return DifficultyProfiles.Hardcore;
                    case DifficultyPreset.Custom:
                        return new CostProfile(CustomMaterialPercent, CustomRefundPercent);
                    default:
                        return DifficultyProfiles.Standard;
                }
            }
        }

        public void ResetToStandard()
        {
            Preset = DifficultyPreset.Standard;
            CustomMaterialPercent = DifficultyProfiles.DefaultCustomMaterialPercent;
            CustomRefundPercent = DifficultyProfiles.DefaultCustomRefundPercent;
        }

        public void ClampValues()
        {
            if (!Enum.IsDefined(typeof(DifficultyPreset), Preset))
            {
                Preset = DifficultyPreset.Standard;
            }

            CustomMaterialPercent = Math.Clamp(CustomMaterialPercent, DifficultyProfiles.MinMaterialPercent, DifficultyProfiles.MaxMaterialPercent);
            CustomRefundPercent = Math.Clamp(CustomRefundPercent, DifficultyProfiles.MinRefundPercent, DifficultyProfiles.MaxRefundPercent);
        }
    }
}
