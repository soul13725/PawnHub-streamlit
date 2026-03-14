import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def rating_line_chart(df: pd.DataFrame):
    fig = px.line(df, x="index", y="rating", title="Rating Progression")
    fig.update_traces(mode="lines+markers")
    return fig


def win_rate_pie(wins: int, losses: int, draws: int):
    fig = px.pie(
        names=["Wins", "Losses", "Draws"],
        values=[wins, losses, draws],
        title="Win Rate Statistics",
    )
    return fig


def opening_usage_bar(df: pd.DataFrame):
    fig = px.bar(df, x="opening", y="count", title="Opening Usage")
    return fig


def evaluation_chart(df: pd.DataFrame):
    fig = px.line(df, x="ply", y="score_cp", title="Engine Evaluation")
    fig.update_layout(yaxis_title="Centipawns")
    return fig


def evaluation_bar(score_cp: int):
    white_adv = max(0, min(100, 50 + score_cp / 40))
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=white_adv,
            title={"text": "Evaluation Bar (White %)"},
            gauge={"axis": {"range": [0, 100]}},
        )
    )
    return fig
