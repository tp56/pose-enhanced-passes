library(dplyr)
library(tidyr)
library(purrr)
library(mgcv)
library(ranger)
library(tibble)
library(vip)
library(pdp)

# =============================================================================
# 1. CONFIG
# =============================================================================

CONFIG <- list(
  seed      = 25,
  eps       = 1e-15,
  n_reps    = 5,
  test_prop = 0.2,
  n_trees   = 500,

  paths = list(
    base_preds    = "data/pass_preds_mapped.RDS",
    biomech_files = c(
      "data/matches/1925299/1925299_pass_level_biomechanical_features.csv",
      "data/matches/1996435/1996435_pass_level_biomechanical_features.csv"
    ),
    out_preds       = "data/pass_preds_biomech.RDS",
    out_overall_rds = "data/biomech_overall_metrics.RDS",
    out_overall_csv = "data/biomech_overall_metrics.csv"
  )
)

# Variable lists. Change them here and every formula below stays readable.
BASE_VARS <- c("pass_distance", "abs_pass_angle_deg")

BIOMECH_VARS <- c(
  "hip_orientation_rel_receiver_t0ms",
  "kick_ankle_speed_t0ms",
  "kick_shin_angle_t0ms",
  "plant_shin_angle_t0ms",
  "kick_knee_flexion_t0ms",
  "plant_knee_flexion_t0ms",
  "hip_rotation_change_t0ms",
  "trunk_hip_separation_t0ms",
  "separation_change_t0ms",
  "kick_knee_flexion_min",
  "kick_shin_angle_min",
  "kick_ankle_angle_min",
  "kick_knee_flexion_max",
  "kick_shin_angle_max",
  "kick_ankle_angle_max",
  "kick_knee_flexion_net_change",
  "kick_shin_angle_net_change",
  "kick_ankle_angle_net_change", 
  "receiver_orientation_rel_passer",
  "receiver_upper_lower_separation"
)

# =============================================================================
# 2. MODEL REGISTRY
#
# Each entry:
#   name    : output column name
#   family  : "glm", "gam", or "ranger"
#   formula : written out in full. Use s() only for gam.
#             Ranger formulas must be plain (no s(), no offset()).
#
# To add a model, copy an entry and edit it.
# To run a subset, set RUN_MODELS below.
# =============================================================================

