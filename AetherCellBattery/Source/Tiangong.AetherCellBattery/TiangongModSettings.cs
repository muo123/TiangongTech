using System;
using Verse;

namespace Tiangong.AetherCellBattery
{
    public sealed class TiangongModSettings : ModSettings
    {
        public const int DefaultSteel = 80;
        public const int DefaultIndustrial = 12;
        public const int DefaultAdvanced = 0;
        public const int DefaultWork = 2400;
        public const int DefaultRefund = 75;

        public DifficultyPreset Preset = DifficultyPreset.Standard;

        public int CustomSteel = DefaultSteel;
        public int CustomIndustrial = DefaultIndustrial;
        public int CustomAdvanced = DefaultAdvanced;
        public int CustomWork = DefaultWork;
        public int CustomRefundPercent = DefaultRefund;

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Values.Look(ref Preset, "difficultyPreset", DifficultyPreset.Standard);
            Scribe_Values.Look(ref CustomSteel, "customSteel", DefaultSteel);
            Scribe_Values.Look(ref CustomIndustrial, "customIndustrialComponents", DefaultIndustrial);
            Scribe_Values.Look(ref CustomAdvanced, "customAdvancedComponents", DefaultAdvanced);
            Scribe_Values.Look(ref CustomWork, "customWorkToBuild", DefaultWork);
            Scribe_Values.Look(ref CustomRefundPercent, "customRefundPercent", DefaultRefund);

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
                        return new CostProfile(CustomSteel, CustomIndustrial, CustomAdvanced, CustomWork, CustomRefundPercent);
                    default:
                        return DifficultyProfiles.Standard;
                }
            }
        }

        public void ResetToStandard()
        {
            Preset = DifficultyPreset.Standard;
            CustomSteel = DefaultSteel;
            CustomIndustrial = DefaultIndustrial;
            CustomAdvanced = DefaultAdvanced;
            CustomWork = DefaultWork;
            CustomRefundPercent = DefaultRefund;
        }

        public void ClampValues()
        {
            if (!Enum.IsDefined(typeof(DifficultyPreset), Preset))
            {
                Preset = DifficultyPreset.Standard;
            }

            CustomSteel = Math.Clamp(CustomSteel, 1, 500);
            CustomIndustrial = Math.Clamp(CustomIndustrial, 0, 50);
            CustomAdvanced = Math.Clamp(CustomAdvanced, 0, 20);
            CustomWork = Math.Clamp(CustomWork, 200, 10000);
            CustomRefundPercent = Math.Clamp(CustomRefundPercent, 0, 100);
        }
    }
}
