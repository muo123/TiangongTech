using System;
using System.Collections.Generic;
using System.Linq;
using RimWorld;
using Verse;

namespace Tiangong.AetherCellBattery
{
    public static class AetherCellDefTuner
    {
        public const string ThingDefName = "AetherCellBattery";

        public static void Apply()
        {
            var settings = TiangongMod.Settings;
            if (settings == null)
            {
                return;
            }

            try
            {
                var def = DefDatabase<ThingDef>.GetNamed(ThingDefName, false);
                if (def == null)
                {
                    Log.Warning("[Tiangong] AetherCellBattery ThingDef is not loaded yet; cost settings were not applied.");
                    return;
                }

                TiangongGameComponent colony = TiangongGameComponent.GetOrCreate();
                CostProfile profile = colony != null ? colony.LockedProfile : settings.CurrentProfile;
                var costs = new List<ThingDefCountClass>
                {
                    new ThingDefCountClass(DefDatabase<ThingDef>.GetNamed("Steel"), profile.Steel)
                };

                if (profile.Industrial > 0)
                {
                    costs.Add(new ThingDefCountClass(DefDatabase<ThingDef>.GetNamed("ComponentIndustrial"), profile.Industrial));
                }

                if (profile.Advanced > 0)
                {
                    costs.Add(new ThingDefCountClass(DefDatabase<ThingDef>.GetNamed("ComponentSpacer"), profile.Advanced));
                }

                def.costList = costs;
                def.resourcesFractionWhenDeconstructed = profile.RefundPercent / 100f;

                StatDef workStat = DefDatabase<StatDef>.GetNamed("WorkToBuild");
                if (def.statBases == null)
                {
                    def.statBases = new List<StatModifier>();
                }

                StatModifier work = def.statBases.FirstOrDefault(item => item.stat == workStat);
                if (work == null)
                {
                    work = new StatModifier { stat = workStat, value = profile.Work };
                    def.statBases.Add(work);
                }
                else
                {
                    work.value = profile.Work;
                }
            }
            catch (Exception exception)
            {
                Log.Error("[Tiangong] Failed to apply Aether Cell Battery difficulty settings: " + exception);
            }
        }
    }
}