MODELS <- list(

  # ---- Base models ----
  list(name = "base_glm", family = "glm",
       formula = completed ~ pass_distance + I(abs(pass_angle_deg)) +
                  passer_nearest_def_dist + receiver_nearest_def_dist +
                  n_defenders_5m_passer + n_defenders_5m_receiver +
                  min_defender_lane_dist + passer_speed + receiver_speed +
                  n_viable_passing_lanes),

  list(name = "base_gam", family = "gam",
       formula = completed ~ s(pass_distance) + s(I(abs(pass_angle_deg))) +
                  s(passer_nearest_def_dist) + s(receiver_nearest_def_dist) +
                  n_defenders_5m_passer + n_defenders_5m_receiver +
                  s(min_defender_lane_dist) + s(passer_speed) +
                  s(receiver_speed) + n_viable_passing_lanes),
    
    list(name = "base_ranger", family = "ranger",
       formula = completed ~ pass_distance + pass_angle_deg +
                  passer_nearest_def_dist + receiver_nearest_def_dist +
                  n_defenders_5m_passer + n_defenders_5m_receiver +
                  min_defender_lane_dist + passer_speed + receiver_speed +
                  n_viable_passing_lanes),

  # ---- Biomech-only models ----
  list(name = "biomech_glm_passer", family = "glm",
       formula = completed ~ hip_orientation_rel_receiver_t0ms +
         kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
         plant_shin_angle_t0ms + kick_knee_flexion_t0ms +plant_knee_flexion_t0ms +
         hip_rotation_change_t0ms + trunk_hip_separation_t0ms + separation_change_t0ms + 
         kick_knee_flexion_min + kick_shin_angle_min + kick_ankle_angle_min +
         kick_knee_flexion_max + kick_shin_angle_max + kick_ankle_angle_max +
         kick_knee_flexion_net_change + kick_shin_angle_net_change +kick_ankle_angle_net_change),

  list(name = "biomech_gam_passer", family = "gam",
       formula = completed ~ hip_orientation_rel_receiver_t0ms +
         kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
         plant_shin_angle_t0ms + kick_knee_flexion_t0ms +plant_knee_flexion_t0ms +
         hip_rotation_change_t0ms + trunk_hip_separation_t0ms + separation_change_t0ms + 
         kick_knee_flexion_min + kick_shin_angle_min + kick_ankle_angle_min +
         kick_knee_flexion_max + kick_shin_angle_max + kick_ankle_angle_max +
         kick_knee_flexion_net_change + kick_shin_angle_net_change +kick_ankle_angle_net_change),

  list(name = "biomech_ranger_passer", family = "ranger",
       formula = completed ~ hip_orientation_rel_receiver_t0ms +
         kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
         plant_shin_angle_t0ms + kick_knee_flexion_t0ms +plant_knee_flexion_t0ms +
         hip_rotation_change_t0ms + trunk_hip_separation_t0ms + separation_change_t0ms + 
         kick_knee_flexion_min + kick_shin_angle_min + kick_ankle_angle_min +
         kick_knee_flexion_max + kick_shin_angle_max + kick_ankle_angle_max +
         kick_knee_flexion_net_change + kick_shin_angle_net_change +kick_ankle_angle_net_change),
  
    list(name = "biomech_glm_full", family = "glm",
       formula = completed ~ hip_orientation_rel_receiver_t0ms +
         kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
         plant_shin_angle_t0ms + kick_knee_flexion_t0ms +plant_knee_flexion_t0ms +
         hip_rotation_change_t0ms + trunk_hip_separation_t0ms + separation_change_t0ms + 
         kick_knee_flexion_min + kick_shin_angle_min + kick_ankle_angle_min +
         kick_knee_flexion_max + kick_shin_angle_max + kick_ankle_angle_max +
         kick_knee_flexion_net_change + kick_shin_angle_net_change +kick_ankle_angle_net_change +
        receiver_orientation_rel_passer + receiver_upper_lower_separation),

  list(name = "biomech_gam_full", family = "gam",
       formula = completed ~ hip_orientation_rel_receiver_t0ms +
         kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
         plant_shin_angle_t0ms + kick_knee_flexion_t0ms +plant_knee_flexion_t0ms +
         hip_rotation_change_t0ms + trunk_hip_separation_t0ms + separation_change_t0ms + 
         kick_knee_flexion_min + kick_shin_angle_min + kick_ankle_angle_min +
         kick_knee_flexion_max + kick_shin_angle_max + kick_ankle_angle_max +
         kick_knee_flexion_net_change + kick_shin_angle_net_change +kick_ankle_angle_net_change +
        receiver_orientation_rel_passer + receiver_upper_lower_separation),

  list(name = "biomech_ranger_full", family = "ranger",
       formula = completed ~ hip_orientation_rel_receiver_t0ms +
         kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
         plant_shin_angle_t0ms + kick_knee_flexion_t0ms +plant_knee_flexion_t0ms +
         hip_rotation_change_t0ms + trunk_hip_separation_t0ms + separation_change_t0ms + 
         kick_knee_flexion_min + kick_shin_angle_min + kick_ankle_angle_min +
         kick_knee_flexion_max + kick_shin_angle_max + kick_ankle_angle_max +
         kick_knee_flexion_net_change + kick_shin_angle_net_change + kick_ankle_angle_net_change +
        receiver_orientation_rel_passer + receiver_upper_lower_separation),
  
  # ---- Combined models: base + biomech full ----
  list(name = "combined_glm", family = "glm",
      formula = completed ~
        pass_distance + I(abs(pass_angle_deg)) +
        passer_nearest_def_dist + receiver_nearest_def_dist +
        n_defenders_5m_passer + n_defenders_5m_receiver +
        min_defender_lane_dist + passer_speed + receiver_speed +
        n_viable_passing_lanes +
        hip_orientation_rel_receiver_t0ms +
        kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
        plant_shin_angle_t0ms + kick_knee_flexion_t0ms +
        plant_knee_flexion_t0ms +
        hip_rotation_change_t0ms + trunk_hip_separation_t0ms +
        separation_change_t0ms +
        kick_knee_flexion_min + kick_shin_angle_min +
        kick_ankle_angle_min +
        kick_knee_flexion_max + kick_shin_angle_max +
        kick_ankle_angle_max +
        kick_knee_flexion_net_change +
        kick_shin_angle_net_change +
        kick_ankle_angle_net_change +
        receiver_orientation_rel_passer +
        receiver_upper_lower_separation),

  list(name = "combined_gam", family = "gam",
      formula = completed ~
        s(pass_distance, k = 5) +
        s(I(abs(pass_angle_deg)), k = 5) +
        s(passer_nearest_def_dist, k = 5) +
        s(receiver_nearest_def_dist, k = 5) +
        n_defenders_5m_passer +
        n_defenders_5m_receiver +
        s(min_defender_lane_dist, k = 5) +
        s(passer_speed, k = 5) +
        s(receiver_speed, k = 5) +
        n_viable_passing_lanes +
        hip_orientation_rel_receiver_t0ms +
        kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
        plant_shin_angle_t0ms + kick_knee_flexion_t0ms +
        plant_knee_flexion_t0ms +
        hip_rotation_change_t0ms + trunk_hip_separation_t0ms +
        separation_change_t0ms +
        kick_knee_flexion_min + kick_shin_angle_min +
        kick_ankle_angle_min +
        kick_knee_flexion_max + kick_shin_angle_max +
        kick_ankle_angle_max +
        kick_knee_flexion_net_change +
        kick_shin_angle_net_change +
        kick_ankle_angle_net_change +
        receiver_orientation_rel_passer +
        receiver_upper_lower_separation),

  list(name = "combined_ranger", family = "ranger",
      formula = completed ~
        pass_distance + pass_angle_deg +
        passer_nearest_def_dist + receiver_nearest_def_dist +
        n_defenders_5m_passer + n_defenders_5m_receiver +
        min_defender_lane_dist + passer_speed + receiver_speed +
        n_viable_passing_lanes +
        hip_orientation_rel_receiver_t0ms +
        kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
        plant_shin_angle_t0ms + kick_knee_flexion_t0ms +
        plant_knee_flexion_t0ms +
        hip_rotation_change_t0ms + trunk_hip_separation_t0ms +
        separation_change_t0ms +
        kick_knee_flexion_min + kick_shin_angle_min +
        kick_ankle_angle_min +
        kick_knee_flexion_max + kick_shin_angle_max +
        kick_ankle_angle_max +
        kick_knee_flexion_net_change +
        kick_shin_angle_net_change +
        kick_ankle_angle_net_change +
        receiver_orientation_rel_passer +
        receiver_upper_lower_separation),

  # ---- Offset models: biomech effects on top of the base logit ----
  list(name = "offset_glm", family = "glm",
      formula = completed ~ offset(base_glm_logit) +
        hip_orientation_rel_receiver_t0ms +
        kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
        plant_shin_angle_t0ms + kick_knee_flexion_t0ms +
        plant_knee_flexion_t0ms +
        hip_rotation_change_t0ms + trunk_hip_separation_t0ms +
        separation_change_t0ms +
        kick_knee_flexion_min + kick_shin_angle_min +
        kick_ankle_angle_min +
        kick_knee_flexion_max + kick_shin_angle_max +
        kick_ankle_angle_max +
        kick_knee_flexion_net_change +
        kick_shin_angle_net_change +
        kick_ankle_angle_net_change +
        receiver_orientation_rel_passer +
        receiver_upper_lower_separation),

  list(name = "offset_gam", family = "gam",
      formula = completed ~ offset(base_gam_logit) +
        s(hip_orientation_rel_receiver_t0ms) +
        s(kick_ankle_speed_t0ms) +
        s(kick_shin_angle_t0ms) +
        s(plant_shin_angle_t0ms) +
        s(kick_knee_flexion_t0ms) +
        s(plant_knee_flexion_t0ms) +
        s(hip_rotation_change_t0ms) +
        s(trunk_hip_separation_t0ms) +
        s(separation_change_t0ms) +
        s(kick_knee_flexion_min) +
        s(kick_shin_angle_min) +
        s(kick_ankle_angle_min) +
        s(kick_knee_flexion_max) +
        s(kick_shin_angle_max) +
        s(kick_ankle_angle_max) +
        s(kick_knee_flexion_net_change) +
        s(kick_shin_angle_net_change) +
        s(kick_ankle_angle_net_change) +
        s(receiver_orientation_rel_passer) +
        s(receiver_upper_lower_separation)),
    
  list(name = "offset_gam_ranger", family = "gam",
     formula = completed ~ offset(ranger_logit) +
        hip_orientation_rel_receiver_t0ms +
        kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
        plant_shin_angle_t0ms + kick_knee_flexion_t0ms +
        plant_knee_flexion_t0ms +
        hip_rotation_change_t0ms + trunk_hip_separation_t0ms +
        separation_change_t0ms +
        kick_knee_flexion_min + kick_shin_angle_min +
        kick_ankle_angle_min +
        kick_knee_flexion_max + kick_shin_angle_max +
        kick_ankle_angle_max +
        kick_knee_flexion_net_change +
        kick_shin_angle_net_change +
        kick_ankle_angle_net_change +
        receiver_orientation_rel_passer +
        receiver_upper_lower_separation),
  
  # ---- Stacked models: base predictions + biomechanics ----
  list(name = "stacked_glm", family = "glm",
      formula = completed ~
        base_gam_logit +
        hip_orientation_rel_receiver_t0ms +
        kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
        plant_shin_angle_t0ms + kick_knee_flexion_t0ms +
        plant_knee_flexion_t0ms +
        hip_rotation_change_t0ms + trunk_hip_separation_t0ms +
        separation_change_t0ms +
        kick_knee_flexion_min + kick_shin_angle_min +
        kick_ankle_angle_min +
        kick_knee_flexion_max + kick_shin_angle_max +
        kick_ankle_angle_max +
        kick_knee_flexion_net_change +
        kick_shin_angle_net_change +
        kick_ankle_angle_net_change +
        receiver_orientation_rel_passer +
        receiver_upper_lower_separation),
  
  list(name = "stacked_gam", family = "gam",
     formula = completed ~
       s(base_gam_logit, k = 5) +
       s(hip_orientation_rel_receiver_t0ms, k = 5) +
       s(kick_ankle_speed_t0ms, k = 5) +
       s(kick_shin_angle_t0ms, k = 5) +
       s(plant_shin_angle_t0ms, k = 5) +
       s(kick_knee_flexion_t0ms, k = 5) +
       s(plant_knee_flexion_t0ms, k = 5) +
       s(hip_rotation_change_t0ms, k = 5) +
       s(trunk_hip_separation_t0ms, k = 5) +
       s(separation_change_t0ms, k = 5) +
       s(kick_knee_flexion_min, k = 5) +
       s(kick_shin_angle_min, k = 5) +
       s(kick_ankle_angle_min, k = 5) +
       s(kick_knee_flexion_max, k = 5) +
       s(kick_shin_angle_max, k = 5) +
       s(kick_ankle_angle_max, k = 5) +
       s(kick_knee_flexion_net_change, k = 5) +
       s(kick_shin_angle_net_change, k = 5) +
       s(kick_ankle_angle_net_change, k = 5) +
       s(receiver_orientation_rel_passer, k = 5) +
       s(receiver_upper_lower_separation, k = 5)),

  list(name = "stacked_ranger", family = "ranger",
      formula = completed ~
        ranger_logit +
        hip_orientation_rel_receiver_t0ms +
        kick_ankle_speed_t0ms + kick_shin_angle_t0ms +
        plant_shin_angle_t0ms + kick_knee_flexion_t0ms +
        plant_knee_flexion_t0ms +
        hip_rotation_change_t0ms + trunk_hip_separation_t0ms +
        separation_change_t0ms +
        kick_knee_flexion_min + kick_shin_angle_min +
        kick_ankle_angle_min +
        kick_knee_flexion_max + kick_shin_angle_max +
        kick_ankle_angle_max +
        kick_knee_flexion_net_change +
        kick_shin_angle_net_change +
        kick_ankle_angle_net_change +
        receiver_orientation_rel_passer +
        receiver_upper_lower_separation))

