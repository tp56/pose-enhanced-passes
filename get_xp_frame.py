# from pathlib import Path
# import numpy as np
# import pandas as pd


# def add_all_pass_features_vectorized(
#     pass_df: pd.DataFrame, track_df: pd.DataFrame
# ) -> pd.DataFrame:
#   """Extracts spatial, kinematic, and contextual defender features at pass release frame (25 fps)."""
#   result = pass_df.copy()

#   # ============================================================================
#   # 0. INITIALIZE RESULT TABLE & ALIAS COLUMN NAMES
#   # ============================================================================
#   if "pass_start_frame" in result.columns and "kick_frame" not in result.columns:
#     result["kick_frame"] = result["pass_start_frame"]
#   if "pass_end_frame" in result.columns and "frame_end" not in result.columns:
#     result["frame_end"] = result["pass_end_frame"]
#   if "passer_event_id" in result.columns and "event_id" not in result.columns:
#     result["event_id"] = result["passer_event_id"]
#   if "team_shortname" in result.columns and "team_name" not in result.columns:
#     result["team_name"] = result["team_shortname"]
#   if "passer_id" not in result.columns and "player_id" in result.columns:
#     result["passer_id"] = result["player_id"]
#   if (
#       "receiver_id" not in result.columns
#       and "targeted_receiver_id" in result.columns
#   ):
#     result["receiver_id"] = result["targeted_receiver_id"]

#   # Reset index to guarantee clean, 0-indexed integer indexing
#   result = result.reset_index(drop=True)
#   result["pass_row_id"] = np.arange(len(result))
#   result["completed"] = (result["pass_outcome"] == "successful").astype("int8")

#   # ============================================================================
#   # 1. GET POSITIONS AT PASS START FRAME
#   # ============================================================================
#   passer_track = track_df[[
#       "frame",
#       "player_id",
#       "x",
#       "y",
#       "period",
#       "direction_player_1st_half",
#       "direction_player_2nd_half",
#   ]].rename(columns={"x": "passer_x", "y": "passer_y"})

#   result = pd.merge(
#       result,
#       passer_track,
#       left_on=["kick_frame", "passer_id"],
#       right_on=["frame", "player_id"],
#       how="left",
#       suffixes=("", "_track_passer"),
#   ).drop(
#       columns=["frame_track_passer", "player_id_track_passer"], errors="ignore"
#   )

#   receiver_track = track_df[["frame", "player_id", "x", "y"]].rename(
#       columns={"x": "receiver_x", "y": "receiver_y"}
#   )

#   result = pd.merge(
#       result,
#       receiver_track,
#       left_on=["kick_frame", "receiver_id"],
#       right_on=["frame", "player_id"],
#       how="left",
#       suffixes=("", "_track_rec"),
#   ).drop(columns=["frame_track_rec", "player_id_track_rec"], errors="ignore")

#   # Clean up duplicate frame/player_id columns if created during merge
#   for col in ["player_id_x", "player_id_y", "frame_x", "frame_y"]:
#     if col in result.columns:
#       result = result.drop(columns=[col])

#   # ============================================================================
#   # 2. CALCULATE PASS DISTANCE AND ANGLE
#   # ============================================================================
#   result["pass_distance"] = np.sqrt(
#       (result["receiver_x"] - result["passer_x"]) ** 2
#       + (result["receiver_y"] - result["passer_y"]) ** 2
#   )
#   result["pass_angle_calc"] = (
#       np.arctan2(
#           result["receiver_y"] - result["passer_y"],
#           result["receiver_x"] - result["passer_x"],
#       )
#       * 180.0
#       / np.pi
#   )

#   # ============================================================================
#   # 3. GET ALL DEFENDERS AT PASS START FRAME
#   # ============================================================================
#   track_at_pass = track_df[track_df["frame"].isin(result["kick_frame"])].copy()
#   if "team_name" in track_at_pass.columns:
#     track_at_pass = track_at_pass.rename(
#         columns={"team_name": "track_team_name"}
#     )

#   pass_team_info = result[[
#       "pass_row_id",
#       "kick_frame",
#       "team_name",
#       "passer_id",
#       "passer_x",
#       "passer_y",
#       "receiver_x",
#       "receiver_y",
#   ]].rename(columns={"team_name": "pass_team_name"})

#   defenders_at_pass = pd.merge(
#       track_at_pass[["frame", "player_id", "x", "y", "track_team_name"]],
#       pass_team_info,
#       left_on="frame",
#       right_on="kick_frame",
#       how="inner",
#   )

#   defenders_at_pass = defenders_at_pass[
#       defenders_at_pass["track_team_name"].notna()
#       & (
#           defenders_at_pass["track_team_name"]
#           != defenders_at_pass["pass_team_name"]
#       )
#   ].rename(
#       columns={
#           "x": "defender_x",
#           "y": "defender_y",
#           "player_id": "defender_id",
#       }
#   )

