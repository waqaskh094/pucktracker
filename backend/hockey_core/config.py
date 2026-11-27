from dataclasses import dataclass, field


@dataclass
class Config:
    # --- detector ---
    imgsz: int = 1280
    puck_conf_low: float = 0.05
    player_conf_low: float = 0.10
    batch: int = 8
    classes: tuple = ("player", "goaltender", "referee")

    # --- puck tracker ---
    init_conf: float = 0.30
    raw_conf: float = 0.25
    gate_px: float = 80
    gate_speed: float = 1.5
    gate_grow: float = 15
    dist_scale: float = 60
    max_coast: int = 12
    coast_damp: float = 0.90
    min_seg_dets: int = 3
    override_conf: float = 0.70
    weak_conf: float = 0.30
    q_pos: float = 3.0
    q_vel: float = 8.0
    r_pos: float = 4.0
    v0_std: float = 30.0
    smooth: bool = True

    # --- players: BoT-SORT ---
    track_high: float = 0.30
    track_low: float = 0.10
    new_track: float = 0.35
    track_buffer: int = 60
    match_thresh: float = 0.80
    gmc_method: str = "sparseOptFlow"

    # --- players: clean-up ---
    min_track_len: int = 15
    relink: bool = True
    relink_gap: int = 30
    relink_px: float = 100

    # --- players: teams ---
    split_flips: bool = True
    team_win: int = 31
    split_min: int = 30
    margin_min: float = 0.10
    team_min_conf: float = 0.40
    min_box_h: float = 50
    occ_frac: float = 0.25
    min_votes: int = 10
    vote_share: float = 0.70
    lab_l_weight: float = 0.70

    # --- possession ---
    hold_dist: float = 1.0
    y_weight: float = 2.0
    switch_frames: int = 5
    switch_margin: float = 0.85
    keep_loose: int = 15
    keep_lost: int = 60
    contest_dist: float = 1.0
    contest_frames: int = 5

    # --- service limits ---
    max_seconds: float = 60.0
    max_bytes: int = 500 * 1024 * 1024
