from pathlib import Path

import pandas as pd
import altair as alt
import streamlit as st


# ==========================================
# 1. Page Configuration
# ==========================================

st.set_page_config(
    page_title="NYC Taxi Travel Patterns",
    page_icon="🚕",
    layout="centered"
)

DATA_DIR = Path(__file__).resolve().parent / "data"


# ==========================================
# 2. Load Processed Data
# ==========================================

@st.cache_data
def load_data():
    hourly = pd.read_csv(DATA_DIR / "hourly.csv")
    top_zones = pd.read_csv(DATA_DIR / "top_zones.csv")
    daily = pd.read_csv(
        DATA_DIR / "daily.csv",
        parse_dates=["date"]
    )
    borough = pd.read_csv(DATA_DIR / "borough.csv")

    return hourly, top_zones, daily, borough


hourly, top_zones, daily, borough = load_data()

daily = daily.sort_values("date")

borough = borough.sort_values(
    "trip_count", ascending=False
)

total_trips = int(daily["trip_count"].sum())
total_days = daily["date"].nunique()
avg_daily = total_trips / total_days

busiest_day = daily.loc[daily["trip_count"].idxmax()]

weekday = hourly[hourly["day_type"] == "Weekday"]
weekend = hourly[hourly["day_type"] == "Weekend"]

weekday_peak = weekday.loc[
    weekday["avg_daily_trips"].idxmax()
]

weekend_peak = weekend.loc[
    weekend["avg_daily_trips"].idxmax()
]

top_borough = borough.iloc[0]

borough_share = (
    top_borough["trip_count"] / total_trips * 100
)

borough_domain = sorted(borough["Borough"].unique())


# ==========================================
# 3. Website Header
# ==========================================

st.caption("URBAN MOBILITY | DATA STORY")

st.title("When and Where Does NYC Take a Taxi?")

st.subheader(
    "Exploring yellow taxi travel patterns in January 2018"
)

st.caption("By Qi Zhang, Xuan He, and Cui Wang")

st.divider()

col1, col2, col3 = st.columns(3)

col1.metric("Total Taxi Trips", f"{total_trips:,}")
col2.metric("Average Daily Trips", f"{avg_daily:,.0f}")
col3.metric("Days Analyzed", total_days)

st.markdown(
    """
    New York City's yellow taxis are an important part
    of its transportation system. But when are taxis
    most frequently used, and where do passengers
    usually begin their trips? This article explores
    yellow taxi pickup records from January 2018 to
    understand how travel patterns vary across time
    and neighborhoods.
    """
)


# ==========================================
# 4. Contextual Visualization 1
# ==========================================

st.divider()

st.header("01 | A Month of Taxi Travel")

st.markdown(
    f"""
    During January 2018, the dataset recorded
    **{total_trips:,} taxi trips**, averaging approximately
    **{avg_daily:,.0f} trips per day**.

    The busiest day in the dataset was
    **{busiest_day['date'].strftime('%B %d, %Y')}**,
    with **{busiest_day['trip_count']:,.0f} pickups**.
    Notably, daily pickups dropped sharply on January 4,
    reflecting severe winter storm disruptions in New York City.
    Looking at daily activity provides a broader context
    for understanding how taxi usage changes throughout
    the month.
    """
)

daily_chart = alt.Chart(daily).mark_line(
    point=True,
    color="#D49A16",
    strokeWidth=3
).encode(
    x=alt.X(
        "date:T",
        title="Date",
        axis=alt.Axis(format="%b %d", tickCount=10)
    ),
    y=alt.Y(
        "trip_count:Q",
        title="Number of Taxi Pickups",
        scale=alt.Scale(zero=True)
    ),
    tooltip=[
        alt.Tooltip(
            "date:T",
            title="Date",
            format="%B %d, %Y"
        ),
        alt.Tooltip(
            "trip_count:Q",
            title="Taxi Pickups",
            format=","
        )
    ]
).properties(
    height=320,
    title="Daily Yellow Taxi Pickups in January 2018"
).configure_axis(
    labelFontSize=12,
    titleFontSize=13
).configure_view(
    stroke=None
)

st.altair_chart(
    daily_chart,
    width="stretch",
    theme=None
)

st.caption(
    "Figure 1. Created by the project team using NYC TLC "
    "Yellow Taxi Trip Records, January 2018."
)


