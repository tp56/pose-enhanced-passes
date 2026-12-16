from pathlib import Path
import pandas as pd


def process_match_passes(match_id: int) -> pd.DataFrame:
  """Extracts pass release (start) and reception/interception (end) frames from SkillCorner dynamic events CSV."""
  file_path = f"data/matches/{match_id}/{match_id}_dynamic_events.csv"
  if not Path(file_path).exists():
    print(f"Warning: File not found {file_path}")
    return pd.DataFrame()

  events = pd.read_csv(file_path)

  # Filter for player possession events
  pp_events = events[events["event_type"] == "player_possession"].copy()
  pp_events = pp_events.sort_values("frame_start").reset_index(drop=True)

  # 1. Extract Pass Releases (Passer's possession ending with a pass)
  pass_releases = pp_events[pp_events["end_type"] == "pass"].copy()
  if pass_releases.empty:
    return pd.DataFrame()

  pass_releases = pass_releases[[
      "match_id",
      "event_id",
      "team_shortname",
      "player_id",
      "player_name",
      "player_targeted_id",
      "player_targeted_name",
      "frame_end",  # Pass release frame
      "pass_outcome",
      "pass_angle",
      "pass_distance",
      "high_pass",
      "third_start",
      "third_end",
      "channel_start",
      "channel_end",
      "time_end"

  ]].rename(
      columns={
          "event_id": "passer_event_id",
          "player_id": "passer_id",
          "player_targeted_id": "targeted_receiver_id",
          "player_targeted_name": "targeted_receiver_name",
          "frame_end": "pass_start_frame",
          "team_shortname": "team_name",
          "time_end":"pass_start_time"
      }
  )

  # Calculate frame of the NEXT pass release in the match to bound the search window
  pass_releases = pass_releases.sort_values("pass_start_frame").reset_index(
      drop=True
  )
  pass_releases["next_pass_start_frame"] = pass_releases[
      "pass_start_frame"
  ].shift(-1)

  # 2. Extract Receptions & Interceptions
  reception_types = [
      "pass_reception",
      "pass_interception",
      "throw_in_reception",
      "throw_in_interception",
  ]
  receptions = pp_events[pp_events["start_type"].isin(reception_types)].copy()

  receptions = receptions[[
      "match_id",
      "event_id",
      "player_id",
      "player_name",
      "team_shortname",
      "frame_start",  # Frame where reception or interception occurs
      "start_type",
      "channel_start",
      "third_start",
  ]].rename(
      columns={
          "event_id": "receiver_event_id",
          "player_id": "actual_receiver_id",
          "player_name": "actual_receiver_name",
          "team_shortname": "actual_receiver_team",
          "frame_start": "pass_end_frame",
          "start_type": "reception_type",
          "channel_start": "reception_channel",
          "third_start": "reception_third",
      }
  )
  receptions = receptions.sort_values("pass_end_frame").reset_index(drop=True)

  # 3. Merge Passer to nearest subsequent Receiver/Interceptor using merge_asof
  passes_df = pd.merge_asof(
      pass_releases,
      receptions,
      left_on="pass_start_frame",
      right_on="pass_end_frame",
      by="match_id",
      direction="forward",
  )

  # 4. Enforce strict boundaries (reception must occur before next pass release and within 10s)
  valid_mask = (
      passes_df["pass_end_frame"].notna()
      & (passes_df["pass_end_frame"] <= passes_df["pass_start_frame"] + 250)
      & (
          passes_df["next_pass_start_frame"].isna()
          | (passes_df["pass_end_frame"] < passes_df["next_pass_start_frame"])
      )
  )

  # For invalid matches (e.g. pass went out of bounds), reset reception details to NaN
  reception_cols = [
      "receiver_event_id",
      "actual_receiver_id",
      "actual_receiver_name",
      "actual_receiver_team",
      "pass_end_frame",
      "reception_type",
      "reception_channel",
      "reception_third",
  ]
  passes_df.loc[~valid_mask, reception_cols] = None

  passes_df = passes_df.drop(columns=["next_pass_start_frame"])

  # Calculate flight duration metrics
  passes_df["ball_flight_frames"] = (
      passes_df["pass_end_frame"] - passes_df["pass_start_frame"]
  )
  passes_df["ball_flight_seconds"] = (
      passes_df["ball_flight_frames"] / 25.0
  )  # SkillCorner 25 fps

  # Export CSV
  output_path = f"data/matches/{match_id}/{match_id}_pass_frames.csv"
  passes_df.to_csv(output_path, index=False)

  return passes_df


if __name__ == "__main__":
  match_ids = [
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

  all_passes_list = [process_match_passes(m_id) for m_id in match_ids]
  all_passes = pd.concat(
      [df for df in all_passes_list if not df.empty], ignore_index=True
  )
  print(
      f"Extracted {len(all_passes)} passes across {len(match_ids)} matches."
  )