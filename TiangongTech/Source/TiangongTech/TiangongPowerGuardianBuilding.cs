using System;
using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;

namespace TiangongTech
{
    /// <summary>
    /// TiangongPowerGuardian (欠压保护器): inline automatic load-shedding switch.
    /// Unlike vanilla PowerSwitch (manual only) and vanilla conduits, it monitors the main-side
    /// grid's stored battery fraction with a single cutoff threshold per tier: opens below cutoff
    /// and restores at or above cutoff, with a 1-game-hour minimum dwell after auto switches.
    /// Uses vanilla Building.TransmitsPowerNow override + PowerNetManager.Notfiy_TransmitterTransmitsPowerNowChanged;
    /// no runtime patches at all, draws 0 W itself via CompPowerTransmitter.
    /// Modes cycled by gizmo: 0 = Auto (default), 1 = ForcedOn, 2 = ForcedOff.
    /// </summary>
    [StaticConstructorOnStartup]
    public sealed class TiangongPowerGuardianBuilding : Building
    {
        public const int ModeAuto = 0;
        public const int ModeForcedOn = 1;
        public const int ModeForcedOff = 2;

        // Single user-facing cutoff threshold per tier: opens below cutoff, restores at or above cutoff.
        public static readonly int[] CutoffPresets = { 20, 30, 45 };

        private const long MinAutoSwitchDwellTicks = 2500L; // 1 game hour cooldown between auto transitions
        private const int AutoCheckIntervalTicks = 60;    // evaluate every 60 ticks (1 game minute, ~1s at 1x)
        private const string BaseTexPath = "Things/Building/TiangongPowerGuardian/TiangongPowerGuardian";

        private int modeIndex = ModeAuto;
        private int thresholdPresetIndex = 1; // default 30% cut / 60% restore
        private bool isClosed = true;         // true = contacts closed (conducting)
        private long lastAutoSwitchTick = -999999L;
        private static readonly IntVec3[] NeighborOffsets = { IntVec3.North, IntVec3.South, IntVec3.East, IntVec3.West, new IntVec3(1, 0, 1), new IntVec3(-1, 0, 1), new IntVec3(1, 0, -1), new IntVec3(-1, 0, -1) };
        private readonly List<PowerNet> candidateScratch = new List<PowerNet>(9);
        private float lastObservedChargePercent = 100f;
        private int autoCheckCountdown = 30;

        private static Texture2D cachedGizmoIcon;
        private TiangongGuardianThresholdGizmo thresholdGizmo;

        private static Texture2D GizmoIcon
        {
            get
            {
                if (cachedGizmoIcon == null)
                {
                    cachedGizmoIcon = ContentFinder<Texture2D>.Get(BaseTexPath, true);
                }
                return cachedGizmoIcon;
            }
        }

        /// <summary>CompPowerTransmitter.TransmitsPowerNow delegates to parent.TransmitsPowerNow in vanilla 1.7.</summary>
        public override bool TransmitsPowerNow => isClosed && base.TransmitsPowerNow;

        public int CurrentCutoffPercent => CutoffPresets[Mathf.Clamp(thresholdPresetIndex, 0, CutoffPresets.Length - 1)];
        public int ThresholdPresetIndex => Mathf.Clamp(thresholdPresetIndex, 0, CutoffPresets.Length - 1);

        /// <summary>Idempotent threshold preset setter called by the custom threshold gauge when tier changes.</summary>
        public void SetThresholdPreset(int index)
        {
            int clamped = Mathf.Clamp(index, 0, CutoffPresets.Length - 1);
            if (thresholdPresetIndex == clamped)
            {
                return;
            }
            thresholdPresetIndex = clamped;
            lastAutoSwitchTick = -999999L; // apply fresh thresholds immediately, bypassing prior auto dwell
            ApplyCutoffRuleImmediately();
        }

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Values.Look(ref modeIndex, "guardianModeIndex", ModeAuto);
            Scribe_Values.Look(ref thresholdPresetIndex, "guardianThresholdPreset", 1);
            Scribe_Values.Look(ref isClosed, "guardianContactsClosed", true);
            Scribe_Values.Look(ref lastAutoSwitchTick, "guardianLastAutoSwitchTick", -999999L);
            Scribe_Values.Look(ref lastObservedChargePercent, "guardianLastChargePercent", 100f);
            modeIndex = Mathf.Clamp(modeIndex, 0, 2);
            thresholdPresetIndex = Mathf.Clamp(thresholdPresetIndex, 0, CutoffPresets.Length - 1);
            lastObservedChargePercent = Mathf.Clamp(lastObservedChargePercent, 0f, 100f);
        }

