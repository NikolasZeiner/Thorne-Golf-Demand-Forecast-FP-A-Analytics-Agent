# ------------------------------------------------------------------
# Module 3, question 1 (worked example): did the promotions work?
#
# Promotion weeks are in data/promo_calendar.csv (Memorial Day and Black
# Friday, extra 15% off). Comparing promo weeks to all other weeks would
# be misleading because promos fall in busy seasons, so this model
# controls for season and year:
#     log(units) ~ promo + week of year (season) + year
# The promo coefficient, converted with exp(), is the % lift.
#
# Run from the project root:  Rscript R/stats_promo_lift.R
# ------------------------------------------------------------------
suppressPackageStartupMessages({ library(dplyr); library(readr) })

sales <- read_csv("data/fact_sales_weekly.csv", show_col_types = FALSE) %>%
  mutate(sku = toupper(trimws(sku))) %>% distinct() %>% filter(units > 0)
promo <- read_csv("data/promo_calendar.csv", show_col_types = FALSE)

weekly <- sales %>%
  group_by(week_ending) %>%
  summarise(units = sum(units), net_revenue = sum(net_revenue), .groups = "drop") %>%
  mutate(promo = as.integer(week_ending %in% promo$week_ending),
         week_of_year = factor(as.integer(format(week_ending, "%V"))),
         year = factor(format(week_ending, "%Y")))

# naive comparison (biased by season)
naive <- weekly %>% group_by(promo) %>% summarise(avg_units = mean(units))
print(naive)

# controlled model
fit <- lm(log(units) ~ promo + week_of_year + year, data = weekly)
est <- summary(fit)$coefficients["promo", ]
ci  <- confint(fit)["promo", ]
cat(sprintf("\nEstimated unit lift from promotions: %.1f%% (95%% CI %.1f%% to %.1f%%), p = %.4f\n",
            (exp(est["Estimate"]) - 1) * 100, (exp(ci[1]) - 1) * 100, (exp(ci[2]) - 1) * 100,
            est["Pr(>|t|)"]))
cat("Next step: units went up, but did revenue and margin? Repeat with net revenue and gross margin.\n")
