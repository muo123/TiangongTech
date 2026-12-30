using RimWorld;
using UnityEngine;
using Verse;

namespace TiangongTech
{
    /// <summary>
    /// Building class for TiangongSuperconductingRing.
    /// Inherits plain Verse.Building (NOT RimWorld.Building_Battery) so none of the vanilla
    /// battery's flame-wick timer or explosion logic (PostApplyDamage / Tick in Building_Battery)
    /// exists on this building. Overrides DrawAt to render a custom rotating ring charge
    /// animation directly on the ring's glowing band: a dark track ring plus a cyan energy arc
    /// that sweeps clockwise from 12 o'clock with stored charge, a bright leading tip cap,
    /// and a slow orbiting highlight when fully charged.
    /// </summary>
    [StaticConstructorOnStartup]
    public sealed class TiangongSuperconductingRingBuilding : Building
    {
        // Placed on the inner dark channel (drawSize 2.2): wraps just outside the inner bright core
        // ring (at r ~ 0.22 cells), inside the open dark groove from r = 0.24 to 0.50 cells.
        private const float InnerRadius = 0.28f;
        private const float OuterRadius = 0.42f;
        // Outer flow-rate halo sits right outside the inner charge band inside the open channel.
        private const float FlowInnerRadius = 0.445f;
        private const float FlowOuterRadius = 0.48f;
        // Ignore the ~5 W self-discharge baseline so idle rings stay dark.
        private const float FlowThresholdWatts = 20f;
        private const float FlowFullScaleWatts = 2500f;
        private const int IntensitySteps = 8;
        private const int SampleIntervalTicks = 15;
        private const float WdPerWattTick = 1f / 60000f;

        // 120 steps = exact 3-degree sweep granularity, smooth and pre-baked with zero per-frame allocations.
        private const int StepCount = 120;
        private const float StepDeg = 360f / StepCount;
        private const float TipSpanDeg = 12f;
        private const float RunnerSpanDeg = 28f;

        private static readonly Color TrackColor = new Color(0.13f, 0.20f, 0.25f);
        private static readonly Color ChargeColor = new Color(0.24f, 0.85f, 1.0f);
        private static readonly Color FullChargeColor = new Color(0.36f, 0.94f, 1.0f);
        private static readonly Color HighlightColor = new Color(0.86f, 0.99f, 1.0f);
        private static readonly Color FlowChargeColor = new Color(0.24f, 0.88f, 1.0f);
        private static readonly Color FlowDischargeColor = new Color(1.0f, 0.66f, 0.24f);

        private static Mesh trackMesh;
        private static Mesh[] stepArcMeshes;
        private static Mesh tipMesh;
        private static Mesh runnerMesh;

        private static Material trackMat;
        private static Material chargeMat;
        private static Material fullChargeMat;
        private static Material highlightMat;
        private static Material[] flowChargeMats;
        private static Material[] flowDischargeMats;
        private static Mesh flowMesh;

        // Transient charge/discharge telemetry (re-sampled after load, never scribed).
        private int lastSampleTick = -1;
        private float lastSampleEnergy = -1f;
        private float smoothedFlowWatts;

        private CompPowerBattery batteryComp;

        private CompPowerBattery Battery
        {
            get
            {
                if (batteryComp == null)
                {
                    batteryComp = GetComp<CompPowerBattery>();
                }
                return batteryComp;
            }
        }

