using System;
using System.Collections.Generic;
using RimWorld;
using Verse;

namespace TiangongTech
{
    /// <summary>
    /// Per-colony difficulty lock, starting Tiangong alloy tech, and starter alloy furnace.
    /// Runs once for new colonies and once for legacy saves without these flags.
    /// </summary>
    public sealed class TiangongGameComponent : GameComponent
    {
        private const string AlloyResearchDefName = "TiangongAlloySmelting";
        private const string StarterFurnaceDefName = "TiangongAlloyFurnace";

        public bool Locked;
        public DifficultyPreset LockedPreset = DifficultyPreset.Standard;
        public int MaterialPercent = DifficultyProfiles.DefaultCustomMaterialPercent;
        public int RefundPercent = DifficultyProfiles.DefaultCustomRefundPercent;
        public bool StarterFurnaceSpawned;

        private int legacySteel = -1;

        public TiangongGameComponent(Game game)
        {
        }

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Values.Look(ref Locked, "difficultyLocked", false);
            Scribe_Values.Look(ref LockedPreset, "lockedPreset", DifficultyPreset.Standard);
            Scribe_Values.Look(ref MaterialPercent, "lockedMaterialPercent", -1);
            Scribe_Values.Look(ref RefundPercent, "lockedRefundPercent", DifficultyProfiles.DefaultCustomRefundPercent);
            Scribe_Values.Look(ref StarterFurnaceSpawned, "starterAlloyFurnaceSpawned", false);
            Scribe_Values.Look(ref legacySteel, "lockedSteel", -1);

            if (Scribe.mode == LoadSaveMode.PostLoadInit)
            {
                MigrateLegacyIfNeeded();
                ClampLockedValues();
            }
        }

        public override void StartedNewGame()
        {
            base.StartedNewGame();
            EnsureColonyBasics();
            EnsureLockedFromSettings();
            TiangongDefTuner.Apply();
        }

        public override void LoadedGame()
        {
            base.LoadedGame();
            EnsureColonyBasics();
            EnsureLockedFromSettings();
            TiangongDefTuner.Apply();
        }

        public void EnsureColonyBasics()
        {
            EnsureAlloyTechUnlocked();
            EnsureStarterFurnace();
        }

        public void EnsureAlloyTechUnlocked()
        {
            ResearchProjectDef project = DefDatabase<ResearchProjectDef>.GetNamed(AlloyResearchDefName, false);
            if (project == null || project.IsFinished)
            {
                return;
            }

            ResearchManager manager = Find.ResearchManager;
            if (manager != null)
            {
                // Silent completion: no completion dialog, no completion letter.
                manager.FinishProject(project, false, null, false);
            }
        }

        public void EnsureStarterFurnace()
        {
            if (StarterFurnaceSpawned)
            {
                return;
            }

            ThingDef def = DefDatabase<ThingDef>.GetNamed(StarterFurnaceDefName, false);
            Map map = PickColonyMap();
            if (def == null || map == null)
            {
                return;
            }

            IntVec3 spot;
            if (TryFindClearSpot(map, def.size, out spot))
            {
                Thing furnace = ThingMaker.MakeThing(def, null);
                furnace.SetFactionDirect(Faction.OfPlayer);
                GenSpawn.Spawn(furnace, spot, map, Rot4.North, WipeMode.VanishOrMoveAside, false, false);
            }

            StarterFurnaceSpawned = true;
        }

        private static Map PickColonyMap()
        {
            if (Current.Game == null)
            {
                return null;
            }

            IReadOnlyList<Map> homes = Current.Game.PlayerHomeMaps;
            if (homes != null)
            {
                for (int i = 0; i < homes.Count; i++)
                {
                    if (homes[i] != null)
                    {
                        return homes[i];
                    }
                }
            }

            return Current.Game.CurrentMap;
        }

        private static bool TryFindClearSpot(Map map, IntVec2 size, out IntVec3 best)
        {
            IntVec3 origin = MapGenerator.PlayerStartSpot;
            if (!origin.IsValid || !origin.InBounds(map))
            {
                origin = map.Center;
            }

            for (int radius = 3; radius <= 20; radius++)
            {
                for (int dx = -radius; dx <= radius; dx++)
                {
                    for (int dz = -radius; dz <= radius; dz++)
                    {
                        if (Math.Abs(dx) != radius && Math.Abs(dz) != radius)
                        {
                            continue;
                        }

                        var candidate = new IntVec3(origin.x + dx, 0, origin.z + dz);
                        if (IsFootprintClear(map, candidate, size))
                        {
                            best = candidate;
                            return true;
                        }
                    }
                }
            }

            best = IntVec3.Invalid;
            return false;
        }

        private static bool IsFootprintClear(Map map, IntVec3 candidate, IntVec2 size)
        {
            CellRect rect = GenAdj.OccupiedRect(candidate, Rot4.North, size);
            if (!rect.InBounds(map))
            {
                return false;
            }

            foreach (IntVec3 cell in rect)
            {
                if (!cell.InBounds(map) || !cell.Standable(map))
                {
                    return false;
                }

                if (map.thingGrid.ThingsListAt(cell).Count > 0)
                {
                    return false;
                }
            }

            return true;
        }

        public CostProfile LockedProfile
        {
            get { return new CostProfile(MaterialPercent, RefundPercent); }
        }

        public void EnsureLockedFromSettings()
        {
            MigrateLegacyIfNeeded();
            ClampLockedValues();

            if (Locked)
            {
                return;
            }

            TiangongModSettings settings = TiangongMod.Settings ?? new TiangongModSettings();
            settings.ClampValues();
            CostProfile profile = settings.CurrentProfile;
            LockedPreset = settings.Preset;
            MaterialPercent = profile.MaterialPercent;
            RefundPercent = profile.RefundPercent;
            Locked = true;
        }

        public void MigrateLegacyIfNeeded()
        {
            if (MaterialPercent >= 0)
            {
                return;
            }

            if (legacySteel > 0)
            {
                int migrated = (int)Math.Round(legacySteel * 100.0 / 80.0, MidpointRounding.AwayFromZero);
                MaterialPercent = Math.Clamp(migrated, DifficultyProfiles.MinMaterialPercent, DifficultyProfiles.MaxMaterialPercent);
            }
            else
            {
                MaterialPercent = DifficultyProfiles.ForPreset(LockedPreset).MaterialPercent;
            }

            legacySteel = -1;
        }

        public void ClampLockedValues()
        {
            if (!Enum.IsDefined(typeof(DifficultyPreset), LockedPreset))
            {
                LockedPreset = DifficultyPreset.Standard;
            }

            if (MaterialPercent < 0)
            {
                MaterialPercent = DifficultyProfiles.DefaultCustomMaterialPercent;
            }

            MaterialPercent = Math.Clamp(MaterialPercent, DifficultyProfiles.MinMaterialPercent, DifficultyProfiles.MaxMaterialPercent);
            RefundPercent = Math.Clamp(RefundPercent, DifficultyProfiles.MinRefundPercent, DifficultyProfiles.MaxRefundPercent);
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
