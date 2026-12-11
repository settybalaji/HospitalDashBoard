from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Hospital Analytics Dashboard", page_icon="🏥", layout="wide")

COLORS = ["#0F766E", "#F25F5C", "#3A86C8", "#F4A940", "#7B6DB5", "#4CB69F"]

st.markdown("""<style>
@keyframes reveal {from {clip-path: inset(0 100% 0 0)} to {clip-path: inset(0 0 0 0)}}
[data-testid="stPlotlyChart"] {background:#fff; border-radius:14px; border:1px solid #D5E8E5;
  animation: reveal 1.1s ease-out both}
[data-testid="stSidebar"] {border-right:4px solid #0F766E}
@media (prefers-reduced-motion: reduce) {[data-testid="stPlotlyChart"] {animation:none}}
</style>""", unsafe_allow_html=True)

here = Path(__file__).parent
real = here / "hospital_data.csv"
df = pd.read_csv(real if real.exists() else here / "sample_data.csv")
if not real.exists():
    st.info("Showing made-up sample data. Add hospital_data.csv to this folder to use your own.")

st.sidebar.title("Dashboard filters")
def pick(label, column):
    options = sorted(df[column].dropna().unique())
    return st.sidebar.multiselect(label, options, default=options)

department = pick("Select department", "Department")
gender = pick("Select gender", "Gender")
data = df[df["Department"].isin(department) & df["Gender"].isin(gender)]

def header(d):
    n = len(d)
    stats = [("Total patients", n, "", "", 0),
             ("Average age", d["Age"].mean() if n else 0, "", " yrs", 1),
             ("Treatment cost", d["Treatment_Cost"].sum(), "₹", "", 0),
             ("Recovery rate", d["Recovery_Rate"].mean() if n else 0, "", "%", 1)]
    cards = "".join(
        f'<div class="card">{label}<b data-v="{float(v)}" data-p="{p}" data-s="{s}" data-d="{dp}">0</b></div>'
        for label, v, p, s, dp in stats)
    beat = "h70 l10 -8 l10 8 h14 l8 10 l12 -62 l12 80 l9 -28 h18 q14 -22 28 0 h39 "
    components.html("""<style>
body{margin:0;font-family:'Trebuchet MS',sans-serif;color:#103B38}
.hero{background:#103B38;color:#fff;border-radius:18px;padding:18px 24px 4px}
h1{margin:0;font-size:30px} svg{width:100%;height:90px}
path{fill:none;stroke:#FF7B72;stroke-width:3;stroke-dasharray:260 1000;animation:run 4s linear infinite}
.base{stroke:#2C615C;stroke-dasharray:none;animation:none}
@keyframes run{from{stroke-dashoffset:1260}to{stroke-dashoffset:0}}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-top:12px}
.card{background:#E6F4F1;border-radius:12px;padding:12px 16px;border-left:5px solid #0F766E}
b{display:block;font-size:27px;margin-top:4px}
@media (prefers-reduced-motion:reduce){path{animation:none;stroke-dasharray:none}}
</style>
<div class="hero"><h1>🏥 Hospital patient analytics</h1>
<svg viewBox="0 0 920 100" preserveAspectRatio="none">
<path class="base" d="M0 60 __BEAT__"/><path pathLength="1000" d="M0 60 __BEAT__"/></svg></div>
<div class="cards">__CARDS__</div>
<script>
const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
document.querySelectorAll('b').forEach(e=>{
 const {v,p,s,d}=e.dataset, start=performance.now();
 const show=x=>e.textContent=p+x.toLocaleString('en-IN',{minimumFractionDigits:+d,maximumFractionDigits:+d})+s;
 const step=t=>{const k=still?1:Math.max(0,Math.min((t-start)/1200,1));show(v*(1-(1-k)**3));if(k<1)requestAnimationFrame(step)};
 step(start); if(!still)requestAnimationFrame(step);
});
</script>""".replace("__BEAT__", beat * 4).replace("__CARDS__", cards), height=370 if n else 370, scrolling=True)

header(data)
if data.empty:
    st.warning("No patients match. Select at least one department and gender in the sidebar.")
    st.stop()

def show(fig):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=20, r=20, t=60, b=20), colorway=COLORS)
    st.plotly_chart(fig, use_container_width=True)

overview, journey, records = st.tabs(["Overview", "Animated view", "Patient records"])
with overview:
    left, right = st.columns(2)
    with left:
        show(px.bar(data["Department"].value_counts().reset_index(), x="Department", y="count",
                    color="Department", color_discrete_sequence=COLORS, title="Patients by department"))
        show(px.histogram(data, x="Gender", color="Gender", color_discrete_sequence=COLORS,
                          title="Patients by gender"))
    with right:
        show(px.pie(data, names="Disease", hole=0.55, color_discrete_sequence=COLORS,
                    title="Disease distribution"))
        cost = data.groupby("Department", as_index=False)["Treatment_Cost"].sum()
        show(px.bar(cost.sort_values("Treatment_Cost"), x="Treatment_Cost", y="Department",
                    orientation="h", title="Treatment cost by department (₹)"))
with journey:
    ages = pd.cut(data["Age"], [0, 18, 35, 50, 65, 200],
                  labels=["0–18", "19–35", "36–50", "51–65", "66+"])
    counts = (data.assign(Age_group=ages)
              .groupby(["Age_group", "Department"], observed=False).size().reset_index(name="Patients"))
    fig = px.bar(counts, x="Department", y="Patients", color="Department",
                 animation_frame="Age_group", color_discrete_sequence=COLORS,
                 range_y=[0, max(counts["Patients"].max(), 1) * 1.15],
                 title="Press play to move through age groups")
    show(fig)
with records:
    st.dataframe(data, use_container_width=True, hide_index=True)
    st.download_button("Download filtered records", data.to_csv(index=False), "patients.csv", "text/csv")
