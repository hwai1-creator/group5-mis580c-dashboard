# MCU box office dashboard - Group 5
# Question: "Is Marvel still at its peak, or has the MCU's success started to decline?"
# Run locally: python app.py     Deploy (Render): gunicorn app:server

# ---- section 1: imports ----
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots
from dash import Dash, dcc, html, Input, Output, State, ctx, no_update

pio.templates.default = "plotly_dark"

# ---- section 2: settings ----
GOLD = "#F5C518"
MUTED = "#9aa0b4"

PHASE_COLORS = {
    "Phase 1": "#ED1D24",
    "Phase 2": "#F78F1E",
    "Phase 3": "#F5C518",
    "Phase 4": "#4FC3F7",
    "Phase 5/6": "#B39DDB",
}
PHASES = list(PHASE_COLORS)

# Release moment (midnight Dec 18, New York time); Countdown
DOOMSDAY_OPENS = "2026-12-18T00:00:00-05:00"
DOOMSDAY_LABEL = "Dec 18, 2026"

# The raw file predates Brand New Day, so data is added here 
ADD_BRAND_NEW_DAY = True
BND_ROW = {
    "title": "Spider-Man: Brand New Day",
    "year": 2026,
    "mcu_phase": "Phase 5/6",
    "gross_b": 2.5239,
    "budget_b": 0.225,
    "rt": 90.0,
}
BND_NOTE = ("Spider-Man: Brand New Day was added by hand because the data file predates its release: "
            "gross as of Nov 23, 2026 (The Numbers), Rotten Tomatoes from rottentomatoes.com.")

# ---- section 3: load and clean the data ----
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "marvel_master.csv")


def load_films():
    """One clean row per MCU film."""
    raw = pd.read_csv(DATA_FILE)

    films = raw[
        (raw["universe"] == "MCU")
        & raw["mcu_phase"].str.startswith("Phase", na=False)
        & (raw["revenue_usd"] > 0)       # drops TV and unreleased titles
        & (raw["budget_usd"] > 0)
    ].copy()

    films["rt"] = pd.to_numeric(films["rt_score"].str.rstrip("%"), errors="coerce")   # "94%" -> 94
    films["gross_b"] = films["revenue_usd"] / 1_000_000_000
    films["budget_b"] = films["budget_usd"] / 1_000_000_000

    films = films[["title", "year", "mcu_phase", "gross_b", "budget_b", "rt"]].reset_index(drop=True)
    films["manual"] = False

    if ADD_BRAND_NEW_DAY:
        bnd = pd.DataFrame([{**BND_ROW, "manual": True}])
        films = pd.concat([films, bnd], ignore_index=True)

    films["order"] = range(len(films))
    films["gross_to_budget"] = films["gross_b"] / films["budget_b"]
    films["rt_text"] = films["rt"].apply(lambda v: "n/a" if pd.isna(v) else f"{v:.0f}%")
    return films


films = load_films()

