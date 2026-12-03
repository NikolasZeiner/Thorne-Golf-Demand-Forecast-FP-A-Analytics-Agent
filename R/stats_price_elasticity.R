# ------------------------------------------------------------------
# Module 3, question 2: how price-sensitive are customers?
#
# Model: log(units) ~ discount % + SKU + week of year + year
# The discount coefficient tells us the % change in units from a 10% discount.
# Closeout weeks (old models being cleared after a successor launches) are
# deep-discounted AND declining, which makes discounts look like they hurt
# sales. So the model is run twice: all weeks, then excluding closeouts.
#
# Run from the project root:  Rscript R/stats_price_elasticity.R
# ------------------------------------------------------------------
suppressPackageStartupMessages({ library(dplyr); library(readr) })

sales <- read_csv("data/fact_sales_weekly.csv", show_col_types = FALSE) %>%
  mutate(sku = toupper(trimws(sku))) %>%
  distinct() %>%
  filter(units > 0)
products <- read_csv("data/dim_product.csv", show_col_types = FALSE)
promo    <- read_csv("data/promo_calendar.csv", show_col_types = FALSE)

# --- question 1 (promo lift), repeated here so all results save together
weekly <- sales %>%
  group_by(week_ending) %>%
  summarise(units = sum(units), .groups = "drop") %>%
  mutate(promo = as.integer(week_ending %in% promo$week_ending),
         week_of_year = factor(as.integer(format(week_ending, "%V"))),
         year = factor(format(week_ending, "%Y")))
naive <- weekly %>% group_by(promo) %>% summarise(avg_units = mean(units))
fit   <- lm(log(units) ~ promo + week_of_year + year, data = weekly)

# --- question 2: price elasticity
weekly_sku <- sales %>%
  group_by(week_ending, sku) %>%
  summarise(units = sum(units),
            gross = sum(gross_revenue),
            disc  = sum(discount_amount), .groups = "drop") %>%
  mutate(discount_pct = disc / gross,
         week_of_year = factor(as.integer(format(week_ending, "%V"))),
         year         = factor(format(week_ending, "%Y"))) %>%
  left_join(products %>% select(sku, discontinued_date), by = "sku") %>%
  mutate(closeout = !is.na(discontinued_date) & week_ending >= discontinued_date)

m1 <- lm(log(units) ~ discount_pct + sku + week_of_year + year, data = weekly_sku)
m2 <- lm(log(units) ~ discount_pct + sku + week_of_year + year,
         data = filter(weekly_sku, !closeout))

ci <- confint(m2)["discount_pct", ]
cat(sprintf("10%% discount, excluding closeouts: %.1f%% more units (95%% CI %.1f%% to %.1f%%)\n",
            (exp(0.10 * coef(m2)["discount_pct"]) - 1) * 100,
            (exp(0.10 * ci[1]) - 1) * 100, (exp(0.10 * ci[2]) - 1) * 100))

results <- data.frame(
  question = c("Promotions", "Promotions", "10% discount", "10% discount"),
  version  = c("Naive comparison", "Controlled for season and year",
               "All weeks (includes closeouts)", "Excluding closeouts"),
  effect_pct = round(c(
    (naive$avg_units[2] / naive$avg_units[1] - 1) * 100,
    (exp(coef(fit)["promo"]) - 1) * 100,
    (exp(0.10 * coef(m1)["discount_pct"]) - 1) * 100,
    (exp(0.10 * coef(m2)["discount_pct"]) - 1) * 100), 1)
)
print(results)
write.csv(results, "output/stats_results.csv", row.names = FALSE)
