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

* **Joint angle & flexion**  
  Here, A–B–C denotes the angle, with B as the joint of interest, and A and C are joints above it.

  * **Included angle**

    $$
    \angle(\mathbf{a},\mathbf{b},\mathbf{c})
    =
    \arccos\left(
    \frac{(\mathbf{a}-\mathbf{b})\cdot(\mathbf{c}-\mathbf{b})}
    {\|\mathbf{a}-\mathbf{b}\|_2\|\mathbf{c}-\mathbf{b}\|_2}
    \right)
    \frac{180^\circ}{\pi}
    $$

  * **Flexion**

    $$
    \mathrm{flex}(\mathbf{a},\mathbf{b},\mathbf{c})
    =
    180^\circ-\angle(\mathbf{a},\mathbf{b},\mathbf{c})
    $$

* **Horizontal orientation & wrapped difference**

  * **Orientation**

    $$
    \theta_{\text{horiz}}(\mathbf{a},\mathbf{b})
    =
    \mathrm{atan2}(b_y-a_y,\ b_x-a_x)
    \frac{180^\circ}{\pi}
    $$

  * **Wrapped difference**

    $$
    \Delta_{\text{wrap}}(\alpha,\beta)
    =
    ((\alpha-\beta+180)\bmod 360)-180
    $$

* **Leg assignment**

  * **Kicking leg, \(k\):** The side \(s\in\{\text{left},\text{right}\}\) with the smaller minimum 3D distance from its ankle, big toe, or heel to the ball at \(t=0\).
  * **Planting leg, \(p\):** The opposite side.

From these primitives, we engineered the following features:

* **Passer & receiver orientation**

  * **Passer hip orientation**

    $$
    \theta_{\text{hip,rel}}(t)
    =
    \Delta_{\text{wrap}}\left(
    \theta_{\text{horiz}}\left(
    \mathbf{p}_{\text{lHip}}(t),
    \mathbf{p}_{\text{rHip}}(t)
    \right),
    \beta_{P\to R}
    \right)
    $$

    Here, \(\beta_{P\to R}\) is the horizontal bearing from the ball at \(t=0\) to the receiver at \(t=0\).

  * **Receiver orientation**

    $$
    \Delta_{\text{wrap}}\left(
    \theta_{\text{horiz}}\left(
    \mathbf{p}_{\text{rec,lSh}}(0),
    \mathbf{p}_{\text{rec,rSh}}(0)
    \right),
    \beta_{R\to P}
    \right)
    $$

    Here, \(\beta_{R\to P}\) is the horizontal bearing from the receiver shoulder midpoint to the ball at \(t=0\).

* **Kicking & planting leg kinematics**

  * **Knee** (\(s\in\{k,p\}\))

    $$
    \phi_{\text{knee},s}(t)
    =
    \mathrm{flex}\left(
    \mathbf{p}_{s,\text{Hip}}(t),
    \mathbf{p}_{s,\text{Knee}}(t),
    \mathbf{p}_{s,\text{Ankle}}(t)
    \right)
    $$

    * **At contact (\(t=0\)):** Kicking knee flexion, \(\phi_{\text{knee},k}(0)\), and planting knee flexion, \(\phi_{\text{knee},p}(0)\).
    * **Maximum (kicking leg):**

      $$
      \max_{t\in\mathcal{T}}\phi_{\text{knee},k}(t)
      $$

    * **Minimum (kicking leg):**

      $$
      \min_{t\in\mathcal{T}}\phi_{\text{knee},k}(t)
      $$

    * **Net change (kicking leg):**

      $$
      \phi_{\text{knee},k}(t_{\text{end}})
      -
      \phi_{\text{knee},k}(t_{\text{start}})
      $$

  * **Ankle** (\(s\in\{k,p\}\))

    $$
    \theta_{\text{ankle},s}(t)
    =
    \angle\left(
    \mathbf{p}_{s,\text{Knee}}(t),
    \mathbf{p}_{s,\text{Ankle}}(t),
    \mathbf{p}_{s,\text{BigToe}}(t)
    \right)
    $$

    * **At contact (\(t=0\)):** Planting ankle angle, \(\theta_{\text{ankle},p}(0)\).
    * **Maximum (kicking leg):**

      $$
      \max_{t\in\mathcal{T}}\theta_{\text{ankle},k}(t)
      $$

    * **Minimum (kicking leg):**

      $$
      \min_{t\in\mathcal{T}}\theta_{\text{ankle},k}(t)
      $$

    * **Net change (kicking leg):**

      $$
      \theta_{\text{ankle},k}(t_{\text{end}})
      -
      \theta_{\text{ankle},k}(t_{\text{start}})
      $$

    * **Speed at contact (kicking leg):**

      $$
      v_{\text{ankle},k}(0)
      =
      \frac{
      \left\|
      \mathbf{p}_{k,\text{Ankle}}(0)
      -
      \mathbf{p}_{k,\text{Ankle}}(t_{-1})
      \right\|_2
      }{
      (0-t_{-1})/1000
      }
      $$

  * **Shin (kicking leg only)**

    $$
    \psi_{\text{shin},k}(t)
    =
    \mathrm{atan2}\left(
    |\delta_z|,
    \sqrt{\delta_x^2+\delta_y^2}
    \right)
    \frac{180^\circ}{\pi}
    $$

    where

    $$
    \boldsymbol{\delta}
    =
    \mathbf{p}_{k,\text{Ankle}}(t)
    -
    \mathbf{p}_{k,\text{Knee}}(t)
    $$

    * **At contact (\(t=0\)):** \(\psi_{\text{shin},k}(0)\).
    * **Maximum:**

      $$
      \max_{t\in\mathcal{T}}\psi_{\text{shin},k}(t)
      $$

    * **Minimum:**

      $$
      \min_{t\in\mathcal{T}}\psi_{\text{shin},k}(t)
      $$

    * **Net change:**

      $$
      \psi_{\text{shin},k}(t_{\text{end}})
      -
      \psi_{\text{shin},k}(t_{\text{start}})
      $$

* **Upper–lower body separation**

  * **Passer separation at contact (\(t=0\))**

    $$
    S(0)
    =
    \Delta_{\text{wrap}}\left(
    \theta_{\text{sh,rel}}(0),
    \theta_{\text{hip,rel}}(0)
    \right)
    $$

    where

    $$
    \theta_{\text{sh,rel}}(t)
    =
    \Delta_{\text{wrap}}\left(
    \theta_{\text{horiz}}\left(
    \mathbf{p}_{\text{lSh}}(t),
    \mathbf{p}_{\text{rSh}}(t)
    \right),
    \beta_{P\to R}
    \right)
    $$

  * **Passer pre-contact change**

    $$
    \Delta_{\text{wrap}}\left(S(0),S(t_{-1})\right)
    $$

  * **Receiver separation at contact (\(t=0\))**

    $$
    \Delta_{\text{wrap}}\left(
    \theta_{\text{horiz}}\left(
    \mathbf{p}_{\text{rec,lSh}}(0),
    \mathbf{p}_{\text{rec,rSh}}(0)
    \right),
    \theta_{\text{horiz}}\left(
    \mathbf{p}_{\text{rec,lHip}}(0),
    \mathbf{p}_{\text{rec,rHip}}(0)
    \right)
    )
    $$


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