#   # ============================================================================
#   # 4, 5 & 6. DEFENDER PROXIMITY, 5M COUNTS, & LANE DISTANCE
#   # ============================================================================
#   if not defenders_at_pass.empty:
#     defenders_at_pass["dist_to_passer"] = np.sqrt(
#         (defenders_at_pass["defender_x"] - defenders_at_pass["passer_x"]) ** 2
#         + (defenders_at_pass["defender_y"] - defenders_at_pass["passer_y"]) ** 2
#     )
#     defenders_at_pass["dist_to_receiver"] = np.sqrt(
#         (defenders_at_pass["defender_x"] - defenders_at_pass["receiver_x"]) ** 2
#         + (defenders_at_pass["defender_y"] - defenders_at_pass["receiver_y"])
#         ** 2
#     )
#     defenders_at_pass["is_5m_passer"] = (
#         defenders_at_pass["dist_to_passer"] <= 5
#     ).astype("int8")
#     defenders_at_pass["is_5m_receiver"] = (
#         defenders_at_pass["dist_to_receiver"] <= 5
#     ).astype("int8")

#     pass_length = np.sqrt(
#         (defenders_at_pass["receiver_x"] - defenders_at_pass["passer_x"]) ** 2
#         + (defenders_at_pass["receiver_y"] - defenders_at_pass["passer_y"]) ** 2
#     )
#     numerator = np.abs(
#         (defenders_at_pass["receiver_y"] - defenders_at_pass["passer_y"])
#         * defenders_at_pass["defender_x"]
#         - (defenders_at_pass["receiver_x"] - defenders_at_pass["passer_x"])
#         * defenders_at_pass["defender_y"]
#         + defenders_at_pass["receiver_x"] * defenders_at_pass["passer_y"]
#         - defenders_at_pass["receiver_y"] * defenders_at_pass["passer_x"]
#     )
#     defenders_at_pass["lane_dist"] = np.where(
#         pass_length > 0, numerator / pass_length, np.nan
#     )

#     def_stats = (
#         defenders_at_pass.groupby("pass_row_id")
#         .agg(
#             passer_nearest_def_dist=("dist_to_passer", "min"),
#             receiver_nearest_def_dist=("dist_to_receiver", "min"),
#             n_defenders_5m_passer=("is_5m_passer", "sum"),
#             n_defenders_5m_receiver=("is_5m_receiver", "sum"),
#             min_defender_lane_dist=("lane_dist", "min"),
#         )
#         .reset_index()
#     )

#     result = pd.merge(result, def_stats, on="pass_row_id", how="left")
#   else:
#     result["passer_nearest_def_dist"] = np.nan
#     result["receiver_nearest_def_dist"] = np.nan
#     result["n_defenders_5m_passer"] = 0
#     result["n_defenders_5m_receiver"] = 0
#     result["min_defender_lane_dist"] = np.nan

#   result["n_defenders_5m_passer"] = result["n_defenders_5m_passer"].fillna(0)
#   result["n_defenders_5m_receiver"] = result["n_defenders_5m_receiver"].fillna(
#       0
#   )

#   # ============================================================================
#   # 7. PLAYER SPEEDS (at kick_frame - SkillCorner 25 fps)
#   # ============================================================================
#   fps = 25.0
#   track_sorted = track_df.sort_values(["player_id", "frame"]).copy()
#   track_sorted["dx"] = track_sorted.groupby("player_id")["x"].diff()
#   track_sorted["dy"] = track_sorted.groupby("player_id")["y"].diff()
#   track_sorted["frame_diff"] = track_sorted.groupby("player_id")[
#       "frame"
#   ].diff()

#   track_sorted["distance_moved"] = np.sqrt(
#       track_sorted["dx"] ** 2 + track_sorted["dy"] ** 2
#   )
#   track_sorted["speed"] = np.where(
#       track_sorted["frame_diff"] > 0,
#       track_sorted["distance_moved"] / (track_sorted["frame_diff"] / fps),
#       np.nan,
#   )

#   speed_lookup = track_sorted[["player_id", "frame", "speed"]].dropna(
#       subset=["speed"]
#   )

#   # Join Passer Speed
#   result = pd.merge(
#       result,
#       speed_lookup.rename(columns={"speed": "passer_speed"}),
#       left_on=["passer_id", "kick_frame"],
#       right_on=["player_id", "frame"],
#       how="left",
#       suffixes=("", "_passer_spd"),
#   ).drop(
#       columns=["player_id_passer_spd", "frame_passer_spd"], errors="ignore"
#   )

#   # Join Receiver Speed
#   result = pd.merge(
#       result,
#       speed_lookup.rename(columns={"speed": "receiver_speed"}),
#       left_on=["receiver_id", "kick_frame"],
#       right_on=["player_id", "frame"],
#       how="left",
#       suffixes=("", "_rec_spd"),
#   ).drop(columns=["player_id_rec_spd", "frame_rec_spd"], errors="ignore")

#   # ============================================================================
#   # 8. COUNT VIABLE PASSING LANES (Teammates within 30m)
#   # ============================================================================
#   teammates_at_pass = pd.merge(
#       track_at_pass[["frame", "player_id", "x", "y", "track_team_name"]],
#       pass_team_info,
#       left_on="frame",
#       right_on="kick_frame",
#       how="inner",
#   )

  

