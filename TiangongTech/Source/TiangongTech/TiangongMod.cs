using System;
using System.Collections.Generic;
using UnityEngine;
using Verse;

namespace TiangongTech
{
    public sealed class TiangongMod : Mod
    {
        private const float SettingsContentHeight = 1040f;
        private Vector2 settingsScroll;

        public static TiangongModSettings Settings;

        public TiangongMod(ModContentPack content) : base(content)
        {
            Settings = GetSettings<TiangongModSettings>();
            LongEventHandler.ExecuteWhenFinished(TiangongDefTuner.Apply);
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
                    listing.Label("Tiangong_Settings.ColonyLocked".Translate(colony.MaterialPercent, colony.RefundPercent));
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
                    TiangongDefTuner.Apply();
                }
            }

            if (Settings.Preset == DifficultyPreset.Custom)
            {
                listing.GapLine(8f);
                listing.Label("Tiangong_Settings.Custom.Header".Translate());

                DrawIntSlider(
                    listing,
                    "Tiangong_Settings.Custom.Material".Translate(Settings.CustomMaterialPercent),
                    ref Settings.CustomMaterialPercent,
                    DifficultyProfiles.MinMaterialPercent,
                    DifficultyProfiles.MaxMaterialPercent);

                DrawIntSlider(
                    listing,
                    "Tiangong_Settings.Custom.Refund".Translate(Settings.CustomRefundPercent),
                    ref Settings.CustomRefundPercent,
                    DifficultyProfiles.MinRefundPercent,
                    DifficultyProfiles.MaxRefundPercent);
            }

            listing.GapLine(10f);
            CostProfile profile = Settings.CurrentProfile;
            listing.Label("Tiangong_Settings.CurrentSummary".Translate(profile.MaterialPercent, profile.RefundPercent));
            foreach (string thingDefName in TiangongDefTuner.TunedThingDefNames)
            {
                string line = FormatBuildingPreview(thingDefName, profile);
                if (!string.IsNullOrEmpty(line))
                {
                    listing.Label(line);
                }
            }

            listing.Gap(6f);
            listing.Label("Tiangong_Settings.ApplyNote".Translate());
            listing.Gap(6f);

            if (listing.ButtonText("Tiangong_Settings.Reset".Translate()))
            {
                Settings.ResetToStandard();
                TiangongDefTuner.Apply();
            }

            listing.End();
            Widgets.EndScrollView();
            base.DoSettingsWindowContents(inRect);
        }

        private static string FormatBuildingPreview(string thingDefName, CostProfile profile)
        {
            ThingDef def = DefDatabase<ThingDef>.GetNamed(thingDefName, false);
            if (def == null)
            {
                return null;
            }

            List<KeyValuePair<ThingDef, int>> scaled = TiangongDefTuner.GetScaledCostEntries(thingDefName, profile.MaterialPercent);
            var costParts = new List<string>();
            var refundParts = new List<string>();
            foreach (KeyValuePair<ThingDef, int> pair in scaled)
            {
                costParts.Add(pair.Value + " " + pair.Key.label);
                int refundCount = Math.Min(pair.Value, (int)Math.Round(pair.Value * profile.RefundPercent / 100.0, MidpointRounding.AwayFromZero));
                if (refundCount > 0)
                {
                    refundParts.Add(refundCount + " " + pair.Key.label);
                }
            }

            string costText = costParts.Count > 0 ? string.Join(" / ", costParts) : "0";
            string refundText = refundParts.Count > 0 ? string.Join(" / ", refundParts) : "Tiangong_Settings.RefundNone".Translate().ToString();
            return "Tiangong_Settings.BuildingLine".Translate(def.label, costText, refundText).ToString();
        }

        private static void DrawIntSlider(Listing_Standard listing, string label, ref int value, int min, int max)
        {
            listing.Label(label);
            float sliderValue = listing.Slider(value, min, max);
            int rounded = (int)Math.Round(sliderValue, MidpointRounding.AwayFromZero);
            if (rounded != value)
            {
                value = Math.Clamp(rounded, min, max);
                TiangongDefTuner.Apply();
            }
        }

        public override void WriteSettings()
        {
            base.WriteSettings();
            if (Settings != null)
            {
                Settings.ClampValues();
                TiangongDefTuner.Apply();
            }
        }
    }
}
