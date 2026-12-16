from pathlib import Path
import pandas as pd
import requests
import pandas as pd
import json
import numpy as np


# Setup pitch and plot
from mplsoccer import Pitch, VerticalPitch

import os
username = os.environ.get("SKILLCORNER_USERNAME")
password = os.environ.get("SKILLCORNER_PASSWORD")


from skillcorner.client import SkillcornerClient

client = SkillcornerClient(username=username, password=password)


def time_to_seconds(time_str):
    if time_str is None or pd.isna(time_str):
        return 90 * 60  # 90 minutes = 5400 seconds

    h, m, s = map(int, str(time_str).split(":"))
    return h * 3600 + m * 60 + s


def process_match(match_id):
    raw_data=pd.read_json(f'data/matches/{match_id}/{match_id}_tracking_extrapolated.jsonl', lines=True)
    # This is common
    raw_df = pd.json_normalize(
        raw_data.to_dict("records"),
        "player_data",
        ["frame", "timestamp", "period", "possession", "ball_data"],
    )

    # Extract 'player_id' and 'group from the 'possession' dictionary
    raw_df["possession_player_id"] = raw_df["possession"].apply(
        lambda x: x.get("player_id")
    )
    raw_df["possession_group"] = raw_df["possession"].apply(lambda x: x.get("group"))


    # (Optional) Expand the ball_data with json_normalize
    raw_df[["ball_x", "ball_y", "ball_z", "is_detected_ball"]] = pd.json_normalize(
        raw_df.ball_data
    )

    # (Optional) Drop the original 'possession' column if you no longer need it
    raw_df = raw_df.drop(columns=["possession", "ball_data"])

    # Add the match_id identifier to your dataframe
    raw_df["match_id"] = match_id
    tracking_df = raw_df.copy()
    tracking_df.head()

    file_path = f'data/matches/{match_id}/{match_id}_match.json'

    with open(file_path, 'r') as f:
        raw_match_data = json.load(f)
    # The output has nested json elements. We process them
    raw_match_df = pd.json_normalize(raw_match_data, max_level=2)
    raw_match_df["home_team_side"] = raw_match_df["home_team_side"].astype(str)

    players_df = pd.json_normalize(
        raw_match_df.to_dict("records"),
        record_path="players",
        meta=[
            "home_team_score",
            "away_team_score",
            "date_time",
            "home_team_side",
            "home_team.name",
            "home_team.id",
            "away_team.name",
            "away_team.id",
        ],  # data we keep
    )


    # Take only players who played and create their total time
    players_df = players_df[
        ~((players_df.start_time.isna()) & (players_df.end_time.isna()))
    ]
    players_df["total_time"] = players_df["end_time"].apply(time_to_seconds) - players_df[
        "start_time"
    ].apply(time_to_seconds)

    # Create a flag for GK
    players_df["is_gk"] = players_df["player_role.acronym"] == "GK"

    # Add a flag if the given player is home or away
    players_df["match_name"] = (
        players_df["home_team.name"] + " vs " + players_df["away_team.name"]
    )


    # Add a flag if the given player is home or away
    players_df["home_away_player"] = np.where(
        players_df.team_id == players_df["home_team.id"], "Home", "Away"
    )

    # Create flag from player
    players_df["team_name"] = np.where(
        players_df.team_id == players_df["home_team.id"],
        players_df["home_team.name"],
        players_df["away_team.name"],
    )

    # Figure out sides
    players_df[["home_team_side_1st_half", "home_team_side_2nd_half"]] = (
        players_df["home_team_side"]
        .astype(str)
        .str.strip("[]")
        .str.replace("'", "")
        .str.split(", ", expand=True)
    )
    # Clean up sides
    players_df["direction_player_1st_half"] = np.where(
        players_df.home_away_player == "Home",
        players_df.home_team_side_1st_half,
        players_df.home_team_side_2nd_half,
    )
    players_df["direction_player_2nd_half"] = np.where(
        players_df.home_away_player == "Home",
        players_df.home_team_side_2nd_half,
        players_df.home_team_side_1st_half,
    )

    # Clean up and keep the columns that we want to keep about

    columns_to_keep = [
        "start_time",
        "end_time",
        "match_name",
        "date_time",
        "home_team.name",
        "away_team.name",
        "id",
        "short_name",
        "number",
        "team_id",
        "team_name",
        "player_role.position_group",
        "total_time",
        "player_role.name",
        "player_role.acronym",
        "is_gk",
        "direction_player_1st_half",
        "direction_player_2nd_half",
    ]
    players_df = players_df[columns_to_keep]
    players_df.head()
    enriched_tracking_data = tracking_df.merge(players_df, left_on=["player_id"], right_on=["id"])
    enriched_tracking_data.head()

    enriched_tracking_data.to_csv(f"data/matches/{match_id}/{match_id}_entriched_tracking.csv", index=False)
    return 0

match_ids = [1927964, 1959846, 1996435, 2006229, 2007448, 2010085, 2013725, 2016236, 1953632, 1986691,
             1996436, 2006363, 2007721, 2011166, 2015213, 2017461]

results = {
    match_id: process_match(match_id)
    for match_id in match_ids
}

from pathlib import Path

import numpy as np
import pandas as pd