#   teammates_at_pass = teammates_at_pass[
#       teammates_at_pass["track_team_name"].notna()
#       & (
#           teammates_at_pass["track_team_name"]
#           == teammates_at_pass["pass_team_name"]
#       )
#       & (teammates_at_pass["player_id"] != teammates_at_pass["passer_id"])
#   ].rename(
#       columns={
#           "x": "teammate_x",
#           "y": "teammate_y",
#           "player_id": "teammate_id",
#       }
#   )

#   if not teammates_at_pass.empty:
#     teammates_at_pass["distance_to_teammate"] = np.sqrt(
#         (teammates_at_pass["teammate_x"] - teammates_at_pass["passer_x"]) ** 2
#         + (teammates_at_pass["teammate_y"] - teammates_at_pass["passer_y"]) ** 2
#     )
#     viable = teammates_at_pass[teammates_at_pass["distance_to_teammate"] <= 30]
#     lanes_count = (
#         viable.groupby("pass_row_id")
#         .size()
#         .reset_index(name="n_viable_passing_lanes")
#     )
#     result = pd.merge(result, lanes_count, on="pass_row_id", how="left")
#   else:
#     result["n_viable_passing_lanes"] = 0

#   result["n_viable_passing_lanes"] = result["n_viable_passing_lanes"].fillna(0)

#   # ============================================================================
#   # 9. NORMALIZED COORDINATES & PASS DIRECTION
#   # ============================================================================
#   period_int = pd.to_numeric(result["period"], errors="coerce")
#   result["player_direction"] = np.where(
#       period_int == 1,
#       result["direction_player_1st_half"],
#       result["direction_player_2nd_half"],
#   )

#   is_l2r = result["player_direction"] == "left_to_right"
#   is_r2l = result["player_direction"] == "right_to_left"

#   result["passer_x_norm"] = np.where(
#       is_l2r, result["passer_x"], np.where(is_r2l, -result["passer_x"], np.nan)
#   )
#   result["passer_y_norm"] = np.where(
#       is_l2r, result["passer_y"], np.where(is_r2l, -result["passer_y"], np.nan)
#   )
#   result["receiver_x_norm"] = np.where(
#       is_l2r,
#       result["receiver_x"],
#       np.where(is_r2l, -result["receiver_x"], np.nan),
#   )
#   result["receiver_y_norm"] = np.where(
#       is_l2r,
#       result["receiver_y"],
#       np.where(is_r2l, -result["receiver_y"], np.nan),
#   )

#   result["dx_normalized"] = result["receiver_x_norm"] - result["passer_x_norm"]
#   result["dy_normalized"] = result["receiver_y_norm"] - result["passer_y_norm"]

#   result["pass_angle_deg"] = (
#       np.arctan2(result["dy_normalized"], result["dx_normalized"])
#       * 180.0
#       / np.pi
#   )

#   dx = result["dx_normalized"]
#   dy = result["dy_normalized"]

#   conditions = [
#       (dx > 2) & (dy > 2),
#       (dx > 2) & (dy < -2),
#       (dx > 2),
#       (dx < -2) & (dy > 2),
#       (dx < -2) & (dy < -2),
#       (dx < -2),
#       (dy > 1),
#       (dy < -1),
#   ]
#   choices = [
#       "forward_right",
#       "forward_left",
#       "forward",
#       "backward_right",
#       "backward_left",
#       "backward",
#       "right",
#       "left",
#   ]

#   pass_dir = np.select(conditions, choices, default="lateral")
#   result["pass_direction"] = np.where(dx.isna() | dy.isna(), None, pass_dir)

#   # ============================================================================
#   # 10. FINAL SELECTION AND CLEANUP
#   # ============================================================================
#   cols_to_keep = [
#       "passer_x",
#       "passer_y",
#       "receiver_x",
#       "receiver_y",
#       "event_id",
#       "completed",
#       "pass_distance",
#       "pass_angle_deg",
#       "passer_nearest_def_dist",
#       "receiver_nearest_def_dist",
#       "n_defenders_5m_passer",
#       "n_defenders_5m_receiver",
#       "min_defender_lane_dist",
#       "passer_speed",
#       "receiver_speed",
#       "n_viable_passing_lanes",
#       "passer_id",
#       "receiver_id",
#       "kick_frame",
#       "frame_end",
#       "pass_start_frame",
#       "pass_end_frame",
#       "pass_direction",
#       "pass_outcome",
#       "team_name",
#       "channel_start",
#       "channel_end",
#       "third_start",
#       "third_end",
#   ]

#   existing_cols = [c for c in cols_to_keep if c in result.columns]
#   return result[existing_cols]


# def build_frame(df: pd.DataFrame) -> pd.DataFrame:
#   """Converts string features into categorical types matching original R factor levels."""
#   frame = df.copy()

#   if "pass_direction" in frame.columns:
#     direction_cats = [
#         "lateral",
#         "forward",
#         "forward_right",
#         "forward_left",
#         "backward",
#         "backward_right",
#         "backward_left",
#         "right",
#         "left",
#     ]
#     frame["pass_direction"] = pd.Categorical(
#         frame["pass_direction"], categories=direction_cats, ordered=False
#     )

