using UnityEngine;
using Verse;

namespace TiangongTech
{
    /// <summary>
    /// Fuel-gauge style threshold selector for TiangongPowerGuardian.
    /// Draws a vanilla-style framed bar where bar fill = live main-grid battery fraction and
    /// band ticks + active marker sit at the REAL cutoff positions on the 0..1 scale:
    /// Low = cutoff/100 (0.20), Medium = cutoff/100 (0.30), High = cutoff/100 (0.45).
    /// Click or drag anywhere on the bar to snap to the nearest cutoff position
    /// (boundaries at midpoints 0.25 and 0.375 of adjacent presets).
    /// </summary>
    [StaticConstructorOnStartup]
    public sealed class TiangongGuardianThresholdGizmo : Gizmo
    {
        private readonly TiangongPowerGuardianBuilding guardian;
        private bool dragging;
        private static Texture2D fillTex;
        private static Texture2D emptyTex;
        private static Texture2D tickTex;
        private static Texture2D activeMarkerTex;

        public TiangongGuardianThresholdGizmo(TiangongPowerGuardianBuilding guardian)
        {
            this.guardian = guardian;
        }

        public override float GetWidth(float maxWidth)
        {
            return Mathf.Min(maxWidth, 200f);
        }

        private static Texture2D MakeSolidTex(Color c)
        {
            var tex = new Texture2D(1, 1, TextureFormat.RGBA32, false)
            {
                wrapMode = TextureWrapMode.Clamp
            };
            tex.SetPixel(0, 0, c);
            tex.Apply();
            return tex;
        }

        private static void EnsureTextures()
        {
            if (fillTex == null) fillTex = MakeSolidTex(new Color(0.22f, 0.72f, 0.86f, 1f));
            if (emptyTex == null) emptyTex = MakeSolidTex(new Color(0.13f, 0.19f, 0.25f, 1f));
            if (tickTex == null) tickTex = MakeSolidTex(new Color(0.85f, 0.95f, 1f, 0.55f));
            if (activeMarkerTex == null) activeMarkerTex = MakeSolidTex(new Color(1f, 1f, 1f, 1f));
        }

        private static float PositionForPreset(int index)
        {
            float cut = TiangongPowerGuardianBuilding.CutoffPresets[Mathf.Clamp(index, 0, 2)];
            return cut / 100f;
        }

        private static int NearestPresetFromFraction(float fraction)
        {
            // Midpoint boundaries between 0.20/0.30 (= 0.25) and 0.30/0.45 (= 0.375).
            if (fraction < 0.25f) return 0;
            if (fraction < 0.375f) return 1;
            return 2;
        }

        private void ApplyFractionAtMouseX(Rect barRect)
        {
            float frac = Mathf.Clamp01((Event.current.mousePosition.x - barRect.x) / Mathf.Max(1f, barRect.width));
            int idx = NearestPresetFromFraction(frac);
            int before = guardian.ThresholdPresetIndex;
            guardian.SetThresholdPreset(idx);
            if (guardian.ThresholdPresetIndex != before)
            {
                Verse.Sound.SoundStarter.PlayOneShotOnCamera(RimWorld.SoundDefOf.DragSlider);
            }
        }

        public override GizmoResult GizmoOnGUI(Vector2 topLeft, float maxWidth, GizmoRenderParms parms)
        {
            EnsureTextures();
            Rect outerRect = new Rect(topLeft.x, topLeft.y, GetWidth(maxWidth), 75f);
            Rect inner = outerRect.ContractedBy(8f);
            Widgets.DrawWindowBackground(outerRect);

            GameFont prevFont = Text.Font;
            TextAnchor prevAnchor = Text.Anchor;
            Color prevColor = GUI.color;

            Text.Font = GameFont.Small;
            Text.Anchor = TextAnchor.UpperLeft;
            GUI.color = Color.white;
            Rect headerRect = new Rect(inner.x, inner.y, inner.width, Text.LineHeight);
            Widgets.Label(headerRect, "Tiangong_Guardian.ThresholdTitle".Translate(ThresholdNameKey(guardian.ThresholdPresetIndex).Translate()));

            Rect barRect = new Rect(inner.x, headerRect.yMax + 8f, inner.width, Mathf.Max(18f, inner.yMax - headerRect.yMax - 8f));
            float livePct = Mathf.Clamp01(guardian.GetGridBatteryChargePercent() / 100f);
            Widgets.FillableBar(barRect, livePct, fillTex, emptyTex, true);

            // Draw band ticks at the real preset cutoff positions (0.20, 0.30, 0.45).
            float[] fractions = { PositionForPreset(0), PositionForPreset(1), PositionForPreset(2) };
            for (int i = 0; i < fractions.Length; i++)
            {
                float tx = barRect.x + 3f + (barRect.width - 8f) * fractions[i];
                GUI.DrawTexture(new Rect(tx - 1f, barRect.yMax - 11f, 2f, 8f), tickTex);
            }

            // Active tier marker line at the exact current cutoff position.
            float activeFrac = guardian.CurrentCutoffPercent / 100f;
            float activeX = barRect.x + activeFrac * barRect.width;
            GUI.DrawTexture(new Rect(activeX - 1.5f, barRect.y - 2f, 3f, barRect.height + 4f), activeMarkerTex);

            Text.Anchor = TextAnchor.MiddleCenter;
            GUI.color = new Color(0.96f, 0.99f, 1f, 1f);
            Widgets.Label(barRect, "Tiangong_Guardian.ThresholdBarLabel".Translate(guardian.CurrentCutoffPercent).ToString());
            Text.Anchor = prevAnchor;
            Text.Font = prevFont;
            GUI.color = prevColor;

            // Input: click or drag bar -> nearest actual cutoff position.
            Event ev = Event.current;
            if (ev != null)
            {
                if (ev.type == EventType.MouseDown && ev.button == 0 && barRect.Contains(ev.mousePosition))
                {
                    dragging = true;
                    ApplyFractionAtMouseX(barRect);
                    ev.Use();
                }
                else if (ev.type == EventType.MouseDrag && dragging)
                {
                    ApplyFractionAtMouseX(barRect);
                    ev.Use();
                }
                else if (ev.type == EventType.MouseUp && ev.button == 0 && dragging)
                {
                    dragging = false;
                    ev.Use();
                }
            }

            bool over = Mouse.IsOver(outerRect);
            if (over && !dragging)
            {
                Widgets.DrawHighlight(outerRect);
            }
            TooltipHandler.TipRegion(outerRect, () => "Tiangong_Guardian.GizmoThresholdDesc".Translate(
                ThresholdNameKey(guardian.ThresholdPresetIndex).Translate(),
                guardian.CurrentCutoffPercent).ToString(), 730000 + guardian.thingIDNumber);

            return new GizmoResult(dragging || over ? GizmoState.Mouseover : GizmoState.Clear);
        }

        public static string ThresholdNameKey(int index)
        {
            switch (index)
            {
                case 0: return "Tiangong_Guardian.ThresholdLow";
                case 2: return "Tiangong_Guardian.ThresholdHigh";
                default: return "Tiangong_Guardian.ThresholdMedium";
            }
        }
    }
}