        protected override void DrawAt(Vector3 drawLoc, bool flip = false)
        {
            base.DrawAt(drawLoc, flip);

            if (!Spawned)
            {
                return;
            }

            CompPowerBattery comp = Battery;
            if (comp == null || comp.Props == null || comp.Props.storedEnergyMax <= 0f)
            {
                return;
            }

            EnsureVisualAssets();

            float fillPercent = Mathf.Clamp01(comp.StoredEnergy / comp.Props.storedEnergyMax);
            bool isFull = fillPercent >= 0.995f;

            // Dark track ring (always visible so empty charge reads clearly as an unlit ring).
            Matrix4x4 trackMatrix = Matrix4x4.TRS(drawLoc + Vector3.up * 0.11f, Quaternion.identity, Vector3.one);
            Graphics.DrawMesh(trackMesh, trackMatrix, trackMat, 0);

            // Clockwise rotating fill arc from 12 o'clock proportional to stored charge.
            int step = Mathf.Clamp(Mathf.RoundToInt(fillPercent * StepCount), 0, StepCount);
            Mesh arcMesh = stepArcMeshes[step];
            if (arcMesh != null)
            {
                Matrix4x4 arcMatrix = Matrix4x4.TRS(drawLoc + Vector3.up * 0.13f, Quaternion.identity, Vector3.one);
                Graphics.DrawMesh(arcMesh, arcMatrix, isFull ? fullChargeMat : chargeMat, 0);

                float sweepDeg = step * StepDeg;
                if (sweepDeg >= TipSpanDeg)
                {
                    // Bright leading cap sits on the end of the swept arc so rotation direction is obvious.
                    Quaternion tipRot = Quaternion.Euler(0f, sweepDeg - TipSpanDeg, 0f);
                    Matrix4x4 tipMatrix = Matrix4x4.TRS(drawLoc + Vector3.up * 0.15f, tipRot, Vector3.one);
                    Graphics.DrawMesh(tipMesh, tipMatrix, highlightMat, 0);
                }
            }

            // Outer flow-rate halo: cyan while charging, warm amber while discharging,
            // brightness scaled by instantaneous flow relative to FlowFullScaleWatts.
            float absFlow = Mathf.Abs(smoothedFlowWatts);
            if (absFlow >= FlowThresholdWatts && flowMesh != null)
            {
                float intensity = Mathf.Clamp01((absFlow - FlowThresholdWatts) / FlowFullScaleWatts);
                int bucket = Mathf.Clamp(Mathf.RoundToInt(intensity * IntensitySteps), 0, IntensitySteps);
                Material flowMat = smoothedFlowWatts > 0f ? flowChargeMats[bucket] : flowDischargeMats[bucket];
                Matrix4x4 flowMatrix = Matrix4x4.TRS(drawLoc + Vector3.up * 0.12f, Quaternion.identity, Vector3.one);
                Graphics.DrawMesh(flowMesh, flowMatrix, flowMat, 0);
            }

            // When full, a soft highlight segment slowly orbits clockwise to show saturated superconducting flow.
            if (isFull)
            {
                int ticks = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
                float spinDeg = (ticks % 900) / 900f * 360f;
                Matrix4x4 runnerMatrix = Matrix4x4.TRS(drawLoc + Vector3.up * 0.15f, Quaternion.Euler(0f, spinDeg, 0f), Vector3.one);
                Graphics.DrawMesh(runnerMesh, runnerMatrix, highlightMat, 0);
            }
        }

        protected override void Tick()
        {
            base.Tick();
            SampleFlow();
        }

        private void SampleFlow()
        {
            CompPowerBattery comp = Battery;
            if (comp == null || Find.TickManager == null)
            {
                return;
            }

            int now = Find.TickManager.TicksGame;
            if (lastSampleTick < 0 || lastSampleEnergy < 0f)
            {
                lastSampleTick = now;
                lastSampleEnergy = comp.StoredEnergy;
                return;
            }

            int dt = now - lastSampleTick;
            if (dt < SampleIntervalTicks)
            {
                return;
            }
            if (dt > 3000)
            {
                lastSampleTick = now;
                lastSampleEnergy = comp.StoredEnergy;
                return;
            }

            float deltaWd = comp.StoredEnergy - lastSampleEnergy;
            float instantWatts = deltaWd / (dt * WdPerWattTick);
            smoothedFlowWatts = smoothedFlowWatts * 0.65f + instantWatts * 0.35f;
            lastSampleTick = now;
            lastSampleEnergy = comp.StoredEnergy;
        }

        public override string GetInspectString()
        {
            string baseText = base.GetInspectString();
            float absFlow = Mathf.Abs(smoothedFlowWatts);
            string flowLine;
            if (absFlow >= FlowThresholdWatts && smoothedFlowWatts > 0f)
            {
                flowLine = "Tiangong_Recipe.RingFlowCharging".Translate(Mathf.RoundToInt(absFlow).ToString());
            }
            else if (absFlow >= FlowThresholdWatts)
            {
                flowLine = "Tiangong_Recipe.RingFlowDischarging".Translate(Mathf.RoundToInt(absFlow).ToString());
            }
            else
            {
                flowLine = "Tiangong_Recipe.RingFlowIdle".Translate();
            }
            return string.IsNullOrEmpty(baseText) ? flowLine : baseText + "\n" + flowLine;
        }