#   channel_cats = [
#       "center",
#       "half_space_left",
#       "half_space_right",
#       "wide_left",
#       "wide_right",
#   ]
#   for col in ["channel_start", "channel_end"]:
#     if col in frame.columns:
#       frame[col] = pd.Categorical(
#           frame[col], categories=channel_cats, ordered=False
#       )

#   third_cats = ["middle_third", "defensive_third", "attacking_third"]
#   for col in ["third_start", "third_end"]:
#     if col in frame.columns:
#       frame[col] = pd.Categorical(
#           frame[col], categories=third_cats, ordered=False
#       )

#   return frame


# # ============================================================================
# # MAIN BATCH SCRIPT (Saves directly to CSV)
# # ============================================================================
# if __name__ == "__main__":
#   match_ids = [
#       1874553,
#       1886347,
#       1899585,
#       1925299,
#       1927964,
#       1959846,
#       1996435,
#       2006229,
#       2007448,
#       2010085,
#       2013725,
#       2016236,
#       1953632,
#       1986691,
#       1996436,
#       2006363,
#       2007721,
#       2011166,
#       2015213,
#       2017461,
#   ]

#   all_features = []

#   for match_id in match_ids:
#     tracking_path = f"data/matches/{match_id}/{match_id}_entriched_tracking.csv"
#     pass_path = f"data/matches/{match_id}/{match_id}_pass_frames.csv"

#     if Path(tracking_path).exists() and Path(pass_path).exists():
#       tracking_df = pd.read_csv(tracking_path)
#       pass_df = pd.read_csv(pass_path)
#       print("Pass columns:", pass_df.columns.tolist())
#       print(pass_df[["channel_start", "channel_end"]].head())
#     #   feat_df = add_all_pass_features_vectorized(pass_df, tracking_df)

#       feat_df = add_all_pass_features_vectorized(pass_df, tracking_df)
#       feat_df["match_id"] = match_id
#       all_features.append(feat_df)

#   if all_features:
#     full_frame = pd.concat(all_features, ignore_index=True)
#     xp_frame = build_frame(full_frame)

#     # Save output to CSV
#     output_csv = "data/full_frame_test.csv"
#     Path("data").mkdir(exist_ok=True)
#     xp_frame.to_csv(output_csv, index=False)
#     print(
#         f"Successfully extracted {len(xp_frame)} passes across"
#         f" {len(all_features)} matches and saved to {output_csv}."
#     )


from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================================
# TEAM NAME NORMALIZATION
# ============================================================================

TEAM_NAME_MAP = {
    "Adelaide United": "Adelaide United",
    "Adelaide United Football Club": "Adelaide United",
    "Brisbane FC": "Brisbane Roar",
    "Brisbane Roar": "Brisbane Roar",
    "Brisbane Roar FC": "Brisbane Roar",
    "Newcastle": "Newcastle Jets",
    "Newcastle Jets": "Newcastle Jets",
    "Newcastle United Jets FC": "Newcastle Jets",
    "Wellington P FC": "Wellington Phoenix",
    "Wellington Phoenix": "Wellington Phoenix",
    "Wellington Phoenix FC": "Wellington Phoenix",
    "Perth Glory": "Perth Glory",
    "Perth Glory Football Club": "Perth Glory",
    "Western Sydney": "Western Sydney Wanderers",
    "Western Sydney Wanderers": "Western Sydney Wanderers",
    "Western Sydney Wanderers FC": "Western Sydney Wanderers",
    "Melbourne V FC": "Melbourne Victory",
    "Melbourne Victory": "Melbourne Victory",
    "Melbourne Victory Football Club": "Melbourne Victory",
    "Melbourne City": "Melbourne City",
    "Melbourne City FC": "Melbourne City",
    "CC Mariners": "Central Coast Mariners",
    "Central Coast Mariners": "Central Coast Mariners",
    "Central Coast Mariners Football Club": "Central Coast Mariners",
    "Sydney FC": "Sydney FC",
    "Sydney Football Club": "Sydney FC",
    "Macarthur FC": "Macarthur FC",
    "Auckland FC": "Auckland FC",
    "Western United": "Western United",
}


def normalize_team_names(series: pd.Series) -> pd.Series:
    """Map known team-name variations; leave other names unchanged."""
    return series.map(TEAM_NAME_MAP).fillna(series)


# ============================================================================
# PASS FEATURE ENGINEERING
# ============================================================================