# Names of models to run. Comment out any you don't want.
RUN_MODELS <- c(
  "base_glm",
  "base_gam",
  "base_ranger",
  "biomech_glm_passer",
  "biomech_gam_passer",
  "biomech_ranger_passer",
  "biomech_glm_full",
  "biomech_gam_full",
  "biomech_ranger_full",
  "combined_glm",
  "combined_gam",
  "combined_ranger",
  "offset_glm",
  "offset_gam",
  "stacked_ranger",
  "offset_gam_ranger"
)

# Columns from the base pipeline to compare against in the metrics
BASELINE_COLS <- c("logit_pred", "gam_pred", "ranger_pred")

# =============================================================================
# 3. DATA LOADING AND PREPARATION
# =============================================================================

load_biomech <- function(files) {
  map(files, read.csv) |> list_rbind()
}

prepare_data <- function(base_preds, biomech, cfg) {
  missing_vars <- setdiff(BIOMECH_VARS, names(biomech))

  if (length(missing_vars) > 0) {
    stop(
      "Missing biomechanical variables:\n",
      paste(missing_vars, collapse = ", "),
      "\n\nAvailable biomechanical variables:\n",
      paste(names(biomech), collapse = ", ")
    )
  }

  biomech_join <- biomech |>
    select(
      match_id,
      event_id = passer_event_id,
      all_of(BIOMECH_VARS)
    )

  base_preds |>
    left_join(
      biomech_join,
      by = c("match_id", "event_id")
    ) |>
    mutate(
      completed = as.integer(as.character(completed)),

      abs_pass_angle_deg = abs(pass_angle_deg),

      base_glm_logit = qlogis(
        pmax(cfg$eps, pmin(1 - cfg$eps, logit_pred))
      ),

      base_gam_logit = qlogis(
        pmax(cfg$eps, pmin(1 - cfg$eps, gam_pred))
      ),

      ranger_logit = qlogis(
        pmax(cfg$eps, pmin(1 - cfg$eps, ranger_pred))
      )
    ) |>
    filter(completed %in% c(0, 1)) |>
    drop_na(
      all_of(c(
        BASE_VARS,
        BIOMECH_VARS,
        "completed",
        "base_glm_logit",
        "base_gam_logit",
        "ranger_logit"
      ))
    )
}