# ==========================================
# 5. Central Interactive Visualization
# ==========================================

st.divider()

st.header("02 | When and Where Do People Take Taxis?")

st.markdown(
    f"""
    Taxi activity follows different patterns on weekdays
    and weekends. The busiest average weekday pickup hour
    was **{int(weekday_peak['hour']):02d}:00**, while the
    busiest average weekend pickup hour was
    **{int(weekend_peak['hour']):02d}:00**.

    To make the comparison fair, trip counts are divided
    by the number of weekdays or weekend days in the
    month. This allows us to compare average daily activity
    rather than total trips across unequal numbers of days.
    """
)

st.info(
    "Click any cell in the heatmap below to explore the "
    "ten most popular pickup zones for that time period. "
    "Hover over the charts to see exact values."
)

selection = alt.selection_point(
    name="selected_period",
    fields=["day_type", "hour"],
    value=[{"day_type": "Weekday", "hour": 18}],
    toggle=False,
    clear=False
)

driver = alt.Chart(hourly).mark_rect(
    strokeWidth=1.5,
    cursor="pointer"
).encode(
    x=alt.X(
        "hour:O",
        title="Pickup Hour (0–23)",
        sort="ascending",
        axis=alt.Axis(labelAngle=0)
    ),
    y=alt.Y(
        "day_type:N",
        title="Day Type",
        sort=["Weekday", "Weekend"]
    ),
    color=alt.Color(
        "avg_daily_trips:Q",
        title="Avg. Daily Pickups",
        scale=alt.Scale(scheme="blues")
    ),
    stroke=alt.condition(
        selection,
        alt.value("#111827"),
        alt.value("#FFFFFF")
    ),
    tooltip=[
        alt.Tooltip("day_type:N", title="Day Type"),
        alt.Tooltip("hour:O", title="Pickup Hour"),
        alt.Tooltip(
            "avg_daily_trips:Q",
            title="Average Daily Pickups",
            format=",.0f"
        )
    ]
).add_params(
    selection
).properties(
    width=480,
    height=100,
    title="Average Taxi Pickups by Day Type and Hour"
)

driven = alt.Chart(top_zones).mark_bar(
    cornerRadiusEnd=3
).encode(
    x=alt.X(
        "avg_daily_trips:Q",
        title="Average Daily Taxi Pickups"
    ),
    y=alt.Y(
        "zone_label:N",
        title="Pickup Zone",
        sort="-x",
        axis=alt.Axis(labelLimit=350)
    ),
    color=alt.Color(
        "Borough:N",
        title="Borough",
        scale=alt.Scale(
            domain=borough_domain,
            scheme="tableau10"
        )
    ),
    tooltip=[
        alt.Tooltip("Zone:N", title="Pickup Zone"),
        alt.Tooltip("Borough:N"),
        alt.Tooltip("day_type:N", title="Day Type"),
        alt.Tooltip("hour:O", title="Pickup Hour"),
        alt.Tooltip(
            "avg_daily_trips:Q",
            title="Average Daily Pickups",
            format=",.0f"
        )
    ]
).transform_filter(
    selection
).properties(
    width=480,
    height=350,
    title="Top 10 Pickup Zones for the Selected Period"
)

dashboard = alt.vconcat(
    driver,
    driven,
    spacing=30
).resolve_scale(
    color="independent"
).configure_axis(
    labelFontSize=12,
    titleFontSize=13
).configure_view(
    stroke=None
)

st.altair_chart(
    dashboard,
    width="content",
    theme=None
)

st.caption(
    "Figure 2. Interactive visualization created by the "
    "project team using NYC TLC trip records and the "
    "Taxi Zone Lookup Table."
)


# ==========================================
# 6. Contextual Visualization 2
# ==========================================

st.divider()

st.header("03 | The Geography of Taxi Travel")

st.markdown(
    f"""
    Taxi pickups are not evenly distributed across the city.
    **{top_borough['Borough']}** accounts for approximately
    **{borough_share:.1f}%** of the recorded pickups,
    making it the largest pickup category in this dataset.

    The geographic distribution adds context to the
    interactive dashboard by showing the overall
    concentration of yellow taxi activity. However,
    recorded pickups do not represent all transportation
    demand, since residents and visitors also travel by
    subway, bus, private vehicles, and other services.
    """
)

