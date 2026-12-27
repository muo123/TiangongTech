using System;
using Verse;
using UnityEngine;

namespace Tiangong.AetherCellBattery
{
    public sealed class TiangongMod : Mod
    {
        private const float SettingsContentHeight = 900f;
        private Vector2 settingsScroll;

        public static TiangongModSettings Settings;

        public TiangongMod(ModContentPack content) : base(content)
        {
            Settings = GetSettings<TiangongModSettings>();
            LongEventHandler.ExecuteWhenFinished(AetherCellDefTuner.Apply);
        }

        public override string SettingsCategory()
        {
            return "Tiangong_Settings.Category".Translate();
        }

        public override void DoSettingsWindowContents(Rect inRect)
        {
            Rect viewRect = new Rect(0f, 0f, inRect.width - 20f, SettingsContentHeight);
            Widgets.BeginScrollView(inRect, ref settingsScroll, viewRect);
            var listing = new Listing_Standard();
            listing.Begin(viewRect);

            listing.Label("Tiangong_Settings.Title".Translate());
            listing.Label("Tiangong_Settings.Intro".Translate());
            listing.Gap(8f);

            if (Current.Game != null)
            {
                TiangongGameComponent colony = TiangongGameComponent.GetOrCreate();
                if (colony != null)
                {
                    listing.Label("Tiangong_Settings.ColonyLocked".Translate(
                        colony.Steel,
                        colony.Industrial,
                        colony.Advanced,
                        colony.Work,
                        colony.RefundPercent));
                }
            }

            listing.GapLine(10f);
            listing.Label("Tiangong_Settings.GlobalHeader".Translate());
            listing.Label("Tiangong_Settings.PresetHeader".Translate());

            foreach (DifficultyPreset preset in Enum.GetValues(typeof(DifficultyPreset)))
            {
                string labelKey = "Tiangong_Settings.Preset." + preset;
                string tooltipKey = labelKey + ".Tooltip";
                bool selected = Settings.Preset == preset;
                if (listing.RadioButton(labelKey.Translate(), selected, 0f, tooltipKey.Translate(), null))
                {
                    Settings.Preset = preset;
                    AetherCellDefTuner.Apply();
                }
            }

            if (Settings.Preset == DifficultyPreset.Custom)
            {
                listing.GapLine(8f);
                listing.Label("Tiangong_Settings.Custom.Header".Translate());

                DrawIntSlider(
                    listing,
                    "Tiangong_Settings.Custom.Steel".Translate(Settings.CustomSteel),
                    ref Settings.CustomSteel,
                    1,
                    500);

                DrawIntSlider(
                    listing,
                    "Tiangong_Settings.Custom.Industrial".Translate(Settings.CustomIndustrial),
                    ref Settings.CustomIndustrial,
                    0,
                    50);

                DrawIntSlider(
                    listing,
                    "Tiangong_Settings.Custom.Advanced".Translate(Settings.CustomAdvanced),
                    ref Settings.CustomAdvanced,
                    0,
                    20);

                DrawIntSlider(
                    listing,
                    "Tiangong_Settings.Custom.Work".Translate(Settings.CustomWork),
                    ref Settings.CustomWork,
                    200,
                    10000);

                DrawIntSlider(
                    listing,
                    "Tiangong_Settings.Custom.Refund".Translate(Settings.CustomRefundPercent),
                    ref Settings.CustomRefundPercent,
                    0,
                    100);
            }

            listing.GapLine(10f);
            CostProfile profile = Settings.CurrentProfile;
            listing.Label("Tiangong_Settings.CostSummary".Translate(profile.Steel, profile.Industrial, profile.Advanced, profile.Work));
            listing.Label("Tiangong_Settings.RefundSummary".Translate(
                profile.RefundPercent,
                profile.Steel * profile.RefundPercent / 100,
                profile.Industrial * profile.RefundPercent / 100,
                profile.Advanced * profile.RefundPercent / 100));
            listing.Label("Tiangong_Settings.FixedCore".Translate());
            listing.Label("Tiangong_Settings.ApplyNote".Translate());
            listing.Gap(6f);

            if (listing.ButtonText("Tiangong_Settings.Reset".Translate()))
            {
                Settings.ResetToStandard();
                AetherCellDefTuner.Apply();
            }

            listing.End();
            Widgets.EndScrollView();
            base.DoSettingsWindowContents(inRect);
        }

        private static void DrawIntSlider(Listing_Standard listing, string label, ref int value, int min, int max)
        {
            listing.Label(label);
            float sliderValue = listing.Slider(value, min, max);
            int rounded = (int)Math.Round(sliderValue, MidpointRounding.AwayFromZero);
            if (rounded != value)
            {
                value = Math.Clamp(rounded, min, max);
                AetherCellDefTuner.Apply();
            }
        }

        public override void WriteSettings()
        {
            base.WriteSettings();
            if (Settings != null)
            {
                Settings.ClampValues();
                AetherCellDefTuner.Apply();
            }
        }
    }
}
