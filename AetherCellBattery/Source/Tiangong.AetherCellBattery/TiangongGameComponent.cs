using System;
using Verse;

namespace Tiangong.AetherCellBattery
{
    /// <summary>
    /// Captures the global difficulty settings once for each colony save.
    /// Cost and deconstruction refunds then stay consistent for that save.
    /// </summary>
    public sealed class TiangongGameComponent : GameComponent
    {
        public bool Locked;
        public DifficultyPreset LockedPreset = DifficultyPreset.Standard;
        public int Steel = TiangongModSettings.DefaultSteel;
        public int Industrial = TiangongModSettings.DefaultIndustrial;
        public int Advanced = TiangongModSettings.DefaultAdvanced;
        public int Work = TiangongModSettings.DefaultWork;
        public int RefundPercent = TiangongModSettings.DefaultRefund;

        public TiangongGameComponent(Game game)
        {
        }

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Values.Look(ref Locked, "difficultyLocked", false);
            Scribe_Values.Look(ref LockedPreset, "lockedPreset", DifficultyPreset.Standard);
            Scribe_Values.Look(ref Steel, "lockedSteel", TiangongModSettings.DefaultSteel);
            Scribe_Values.Look(ref Industrial, "lockedIndustrialComponents", TiangongModSettings.DefaultIndustrial);
            Scribe_Values.Look(ref Advanced, "lockedAdvancedComponents", TiangongModSettings.DefaultAdvanced);
            Scribe_Values.Look(ref Work, "lockedWorkToBuild", TiangongModSettings.DefaultWork);
            Scribe_Values.Look(ref RefundPercent, "lockedRefundPercent", TiangongModSettings.DefaultRefund);

            if (Scribe.mode == LoadSaveMode.PostLoadInit)
            {
                ClampLockedValues();
            }
        }

        public override void StartedNewGame()
        {
            base.StartedNewGame();
            EnsureLockedFromSettings();
            AetherCellDefTuner.Apply();
        }

        public override void LoadedGame()
        {
            base.LoadedGame();
            EnsureLockedFromSettings();
            AetherCellDefTuner.Apply();
        }

        public CostProfile LockedProfile
        {
            get { return new CostProfile(Steel, Industrial, Advanced, Work, RefundPercent); }
        }

        public void EnsureLockedFromSettings()
        {
            if (Locked)
            {
                return;
            }

            TiangongModSettings settings = TiangongMod.Settings ?? new TiangongModSettings();
            CostProfile profile = settings.CurrentProfile;
            LockedPreset = settings.Preset;
            Steel = profile.Steel;
            Industrial = profile.Industrial;
            Advanced = profile.Advanced;
            Work = profile.Work;
            RefundPercent = profile.RefundPercent;
            Locked = true;
        }

        public void ClampLockedValues()
        {
            if (!Enum.IsDefined(typeof(DifficultyPreset), LockedPreset))
            {
                LockedPreset = DifficultyPreset.Standard;
            }

            Steel = Math.Clamp(Steel, 1, 500);
            Industrial = Math.Clamp(Industrial, 0, 50);
            Advanced = Math.Clamp(Advanced, 0, 20);
            Work = Math.Clamp(Work, 200, 10000);
            RefundPercent = Math.Clamp(RefundPercent, 0, 100);
        }

        public static TiangongGameComponent GetOrCreate()
        {
            if (Current.Game == null)
            {
                return null;
            }

            TiangongGameComponent component = Current.Game.GetComponent<TiangongGameComponent>();
            if (component != null)
            {
                component.EnsureLockedFromSettings();
            }

            return component;
        }
    }
}
