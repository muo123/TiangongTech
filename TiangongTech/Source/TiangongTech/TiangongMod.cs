using System;
using System.Collections.Generic;
using UnityEngine;
using Verse;

namespace TiangongTech
{
    public sealed class TiangongMod : Mod
    {
        private const float SettingsContentHeight = 1120f;

        // Display order matches player documentation: Furnace -> Power -> Ring -> Terminal.
        private static readonly string[] BuildingDisplayOrder =
        {
            "TiangongAlloyFurnace",
            "TiangongPowerSupply",
            "TiangongSuperconductingRing",
            "TiangongArchiveTerminal"
        };

        private static readonly DifficultyPreset[] PresetOrder =
        {
            DifficultyPreset.Easy,
            DifficultyPreset.Standard,
            DifficultyPreset.Hardcore,
            DifficultyPreset.Custom
        };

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

            Text.Font = GameFont.Medium;
            listing.Label("Tiangong_Settings.Title".Translate());
            Text.Font = GameFont.Small;
            listing.Label("Tiangong_Settings.Intro".Translate());
            listing.Gap(6f);

            // 1. Active colony panel (separate from global defaults so in-game users see actual locked costs).
            if (Current.Game != null)
            {
                TiangongGameComponent colony = TiangongGameComponent.GetOrCreate();
                if (colony != null)
                {
                    DrawSectionHeader(listing, "Tiangong_Settings.LockedPanelHeader".Translate());
                    CostProfile lockedProfile = colony.LockedProfile;
                    listing.Label("Tiangong_Settings.ColonyLocked".Translate(lockedProfile.MaterialPercent, lockedProfile.RefundPercent));
                    DrawCostTable(listing, lockedProfile, "Tiangong_Settings.LockedPreviewHeader".Translate().ToString());
                    listing.Gap(4f);
                }
            }

            // 2. Global defaults for future colonies.
            listing.GapLine(10f);
            DrawSectionHeader(listing, "Tiangong_Settings.GlobalHeader".Translate());
            listing.Label("Tiangong_Settings.PresetHeader".Translate());

            for (int i = 0; i < PresetOrder.Length; i++)
            {
                DrawPresetRow(listing, PresetOrder[i], 4100 + i);
            }

            // 3. Custom sliders (only visible when Custom is selected).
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

            // 4. Aligned cost preview table for the selected new-colony preset.
            listing.GapLine(10f);
            CostProfile globalProfile = Settings.CurrentProfile;
            DrawCostTable(listing, globalProfile, "Tiangong_Settings.GlobalPreviewHeader".Translate(globalProfile.MaterialPercent, globalProfile.RefundPercent).ToString());

            listing.Gap(8f);
            GUI.color = new Color(0.86f, 0.89f, 0.92f);
            listing.Label("Tiangong_Settings.ApplyNote".Translate());
            GUI.color = Color.white;

            listing.Gap(8f);
            Rect resetRect = listing.GetRect(32f);
            Rect resetBtn = new Rect(resetRect.xMax - 230f, resetRect.y, 230f, 30f);
            if (Widgets.ButtonText(resetBtn, "Tiangong_Settings.Reset".Translate()))
            {
                Settings.ResetToStandard();
                TiangongDefTuner.Apply();
            }
            string resetTip = "Tiangong_Settings.ResetTooltip".Translate();
            TooltipHandler.TipRegion(resetBtn, () => resetTip, 4199);

            listing.End();
            Widgets.EndScrollView();
            base.DoSettingsWindowContents(inRect);
        }

        private static void DrawSectionHeader(Listing_Standard listing, string title)
        {
            Text.Font = GameFont.Medium;
            listing.Label(title);
            Text.Font = GameFont.Small;
        }