        private static void EnsureVisualAssets()
        {
            if (trackMat == null)
            {
                trackMat = SolidColorMaterials.SimpleSolidColorMaterial(TrackColor, false);
            }
            if (chargeMat == null)
            {
                chargeMat = SolidColorMaterials.SimpleSolidColorMaterial(ChargeColor, false);
            }
            if (fullChargeMat == null)
            {
                fullChargeMat = SolidColorMaterials.SimpleSolidColorMaterial(FullChargeColor, false);
            }
            if (highlightMat == null)
            {
                highlightMat = SolidColorMaterials.SimpleSolidColorMaterial(HighlightColor, false);
            }

            if (flowChargeMats == null)
            {
                flowChargeMats = new Material[IntensitySteps + 1];
                flowDischargeMats = new Material[IntensitySteps + 1];
                for (int i = 0; i <= IntensitySteps; i++)
                {
                    float t = 0.25f + 0.75f * (i / (float)IntensitySteps);
                    flowChargeMats[i] = SolidColorMaterials.SimpleSolidColorMaterial(Color.Lerp(TrackColor, FlowChargeColor, t), false);
                    flowDischargeMats[i] = SolidColorMaterials.SimpleSolidColorMaterial(Color.Lerp(TrackColor, FlowDischargeColor, t), false);
                }
            }
            if (flowMesh == null)
            {
                flowMesh = BuildArcMesh(0f, 360f, FlowInnerRadius, FlowOuterRadius);
            }
            if (trackMesh == null)
            {
                trackMesh = BuildArcMesh(0f, 360f, InnerRadius, OuterRadius);
            }
            if (tipMesh == null)
            {
                tipMesh = BuildArcMesh(0f, TipSpanDeg, InnerRadius + 0.008f, OuterRadius - 0.008f);
            }
            if (runnerMesh == null)
            {
                runnerMesh = BuildArcMesh(0f, RunnerSpanDeg, InnerRadius + 0.012f, OuterRadius - 0.012f);
            }
            if (stepArcMeshes == null)
            {
                stepArcMeshes = new Mesh[StepCount + 1];
                for (int i = 1; i <= StepCount; i++)
                {
                    stepArcMeshes[i] = BuildArcMesh(0f, i * StepDeg, InnerRadius, OuterRadius);
                }
            }
        }

        /// <summary>
        /// Builds a flat annular sector in the XZ plane centered at local origin.
        /// Angles are degrees clockwise from +Z (north / 12 o'clock), so positive angle sweep
        /// matches clockwise rotation on the map. Double-sided triangles guarantee visibility.
        /// </summary>
        private static Mesh BuildArcMesh(float startDeg, float endDeg, float innerRadius, float outerRadius)
        {
            float totalSpan = Mathf.Clamp(endDeg - startDeg, 0f, 360f);
            int segments = Mathf.Max(1, Mathf.CeilToInt(totalSpan / 4f));
            Vector3[] vertices = new Vector3[segments * 4];
            Vector3[] normals = new Vector3[segments * 4];
            int[] triangles = new int[segments * 12];
            Vector3 up = Vector3.up;

            for (int s = 0; s < segments; s++)
            {
                float a0 = Mathf.Deg2Rad * (startDeg + totalSpan * s / segments);
                float a1 = Mathf.Deg2Rad * (startDeg + totalSpan * (s + 1) / segments);
                float sin0 = Mathf.Sin(a0), cos0 = Mathf.Cos(a0);
                float sin1 = Mathf.Sin(a1), cos1 = Mathf.Cos(a1);

                int v = s * 4;
                vertices[v] = new Vector3(innerRadius * sin0, 0f, innerRadius * cos0);
                vertices[v + 1] = new Vector3(outerRadius * sin0, 0f, outerRadius * cos0);
                vertices[v + 2] = new Vector3(outerRadius * sin1, 0f, outerRadius * cos1);
                vertices[v + 3] = new Vector3(innerRadius * sin1, 0f, innerRadius * cos1);

                normals[v] = up;
                normals[v + 1] = up;
                normals[v + 2] = up;
                normals[v + 3] = up;

                int t = s * 12;
                triangles[t] = v;
                triangles[t + 1] = v + 1;
                triangles[t + 2] = v + 2;
                triangles[t + 3] = v;
                triangles[t + 4] = v + 2;
                triangles[t + 5] = v + 3;

                triangles[t + 6] = v + 2;
                triangles[t + 7] = v + 1;
                triangles[t + 8] = v;
                triangles[t + 9] = v + 3;
                triangles[t + 10] = v + 2;
                triangles[t + 11] = v;
            }

            Mesh mesh = new Mesh();
            mesh.name = "TiangongRingChargeArc";
            mesh.vertices = vertices;
            mesh.normals = normals;
            mesh.triangles = triangles;
            mesh.RecalculateBounds();
            return mesh;
        }
    }
}
