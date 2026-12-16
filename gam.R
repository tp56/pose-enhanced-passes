library(broom)
library(mgcv)
library(gratia)
library(ranger)
library(dplyr)
library(purrr)
library(tibble)
library(tidyverse)

xp_frame <- read.csv("data/full_frame.csv")
xp_frame <- xp_frame |>
  mutate(completed = factor(completed))

# pass_gam <- gam(
#     completed ~ s(pass_distance) + s(I(abs(pass_angle_deg))) +
#       s(passer_nearest_def_dist) + s(receiver_nearest_def_dist) +
#       s(n_defenders_5m_passer, k = 3) + s(n_defenders_5m_receiver, k = 3) +
#       s(min_defender_lane_dist) + s(passer_speed) +
#       s(receiver_speed) + s(n_viable_passing_lanes, k = 3) +
#       factor(pass_direction),
#     data = xp_frame,
#     na.action = na.omit,
#     family = binomial()
#   )
# tidy(pass_gam)

# summary(pass_gam)
# # exp(coef(pass_gam))
# plot(pass_gam, pages = 1, shade = TRUE, scale = 0)
# draw(pass_gam)


# cv ---------------------------------------------------------------------

set.seed(25)
N_FOLDS <- 10

games_folds <- xp_frame |>
  distinct(match_id) |>
  mutate(fold = sample(rep(1:N_FOLDS, length.out = n())))

xp_frame <- xp_frame |>
  left_join(games_folds, by = join_by(match_id))

pass_cv <- function(x) {
  pass_train <- xp_frame |> filter(fold != x)
  pass_train <- xp_frame |> filter(fold != 1)

  pass_glm <- glm(
    completed ~ pass_distance + I(abs(pass_angle_deg)) +
      passer_nearest_def_dist + receiver_nearest_def_dist +
      n_defenders_5m_passer + n_defenders_5m_receiver +
      min_defender_lane_dist + passer_speed + receiver_speed +
      n_viable_passing_lanes,
    data = pass_train,
    na.action = na.omit,
    family = binomial(link = "logit")
  )
  
  pass_gam <- gam(
    completed ~ s(pass_distance) + s(I(abs(pass_angle_deg))) +
      s(passer_nearest_def_dist) + s(receiver_nearest_def_dist) +
      s(n_defenders_5m_passer, k = 3) + s(n_defenders_5m_receiver, k = 3) +
      s(min_defender_lane_dist) + s(passer_speed) +
      s(receiver_speed) + s(n_viable_passing_lanes, k = 3) ,
    data = pass_train,
    na.action = na.omit,
    family = binomial(link = "logit")
  )

  pass_ranger <- ranger(
    completed ~ pass_distance + pass_angle_deg +
      passer_nearest_def_dist + receiver_nearest_def_dist +
      n_defenders_5m_passer + n_defenders_5m_receiver +
      min_defender_lane_dist + passer_speed + receiver_speed +
      n_viable_passing_lanes,
    data = pass_train,
    num.trees = 500,
    probability = TRUE,
    na.action = "na.omit"
  )

  glm_pred <- predict(pass_glm, newdata = pass_test, type = "response")
  gam_pred <- predict(pass_gam, newdata = pass_test, type = "response")

  ranger_probs <- predict(pass_ranger, data = pass_test)$predictions
  print(pass_ranger$forest$levels)

  ranger_pred <- ranger_probs[, "1"]  

  pass_out <- pass_test |>
  mutate(
    gam_pred = as.numeric(gam_pred),
    logit_pred = as.numeric(glm_pred),
    ranger_pred = as.numeric(ranger_pred),
    test_actual = completed,
    test_fold = x
  )

  return(pass_out)
}

pass_preds <- purrr::map(1:N_FOLDS, pass_cv) |>
  purrr::list_rbind()

saveRDS(pass_preds, "data/pass_preds_mapped.RDS")
eps <- 1e-15

# pass_preds |>
#   summarise(
#     # gam_brier = mean((test_actual - gam_pred)^2, na.rm = TRUE),
#     # logit_brier = mean((test_actual - logit_pred)^2, na.rm = TRUE),
#     ranger_brier = mean((test_actual - ranger_pred)^2, na.rm = TRUE),