        /// <summary>
        /// Engine dispatch in RimWorld 1.7 Thing.DoTick: tickerType Normal (1) invokes Tick() only,
        /// NEVER TickRare() (which only runs for tickerType Rare = 2). With Normal tickerType we must
        /// override Tick() and throttle our grid check ourselves (60 ticks ~ 1 real second at 1x).
        /// </summary>
        protected override void Tick()
        {
            base.Tick();
            if (!Spawned || modeIndex != ModeAuto)
            {
                return;
            }
            if (--autoCheckCountdown > 0)
            {
                return;
            }
            autoCheckCountdown = AutoCheckIntervalTicks;
            RunAutoEvaluation();
        }

        private void RunAutoEvaluation()
        {
            long now = Find.TickManager.TicksGame;
            if (now - lastAutoSwitchTick < MinAutoSwitchDwellTicks)
            {
                return;
            }
            float pct = GetGridBatteryChargePercent();
            if (isClosed && pct < CurrentCutoffPercent - 1e-3f)
            {
                SetClosedState(false);
            }
            else if (!isClosed && pct >= CurrentCutoffPercent - 1e-3f)
            {
                SetClosedState(true);
            }
        }

        /// <summary>
        /// Returns stored battery charge fraction (0..100) of the monitored main-side grid.
        /// IMPORTANT: when this switch opens, vanilla ResetPowerVars clears its transNet and TryCreateNetAt
        /// excludes non-transmitting switches from PowerNets, so PowerComp.PowerNet becomes null.
        /// Therefore we always sample adjacent cells' power nets via Map.powerNetGrid.TransmittedPowerNetAt
        /// and pick the adjacent net with the largest battery capacity (the main storage bus, not the shed branch).
        /// Returns 100 only when there are genuinely no batteries on any adjacent net (or transient rebuild, using last known).
        /// </summary>
        public float GetGridBatteryChargePercent()
        {
            if (Map == null)
            {
                return lastObservedChargePercent;
            }

            candidateScratch.Clear();
            CompPower compPower = PowerComp;
            if (compPower != null && compPower.PowerNet != null)
            {
                candidateScratch.Add(compPower.PowerNet);
            }

            IntVec3 pos = Position;
            for (int i = 0; i < NeighborOffsets.Length; i++)
            {
                IntVec3 c = pos + NeighborOffsets[i];
                if (!c.InBounds(Map))
                {
                    continue;
                }
                PowerNet net = Map.powerNetGrid.TransmittedPowerNetAt(c);
                if (net != null && !candidateScratch.Contains(net))
                {
                    candidateScratch.Add(net);
                }
            }

            PowerNet bestNet = null;
            float bestCap = 0f;
            for (int i = 0; i < candidateScratch.Count; i++)
            {
                List<CompPowerBattery> bats = candidateScratch[i].batteryComps;
                if (bats == null || bats.Count == 0)
                {
                    continue;
                }
                float cap = 0f;
                for (int j = 0; j < bats.Count; j++)
                {
                    CompPowerBattery b = bats[j];
                    if (b != null && b.Props != null)
                    {
                        cap += b.Props.storedEnergyMax;
                    }
                }
                if (cap > bestCap)
                {
                    bestCap = cap;
                    bestNet = candidateScratch[i];
                }
            }

            if (bestNet == null || bestCap <= 0f)
            {
                // No batteries adjacent: keep last observed percentage briefly during topology rebuild frames.
                return lastObservedChargePercent;
            }

            List<CompPowerBattery> batteries = bestNet.batteryComps;
            float stored = 0f;
            float maxCap = 0f;
            for (int i = 0; i < batteries.Count; i++)
            {
                CompPowerBattery b = batteries[i];
                if (b == null || b.Props == null)
                {
                    continue;
                }
                stored += b.StoredEnergy;
                maxCap += b.Props.storedEnergyMax;
            }
            if (maxCap <= 0f)
            {
                return lastObservedChargePercent;
            }
            lastObservedChargePercent = Mathf.Clamp(stored / maxCap * 100f, 0f, 100f);
            return lastObservedChargePercent;
        }