describe_data <- function(data) {
  cat("Passes:", nrow(data), "\n")
  cat("Matches:", n_distinct(data$match_id), "\n")
  print(table(data$completed))
  invisible(data)
}

# =============================================================================
# 4. RANDOM PASS-LEVEL 5-FOLD CROSS-VALIDATION
# =============================================================================

make_splits <- function(data, n_reps = 5, seed = 25) {

  set.seed(seed)

  n <- nrow(data)

  # Randomly allocate every pass to one of five folds
  fold_assignments <- sample(
    rep(seq_len(n_reps), length.out = n)
  )

  tibble(
    pass_row = seq_len(n),
    split = fold_assignments
  )
}

attach_splits <- function(data, split_table) {

  data |>
    mutate(pass_row = row_number()) |>
    left_join(
      split_table,
      by = "pass_row"
    ) |>
    select(-pass_row)
}

# =============================================================================
# 5. FITTING
# =============================================================================

has_offset <- function(formula) {
  grepl("offset(", paste(deparse(formula), collapse = ""), fixed = TRUE)
}

check_gam_smooths <- function(model, train) {

  smooth_vars <- all.vars(model$formula)

  cat("\nMODEL:", model$name, "\n")

  for (v in smooth_vars) {

    if (v %in% names(train)) {

      cat(
        v, ":",
        n_distinct(train[[v]], na.rm = TRUE),
        "unique values\n"
      )

    }
  }
}