#     # gam_log_loss = -mean(
#     #   test_actual * log(pmax(eps, pmin(1 - eps, gam_pred))) +
#     #     (1 - test_actual) * log(pmax(eps, pmin(1 - eps, 1 - gam_pred))),
#     #   na.rm = TRUE
#     # ),
#     # logit_log_loss = -mean(
#     #   test_actual * log(pmax(eps, pmin(1 - eps, logit_pred))) +
#     #     (1 - test_actual) * log(pmax(eps, pmin(1 - eps, 1 - logit_pred))),
#     #   na.rm = TRUE
#     # ),
#     ranger_log_loss = -mean(
#       test_actual * log(pmax(eps, pmin(1 - eps, ranger_pred))) +
#         (1 - test_actual) * log(pmax(eps, pmin(1 - eps, 1 - ranger_pred))),
#       na.rm = TRUE
#     )
#   ) |>
#   print(digits = 10)

# pass_preds |>
#   group_by(test_fold) |>
#   summarise(
#     n = n(),
#     # gam_brier = mean((test_actual - gam_pred)^2, na.rm = TRUE),
#     # logit_brier = mean((test_actual - logit_pred)^2, na.rm = TRUE),
#     ranger_brier = mean((test_actual - ranger_pred)^2, na.rm = TRUE),

#     # gam_log_loss = -mean(
#     #   test_actual * log(pmax(eps, pmin(1 - eps, gam_pred))) +
#     #     (1 - test_actual) * log(pmax(eps, pmin(1 - eps, 1 - gam_pred))),
#     #   na.rm = TRUE
#     # ),
#     # logit_log_loss = -mean(
#     #   test_actual * log(pmax(eps, pmin(1 - eps, logit_pred))) +
#     #     (1 - test_actual) * log(pmax(eps, pmin(1 - eps, 1 - logit_pred))),
#     #   na.rm = TRUE
#     # ),
#     ranger_log_loss = -mean(
#       test_actual * log(pmax(eps, pmin(1 - eps, ranger_pred))) +
#         (1 - test_actual) * log(pmax(eps, pmin(1 - eps, 1 - ranger_pred))),
#       na.rm = TRUE
#     ),
#     # mean_abs_diff_gam_logit = mean(abs(gam_pred - logit_pred), na.rm = TRUE),
#     # mean_abs_diff_gam_ranger = mean(abs(gam_pred - ranger_pred), na.rm = TRUE),
#     # mean_abs_diff_logit_ranger = mean(abs(logit_pred - ranger_pred), na.rm = TRUE),
#     .groups = "drop"
#   )


# pass_preds |>
#   select(test_actual, gam_pred, logit_pred, ranger_pred) |>
#   pivot_longer(
#     cols = c(gam_pred, logit_pred, ranger_pred),
#     names_to = "model",
#     values_to = "test_pred_prob"
#   ) |>
#   filter(!is.na(test_pred_prob)) |>
#   mutate(
#     model = recode(
#       model,
#       gam_pred = "GAM",
#       logit_pred = "GLM",
#       ranger_pred = "Ranger"
#     ),
#     bin_pred_prob = round(test_pred_prob / 0.05) * 0.05
#   ) |>
#   group_by(model, bin_pred_prob) |>
#   summarize(
#     n_passes = n(),
#     bin_actual_prob = mean(test_actual, na.rm = TRUE),
#     bin_se = sqrt(bin_actual_prob * (1 - bin_actual_prob) / n_passes),
#     .groups = "drop"
#   ) |>
#   mutate(
#     bin_upper = pmin(bin_actual_prob + 2 * bin_se, 1),
#     bin_lower = pmax(bin_actual_prob - 2 * bin_se, 0)
#   ) |>
#   ggplot(aes(x = bin_pred_prob, y = bin_actual_prob)) +
#   geom_point() +
#   geom_errorbar(aes(ymin = bin_lower, ymax = bin_upper)) +
#   geom_abline(
#     slope = 1, intercept = 0,
#     color = "black", linetype = "dashed"
#   ) +
#   facet_wrap(~model, ncol = 3) +
#   coord_equal() +
#   scale_x_continuous(limits = c(0, 1)) +
#   scale_y_continuous(limits = c(0, 1)) +
#   labs(
#     x = "Estimated completion probability",
#     y = "Observed completion frequency"
#   ) +
#   theme_bw() +
#   theme(
#     legend.position = "bottom",
#     strip.background = element_blank()
#   )