        private static void DrawPresetRow(Listing_Standard listing, DifficultyPreset preset, int tooltipId)
        {
            string labelKey = "Tiangong_Settings.Preset." + preset;
            string label = labelKey.Translate();
            string tooltip = labelKey + ".Tooltip";
            string tipText = TooltipTextForKey(tooltip);

            Rect rowRect = listing.GetRect(30f);
            if (Mouse.IsOver(rowRect))
            {
                Widgets.DrawHighlight(rowRect);
            }

            Rect radioRect = new Rect(rowRect.x, rowRect.y, rowRect.width - 215f, rowRect.height);
            bool chosen = Settings.Preset == preset;
            if (Widgets.RadioButtonLabeled(radioRect, label, chosen))
            {
                Settings.Preset = preset;
                TiangongDefTuner.Apply();
            }

            string meta = preset == DifficultyPreset.Custom
                ? "Tiangong_Settings.PresetMetaCustom".Translate().ToString()
                : "Tiangong_Settings.PresetMeta".Translate(DifficultyProfiles.ForPreset(preset).MaterialPercent, DifficultyProfiles.ForPreset(preset).RefundPercent).ToString();

            Rect metaRect = new Rect(rowRect.xMax - 210f, rowRect.y, 204f, rowRect.height);
            Text.Anchor = TextAnchor.MiddleRight;
            GUI.color = chosen ? new Color(0.85f, 0.96f, 1f) : new Color(0.82f, 0.86f, 0.9f);
            Widgets.Label(metaRect, meta);
            GUI.color = Color.white;
            Text.Anchor = TextAnchor.UpperLeft;

            TooltipHandler.TipRegion(rowRect, () => tipText, tooltipId);
        }

        private static string TooltipTextForKey(string key)
        {
            return key.Translate().ToString();
        }

        private static void DrawCostTable(Listing_Standard listing, CostProfile profile, string tableTitle)
        {
            listing.Label(tableTitle);

            Rect headerRect = listing.GetRect(22f);
            DrawThreeColumns(headerRect, new Color(0.74f, 0.84f, 0.9f), new Color(0.74f, 0.84f, 0.9f), new Color(0.74f, 0.84f, 0.9f),
                "Tiangong_Settings.ColTableName".Translate(), "Tiangong_Settings.ColTableCost".Translate(), "Tiangong_Settings.ColTableRefund".Translate());

            foreach (string thingDefName in BuildingDisplayOrder)
            {
                GetBuildingCostStrings(thingDefName, profile, out string nameText, out string costText, out string refundText);
                if (nameText != null)
                {
                    Rect r = listing.GetRect(24f);
                    DrawThreeColumns(r, Color.white, Color.white, new Color(0.82f, 0.92f, 0.95f), nameText, costText, refundText);
                }
            }
        }

        private static void DrawThreeColumns(Rect rect, Color nameColor, Color costColor, Color refundColor, string c1, string c2, string c3)
        {
            float w = rect.width;
            Rect r1 = new Rect(rect.x, rect.y, w * 0.36f, rect.height);
            Rect r2 = new Rect(rect.x + w * 0.36f, rect.y, w * 0.34f, rect.height);
            Rect r3 = new Rect(rect.x + w * 0.70f, rect.y, w * 0.30f, rect.height);

            Text.Anchor = TextAnchor.MiddleLeft;
            GUI.color = nameColor;
            Widgets.Label(r1, c1);
            GUI.color = costColor;
            Widgets.Label(r2, c2);
            GUI.color = refundColor;
            Widgets.Label(r3, c3);
            GUI.color = Color.white;
            Text.Anchor = TextAnchor.UpperLeft;
        }

        private static void GetBuildingCostStrings(string thingDefName, CostProfile profile, out string nameText, out string costText, out string refundText)
        {
            nameText = null;
            costText = null;
            refundText = null;
            ThingDef def = DefDatabase<ThingDef>.GetNamed(thingDefName, false);
            if (def == null)
            {
                return;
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

            nameText = def.label.ToString();
            costText = costParts.Count > 0 ? string.Join(" / ", costParts) : "0";
            refundText = refundParts.Count > 0 ? string.Join(" / ", refundParts) : "Tiangong_Settings.RefundNone".Translate().ToString();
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