        private void SetClosedState(bool closed)
        {
            if (isClosed == closed)
            {
                return;
            }
            isClosed = closed;
            lastAutoSwitchTick = Find.TickManager.TicksGame;
            NotifyGridTopologyChanged();
        }

        private void NotifyGridTopologyChanged()
        {
            CompPower compPower = PowerComp;
            if (compPower != null && Map != null && Map.powerNetManager != null)
            {
                Map.powerNetManager.Notfiy_TransmitterTransmitsPowerNowChanged(compPower);
            }
        }

        private void CycleMode()
        {
            modeIndex = (modeIndex + 1) % 3;
            if (modeIndex == ModeForcedOn)
            {
                SetClosedState(true);
            }
            else if (modeIndex == ModeForcedOff)
            {
                SetClosedState(false);
            }
            else
            {
                // Entering Auto: evaluate immediately against monitored main-side charge (no artificial 1h lockout).
                ApplyCutoffRuleImmediately();
            }
        }

        /// <summary>
        /// Called when the user explicitly changes threshold tier or switches back to Auto mode.
        /// Aligns immediately to the new tier's single cutoff: if charge >= cutoff it closes right away,
        /// otherwise it opens. If a contact switch happens, its 1-hour anti-chatter dwell timestamp is kept.
        /// </summary>
        private void ApplyCutoffRuleImmediately()
        {
            if (modeIndex != ModeAuto || !Spawned)
            {
                return;
            }
            lastAutoSwitchTick = -999999L; // manual tier/mode action is never blocked by prior auto dwell
            float pct = GetGridBatteryChargePercent();
            if (isClosed && pct < CurrentCutoffPercent - 1e-3f)
            {
                SetClosedState(false);
            }
            else if (!isClosed && pct >= CurrentCutoffPercent - 1e-3f)
            {
                SetClosedState(true);
            }
        }

        public override string GetInspectString()
        {
            // Deliberately skip the vanilla base inspect text: the only comp on this building is CompPowerTransmitter,
            // whose vanilla CompInspectStringExtra appends "Connected to grid... stored xxx Wd" when closed (duplicating
            // our charge readout) and "Not connected to grid" when open (misleading: the switch tripped intentionally).
            float pct = GetGridBatteryChargePercent();
            string chargeText = pct.ToString("0");
            string stateKey = modeIndex == ModeForcedOn
                ? "Tiangong_Guardian.InspectForcedOn"
                : (modeIndex == ModeForcedOff
                    ? "Tiangong_Guardian.InspectForcedOff"
                    : (isClosed ? "Tiangong_Guardian.InspectAutoClosed" : "Tiangong_Guardian.InspectAutoOpen"));
            string line1 = stateKey.Translate().ToString();
            string line2 = "Tiangong_Guardian.InspectChargeLine".Translate(chargeText, CurrentCutoffPercent).ToString();
            return line1 + "\n" + line2;
        }

        public override IEnumerable<Gizmo> GetGizmos()
        {
            foreach (Gizmo g in base.GetGizmos())
            {
                yield return g;
            }

            string modeLabelKey = modeIndex == ModeAuto
                ? "Tiangong_Guardian.GizmoModeAuto"
                : (modeIndex == ModeForcedOn ? "Tiangong_Guardian.GizmoModeForcedOn" : "Tiangong_Guardian.GizmoModeForcedOff");
            string modeDescKey = modeLabelKey + "Desc";

            yield return new Command_Action
            {
                defaultLabel = modeLabelKey.Translate(),
                defaultDesc = modeDescKey.Translate(),
                icon = GizmoIcon,
                action = () => CycleMode()
            };

            if (thresholdGizmo == null)
            {
                thresholdGizmo = new TiangongGuardianThresholdGizmo(this);
            }
            yield return thresholdGizmo;
        }
    }
}
