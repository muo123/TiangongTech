using System;
using RimWorld;
using Verse;

namespace TiangongTech
{
    /// <summary>
    /// Building class for TiangongSignalListener (1x1 narrowband array).
    /// Inherits plain Verse.Building, uses vanilla CompPowerTrader (1,000 W) + Flickable.
    /// Only accumulates listening time while powered on and switched on; at saved milestones
    /// it sends lore signal letters and grants modest research progress on the current project
    /// (knowledge reward only, never tradable loot).
    /// </summary>
    public sealed class TiangongSignalListenerBuilding : Building
    {
        public const long FirstSignalTicks = 15000L;          // 6 game hours of powered listening
        public const long IntervalTicks = 180000L;            // every 3 game days of powered listening after that
        public const float ResearchGrantPerSignal = 300f;     // modest knowledge boost per decoded signal
        private const long SampleStepTicks = 60L;             // evaluate once per game second
        private const float TicksPerGameHour = 2500f;         // 60,000 ticks per game day / 24 h

        private long poweredTicksAccumulated;
        private int signalsDecoded;
        private long lastSampleTick = -1L;
        private CompPowerTrader powerTrader;

        private CompPowerTrader PowerTraderComp
        {
            get
            {
                if (powerTrader == null)
                {
                    powerTrader = GetComp<CompPowerTrader>();
                }
                return powerTrader;
            }
        }

        public static long RequiredPoweredTicks(int eventsAlreadySent)
        {
            if (eventsAlreadySent <= 0)
            {
                return FirstSignalTicks;
            }
            return FirstSignalTicks + IntervalTicks * (long)eventsAlreadySent;
        }

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Values.Look(ref poweredTicksAccumulated, "listenerPoweredTicks", 0L);
            Scribe_Values.Look(ref signalsDecoded, "listenerSignalsDecoded", 0);
            if (Scribe.mode == LoadSaveMode.LoadingVars || Scribe.mode == LoadSaveMode.PostLoadInit)
            {
                lastSampleTick = -1L;
            }
        }

        protected override void Tick()
        {
            base.Tick();

            CompPowerTrader power = PowerTraderComp;
            if (power == null || Find.TickManager == null || !Spawned)
            {
                lastSampleTick = -1L;
                return;
            }

            if (!power.PowerOn || power.Off)
            {
                lastSampleTick = -1L;
                return;
            }

            long now = Find.TickManager.TicksGame;
            if (lastSampleTick < 0L)
            {
                lastSampleTick = now;
                return;
            }

            long dt = now - lastSampleTick;
            if (dt < SampleStepTicks)
            {
                return;
            }
            lastSampleTick = now;
            if (dt > 600L)
            {
                dt = SampleStepTicks;
            }

            poweredTicksAccumulated += dt;
            if (poweredTicksAccumulated >= RequiredPoweredTicks(signalsDecoded))
            {
                signalsDecoded++;
                SendSignalLetter();
            }
        }

        private void SendSignalLetter()
        {
            if (Find.LetterStack == null)
            {
                return;
            }

            int loreIndex = (signalsDecoded - 1) % 3 + 1;
            string body = ("Tiangong_Listener.Lore" + loreIndex).Translate().ToString();

            ResearchManager researchManager = Find.ResearchManager;
            ResearchProjectDef currentProject = null;
            if (researchManager != null)
            {
                foreach (ResearchProjectDef project in DefDatabase<ResearchProjectDef>.AllDefs)
                {
                    if (researchManager.IsCurrentProject(project))
                    {
                        currentProject = project;
                        break;
                    }
                }
            }

            if (currentProject != null && researchManager != null)
            {
                researchManager.AddProgress(currentProject, ResearchGrantPerSignal, null);
                body += "\n\n" + "Tiangong_Listener.ProgressLine".Translate(currentProject.label, ResearchGrantPerSignal.ToString("0")).ToString();
            }
            else
            {
                body += "\n\n" + "Tiangong_Listener.NoActiveResearchLine".Translate().ToString();
            }

            LetterDef letterDef = DefDatabase<LetterDef>.GetNamed("PositiveEvent", false);
            if (letterDef == null)
            {
                foreach (LetterDef def in DefDatabase<LetterDef>.AllDefs)
                {
                    if (def != null)
                    {
                        letterDef = def;
                        break;
                    }
                }
            }
            if (letterDef != null)
            {
                Find.LetterStack.ReceiveLetter("Tiangong_Listener.LetterTitle".Translate(), body, letterDef, "TiangongSignalListener", 0, true);
            }
        }

        public override string GetInspectString()
        {
            string baseText = base.GetInspectString();
            long remaining = Math.Max(0L, RequiredPoweredTicks(signalsDecoded) - poweredTicksAccumulated);
            string hoursText = (remaining / TicksPerGameHour).ToString("0.0");
            string line = "Tiangong_Listener.InspectProgress".Translate(hoursText).ToString();
            return string.IsNullOrEmpty(baseText) ? line : baseText + "\n" + line;
        }
    }
}