fit_predict <- function(model, train, test, cfg) {

  if (model$family == "ranger") {
    if (has_offset(model$formula)) {
      stop(model$name, ": ranger does not support offset() terms")
    }
    if (grepl("s(", paste(deparse(model$formula), collapse = ""), fixed = TRUE)) {
      stop(model$name, ": ranger formulas must not contain s() terms")
    }

    train_r <- train |> mutate(completed = factor(completed, levels = c(0, 1)))

    fit <- ranger(
      model$formula,
      data        = train_r,
      num.trees   = cfg$n_trees,
      probability = TRUE,
      seed        = cfg$seed
    )
    probs <- predict(fit, data = test)$predictions
    return(as.numeric(probs[, "1"]))
  }

  if (model$family == "gam") {
    # check_gam_smooths(model, train)
    fit <- gam(model$formula, data = train,
               family = binomial(link = "logit"), method = "REML")
  } else if (model$family == "glm") {
    fit <- glm(model$formula, data = train,
               family = binomial(link = "logit"))
  } else {
    stop(model$name, ": unknown family '", model$family, "'")
  }

  as.numeric(predict(fit, newdata = test, type = "response"))
}

get_models <- function(names_to_run, registry = MODELS) {
  registry[map_chr(registry, "name") %in% names_to_run]
}