def add_all_pass_features_vectorized(
    pass_df: pd.DataFrame,
    track_df: pd.DataFrame,
) -> pd.DataFrame:
    """Add spatial, speed, defender, and teammate features to each pass."""

    result = pass_df.copy()

    # =========================================================================
    # 0. STANDARDIZE COLUMN NAMES AND VALIDATE INPUTS
    # =========================================================================
    aliases = {
        "pass_start_frame": "kick_frame",
        "pass_end_frame": "frame_end",
        "passer_event_id": "event_id",
        "team_shortname": "team_name",
        "player_id": "passer_id",
        "targeted_receiver_id": "receiver_id",
    }

    for source, target in aliases.items():
        if source in result.columns and target not in result.columns:
            result[target] = result[source]

    required_pass_cols = [
        "kick_frame",
        "passer_id",
        "receiver_id",
        "pass_outcome",
        "team_name",
    ]
    missing_pass_cols = [
        col for col in required_pass_cols if col not in result.columns
    ]
    if missing_pass_cols:
        raise KeyError(
            f"pass_df is missing required columns: {missing_pass_cols}"
        )

    required_track_cols = [
        "frame",
        "player_id",
        "x",
        "y",
        "team_name",
    ]
    missing_track_cols = [
        col for col in required_track_cols if col not in track_df.columns
    ]
    if missing_track_cols:
        raise KeyError(
            f"track_df is missing required columns: {missing_track_cols}"
        )

    result = result.reset_index(drop=True)
    result["pass_row_id"] = np.arange(len(result))
    result["completed"] = (result["pass_outcome"] == "successful").astype("int8")

    # =========================================================================
    # 1. GET PASSER AND RECEIVER POSITIONS AT PASS START FRAME
    # =========================================================================

    # Passer positions and attacking directions
    passer_track = track_df[
        [
            "frame",
            "player_id",
            "x",
            "y",
            "direction_player_1st_half",
            "direction_player_2nd_half",
            "period"
        ]
    ].copy()

    passer_track = passer_track.rename(
        columns={
            "x": "passer_x",
            "y": "passer_y",
            "direction_player_1st_half": "direction_1st",
            "direction_player_2nd_half": "direction_2nd",
        }
    )

    # Remove any existing conflicting columns
    result = result.drop(
        columns=[
            "passer_x",
            "passer_y",
            "receiver_x",
            "receiver_y",
            "direction_1st",
            "direction_2nd",
        ],
        errors="ignore",
    )

    result = result.merge(
        passer_track,
        left_on=["kick_frame", "passer_id"],
        right_on=["frame", "player_id"],
        how="left",
        validate="many_to_one",
    )

    result = result.drop(
        columns=["frame", "player_id"],
    )

    # Receiver positions
    receiver_track = track_df[
        ["frame", "player_id", "x", "y"]
    ].copy()

    receiver_track = receiver_track.rename(
        columns={
            "x": "receiver_x",
            "y": "receiver_y",
        }
    )

    result = result.merge(
        receiver_track,
        left_on=["kick_frame", "receiver_id"],
        right_on=["frame", "player_id"],
        how="left",
        validate="many_to_one",
    )

    result = result.drop(
        columns=["frame", "player_id"],
    )

    # Verify
    print("\nPOSITION MERGE CHECK:")
    print(
        result[
            [
                "passer_x",
                "passer_y",
                "receiver_x",
                "receiver_y",
                "direction_1st",
                "direction_2nd",
            ]
        ].isna().sum()
    )

    # =========================================================================
    # 2. CALCULATE PASS DISTANCE AND RAW-COORDINATE ANGLE
    # =========================================================================
    result["pass_distance"] = np.hypot(
        result["receiver_x"] - result["passer_x"],
        result["receiver_y"] - result["passer_y"],
    )

    result["pass_angle_deg"] = np.degrees(
        np.arctan2(
            result["receiver_y"] - result["passer_y"],
            result["receiver_x"] - result["passer_x"],
        )
    )

    # =========================================================================
    # 3. GET ALL PLAYERS AT EACH PASS FRAME
    # =========================================================================
    track_at_pass = track_df.loc[
        track_df["frame"].isin(result["kick_frame"])
    ].copy()

    track_at_pass = track_at_pass.rename(
        columns={
            "team_name": "track_team_name",
            "x": "player_x",
            "y": "player_y",
        }
    )
    track_at_pass["track_team_normalized"] = normalize_team_names(
        track_at_pass["track_team_name"]
    )

    pass_team_info = result[
        [
            "pass_row_id",
            "kick_frame",
            "team_name",
            "passer_id",
            "passer_x",
            "passer_y",
            "receiver_x",
            "receiver_y",
        ]
    ].rename(columns={"team_name": "pass_team_name"})

    pass_team_info["pass_team_normalized"] = normalize_team_names(
        pass_team_info["pass_team_name"]
    )

    players_at_pass = track_at_pass[
        [
            "frame",
            "player_id",
            "player_x",
            "player_y",
            "track_team_name",
            "track_team_normalized",
        ]
    ].merge(
        pass_team_info,
        left_on="frame",
        right_on="kick_frame",
        how="inner",
    )

    # =========================================================================
    # 4, 5 & 6. DEFENDER DISTANCES, 5M COUNTS, AND PASSING-LANE DISTANCE
    # =========================================================================
    defenders = players_at_pass.loc[
        players_at_pass["track_team_normalized"].notna()
        & players_at_pass["pass_team_normalized"].notna()
        & (
            players_at_pass["track_team_normalized"]
            != players_at_pass["pass_team_normalized"]
        )
    ].copy()

    if not defenders.empty:
        defenders["dist_to_passer"] = np.hypot(
            defenders["player_x"] - defenders["passer_x"],
            defenders["player_y"] - defenders["passer_y"],
        )
        defenders["dist_to_receiver"] = np.hypot(
            defenders["player_x"] - defenders["receiver_x"],
            defenders["player_y"] - defenders["receiver_y"],
        )

        defenders["is_5m_passer"] = (
            defenders["dist_to_passer"] <= 5
        ).astype("int8")
        defenders["is_5m_receiver"] = (
            defenders["dist_to_receiver"] <= 5
        ).astype("int8")

        pass_dx = defenders["receiver_x"] - defenders["passer_x"]
        pass_dy = defenders["receiver_y"] - defenders["passer_y"]
        pass_length = np.hypot(pass_dx, pass_dy)

        numerator = np.abs(
            pass_dy * defenders["player_x"]
            - pass_dx * defenders["player_y"]
            + defenders["receiver_x"] * defenders["passer_y"]
            - defenders["receiver_y"] * defenders["passer_x"]
        )

        defenders["lane_dist"] = np.where(
            pass_length > 0,
            numerator / pass_length,
            np.nan,
        )

        defender_stats = (
            defenders.groupby("pass_row_id")
            .agg(
                passer_nearest_def_dist=("dist_to_passer", "min"),
                receiver_nearest_def_dist=("dist_to_receiver", "min"),
                n_defenders_5m_passer=("is_5m_passer", "sum"),
                n_defenders_5m_receiver=("is_5m_receiver", "sum"),
                min_defender_lane_dist=("lane_dist", "min"),
            )
            .reset_index()
        )

        result = result.merge(
            defender_stats,
            on="pass_row_id",
            how="left",
        )
    else:
        result["passer_nearest_def_dist"] = np.nan
        result["receiver_nearest_def_dist"] = np.nan
        result["n_defenders_5m_passer"] = 0
        result["n_defenders_5m_receiver"] = 0
        result["min_defender_lane_dist"] = np.nan

    result["n_defenders_5m_passer"] = (
        result["n_defenders_5m_passer"].fillna(0)
    )
    result["n_defenders_5m_receiver"] = (
        result["n_defenders_5m_receiver"].fillna(0)
    )

    # =========================================================================
    # 7. PLAYER SPEEDS AT KICK FRAME (25 FRAMES PER SECOND)
    # =========================================================================
    fps = 25.0
    track_sorted = track_df.sort_values(
        ["player_id", "frame"]
    ).copy()

    track_sorted["dx"] = track_sorted.groupby("player_id")["x"].diff()
    track_sorted["dy"] = track_sorted.groupby("player_id")["y"].diff()
    track_sorted["frame_diff"] = (
        track_sorted.groupby("player_id")["frame"].diff()
    )

    distance_moved = np.hypot(
        track_sorted["dx"],
        track_sorted["dy"],
    )

    track_sorted["speed"] = np.where(
        track_sorted["frame_diff"] > 0,
        distance_moved / (track_sorted["frame_diff"] / fps),
        np.nan,
    )

    speed_lookup = track_sorted[
        ["player_id", "frame", "speed"]
    ].dropna(subset=["speed"])

    passer_speed = speed_lookup.rename(
        columns={"speed": "passer_speed"}
    )
    result = result.merge(
        passer_speed,
        left_on=["passer_id", "kick_frame"],
        right_on=["player_id", "frame"],
        how="left",
        suffixes=("", "_passer_speed"),
    )

    for col in ["player_id", "frame"]:
        duplicate_col = f"{col}_passer_speed"
        if duplicate_col in result.columns:
            result = result.drop(columns=duplicate_col)

    receiver_speed = speed_lookup.rename(
        columns={"speed": "receiver_speed"}
    )
    result = result.merge(
        receiver_speed,
        left_on=["receiver_id", "kick_frame"],
        right_on=["player_id", "frame"],
        how="left",
        suffixes=("", "_receiver_speed"),
    )

    for col in ["player_id", "frame"]:
        duplicate_col = f"{col}_receiver_speed"
        if duplicate_col in result.columns:
            result = result.drop(columns=duplicate_col)

    # =========================================================================
    # 8. COUNT TEAMMATES WITHIN 30M OF THE PASSER
    # =========================================================================
    teammates = players_at_pass.loc[
        players_at_pass["track_team_normalized"].notna()
        & players_at_pass["pass_team_normalized"].notna()
        & (
            players_at_pass["track_team_normalized"]
            == players_at_pass["pass_team_normalized"]
        )
        & (
            players_at_pass["player_id"]
            != players_at_pass["passer_id"]
        )
    ].copy()

    if not teammates.empty:
        teammates["distance_to_teammate"] = np.hypot(
            teammates["player_x"] - teammates["passer_x"],
            teammates["player_y"] - teammates["passer_y"],
        )

        viable_teammates = teammates.loc[
            teammates["distance_to_teammate"] <= 30
        ]

        lane_counts = (
            viable_teammates.groupby("pass_row_id")
            .size()
            .reset_index(name="n_viable_passing_lanes")
        )

        result = result.merge(
            lane_counts,
            on="pass_row_id",
            how="left",
        )
    else:
        result["n_viable_passing_lanes"] = 0

    result["n_viable_passing_lanes"] = (
        result["n_viable_passing_lanes"].fillna(0)
    )

    # =========================================================================
    # 9. NORMALIZE COORDINATES AND CALCULATE PASS DIRECTION
    # =========================================================================

    period = pd.to_numeric(result["period"], errors="coerce")

    result["player_direction"] = np.where(
        period == 1,
        result["direction_1st"],
        result["direction_2nd"],
    )

    dx = result["receiver_x"] - result["passer_x"]
    dy = result["receiver_y"] - result["passer_y"]

    is_l2r = result["player_direction"].eq("left_to_right")
    is_r2l = result["player_direction"].eq("right_to_left")

    result["dx_normalized"] = np.select(
        [is_l2r, is_r2l],
        [dx, -dx],
        default=np.nan,
    )

    result["dy_normalized"] = np.select(
        [is_l2r, is_r2l],
        [dy, -dy],
        default=np.nan,
    )

    result["pass_angle_deg"] = np.degrees(
        np.arctan2(
            result["dy_normalized"],
            result["dx_normalized"],
        )
    )
    dx = result["dx_normalized"]
    dy = result["dy_normalized"]

    conditions = [
        (dx > 2) & (dy > 2),
        (dx > 2) & (dy < -2),
        (dx > 2),
        (dx < -2) & (dy > 2),
        (dx < -2) & (dy < -2),
        (dx < -2),
        (dy > 1),
        (dy < -1),
    ]

    choices = [
        "forward_right",
        "forward_left",
        "forward",
        "backward_right",
        "backward_left",
        "backward",
        "right",
        "left",
    ]

    result["pass_direction"] = np.select(
        conditions,
        choices,
        default="lateral",
    )

    result.loc[
        dx.isna() | dy.isna(),
        "pass_direction",
    ] = None

    # =========================================================================
    # 10. SELECT OUTPUT COLUMNS
    # =========================================================================
    cols_to_keep = [
        "passer_x",
        "passer_y",
        "receiver_x",
        "receiver_y",
        "event_id",
        "completed",
        "pass_distance",
        "pass_angle_deg",
        "passer_nearest_def_dist",
        "receiver_nearest_def_dist",
        "n_defenders_5m_passer",
        "n_defenders_5m_receiver",
        "min_defender_lane_dist",
        "passer_speed",
        "receiver_speed",
        "n_viable_passing_lanes",
        "passer_id",
        "receiver_id",
        "kick_frame",
        "frame_end",
        "pass_start_frame",
        "pass_end_frame",
        "pass_direction",
        "pass_outcome",
        "team_name",
        "channel_start",
        "channel_end",
        "third_start",
        "third_end",
    ]

    existing_cols = [
        col for col in cols_to_keep if col in result.columns
    ]
    return result[existing_cols]


