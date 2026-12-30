using System;
using UnityEngine;
using Verse;

namespace TiangongTech
{
    public sealed class TiangongMod : Mod
    {
        // Updated from listing.CurHeight after each layout pass so the scroll area exactly matches
        // rendered content (Custom sliders visible vs hidden, localized text wrapping, menu vs colony).
        private float settingsContentHeight = 900f;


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
            float viewWidth = Mathf.Max(100f, inRect.width - 20f);
            Rect viewRect = new Rect(0f, 0f, viewWidth, Mathf.Max(inRect.height, settingsContentHeight));
            Widgets.BeginScrollView(inRect, ref settingsScroll, viewRect);
            var listing = new Listing_Standard();
            listing.Begin(viewRect);

            string detailTip = "Tiangong_Settings.ApplyNote".Translate().ToString();
            string lockTip = "Tiangong_Settings.LockedTooltip".Translate().ToString();

            Text.Font = GameFont.Medium;
            DrawLabelWithTip(listing, "Tiangong_Settings.Title".Translate().ToString(), detailTip, 4200, 30f);
            Text.Font = GameFont.Small;
            GUI.color = new Color(0.82f, 0.88f, 0.93f);
            listing.Label("Tiangong_Settings.Intro".Translate());
            GUI.color = Color.white;

            // 1. Active colony panel (locked summary + one-line lock hint; full detail on hover).
            if (Current.Game != null)
            {
                TiangongGameComponent colony = TiangongGameComponent.GetOrCreate();
                if (colony != null)
                {
                    listing.Gap(4f);
                    DrawSectionHeader(listing, "Tiangong_Settings.LockedPanelHeader".Translate());
                    CostProfile lockedProfile = colony.LockedProfile;
                    DrawLabelWithTip(
                        listing,
                        "Tiangong_Settings.ColonyLocked".Translate(lockedProfile.MaterialPercent, lockedProfile.RefundPercent).ToString(),
                        lockTip,
                        4201);
                    GUI.color = new Color(0.76f, 0.82f, 0.87f);
                    listing.Label("Tiangong_Settings.LockedHint".Translate());
                    GUI.color = Color.white;
                }
            }

            // 2. Global defaults for future colonies.
            listing.GapLine(10f);
            Text.Font = GameFont.Medium;
            DrawLabelWithTip(listing, "Tiangong_Settings.GlobalHeader".Translate().ToString(), detailTip, 4202, 28f);
            Text.Font = GameFont.Small;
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
                GUI.color = new Color(0.76f, 0.82f, 0.87f);
                listing.Label("Tiangong_Settings.Custom.Hint".Translate());
                GUI.color = Color.white;
                DrawIntSlider(
                    listing,
                    "Tiangong_Settings.Custom.Material".Translate(Settings.CustomMaterialPercent),
                    ref Settings.CustomMaterialPercent,
                    DifficultyProfiles.MinMaterialPercent,
                    DifficultyProfiles.MaxMaterialPercent,
                    detailTip,
                    4210);
                DrawIntSlider(
                    listing,
                    "Tiangong_Settings.Custom.Refund".Translate(Settings.CustomRefundPercent),
                    ref Settings.CustomRefundPercent,
                    DifficultyProfiles.MinRefundPercent,
                    DifficultyProfiles.MaxRefundPercent,
                    detailTip,
                    4211);
            }

            listing.Gap(12f);
            Rect resetRect = listing.GetRect(32f);
            Rect resetBtn = new Rect(resetRect.xMax - 230f, resetRect.y, 230f, 30f);
            if (Widgets.ButtonText(resetBtn, "Tiangong_Settings.Reset".Translate()))
            {
                Settings.ResetToStandard();
                TiangongDefTuner.Apply();
            }
            string resetTip = "Tiangong_Settings.ResetTooltip".Translate();
            TooltipHandler.TipRegion(resetBtn, () => resetTip, 4199);

            settingsContentHeight = listing.CurHeight;
            listing.End();
            Text.Font = GameFont.Small;
            Text.Anchor = TextAnchor.UpperLeft;
            GUI.color = Color.white;
            settingsScroll.y = Mathf.Clamp(settingsScroll.y, 0f, Mathf.Max(0f, settingsContentHeight - inRect.height));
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

            Rect radioRect = new Rect(rowRect.x, rowRect.y, rowRect.width, rowRect.height);
            bool chosen = Settings.Preset == preset;
            if (Widgets.RadioButtonLabeled(radioRect, label, chosen))
            {
                Settings.Preset = preset;
                TiangongDefTuner.Apply();
            }

            TooltipHandler.TipRegion(rowRect, () => tipText, tooltipId);
        }

        private static string TooltipTextForKey(string key)
        {
            return key.Translate().ToString();
        }

        private static void DrawLabelWithTip(Listing_Standard listing, string text, string tip, int tipId, float height = 24f)
        {
            Rect rect = listing.GetRect(height);
            Widgets.Label(rect, text);
            TooltipHandler.TipRegion(rect, () => tip, tipId);
        }

        private static void DrawIntSlider(Listing_Standard listing, string label, ref int value, int min, int max, string tip, int tipId)
        {
            DrawLabelWithTip(listing, label, tip, tipId);
            Rect sliderRect = listing.GetRect(22f);
            float sliderValue = Widgets.HorizontalSlider(sliderRect, value, min, max);
            TooltipHandler.TipRegion(sliderRect, () => tip, tipId + 20);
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