run_split <- function(split_id, data, models, cfg) {
  message("Running fold ", split_id, " of ", cfg$n_reps)
  train <- data |>  filter(split != split_id)
  test <- data |> filter(split == split_id) |> mutate(test_fold = split_id)
  preds <- map(models, ~ fit_predict(.x, train, test, cfg))
  names(preds) <- map_chr(models, "name")
  bind_cols(test, as_tibble(preds))
}

# =============================================================================
# 6. METRICS
# =============================================================================

clip_prob <- function(p, eps) pmax(eps, pmin(1 - eps, p))

brier_score <- function(truth, p) mean((truth - p)^2, na.rm = TRUE)

log_loss <- function(truth, p, eps) {
  p <- clip_prob(p, eps)
  -mean(truth * log(p) + (1 - truth) * log(1 - p), na.rm = TRUE)
}

calc_metrics <- function(data, pred_cols, cfg, truth_col = "completed") {
  map_dfr(pred_cols, function(col) {
    tibble(
      model    = col,
      brier    = brier_score(data[[truth_col]], data[[col]]),
      log_loss = log_loss(data[[truth_col]], data[[col]], cfg$eps)
    )
  })
}

# =============================================================================
# 7. PIPELINE
# =============================================================================

run_pipeline <- function(cfg = CONFIG, models_to_run = RUN_MODELS, save = TRUE) {
  base_preds <- readRDS(cfg$paths$base_preds)
  biomech    <- load_biomech(cfg$paths$biomech_files)
  modelling <- prepare_data(base_preds, biomech, cfg) |> describe_data()
  split_table <- make_splits(modelling, n_reps = cfg$n_reps,
                             seed = cfg$seed)
  data <- attach_splits(modelling, split_table)

  train <- data |>
    filter(split != 1)
  models <- get_models(models_to_run)
  if (length(models) == 0) stop("No models matched RUN_MODELS")

  pass_preds <- map_dfr(seq_len(cfg$n_reps),
                        ~ run_split(.x, data, models, cfg))

  pred_cols       <- c(map_chr(models, "name"), BASELINE_COLS)
  overall_metrics <- calc_metrics(pass_preds, pred_cols, cfg) |>
    arrange(log_loss)

  print(overall_metrics)

  if (save) {
    saveRDS(pass_preds,      cfg$paths$out_preds)
    saveRDS(overall_metrics, cfg$paths$out_overall_rds)
    write.csv(overall_metrics, cfg$paths$out_overall_csv, row.names = FALSE)
  }

  invisible(list(predictions = pass_preds, overall = overall_metrics))
}