borough_chart = alt.Chart(borough).mark_bar(
    cornerRadiusEnd=4
).encode(
    x=alt.X(
        "trip_count:Q",
        title="Total Taxi Pickups",
        axis=alt.Axis(format="~s", tickCount=8)
    ),
    y=alt.Y(
        "Borough:N",
        title="Pickup Borough",
        sort="-x"
    ),
    color=alt.Color(
        "Borough:N",
        scale=alt.Scale(
            domain=borough_domain,
            scheme="tableau10"
        ),
        legend=None
    ),
    tooltip=[
        alt.Tooltip("Borough:N"),
        alt.Tooltip(
            "trip_count:Q",
            title="Total Taxi Pickups",
            format=","
        )
    ]
).properties(
    height=320,
    title="Yellow Taxi Pickups by Borough"
).configure_axis(
    labelFontSize=12,
    titleFontSize=13
).configure_view(
    stroke=None
)

st.altair_chart(
    borough_chart,
    width="stretch",
    theme=None
)

st.caption(
    "Figure 3. Created by the project team using NYC TLC "
    "Yellow Taxi Trip Records and Taxi Zone Lookup Table."
)


# ==========================================
# 7. Conclusion
# ==========================================

st.divider()

st.header("04 | What Can We Learn?")

st.markdown(
    """
    This analysis highlights the importance of both time
    and location in understanding urban mobility.
    The interactive dashboard allows readers to explore
    how the busiest pickup neighborhoods change throughout
    the day and between weekdays and weekends.

    These patterns could help transportation planners
    and taxi operators better understand historical
    pickup activity. Future research could incorporate
    subway ridership, weather conditions, public holidays,
    and additional months of taxi records to provide a
    more comprehensive picture of travel behavior.
    """
)


# ==========================================
# 8. Data Sources and Methodology
# ==========================================

st.divider()

st.header("Data Sources & Methodology")

st.markdown(
    """
    ### Primary Dataset

    - [NYC TLC Trip Record Data](
      https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
    - [January 2018 Yellow Taxi Dataset](
      https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2018-01.parquet)
    - [NYC Taxi Zone Lookup Table](
      https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv)

    ### Potential Contextual Dataset for Future Research

    - [MTA Subway Turnstile Usage Data: 2018](
      https://catalog.data.gov/dataset/mta-subway-turnstile-usage-data-2018)

    The MTA dataset is identified for future research
    and is not used to calculate the charts on this page.

    ### Methodology

    Records were filtered to include pickup timestamps
    within January 2018. Trips were grouped by date,
    pickup hour, day type, and pickup location.

    Weekday and weekend averages were calculated using
    23 weekdays and 8 weekend days, respectively.
    Weekdays are defined as Monday through Friday,
    regardless of public holidays.

    Pickup location IDs were matched with the NYC Taxi
    Zone Lookup Table to obtain zone and borough names.

    All visualizations were created by the project team
    using Python, Pandas, and Altair.

    ### Limitations

    This analysis covers only yellow taxi pickups during
    January 2018. It does not represent all NYC travel
    activity, current transportation conditions, or
    unmet taxi demand. Unknown pickup locations may
    also be present in the data.
    """
)

st.subheader("Download Processed Data")

for name in [
    "hourly.csv",
    "top_zones.csv",
    "daily.csv",
    "borough.csv"
]:
    st.download_button(
        label=f"Download {name}",
        data=(DATA_DIR / name).read_bytes(),
        file_name=name,
        mime="text/csv"
    )

st.subheader("Analysis and Source Code")

st.markdown("""
- [Project GitHub Repository](https://github.com/Q11z/IS445-Final-Project)
- [Visualization Source Code](https://github.com/Q11z/IS445-Final-Project/blob/main/app.py)
- [Data Analysis Notebook](https://github.com/Q11z/IS445-Final-Project/blob/main/Final_Project_Part2.ipynb)
""")

notebook_path = (
    DATA_DIR.parent / "Final_Project_Part2.ipynb"
)

if notebook_path.exists():
    st.download_button(
        label="Download Analysis Notebook",
        data=notebook_path.read_bytes(),
        file_name=notebook_path.name,
        mime="application/json"
    )

st.download_button(
    label="Download Streamlit Source Code",
    data=Path(__file__).read_bytes(),
    file_name="app.py",
    mime="text/plain"
)

st.divider()

st.caption(
    "IS 445 – Data Visualization | Final Project Part 3.1"
)