# ---- section 4: shared chart helpers ----
def style_fig(fig, title):
    """Shared chart look."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color="#f2f2f2"), x=0.02),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#f2f2f2", size=12),
        margin=dict(l=55, r=25, t=55, b=45),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.08)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.08)")
    return fig


def empty_fig(message):
    """Blank chart with a message."""
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=15, color=MUTED))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style_fig(fig, "")

# ---- section 5: number cards and verdict ----
def compute_bans(view):
    """Values for the four number cards."""
    return (
        f"{len(view)}",
        f"${view['gross_b'].mean():,.2f}B",
        f"{view['rt'].mean():.0f}%",
        f"{view['gross_to_budget'].mean():.1f}x",
    )


def ban_card(label, value_id):
    """One number card; its value is filled by a callback."""
    return html.Div([
        html.Div(label, className="ban-label"),
        html.Div("-", id=value_id, className="ban-value"),
    ], className="card ban")


def build_verdict():
    """The Verdict card; numbers are computed from all films."""
    s = films.groupby("mcu_phase").agg(
        avg=("gross_b", "mean"), med=("gross_b", "median"), rt=("rt", "mean")).reindex(PHASES)
    peak, latest = s["avg"].idxmax(), PHASES[-1]
    drop = 1 - s.loc[latest, "med"] / s.loc[peak, "med"]
    total = films["gross_b"].sum()
    top5 = films.nlargest(5, "gross_b")["gross_b"].sum() / total
    top10 = films.nlargest(10, "gross_b")["gross_b"].sum() / total
    hit = films[films["mcu_phase"] == latest].nlargest(1, "gross_b").iloc[0]

    points = [
        f"{peak} was the peak: the average film earned ${s.loc[peak, 'avg']:,.2f}B "
        f"and critics gave it {s.loc[peak, 'rt']:.0f}%.",
        f"The typical film has slipped: in {latest} it earned ${s.loc[latest, 'med']:,.2f}B, "
        f"{drop:.0%} below the typical {peak} film.",
        f"Reviews fell too: critic scores averaged {s.loc[peak, 'rt']:.0f}% in {peak} "
        f"and {s.loc[latest, 'rt']:.0f}% in {latest}.",
        f"Success is concentrated: the top 5 films earned {top5:.0%} of all gross, the top 10 earned {top10:.0%}.",
        f"Event films still hit: {hit['title']} earned ${hit['gross_b']:,.2f}B, "
        f"and Avengers: Doomsday opens {DOOMSDAY_LABEL}.",
    ]
    return html.Div([
        html.Div("The verdict", className="verdict-kicker"),
        html.Div([
            html.Div([
                html.H2("Past its peak, but not finished."),
                html.P("The typical MCU film has declined since Phase 3, but a few event films "
                       "still break records, so the franchise now depends on its biggest releases."),
            ], className="verdict-answer"),
            html.Ul([html.Li(p) for p in points], className="verdict-points"),
        ], className="verdict-body"),
        html.Div("Dollars are not adjusted for inflation. Gross is worldwide box office, not profit.",
                 className="verdict-note"),
    ], className="card verdict")

# ---- section 6: the four charts ----
def build_trend(view):
    """Chart 1, dual axis: bars = gross, line = Rotten Tomatoes."""
    if view.empty:
        return empty_fig("No films selected")

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    for phase in PHASES:
        sub = view[view["mcu_phase"] == phase]
        if sub.empty:
            continue
        fig.add_trace(go.Bar(
            x=sub["order"], y=sub["gross_b"], name=phase,
            marker_color=PHASE_COLORS[phase],
            customdata=sub[["title", "year", "rt_text"]].to_numpy(),
            hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                          "Gross: $%{y:,.2f}B<br>Rotten Tomatoes: %{customdata[2]}<extra></extra>",
        ), secondary_y=False)

    fig.add_trace(go.Scatter(
        x=view["order"], y=view["rt"], mode="lines+markers", name="Rotten Tomatoes",
        line=dict(color="#ffffff", width=2), marker=dict(size=6),
        customdata=view[["title"]].to_numpy(),
        hovertemplate="<b>%{customdata[0]}</b><br>Rotten Tomatoes: %{y:.0f}%<extra></extra>",
    ), secondary_y=True)

    first_of_year = view.groupby("year")["order"].min()
    span = view["order"].max() - view["order"].min() + 1.6
    min_gap = max(0.9, 0.068 * span)
    ticks, last = [], -99
    for yr, pos in first_of_year.items():
        if pos - last >= min_gap:
            ticks.append((pos, str(yr)))
            last = pos
    fig.update_xaxes(
        tickmode="array", tickvals=[t[0] for t in ticks],
        ticktext=[t[1] for t in ticks], tickangle=0,
        range=[view["order"].min() - 0.8, view["order"].max() + 0.8],
        title_text="Release year (one bar per film, in release order)",
    )
    fig.update_yaxes(title_text="Worldwide gross ($B)", secondary_y=False)
    fig.update_yaxes(title_text="Rotten Tomatoes", range=[0, 105], tickvals=[0, 20, 40, 60, 80, 100],
                     ticksuffix="%", showgrid=False, secondary_y=True)
    style_fig(fig, "Gross vs critic score, film by film")
    fig.update_layout(barmode="overlay",
                      legend=dict(orientation="h", y=-0.28, x=0),
                      margin=dict(b=100))
    return fig


def build_phase_bar(data, selected_phase):
    """Chart 2, bar: median film per phase, diamond = average. Clicking a bar filters the other charts."""
    if data.empty:
        return empty_fig("No films selected")

    g = (data.groupby("mcu_phase")
             .agg(median_gross=("gross_b", "median"),
                  avg_gross=("gross_b", "mean"),
                  films=("title", "count"))
             .reindex(PHASES).dropna().reset_index())

    opacity = [1.0 if (selected_phase is None or p == selected_phase) else 0.35 for p in g["mcu_phase"]]
    outline = [GOLD if p == selected_phase else "rgba(0,0,0,0)" for p in g["mcu_phase"]]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=g["mcu_phase"], y=g["median_gross"], name="Typical film (median)", showlegend=False,
        marker=dict(color=[PHASE_COLORS[p] for p in g["mcu_phase"]], opacity=opacity,
                    line=dict(color=outline, width=3)),
        text=[f"${v:,.2f}B" for v in g["median_gross"]], textposition="inside",
        insidetextanchor="middle", textangle=0,
        textfont=dict(color="#14161f", size=11),
        customdata=g[["mcu_phase"]].to_numpy(),
        hovertemplate="<b>%{x}</b><br>Typical film (median): $%{y:,.2f}B<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=g["mcu_phase"], y=g["avg_gross"], mode="markers", name="Average film", showlegend=False,
        marker=dict(symbol="diamond", size=13, color="#ffffff", line=dict(color="#14161f", width=1.5)),
        customdata=g[["mcu_phase"]].to_numpy(),
        hovertemplate="<b>%{x}</b><br>Average: $%{y:,.2f}B<extra></extra>",
    ))
    fig.update_xaxes(
        tickmode="array", tickvals=g["mcu_phase"].tolist(),
        ticktext=[f"{p}<br>({n} films)" for p, n in zip(g["mcu_phase"], g["films"])],
    )
    fig.update_yaxes(title_text="Worldwide gross per film ($B)",
                     range=[0, max(g["avg_gross"].max(), g["median_gross"].max()) * 1.15])
    style_fig(fig, "Which phase peaked?<br><sup>Bar = typical film (median)  |  ◆ = average film</sup>")
    fig.update_layout(margin=dict(t=75, b=60))
    return fig


def build_treemap(view):
    """Chart 3, treemap: size = gross, color = phase, brackets = gross / budget."""
    if view.empty:
        return empty_fig("No films selected")

    tree = view.assign(film=view["title"] + " (" + view["gross_to_budget"].round(1).astype(str) + "x)")

    fig = px.treemap(
        tree, path=[px.Constant("MCU"), "mcu_phase", "film"],
        values="gross_b",
        color="mcu_phase",
        color_discrete_map={**PHASE_COLORS, "(?)": "#1e2130"},
    )
    fig.update_traces(
        root_color="rgba(0,0,0,0)",
        texttemplate="%{label}<br>$%{value:,.2f}B",
        hovertemplate="<b>%{label}</b><br>Gross: $%{value:,.2f}B<extra></extra>",
        marker_line_width=2, marker_line_color="#14161f",
    )
    style_fig(fig, "Where the money came from  (size = gross, color = phase, brackets = gross ÷ budget)")
    fig.update_layout(margin=dict(l=10, r=10, t=55, b=10))
    return fig


def build_scatter(view):
    """Chart 4, scatter: budget vs gross with 1x, 3x and 5x guide lines."""
    if view.empty:
        return empty_fig("No films selected")

    # axis limits come from all films so the frame stays put when filtering
    x0, x1 = films["budget_b"].min() * 0.9, films["budget_b"].max() * 1.05
    y1 = films["gross_b"].max() * 1.1

    fig = px.scatter(
        view, x="budget_b", y="gross_b",
        color="mcu_phase", color_discrete_map=PHASE_COLORS, category_orders={"mcu_phase": PHASES},
        hover_name="title",
        hover_data={"budget_b": ":.2f", "gross_b": ":,.2f", "gross_to_budget": ":.1f", "rt_text": True,
                    "mcu_phase": False},
        labels={"budget_b": "Budget ($B)", "gross_b": "Worldwide gross ($B)",
                "gross_to_budget": "Gross ÷ budget", "rt_text": "Rotten Tomatoes", "mcu_phase": "Phase"},
    )
    fig.update_traces(marker=dict(size=11, line=dict(width=1, color="#14161f")))

    for k in (1, 3, 5):
        fig.add_trace(go.Scatter(
            x=[x0, x1], y=[k * x0, k * x1], mode="lines",
            line=dict(color="rgba(255,255,255,0.35)", dash="dash", width=1),
            hoverinfo="skip", showlegend=False))
        fig.add_annotation(x=x1, y=k * x1, text=f"{k}x", showarrow=False,
                           xanchor="right", yanchor="bottom", font=dict(color=MUTED, size=11))

    best = view.nlargest(1, "gross_to_budget").iloc[0]
    worst = view.nsmallest(1, "gross_to_budget").iloc[0]
    for row in (best, worst):
        fig.add_annotation(x=row["budget_b"], y=row["gross_b"], text=row["title"], showarrow=True,
                           arrowhead=0, arrowcolor=MUTED, ax=-10, ay=-28,
                           font=dict(color="#f2f2f2", size=11), bgcolor="rgba(20,22,31,0.8)")

    fig.update_xaxes(title_text="Production budget ($B)", range=[x0, x1])
    fig.update_yaxes(title_text="Worldwide gross ($B)", range=[0, y1])
    style_fig(fig, "Are films earning their budget?")
    fig.update_layout(legend=dict(title_text="", orientation="h", y=-0.25, x=0), margin=dict(b=90))
    return fig

# ---- section 7: layout = what the page looks like ----
app = Dash(__name__)
app.title = "MCU Box Office"
server = app.server

NO_BAR = {"displayModeBar": False}


def countdown_tile(tile_id, label):
    """One countdown box: big number (filled by JavaScript) + small label."""
    return html.Div([
        html.Div("--", id=tile_id, className="tile-num"),
        html.Div(label, className="tile-label"),
    ], className="tile")


app.layout = html.Div(className="page", children=[

    # header
    html.Div(className="header", children=[
        html.Img(src=app.get_asset_url("logo.svg"), className="logo", alt="logo"),
        html.Div([
            html.H1("Is Marvel still at its peak?"),
            html.Div(f"{len(films)} MCU films from Iron Man (2008) to Spider-Man: Brand New Day (2026)",
                     className="subtitle"),
        ]),
    ]),

    # doomsday countdown
    html.Div(className="hero", children=[
        html.Div([
            html.Div(f"Next up  |  {DOOMSDAY_LABEL}", className="hero-kicker"),
            html.H2("Avengers: Doomsday", className="hero-title"),
            html.Div("", id="cd-status", className="hero-status"),
        ], className="hero-text"),
        html.Div([
            countdown_tile("cd-days", "Days"),
            countdown_tile("cd-hours", "Hours"),
            countdown_tile("cd-mins", "Minutes"),
            countdown_tile("cd-secs", "Seconds"),
        ], className="clock"),
    ]),

    # shared filter
    html.Div(className="card controls", children=[
        html.Div([
            html.Div("MCU phases", className="control-label"),
            dcc.Dropdown(id="phase-dropdown",
                         options=[{"label": p, "value": p} for p in PHASES],
                         value=PHASES, multi=True, className="dropdown"),
        ], className="control-main"),
        html.Button("Clear phase click", id="clear-btn", n_clicks=0, className="btn"),
    ]),

    dcc.Store(id="selected-phase"),
    dcc.Interval(id="countdown-timer", interval=1000),

    # number cards
    html.Div(className="ban-row", children=[
        ban_card("Films in selection", "ban-films"),
        ban_card("Avg. worldwide gross", "ban-gross"),
        ban_card("Avg. Rotten Tomatoes", "ban-rt"),
        ban_card("Avg. gross ÷ budget", "ban-ratio"),
    ]),

    html.Div(id="view-note", className="view-note"),

    # charts
    html.Div(className="grid grid-top", children=[
        html.Div(dcc.Graph(id="trend-chart", config=NO_BAR, className="graph"), className="card"),
        html.Div(dcc.Graph(id="phase-chart", config=NO_BAR, className="graph"), className="card"),
    ]),

    html.Div(className="grid grid-bottom", children=[
        html.Div(dcc.Graph(id="treemap-chart", config=NO_BAR, className="graph"), className="card"),
        html.Div(dcc.Graph(id="scatter-chart", config=NO_BAR, className="graph"), className="card"),
    ]),

    # verdict and footer
    build_verdict(),

    html.Div(className="footer", children=[
        "Data: marvel_master.csv (see data/PROVENANCE.json). Dollars are not adjusted for inflation. "
        "Gross ÷ budget ignores marketing costs and the theaters' share, so it is not profit. "
        + (BND_NOTE if ADD_BRAND_NEW_DAY else ""),
    ]),
])

# ---- section 8: callbacks = the interactivity ----

# click a phase bar: remember it (click again or Clear to reset)
@app.callback(
    Output("selected-phase", "data"),
    Input("phase-chart", "clickData"),
    Input("clear-btn", "n_clicks"),
    State("selected-phase", "data"),
    prevent_initial_call=True,
)
def remember_phase(click, n_clicks, current):
    if ctx.triggered_id == "clear-btn":
        return None
    if not click:
        return no_update
    clicked = click["points"][0]["customdata"][0]
    return None if clicked == current else clicked


# countdown: runs as JavaScript in the browser, once per second
COUNTDOWN_JS = """
function(n) {
    var left = new Date("__TARGET__").getTime() - Date.now();
    if (left <= 0) { return ["0", "00", "00", "00", "Now in theaters"]; }
    var s = Math.floor(left / 1000);
    var pad = function(x) { return String(x).padStart(2, "0"); };
    return [
        String(Math.floor(s / 86400)),
        pad(Math.floor((s % 86400) / 3600)),
        pad(Math.floor((s % 3600) / 60)),
        pad(s % 60),
        "Opens in U.S. theaters __LABEL__"
    ];
}
""".replace("__TARGET__", DOOMSDAY_OPENS).replace("__LABEL__", DOOMSDAY_LABEL)

app.clientside_callback(
    COUNTDOWN_JS,
    Output("cd-days", "children"),
    Output("cd-hours", "children"),
    Output("cd-mins", "children"),
    Output("cd-secs", "children"),
    Output("cd-status", "children"),
    Input("countdown-timer", "n_intervals"),
)


# main callback: filter or click -> cards and all four charts
@app.callback(
    Output("ban-films", "children"),
    Output("ban-gross", "children"),
    Output("ban-rt", "children"),
    Output("ban-ratio", "children"),
    Output("view-note", "children"),
    Output("trend-chart", "figure"),
    Output("phase-chart", "figure"),
    Output("treemap-chart", "figure"),
    Output("scatter-chart", "figure"),
    Input("phase-dropdown", "value"),
    Input("selected-phase", "data"),
)
def update_dashboard(phases, selected):
    phases = phases or PHASES
    data = films[films["mcu_phase"].isin(phases)]
    if selected not in phases:
        selected = None
    view = data if selected is None else data[data["mcu_phase"] == selected]

    note = ("Showing: all selected phases" if selected is None
            else f"Showing: {selected} only. Click the bar again, or press Clear, to go back.")

    films_n, gross, rt, ratio = compute_bans(view)
    return (films_n, gross, rt, ratio, note,
            build_trend(view),
            build_phase_bar(data, selected),
            build_treemap(view),
            build_scatter(view))

# ---- section 9: start the app ----
if __name__ == "__main__":
    app.run(debug=True)
  
