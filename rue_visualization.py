"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import rue_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, bottom=10):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=bottom), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _pct_label(p):
    return f"{100.0 * p:.1f}".replace(".", ",") + " %"


def build_stage_path(path):
    """Wachsendes Beispiel: exaktes P(R kommt weiter) nach jeder Stufe des gewürfelten Duells (Achse fest von 0 bis 100 %)."""
    xs = [p["stage"] for p in path]
    ys = [100.0 * p["p"] for p in path]
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines+markers+text", line=dict(color=C.COLOR_R, width=3, shape="hv"), marker=dict(size=10, color=C.COLOR_R),
                               text=[_pct_label(p["p"]) for p in path], textposition="top center", cliponaxis=False,
                               hovertemplate="%{x}: %{y:.2f} %<extra></extra>", name="P(R kommt weiter)"))
    fig.add_hline(y=50, line=dict(color=C.COLOR_GREY, dash="dot"))
    fig.update_yaxes(title_text="R kommt weiter (%)", range=[-5, 110])
    fig.update_xaxes(type="category")
    return _base(fig, height=340)


def build_stages(outcome):
    """Wie und für wen das Duell entschieden wird: gestapelte Balken je Stufe, Anteile aller Duelle in Prozent."""
    labels = [C.STAGE_LABEL[s] for s in C.STAGES]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=labels, x=[100.0 * outcome.by_stage[s][0] for s in C.STAGES], orientation="h", marker_color=C.COLOR_R, name="R kommt weiter (Gastgeber des Rückspiels)",
                         hovertemplate="%{y}: %{x:.2f} %<extra></extra>"))
    fig.add_trace(go.Bar(y=labels, x=[100.0 * outcome.by_stage[s][1] for s in C.STAGES], orientation="h", marker_color=C.COLOR_O, name="O kommt weiter (Gastgeber des Hinspiels)",
                        hovertemplate="%{y}: %{x:.2f} %<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title_text="Anteil aller Duelle (%)")
    return _base(fig, height=340, bottom=40)


def _line_fig(xs, series, xtitle, ytitle, height=340):
    fig = go.Figure()
    for name, ys, color, dash in series:
        fig.add_trace(go.Scatter(x=xs, y=[100.0 * y for y in ys], mode="lines+markers", name=name, line=dict(color=color, width=3, dash=dash),
                                 hovertemplate="%{x}: %{y:.2f} Prozentpunkte<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=C.COLOR_GREY, dash="dot"))
    fig.update_xaxes(title_text=xtitle)
    fig.update_yaxes(title_text=ytitle)
    return _base(fig, height=height, bottom=40)


def build_sweep_home(rows):
    xs = [r["lam_home"] for r in rows]
    return _line_fig(xs, [
        ("ohne Regel, mit Verlängerung", [r["delta_et"] for r in rows], C.COLOR_R, "solid"),
        ("mit Auswärtstorregel, mit Verlängerung", [r["delta_rule_et"] for r in rows], C.COLOR_O, "solid"),
        ("ohne Verlängerung (ohne und mit Regel)", [r["delta_no_et"] for r in rows], C.COLOR_LINE, "dash"),
    ], "Heim-Mittel (Tore je 90 Minuten; Auswärts-Mittel = 2,6 minus Heim-Mittel)", "Wert des Rückspiel-Heimrechts (Prozentpunkte)")


def build_sweep_elo(rows):
    xs = [r["elo"] for r in rows]
    return _line_fig(xs, [
        ("ohne Regel, mit Verlängerung", [r["delta_et"] for r in rows], C.COLOR_R, "solid"),
        ("mit Auswärtstorregel, mit Verlängerung", [r["delta_rule_et"] for r in rows], C.COLOR_O, "solid"),
        ("ohne Verlängerung (ohne und mit Regel)", [r["delta_no_et"] for r in rows], C.COLOR_LINE, "dash"),
    ], "Elo-Abstand (Rückspiel-Gastgeber minus anderer)", "Wert des Rückspiel-Heimrechts (Prozentpunkte)")
