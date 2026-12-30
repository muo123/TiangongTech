using System;
using System.Collections.Generic;
using RimWorld;
using Verse;

namespace TiangongTech
{
    /// <summary>
    /// Applies the locked/global material multiplier and deconstruction refund
    /// to every Tiangong building in TunedThingDefNames.
    /// Base costs are snapshotted once before mutation so multipliers never compound.
    /// </summary>
    public static class TiangongDefTuner
    {
        public static readonly string[] TunedThingDefNames =
        {
            "TiangongPowerSupply",
            "TiangongSuperconductingRing",
            "TiangongArchiveTerminal",
            "TiangongAlloyFurnace",
            "TiangongMatterReconstructor",
            "TiangongComponentPrinter",
            "TiangongSignalListener",
            "TiangongPowerGuardian"
        };

        private static Dictionary<string, List<KeyValuePair<string, int>>> baseCostSnapshots;

        public static void EnsureBaseCostsCaptured()
        {
            if (baseCostSnapshots != null)
            {
                return;
            }

            var snapshots = new Dictionary<string, List<KeyValuePair<string, int>>>();
            foreach (string thingDefName in TunedThingDefNames)
            {
                ThingDef def = DefDatabase<ThingDef>.GetNamed(thingDefName, false);
                if (def == null)
                {
                    continue;
                }

                var entries = new List<KeyValuePair<string, int>>();
                if (def.costList != null)
                {
                    foreach (ThingDefCountClass entry in def.costList)
                    {
                        if (entry?.thingDef != null && entry.count > 0f)
                        {
                            entries.Add(new KeyValuePair<string, int>(entry.thingDef.defName, (int)entry.count));
                        }
                    }
                }

                snapshots[thingDefName] = entries;
            }

            baseCostSnapshots = snapshots;
        }

        public static int ScaleMaterialCount(int baseCount, int materialPercent)
        {
            if (baseCount <= 0)
            {
                return 0;
            }

            double scaled = baseCount * materialPercent / 100.0;
            return Math.Max(1, (int)Math.Ceiling(scaled - 1e-9));
        }

        public static List<KeyValuePair<ThingDef, int>> GetScaledCostEntries(string thingDefName, int materialPercent)
        {
            EnsureBaseCostsCaptured();
            var result = new List<KeyValuePair<ThingDef, int>>();
            if (baseCostSnapshots == null || !baseCostSnapshots.TryGetValue(thingDefName, out List<KeyValuePair<string, int>> entries))
            {
                return result;
            }

            foreach (KeyValuePair<string, int> entry in entries)
            {
                ThingDef materialDef = DefDatabase<ThingDef>.GetNamed(entry.Key, false);
                if (materialDef == null)
                {
                    continue;
                }

                int count = ScaleMaterialCount(entry.Value, materialPercent);
                if (count > 0)
                {
                    result.Add(new KeyValuePair<ThingDef, int>(materialDef, count));
                }
            }

            return result;
        }

        public static void Apply()
        {
            TiangongModSettings settings = TiangongMod.Settings;
            if (settings == null)
            {
                return;
            }

            try
            {
                settings.ClampValues();
                EnsureBaseCostsCaptured();
                TiangongGameComponent colony = TiangongGameComponent.GetOrCreate();
                CostProfile profile = colony != null ? colony.LockedProfile : settings.CurrentProfile;

                foreach (string thingDefName in TunedThingDefNames)
                {
                    ThingDef def = DefDatabase<ThingDef>.GetNamed(thingDefName, false);
                    if (def == null)
                    {
                        continue;
                    }

                    var scaled = new List<ThingDefCountClass>();
                    foreach (KeyValuePair<ThingDef, int> pair in GetScaledCostEntries(thingDefName, profile.MaterialPercent))
                    {
                        scaled.Add(new ThingDefCountClass(pair.Key, pair.Value));
                    }

                    def.costList = scaled;
                    def.resourcesFractionWhenDeconstructed = profile.RefundPercent / 100f;
                }
            }
            catch (Exception exception)
            {
                Log.Error("[Tiangong] Failed to apply difficulty settings: " + exception);
            }
        }
    }
}
