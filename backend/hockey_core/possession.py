"""Who has the puck: nearest player with hysteresis, plus a 'contested' flag (ported from the notebook)."""
import numpy as np
import pandas as pd


def compute_possession(players: pd.DataFrame, res: pd.DataFrame, start: int, end: int, cfg) -> pd.DataFrame:
    pteam = players.groupby("id").team.first()
    pf = {f: g for f, g in players[players.cls != "referee"].groupby("frame")}
    res_i = res.set_index("frame")

    rows = []
    holder = cand = None
    cand_n = gap = c_on_n = c_off_n = 0
    c_on = False
    for f in range(start, end):
        g = pf.get(f)
        pr = res_i.loc[f]
        puck_ok = (pr.status != "lost") and g is not None and len(g) > 0
        within, dist, within_c = [], {}, []
        if puck_ok:
            h = (g.y2 - g.y1).values.astype(float)
            dd = np.hypot((pr.trk_x - g.fx.values) / h, cfg.y_weight * (pr.trk_y - g.fy.values) / h)
            ids = g.id.values
            dist = dict(zip(ids, dd))
            within = [i for i, v in zip(ids, dd) if v <= cfg.hold_dist]
            within_c = [i for i, v in zip(ids, dd) if v <= cfg.contest_dist]

        state = "none"
        if puck_ok and within:
            gap = 0
            n = min(within, key=lambda i: dist[i])
            if holder is None or n != holder:
                nearer = holder is None or dist[n] < cfg.switch_margin * dist.get(holder, np.inf)
                if nearer:
                    cand_n = cand_n + 1 if cand == n else 1
                    cand = n
                    if cand_n >= cfg.switch_frames:
                        holder, cand = n, None
                else:
                    cand = None
            else:
                cand = None
            state = "holding" if holder is not None else "none"
        elif puck_ok:
            gap += 1
            if holder is not None and gap <= cfg.keep_loose:
                state = "kept_loose"
            else:
                holder, state = None, "loose"
        else:
            gap += 1
            if holder is not None and gap <= cfg.keep_lost:
                state = "kept_hidden"
            else:
                holder, state = None, "none"

        teams = {pteam.get(i) for i in within_c} & {"A", "B"}
        raw_c = puck_ok and len(teams) == 2
        c_on_n, c_off_n = (c_on_n + 1, 0) if raw_c else (0, c_off_n + 1)
        if not c_on and c_on_n >= cfg.contest_frames:
            c_on = True
        if c_on and c_off_n >= cfg.contest_frames:
            c_on = False
        show_c = bool(c_on and raw_c)
        rows.append((f, -1 if holder is None else int(holder), pteam.get(holder, "") if holder is not None else "",
                     state, show_c, ";".join(str(int(i)) for i in within_c) if show_c else ""))

    return pd.DataFrame(rows, columns=["frame", "holder_id", "holder_team", "state", "contested", "contest_ids"])
