##
# @file      gui.py
# @author    Leo Plute
# @brief     Streamlit GUI that reads from the analysis-out.db where all the data analysis done in the last
#            step lives, and populate the GUI with that data.
##

import sqlite3
import streamlit as st
import pandas as pd
import plotly.express as px

OUTPUT_DATABASE_FILE_NAME = "analysis-output.db"

# Main page title
st.title("Loblaw Bio")

# Create a connection to the output database and read in the relevant tables
con = sqlite3.connect(OUTPUT_DATABASE_FILE_NAME)
frequencies             = pd.read_sql_query("SELECT * FROM population_frequencies;", con)
responder_frequencies   = pd.read_sql_query("SELECT * FROM responder_frequencies;", con)
responder_stats         = pd.read_sql_query("SELECT * FROM responder_stats;", con)
baseline_subset_summary = pd.read_sql_query("SELECT * FROM baseline_subset_summary;", con)
con.close()

# Part 2 displayed with streamlit dataframe, with the ability to sort by any column, search, download, or filter out
# certain columns entirely
st.header("Cell Population Frequencies")
st.dataframe(frequencies)

# Part 3 displayed with a box plot, and a table of statistical significance for each population
st.header("Responders vs Non-Responders (Melanoma, Miraclib, PBMC)")

# Use Plotly to create an interactive box plot with the data from the statistical analysis
fig = px.box(
    responder_frequencies,
    x="population",
    y="percentage",
    color="response",
    points="all",
    title="Relative Frequency by Population: Responders vs Non-Responders",
    )
st.plotly_chart(fig)

# Display statistical significance results underneath the interactive box plot, with same abilities 
st.subheader("Statistical Significance (Mann-Whitney U, p < 0.05)")
st.dataframe(responder_stats)

# Part 4 displayed with three separate dataframes, one for each dimension (project, response, sex) of the baseline
st.header("Baseline Melanoma / Miraclib / PBMC Subset")
by_project  = baseline_subset_summary[baseline_subset_summary["dimension"] == "project"][["value", "count"]]
by_response = baseline_subset_summary[baseline_subset_summary["dimension"] == "response"][["value", "count"]]
by_sex      = baseline_subset_summary[baseline_subset_summary["dimension"] == "sex"][["value", "count"]]

col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("By Project")
    st.dataframe(by_project, hide_index=True)

with col2:
    st.subheader("By Response")
    st.dataframe(by_response, hide_index=True)

with col3:
    st.subheader("By Sex")
    st.dataframe(by_sex, hide_index=True)