TEAM_NAME_LOOKUP = {
    "Adelaide United": "Adelaide United Football Club",
    "Auckland": "Auckland FC",
    "Brisbane FC": "Brisbane Roar FC",
    "Central Coast Mariners": "Central Coast Mariners Football Club",
    "Macarthur": "Macarthur FC",
    "Melbourne City": "Melbourne City FC",
    "Melbourne Victory": "Melbourne Victory Football Club",
    "Newcastle": "Newcastle United Jets FC",
    "Perth Glory": "Perth Glory Football Club",
    "Sydney FC": "Sydney Football Club",
    "Wellington P FC": "Wellington Phoenix FC",
    "Western United": "Western United",
}


def process_match_pass(match_id):
    match_id = str(match_id)
    match_dir = Path("data/matches") / match_id

    events = pd.read_csv(match_dir / f"{match_id}_dynamic_events.csv")
    tracking = pd.read_csv(match_dir / f"{match_id}_entriched_tracking.csv")

    # Select passes and rename fields to match the R output.
    passes = events.loc[
        events["event_type"].eq("player_possession")
        & events["end_type"].eq("pass")
    ].copy()

    passes["team_name"] = (
        passes["team_shortname"]
        .astype("string")
        .replace(TEAM_NAME_LOOKUP)
    )

    passes = passes.rename(
        columns={
            "player_id": "passer_id",
            "player_targeted_id": "receiver_id",
        }
    )

    pass_columns = [
        "event_id",
        "passer_id",
        "receiver_id",
        "frame_start",
        "frame_end",
        "pass_outcome",
        "team_name",
        "player_name",
        "player_targeted_name",
        "pass_direction",
        "pass_direction_received",
        "trajectory_angle",
        "pass_angle",
        "pass_angle_received",
        "channel_start",
        "channel_end",
        "third_start",
        "third_end",
        "high_pass",
    ]
    passes = passes[pass_columns].copy()

    # Compute ball speed, preserving the R code's distinct-and-sort behavior.
    ball_tracking = (
        tracking[["frame", "ball_x", "ball_y", "ball_z"]]
        .drop_duplicates()
        .sort_values("frame")
        .copy()
    )

    coords = ball_tracking[["ball_x", "ball_y", "ball_z"]].to_numpy(dtype=float)
    deltas = np.diff(coords, axis=0, prepend=np.full((1, 3), np.nan))
    ball_tracking["ball_speed"] = np.linalg.norm(deltas, axis=1) * 10

    ball_frames = ball_tracking["frame"].to_numpy()
    ball_speeds = ball_tracking["ball_speed"].to_numpy()

    # For each pass, find the peak-speed frame in [frame_start, frame_end + 5].
    starts = passes["frame_start"].to_numpy()
    ends = passes["frame_end"].to_numpy()

    kick_frame = np.full(len(passes), np.nan)
    peak_frame = np.full(len(passes), np.nan)
    peak_speed = np.full(len(passes), np.nan)

    for i, (start, end) in enumerate(zip(starts, ends)):
        if pd.isna(start) or pd.isna(end):
            continue

        left = np.searchsorted(ball_frames, start, side="left")
        right = np.searchsorted(ball_frames, end + 5, side="right")

        if right - left < 5:
            continue

        window_speeds = ball_speeds[left:right]
        if np.all(np.isnan(window_speeds)):
            continue

        peak_idx = left + np.nanargmax(window_speeds)
        peak_frame[i] = ball_frames[peak_idx]
        peak_speed[i] = ball_speeds[peak_idx]
        kick_frame[i] = ball_frames[peak_idx] - 1

    passes["kick_frame"] = kick_frame
    passes["kick_frame_minus_5"] = kick_frame - 5
    passes["peak_ball_speed_frame"] = peak_frame
    passes["peak_ball_speed"] = peak_speed

    # Find the first non-null possession frame at or after the kick
    # where the player is not the passer.
    possession = (
        tracking[["frame", "possession_player_id"]]
        .drop_duplicates()
        .dropna(subset=["frame", "possession_player_id"])
        .sort_values("frame")
    )

    possession_frames = possession["frame"].to_numpy()
    possession_players = possession["possession_player_id"].to_numpy()

    reception_frames = np.full(len(passes), np.nan)
    passers = passes["passer_id"].to_numpy()

    for i, kick in enumerate(kick_frame):
        if pd.isna(kick):
            continue

        pos = np.searchsorted(possession_frames, kick, side="left")
        later_frames = possession_frames[pos:]
        later_players = possession_players[pos:]

        eligible = later_players != passers[i]
        if eligible.any():
            reception_frames[i] = later_frames[np.flatnonzero(eligible)[0]]

    passes["reception_frame"] = reception_frames
    passes["ball_flight_frames"] = reception_frames - kick_frame
    passes.insert(0, "match_id", match_id)

    passes.to_csv(match_dir / f"{match_id}_pass_frames.csv", index=False)
    return passes


# match_ids = [
#     1927964, 1959846, 1996435, 2006229, 2007448, 2010085,
#     2013725, 2016236, 1953632, 1986691, 1996436, 2006363,
#     2007721, 2011166, 2015213, 2017461,
# ]

match_ids = [1925299]

results_pass = [process_match_pass(match_id) for match_id in match_ids]
