"""Three-view QA dashboard for Streamlit in Snowflake. All data are synthetic."""
import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(page_title="PIP assessment quality", layout="wide")
session = get_active_session()

# Cache each SQL result for five minutes so switching views does not repeat every query.
@st.cache_data(ttl=300)
def query(sql):
    return session.sql(sql).to_pandas()

st.title("PIP assessment quality")
st.caption("Synthetic demonstration data. Use for QA review, not automated claimant or assessor decisions.")
# Each sidebar choice answers a different review question: overall outcomes,
# cases nearing the turnaround target, or variation between assessors.
view = st.sidebar.radio("View", ["KPI overview", "At-risk caseload", "Assessor consistency"])

if view == "KPI overview":
    # Award rows are grouped before the chart; the detailed table below keeps
    # assessor and assessment-type detail for follow-up review.
    awards = query("SELECT COMPONENT, AWARD_LEVEL, REGION, SUM(CASES) CASES FROM PIP_QUALITY.MART.AWARD_RATES GROUP BY 1,2,3")
    overturn = query("SELECT * FROM PIP_QUALITY.MART.OVERTURN_RATES")
    # Weight regional assessor averages by case count to get a case-level mean.
    quality = query("SELECT SUM(AVG_AUDIT_QUALITY_SCORE * CASES) / NULLIF(SUM(CASES),0) SCORE FROM PIP_QUALITY.MART.ASSESSOR_REVIEW")
    c1, c2, c3 = st.columns(3)
    # The first metric counts component decisions: a closed case can contribute
    # one daily-living decision and one mobility decision.
    c1.metric("Closed component decisions", int(awards.CASES.sum()))
    c2.metric("MR overturn rate", f"{float(overturn.iloc[0].OVERTURN_RATE):.1%}")
    c3.metric("Mean assessor audit score", f"{float(quality.iloc[0].SCORE):.2f}/5")
    st.subheader("Award outcomes by component and region")
    st.bar_chart(awards, x="REGION", y="CASES", color="AWARD_LEVEL", stack=True)
    st.dataframe(query("SELECT COMPONENT, AWARD_LEVEL, REGION, ASSESSOR_ID, ASSESSMENT_TYPE, CASES, AWARD_RATE, AVG_POINTS, MEDIAN_TURNAROUND_DAYS, P90_TURNAROUND_DAYS FROM PIP_QUALITY.MART.AWARD_RATES ORDER BY COMPONENT,REGION"), use_container_width=True)

elif view == "At-risk caseload":
    # The mart already filters to open cases aged at least 35 calendar days;
    # sort by days remaining so overdue cases appear first.
    st.write("Open cases at day 35 or later against an assumed 40-day target.")
    risk = query("SELECT CASE_ID, ASSESSOR_ID, TEAM_ID, REGION, ASSESSMENT_TYPE, REFERRAL_DATE, DAYS_OPEN, DAYS_TO_TARGET FROM PIP_QUALITY.MART.AT_RISK_CASES ORDER BY DAYS_TO_TARGET,CASE_ID")
    st.metric("Cases needing review", len(risk))
    st.dataframe(risk, use_container_width=True)

else:
    # Observed versus expected rates are an investigation aid. Case count on
    # the x-axis shows why small caseloads need wider control limits.
    st.write("Funnel limits account for caseload size and standardize for assessment type and condition category.")
    funnel = query("SELECT * FROM PIP_QUALITY.MART.FUNNEL ORDER BY N")
    # The chart compares observed and adjusted rates; the table also shows
    # the 95% and 99.8% control limits and their outlier flag.
    st.scatter_chart(funnel, x="N", y=["OBSERVED_RATE", "EXPECTED_RATE"])
    st.dataframe(funnel, use_container_width=True)
    # Show the latest stored draw; the static demo data may not include cases
    # from the current month.
    st.subheader("Latest available audit sample")
    sample = query("SELECT SAMPLE_MONTH,CASE_ID,REGION,ASSESSMENT_TYPE,OUTCOME,RISK_FLAG,RATIONALE,RUN_DATE FROM PIP_QUALITY.MART.AUDIT_SAMPLE WHERE SAMPLE_MONTH=(SELECT MAX(SAMPLE_MONTH) FROM PIP_QUALITY.MART.AUDIT_SAMPLE) ORDER BY REGION,ASSESSMENT_TYPE,CASE_ID")
    st.dataframe(sample, use_container_width=True)
    st.subheader("Points versus recorded band exceptions")
    st.dataframe(query("SELECT * FROM PIP_QUALITY.MART.ASSESSOR_REVIEW ORDER BY EXCEPTION_RATE DESC"), use_container_width=True)