# ============================================================================
# CATEGORICAL FEATURE CLEANUP
# ============================================================================

def build_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Convert selected string features to categorical columns."""

    frame = df.copy()

    direction_categories = [
        "lateral",
        "forward",
        "forward_right",
        "forward_left",
        "backward",
        "backward_right",
        "backward_left",
        "right",
        "left",
    ]

    if "pass_direction" in frame.columns:
        frame["pass_direction"] = pd.Categorical(
            frame["pass_direction"],
            categories=direction_categories,
            ordered=False,
        )

    channel_categories = [
        "center",
        "half_space_left",
        "half_space_right",
        "wide_left",
        "wide_right",
    ]

    for col in ["channel_start", "channel_end"]:
        if col in frame.columns:
            frame[col] = pd.Categorical(
                frame[col],
                categories=channel_categories,
                ordered=False,
            )

    third_categories = [
        "middle_third",
        "defensive_third",
        "attacking_third",
    ]

    for col in ["third_start", "third_end"]:
        if col in frame.columns:
            frame[col] = pd.Categorical(
                frame[col],
                categories=third_categories,
                ordered=False,
            )

    return frame


# ============================================================================
# BATCH PROCESSING
# ============================================================================

def diagnose_match(pass_df, tracking_df, match_id):
    print("\n" + "=" * 70)
    print(f"DIAGNOSTICS FOR MATCH {match_id}")
    print("=" * 70)

    # ---------------------------------------------------------
    # 1. PASS OUTCOME DISTRIBUTION
    # ---------------------------------------------------------
    print("\nPASS OUTCOME DISTRIBUTION:")
    print(pass_df["pass_outcome"].value_counts(dropna=False))

    print("\nPASS OUTCOME UNIQUE VALUES:")
    print(pass_df["pass_outcome"].unique())

    print("\nCOMPLETION COUNTS:")
    print(
        (pass_df["pass_outcome"] == "successful")
        .value_counts(dropna=False)
    )

    print("\nCOMPLETION RATE:")
    print(
        (pass_df["pass_outcome"] == "successful").mean()
    )

    # ---------------------------------------------------------
    # 2. TEAM NAME COMPARISON
    # ---------------------------------------------------------
    print("\nTEAM NAME COMPARISON:")

    print("\nPass data:")
    print(pass_df["team_name"].unique())

    print("\nTracking data:")
    print(tracking_df["team_name"].unique())

    # ---------------------------------------------------------
    # 3. NORMALIZED TEAM NAME COMPARISON
    # ---------------------------------------------------------
    pass_teams = set(
        normalize_team_names(pass_df["team_name"]).dropna().unique()
    )

    tracking_teams = set(
        normalize_team_names(tracking_df["team_name"]).dropna().unique()
    )

    print("\nNORMALIZED TEAM NAMES:")
    print("Pass teams:", pass_teams)
    print("Tracking teams:", tracking_teams)

    print("\nTEAMS MISSING FROM TRACKING:")
    print(pass_teams - tracking_teams)

    print("\nTEAMS MISSING FROM PASS DATA:")
    print(tracking_teams - pass_teams)

    # ---------------------------------------------------------
    # 4. PLAYER ID CHECK
    # ---------------------------------------------------------
    print("\nPLAYER ID CHECK:")

    pass_players = set(pass_df["passer_id"].dropna().unique())
    tracking_players = set(tracking_df["player_id"].dropna().unique())

    print("Passer IDs:", len(pass_players))
    print("Tracking player IDs:", len(tracking_players))

    print("\nPASSERS NOT FOUND IN TRACKING:")
    print(pass_players - tracking_players)

    # ---------------------------------------------------------
    # 5. FRAME CHECK
    # ---------------------------------------------------------
    print("\nFRAME CHECK:")

    print(
        "Pass frame range:",
        pass_df["pass_start_frame"].min(),
        "-",
        pass_df["pass_start_frame"].max(),
    )

    print(
        "Tracking frame range:",
        tracking_df["frame"].min(),
        "-",
        tracking_df["frame"].max(),
    )

    missing_frames = set(
        pass_df["pass_start_frame"].dropna().unique()
    ) - set(tracking_df["frame"].dropna().unique())

    print("Pass frames missing from tracking:", len(missing_frames))

    print("\n" + "=" * 70)

def process_matches(
    match_ids: list[int],
    data_dir: str | Path = "data",
    output_csv: str | Path = "data/full_frame_test.csv",
) -> pd.DataFrame:
    """Process available matches, save features to CSV, and return the result."""

    data_dir = Path(data_dir)
    output_csv = Path(output_csv)

    all_features = []
    missing_matches = []

    for match_id in match_ids:
        match_dir = data_dir / "matches" / str(match_id)

        # Check that this spelling matches the actual tracking filenames.
        tracking_path = match_dir / f"{match_id}_entriched_tracking.csv"
        pass_path = match_dir / f"{match_id}_pass_frames.csv"

        if not tracking_path.exists() or not pass_path.exists():
            missing_matches.append(match_id)
            print(
                f"Skipping match {match_id}: "
                "one or both input files are missing."
            )
            continue

        print(f"Processing match {match_id}...")

        tracking_df = pd.read_csv(tracking_path)
        pass_df = pd.read_csv(pass_path)

        diagnose_match(
            pass_df=pass_df,
            tracking_df=tracking_df,
            match_id=match_id,
        )

        features_df = add_all_pass_features_vectorized(
            pass_df=pass_df,
            track_df=tracking_df,
        )
        features_df["match_id"] = match_id
        all_features.append(features_df)

    if not all_features:
        raise FileNotFoundError(
            "No matches were processed. Check the data directory "
            "and input filenames."
        )

    full_frame = pd.concat(all_features, ignore_index=True)
    full_frame = build_frame(full_frame)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    full_frame.to_csv(output_csv, index=False)

    print(
        f"Saved {len(full_frame):,} passes from "
        f"{len(all_features)} matches to {output_csv}."
    )

    if missing_matches:
        print(f"Skipped {len(missing_matches)} match(es): {missing_matches}")

    return full_frame


def summarize_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Calculate selected feature averages for each match."""

    columns_to_average = [
        "n_viable_passing_lanes",
        "n_defenders_5m_passer",
        "n_defenders_5m_receiver",
        "passer_nearest_def_dist",
        "receiver_nearest_def_dist",
    ]

    available_columns = [
        col for col in columns_to_average if col in frame.columns
    ]

    if "match_id" not in frame.columns:
        raise KeyError("The dataframe must contain a 'match_id' column.")

    return (
        frame.groupby("match_id")[available_columns]
        .mean()
        .round(2)
    )


# ============================================================================
# MAIN: EDIT MATCH_IDS AND OUTPUT_CSV, THEN RUN THIS FILE
# ============================================================================

if __name__ == "__main__":
    MATCH_IDS = [
        1874553,
        1886347,
        1899585,
        1925299,
        1927964,
        1959846,
        1996435,
        2006229,
        2007448,
        2010085,
        2013725,
        2016236,
        1953632,
        1986691,
        1996436,
        2006363,
        2007721,
        2011166,
        2015213,
        2017461,
    ]

    OUTPUT_CSV = "data/full_frame.csv"

    xp_frame = process_matches(
        match_ids=MATCH_IDS,
        data_dir="data",
        output_csv=OUTPUT_CSV,
    )

    print("\nAverage features by match:")
    print(summarize_features(xp_frame))

xp_frame.to_csv(OUTPUT_CSV)