fit_full_model <- function(model, data, cfg) {
  if (model$family == "ranger") {
    if (has_offset(model$formula)) {
      stop(model$name, ": ranger does not support offset() terms")
    }

    train <- data |>
      mutate(completed = factor(completed, levels = c(0, 1)))

    return(ranger(
      model$formula,
      data = train,
      num.trees = cfg$n_trees,
      probability = TRUE,
      importance = "permutation",
      seed = cfg$seed
    ))
  }

  if (model$family == "gam") {
    return(mgcv::gam(
      model$formula,
      data = data,
      family = binomial(link = "logit"),
      method = "REML"
    ))
  }

  if (model$family == "glm") {
    return(glm(
      model$formula,
      data = data,
      family = binomial(link = "logit")
    ))
  }

  stop(model$name, ": unknown family '", model$family, "'")
}

# =============================================================================
# 8. RUN
# =============================================================================
biomech <- load_biomech(CONFIG$paths$biomech_files)

# Inspect all available columns
# names(biomech)
# # Check which requested variables are missing
# setdiff(BIOMECH_VARS, names(biomech))
# # Check which requested variables are available
# intersect(BIOMECH_VARS, names(biomech))
# file_cols <- map(CONFIG$paths$biomech_files, function(f) {
#   names(read.csv(f, nrows = 1))
# })
# names(file_cols) <- basename(CONFIG$paths$biomech_files)

# file_cols
# results <- run_pipeline()


# base_preds <- readRDS(CONFIG$paths$base_preds) |> filter(match_id == 1925299 | match_id == 1996435)

# cat("ORIGINAL BASE PREDICTIONS\n")
# cat("Rows:", nrow(base_preds), "\n")
# cat("Matches:", n_distinct(base_preds$match_id), "\n")

# summary(base_preds$passer_nearest_def_dist)
# summary(base_preds$receiver_nearest_def_dist)
# summary(base_preds$n_viable_passing_lanes)

# =============================================================================
# 8. FIT
# =============================================================================
predictions <- readRDS(CONFIG$paths$out_preds)

base_preds <- readRDS(CONFIG$paths$base_preds)
biomech <- load_biomech(CONFIG$paths$biomech_files)
model_data <- prepare_data(base_preds, biomech, CONFIG)

# Select the models you want to interpret
models_to_plot <- get_models(c(
  "base_glm",
  "base_gam",
  "base_ranger",
  "biomech_glm_passer",
  "biomech_gam_passer",
  "biomech_ranger_passer",
  "biomech_glm_full",
  "biomech_gam_full",
  "biomech_ranger_full",
  "combined_glm",
  "combined_gam",
  "combined_ranger",
  "offset_glm",
  "offset_gam",
  "stacked_ranger",
  "offset_gam_ranger"
))

interpretation_fits <- purrr::map(models_to_plot, function(model) {
  fit <- fit_full_model(model, model_data, CONFIG)
})

names(interpretation_fits) <- purrr::map_chr(models_to_plot, "name")
saveRDS(interpretation_fits, "interpretation_fits.rds")

# pdps -------------------------------------------------------------------
fits <- readRDS("interpretation_fits.rds")

plot_pdps <- function(name) {

  fit <- fits[[name]]

  if (is.null(fit)) {
    stop("Model not found: ", name)
  }

  model <- get_models(name)[[1]]

  features <- model_features(
    model$formula,
    modelling
  )

  results <- list()

  for (feature in features) {

    message("Generating PDP: ", name, " - ", feature)

    pd <- pdp::partial(
      object = fit,
      pred.var = feature,
      train = modelling,
      pred.fun = model_pred,
      grid.resolution = pdp_grid_resolution,
      ice = FALSE,
      plot = FALSE
    )

    pd <- pd |>
      dplyr::group_by(.data[[feature]]) |>
      dplyr::summarise(
        yhat = mean(yhat, na.rm = TRUE),
        .groups = "drop"
      ) |>
      dplyr::arrange(.data[[feature]])

    p <- ggplot(
      pd,
      aes(
        x = .data[[feature]],
        y = yhat,
        group = 1
      )
    ) +
      geom_line(
        linewidth = 0.9,
        colour = "#2878A5"
      ) +
      labs(
        title = paste(name, "-", feature),
        x = feature,
        y = "Predicted probability"
      ) +
      theme_minimal(base_size = 11)

    results[[feature]] <- p
  }

  results
}
