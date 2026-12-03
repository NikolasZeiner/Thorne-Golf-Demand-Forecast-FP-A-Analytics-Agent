# ------------------------------------------------------------------
# Thorne Golf Co. - monthly demand forecast by category
#
# 1. Aggregate weekly sales to monthly net revenue by category
# 2. Hold out May-Oct 2026 and compare three models on that holdout:
#      ETS (exponential smoothing), ARIMA, and a regression with
#      trend + month-of-year + "recent launch" indicator
# 3. Refit the best model per category on all data and forecast
#    Nov 2026 - Oct 2027 with 80% and 95% intervals
# 4. Write CSVs for Power BI: model accuracy and the forecast
#
# Run from the project root:  Rscript R/forecast_demand.R
# ------------------------------------------------------------------
suppressPackageStartupMessages({
  library(dplyr); library(readr); library(tidyr); library(forecast); library(ggplot2)
})

sales    <- read_csv("data/fact_sales_weekly.csv", show_col_types = FALSE)
products <- read_csv("data/dim_product.csv", show_col_types = FALSE)
launches <- read_csv("data/product_launches.csv", show_col_types = FALSE)
planned  <- read_csv("data/planned_launches_2027.csv", show_col_types = FALSE)

# --- clean (mirrors the Power Query steps) --------------------------
sales <- sales %>%
  mutate(sku = toupper(trimws(sku))) %>%
  distinct()                                   # removes the duplicated R112 April 2025 load

monthly <- sales %>%
  inner_join(products %>% select(sku, category), by = "sku") %>%
  mutate(month = as.Date(format(week_ending, "%Y-%m-01"))) %>%
  group_by(category, month) %>%
  summarise(net_revenue = sum(net_revenue), .groups = "drop") %>%
  complete(category, month = seq(min(month), max(month), by = "month"),
           fill = list(net_revenue = 0)) %>%
  group_by(category) %>%
  filter(month >= min(month[net_revenue > 0])) %>%   # drop months before a category's first sale
  ungroup()

# --- launch indicator: a new model launched in this category in the last 3 months
launch_months <- bind_rows(
  launches %>% transmute(category, launch = as.Date(format(launch_date, "%Y-%m-01"))),
  planned  %>% transmute(category, launch = as.Date(format(planned_launch_date, "%Y-%m-01")))
)
recent_launch <- function(cat, months) {
  l <- launch_months$launch[launch_months$category == cat]
  if (length(l) == 0) return(rep(0L, length(months)))
  sapply(months, function(m) {
    gap <- (as.integer(format(m, "%Y")) - as.integer(format(l, "%Y"))) * 12 +
           (as.integer(format(m, "%m")) - as.integer(format(l, "%m")))
    as.integer(any(gap >= 0 & gap <= 2))
  })
}

train_end   <- as.Date("2026-04-01")
test_months <- seq(as.Date("2026-05-01"), as.Date("2026-10-01"), by = "month")
future      <- seq(as.Date("2026-11-01"), by = "month", length.out = 12)
mape <- function(a, f) mean(abs((a - f) / a)) * 100

results <- list(); fcasts <- list()
for (cat in sort(unique(monthly$category))) {
  d <- monthly %>% filter(category == cat) %>% arrange(month)
  d <- d %>% filter(month >= min(month[net_revenue > 0]))       # start at first sale
  y_all <- ts(d$net_revenue, start = c(as.integer(format(d$month[1], "%Y")), as.integer(format(d$month[1], "%m"))), frequency = 12)
  tr <- d$month <= train_end
  y_tr <- ts(d$net_revenue[tr], start = start(y_all), frequency = 12)
  x_all <- matrix(recent_launch(cat, d$month), ncol = 1, dimnames = list(NULL, "launch"))
  x_tr <- x_all[tr, , drop = FALSE]; x_te <- x_all[!tr, , drop = FALSE]
  actual <- d$net_revenue[!tr]
  h <- sum(!tr)

  fits <- list(
    ETS   = function(y, x, xf, h) forecast(ets(y), h = h),
    ARIMA = function(y, x, xf, h) forecast(auto.arima(y, xreg = if (sd(x) > 0) x else NULL),
                                           xreg = if (sd(x) > 0) xf else NULL, h = h),
    Regression = function(y, x, xf, h) {
      df <- data.frame(launch = x[, 1]); nd <- data.frame(launch = xf[, 1])
      fit <- if (sd(x) > 0) tslm(y ~ trend + season + launch, data = df) else tslm(y ~ trend + season)
      forecast(fit, newdata = nd, h = h)
    })
  acc <- sapply(names(fits), function(m) {
    f <- tryCatch(fits[[m]](y_tr, x_tr, x_te, h), error = function(e) NULL)
    if (is.null(f)) NA else mape(actual, as.numeric(f$mean))
  })
  best <- names(which.min(acc))
  results[[cat]] <- data.frame(category = cat, model = names(acc), holdout_mape = round(acc, 1),
                               is_best = names(acc) == best)

  x_f <- matrix(recent_launch(cat, future), ncol = 1, dimnames = list(NULL, "launch"))
  f <- fits[[best]](y_all, x_all, x_f, 12)
  fcasts[[cat]] <- data.frame(category = cat, month = future, model = best,
                              forecast = pmax(as.numeric(f$mean), 0),
                              lo80 = pmax(as.numeric(f$lower[, 1]), 0), hi80 = as.numeric(f$upper[, 1]),
                              lo95 = pmax(as.numeric(f$lower[, 2]), 0), hi95 = as.numeric(f$upper[, 2]))
}

accuracy <- bind_rows(results); forecast_out <- bind_rows(fcasts)
write_csv(accuracy, "output/model_accuracy.csv")
write_csv(forecast_out %>% mutate(across(where(is.numeric), ~ round(.x, 0))), "output/forecast_by_category.csv")
write_csv(monthly, "output/monthly_actuals_by_category.csv")

print(accuracy %>% filter(is_best) %>% select(category, model, holdout_mape))
cat("\nTotal forecast Nov 2026 - Oct 2027: $", format(round(sum(forecast_out$forecast)), big.mark = ","), "\n", sep = "")

# chart: actuals + forecast with 80% band, all categories
p <- ggplot() +
  geom_line(data = monthly, aes(month, net_revenue / 1e3)) +
  geom_ribbon(data = forecast_out, aes(month, ymin = lo80 / 1e3, ymax = hi80 / 1e3), alpha = 0.2) +
  geom_line(data = forecast_out, aes(month, forecast / 1e3), linetype = "dashed") +
  facet_wrap(~ category, scales = "free_y") +
  labs(title = "Thorne Golf - monthly net revenue and 12-month forecast",
       x = NULL, y = "Net revenue ($K)") + theme_minimal()
ggsave("output/forecast_chart.png", p, width = 12, height = 8, dpi = 120)
