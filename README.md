# pose-enhanced-passes

Pose-Enhanced Passes: Linking Biomechanics with Defensive Positioning to Estimate Pass Probabilities
Theresa Pham's PySport Analytics 2.0 Cup Submission

## Introduction
Passing probabilities have traditionally been modeled using tracking data alone. Yet defensive positioning can shape a pass by limiting the passer’s time and options, applying pressure to the intended receiver, or occupying a passing lane. Tracking data can capture aspects of this context, including defender proximity and the availability of passing lanes, while pose data may provide additional information about the passer’s body position during the action.

The public release of pose data creates an opportunity to assess whether biomechanical features improve pass prediction when considered alongside tracking-derived measures of defensive pressure and passing options. Using publicly available SkillCorner pose data from two Australian A-Leauge matches, we derived biomechanical features and compared models trained on biomechanical features, tracking-derived features, and both feature sets, including models incorporating tracking-model predictions. Biomechanics-only models were less predictive than tracking-based models. The stacked random forest performed the best, with a log loss and Brier score of 0.00583 and 0.0473 respectively. 

## Methods
We analyzed passes from two matches with publicly available SkillCorner tracking and pose data. Features were derived for each pass to represent passing context, defensive pressure, and player biomechanics. The defensive features describe local pressure and passing options; they do not directly measure team-level defensive shape or marking assignments.

### Tracking Features
Tracking-derived features included pass distance and angle relative to goal; passer and receiver speed (m/s); the distance from the nearest defender to the passer, intended receiver, and hypothetical passing lane (m); the number of hypothetical passing lanes from the passer to teammates, defined by drawing a line from the passer to each eligible teammate at ball contact; and the number of defenders within 5 m of the passer and within 5 m of the intended receiver. These features capture aspects of defensive pressure around the ball carrier and target, proximity to the potential passing route, and the passer’s available options.

### Pose & Biomechanical Features
Pose-derived features were included to characterize the passer’s and receiver’s body orientation and the passer’s kicking mechanics in the context of the pass. Whereas the tracking features describe defender proximity, passing-lane coverage, and the number of available options, the pose features describe body positioning and movement around ball contact. 

<!-- Figure 1 provides a visual overview of the biomechanics features. 

![Visual Overview of Biomechanics Features](images/biomech_features.png)

Figure 1: Visual Overview of Biomechanics Features -->

