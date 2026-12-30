using RimWorld;
using Verse;

namespace TiangongTech
{
    /// <summary>
    /// Converts ingredient counts by each mineral's vanilla market value.
    /// Recipe ingredient <count> is the target total market value for one batch;
    /// vanilla IngredientCount divides by ValuePerUnitOf and rounds up.
    /// </summary>
    public sealed class TiangongAlloyValueGetter : IngredientValueGetter
    {
        public override float ValuePerUnitOf(ThingDef thingDef)
        {
            if (thingDef == null)
            {
                return 1f;
            }

            float value = thingDef.BaseMarketValue;
            return value > 0f ? value : 1f;
        }

        public override string BillRequirementsDescription(RecipeDef recipe, IngredientCount ing)
        {
            string baseCount = ing.GetBaseCount().ToString("0");
            string summary = ing.filter != null ? ing.filter.Summary : string.Empty;
            return "Tiangong_Recipe.AlloyBillSummary".Translate(baseCount, summary).ToString();
        }

        public override string ExtraDescriptionLine(RecipeDef recipe)
        {
            int alloyYield = 0;
            if (recipe != null && recipe.products != null)
            {
                foreach (ThingDefCountClass product in recipe.products)
                {
                    if (product != null && product.thingDef != null && product.thingDef.defName == "TiangongAlloy")
                    {
                        alloyYield += (int)product.count;
                    }
                }
            }

            string key = alloyYield >= 10 ? "Tiangong_Recipe.AlloyBatchRatioLine" : "Tiangong_Recipe.AlloyRatioLine";
            return key.Translate().ToString();
        }
    }
}