The following mathematical definitions formalize the quantities illustrated in the figure. Let $\mathbf{p}_j(t) = (x_j(t), y_j(t), z_j(t)) \in \mathbb{R}^3$ denote the 3D position of joint $j$ at relative time $t$ (where $t = 0\text{ ms}$ is passer's inital contact with the ball using their kicking foot). We define three shared primitives:

* **Joint angle & flexion** (`A–B–C`, where `B` is the joint of interest):
  * **Included angle:** The angle between vectors `a − b` and `c − b`:

    `arccos(((a − b) · (c − b)) / (||a − b||₂ × ||c − b||₂)) × 180° / π`

  * **Flexion:** `180° − included angle`

* **Horizontal orientation & wrapped difference**:
  * **Orientation:** The horizontal angle from point `a` to point `b`:

    `atan2(b_y − a_y, b_x − a_x) × 180° / π`

  * **Wrapped difference:**

    `((α − β + 180) mod 360) − 180`

* **Leg assignment**:
  * **Kicking leg (`k`):** The side (`left` or `right`) with the smaller minimum 3D distance from its ankle, big toe, or heel to the ball at `t = 0`.
  * **Planting leg (`p`):** The opposite side.

From these primitives, we engineered the following features:

* **Passer & receiver orientation**:
  * **Passer hip orientation:** The wrapped difference between the horizontal orientation from the passer's left hip to right hip at time `t` and the horizontal bearing from the ball at `t = 0` to the receiver at `t = 0`.

    `θ_hip,rel(t) = wrap(orientation(p_lHip(t), p_rHip(t)), β_P→R)`

  * **Receiver orientation:** The wrapped difference between the horizontal orientation from the receiver's left shoulder to right shoulder at `t = 0` and the bearing from the receiver shoulder midpoint to the ball at `t = 0`.

    `wrap(orientation(p_rec,lSh(0), p_rec,rSh(0)), β_R→P)`

* **Kicking & planting leg kinematics**:
  * **Knee (`s ∈ {k, p}`):**

    `φ_knee,s(t) = flex(p_s,Hip(t), p_s,Knee(t), p_s,Ankle(t))`

    * **At contact (`t = 0`):** Kicking knee flexion `φ_knee,k(0)` and planting knee flexion `φ_knee,p(0)`.
    * **Maximum (kicking leg):** `max over t ∈ T of φ_knee,k(t)`.
    * **Minimum (kicking leg):** `min over t ∈ T of φ_knee,k(t)`.
    * **Net change (kicking leg):** `φ_knee,k(t_end) − φ_knee,k(t_start)`.

  * **Ankle (`s ∈ {k, p}`):**

    `θ_ankle,s(t) = angle(p_s,Knee(t), p_s,Ankle(t), p_s,BigToe(t))`

    * **At contact (`t = 0`):** Planting ankle angle `θ_ankle,p(0)`.
    * **Maximum (kicking leg):** `max over t ∈ T of θ_ankle,k(t)`.
    * **Minimum (kicking leg):** `min over t ∈ T of θ_ankle,k(t)`.
    * **Net change (kicking leg):** `θ_ankle,k(t_end) − θ_ankle,k(t_start)`.
    * **Speed at contact (kicking leg):**

      `v_ankle,k(0) = ||p_k,Ankle(0) − p_k,Ankle(t₋₁)||₂ / ((0 − t₋₁) / 1000)`

  * **Shin (kicking leg only):**

    `ψ_shin,k(t) = atan2(|δ_z|, sqrt(δ_x² + δ_y²)) × 180° / π`

    where:

    `δ = p_k,Ankle(t) − p_k,Knee(t)`

    * **At contact (`t = 0`):** `ψ_shin,k(0)`.
    * **Maximum:** `max over t ∈ T of ψ_shin,k(t)`.
    * **Minimum:** `min over t ∈ T of ψ_shin,k(t)`.
    * **Net change:** `ψ_shin,k(t_end) − ψ_shin,k(t_start)`.

* **Upper–lower body separation**:
  * **Passer separation at contact (`t = 0`):**

    `S(0) = wrap(θ_sh,rel(0), θ_hip,rel(0))`

    where:

    `θ_sh,rel(t) = wrap(orientation(p_lSh(t), p_rSh(t)), β_P→R)`

  * **Passer pre-contact change:**

    `wrap(S(0), S(t₋₁))`

  * **Receiver separation at contact (`t = 0`):**

    `wrap(orientation(p_rec,lSh(0), p_rec,rSh(0)), orientation(p_rec,lHip(0), p_rec,rHip(0)))`



### Modeling
We fit generalized linear models (GLMs), generalized additive models (GAMs), and random forests on three feature sets: tracking-only, biomechanics-only, and combined. We also evaluated offset GLMs/GAMs using the tracking-only random forest predictions, and a stacked random forest incorporating the tracking-only random forest's predicted logit alongside the biomechanics features. All models were evaluated on the performance cross validation process (an 80/20 split with two folds, one fold = one match) on the two matches with publicly available biomechanics data. 

## Results
The tracking-only random forest outperformed the biomechanics-only random forest (log loss: 0.102 vs. 0.116; Brier score: 0.335 vs. 0.385). The combined-feature random forest performed slightly better than the tracking-only model (0.0990 and 0.325), while the stacked random forest had the lowest reported scores (log loss: 0.00583; Brier score: 0.0473).

| Model | Log loss | Brier score |
|---|---:|---:|
| Stacked random forest | 0.00583 | 0.0473 |
| GAM-offset random forest | 0.0339 | 0.148 |
| Tracking GLM | 0.0979 | 0.320 |
| Tracking GAM | 0.0988 | 0.322 |
| Combined-feature random forest | 0.0990 | 0.325 |
| Tracking random forest | 0.102 | 0.335 |
| GLM with offset | 0.0968 | 0.339 |
| Combined-feature GLM | 0.0993 | 0.341 |
| Combined-feature GAM | 0.100 | 0.343 |
| GAM with offset | 0.0987 | 0.348 |
| Biomechanics random forest | 0.116 | 0.385 |
| Biomechanics GLM | 0.121 | 0.425 |
| Biomechanics GAM | 0.121 | 0.425 |
Table 1: Performance for Various Model Types

As shown in Figure 1, maximum kicking-ankle angle and kicking-knee flexion at ball contact were the most important variables in the stacked random forest. These pose-derived features may contribute information alongside tracking measures of defensive pressure and passing options, though they do not directly measure defensive positioning. Results should be interpreted cautiously given the two-match evaluation.

![Stacked Model Variable Importance Plot](images/stacked_vip.png)
Figure 1: Stacked Model Variable Importances Plot

## Conclusion
We found that pose-derived biomechanical features may add predictive information when combined with tracking measures of defensive pressure and passing options, although biomechanics-only models were less predictive than tracking-based models. The stacked random forest performed best in our two-match evaluation, with kicking-ankle angle and knee flexion at ball contact among its most important features. However, these results are preliminary. The small dataset and limited evaluation restrict how broadly they can be interpreted, and the analysis does not directly establish how defensive positioning affects pass outcomes. Future work should test the approach on more matches, improve pass extraction and ball-contact estimates, and explore pose-based measures of balance alongside team-level defensive shape and spacing.

## Instructions:
1. **Pull the data**
   - Download data from SkillCorner into the `data` folder.
   - Download all requirment packages (list in `requirements.txt`)

2. **Process the data**
   - Run `load_tracking.py` for each `match_id` to include in the analysis. Save the list of `match_id`s for the following steps.
   - Run `get_passes.py` to extract passing events from the dynamic events.
   - Run `get_xp_frame.py` to create a tracking-features-only dataset.
   - Run `match_pose_tracking.py` to load pose data, then run `featurize.py` to build a pose-only featurized dataset.

3. **Modeling**
   - Run `gam.R` to build models comparing tracking-data-only models.
   - Run `biomech_comparison.R` to build pose-plus-tracking models and perform the analysis.




