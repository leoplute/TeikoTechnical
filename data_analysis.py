##
# @file      data_analysis.py
# @author    Leo Plute
# @brief     Do all data analysis for steps 2-4, put results in an output database for the GUI to read from
##

import sqlite3
import pandas as pd
from scipy.stats import mannwhitneyu

SOURCE_DATABASE_FILE_NAME   = "cell-database.db"
OUTPUT_DATABASE_FILE_NAME   = "analysis-output.db"

##
# @brief      Part 2: Compute the relative frequency of each cell population per sample
#
# @param con  Connection to the source database
#
# @return     Dataframe with columns: sample, total_count, population, count, percentage
##
def compute_population_frequencies(con):

    cell_counts = pd.read_sql_query("SELECT * FROM cell_counts;", con)

    population_columns = [column for column in cell_counts.columns if column != "sample"]
    
    cell_counts["total_count"] = cell_counts[population_columns].sum(axis=1)

    # make the 5 cell types different rows instead of columns
    frequencies = cell_counts.melt(
        id_vars=["sample", "total_count"],
        value_vars=population_columns,
        var_name="population",
        value_name="count",
        )

    # add percentage of each of those 5 columns relative to the total count for that sample
    frequencies["percentage"] = frequencies["count"] / frequencies["total_count"] * 100

    return frequencies[["sample", "total_count", "population", "count", "percentage"]]

##
# @brief               Part 3: Compute the relative frequency of each cell population per sample, and compare responders vs 
#                      non-responders for melanoma/miraclib/PBMC samples 
#
# @param source_con    Connection to the source database
# @param frequencies   Dataframe with columns: sample, total_count, population, count, percentage
#
# @returns             Tuple of (filtered_dataframe, statistics_dataframe)
##
def compute_responder_comparison(source_con, frequencies):

    SIGNIFICANCE_THRESHOLD = 0.05

    # get all the metadata and join from the output from the last analysis
    sample_metadata = pd.read_sql_query(
        '''SELECT samples.sample, samples.sample_type,
                  subjects.condition, subjects.treatment, subjects.response
           FROM samples
           JOIN subjects ON samples.subject = subjects.subject;''',
        source_con,
        )

    merged = frequencies.merge(sample_metadata, on="sample")

    # filter to get only the data matching the 3 conditions, then take ust the rows needed for the statistical analysis
    filtered = merged[
        (merged["condition"] == "melanoma") & (merged["treatment"] == "miraclib") & (merged["sample_type"] == "PBMC")
    ][["sample", "population", "percentage", "response"]]

    # use SciPy library to compute mann-whitney u test for each population
    stats_rows = []
    for population, group in filtered.groupby("population"):
        responders     = group.loc[group["response"] == "yes", "percentage"]
        non_responders = group.loc[group["response"] == "no", "percentage"]

        _, p_value = mannwhitneyu(responders, non_responders, alternative="two-sided")

        # put the p value and significance into a stats_rows
        stats_rows.append({
            "population":  population,
            "p_value":     p_value,
            "significant": p_value < SIGNIFICANCE_THRESHOLD,
            })

    # return the 2 computed dataframes
    # - one for box plot visualize
    # - one for statistical significance table
    return filtered, pd.DataFrame(stats_rows)

##
# @brief             Part 4: Compute the baseline subset summary for melanoma/miraclib/PBMC samples 
#
# @param source_con  Connection to the source database
#
# @returns           Dataframe with columns: dimension, value, count
##
def compute_baseline_subset_summary(source_con):

    # more complex sql query to get the all information at once for the 3 tables
    subset = pd.read_sql_query(
        '''SELECT samples.sample, samples.subject, samples.sample_type,
                  samples.time_from_treatment_start,
                  subjects.project, subjects.condition, subjects.treatment,
                  subjects.response, subjects.sex
           FROM samples
           JOIN subjects ON samples.subject = subjects.subject
           WHERE subjects.condition = 'melanoma'
             AND subjects.treatment = 'miraclib'
             AND samples.sample_type = 'PBMC'
             AND samples.time_from_treatment_start = 0;''',
        source_con,
        )

    # get the distinct data for each column a table is needed for
    all_projects  = pd.read_sql_query("SELECT DISTINCT project FROM subjects WHERE project IS NOT NULL AND project != '';", source_con)["project"]
    all_responses = pd.read_sql_query("SELECT DISTINCT response FROM subjects WHERE response IS NOT NULL AND response != '';", source_con)["response"]
    all_sexes     = pd.read_sql_query("SELECT DISTINCT sex FROM subjects WHERE sex IS NOT NULL AND sex != '';", source_con)["sex"]

    # compute the frequency of each category for each column
    by_project = subset["project"].value_counts().reindex(all_projects, fill_value=0)
    by_project = by_project.rename_axis("value").reset_index(name="count")
    by_project.insert(0, "dimension", "project")

    subjects_subset = subset.drop_duplicates(subset="subject")

    by_response = subjects_subset["response"].value_counts().reindex(all_responses, fill_value=0)
    by_response = by_response.rename_axis("value").reset_index(name="count")
    by_response.insert(0, "dimension", "response")

    by_sex = subjects_subset["sex"].value_counts().reindex(all_sexes, fill_value=0)
    by_sex = by_sex.rename_axis("value").reset_index(name="count")
    by_sex.insert(0, "dimension", "sex")

    # combine all dataframes into one
    return pd.concat([by_project, by_response, by_sex], ignore_index=True)

##
# @brief  Run all data analysis steps and write results to the output database for the GUI to read from
##
def main():

    source_con = sqlite3.connect(SOURCE_DATABASE_FILE_NAME)
    output_con = sqlite3.connect(OUTPUT_DATABASE_FILE_NAME)
    try:
        # get the frequencies and put them in their own table in the output database
        frequencies = compute_population_frequencies(source_con)
        frequencies.to_sql("population_frequencies", output_con, if_exists="replace", index=False)

        # get the two dataframes for the responder comparison and put them in their own tables in the output database
        responder_frequencies, responder_stats = compute_responder_comparison(source_con, frequencies)
        responder_frequencies.to_sql("responder_frequencies", output_con, if_exists="replace", index=False)
        responder_stats.to_sql("responder_stats", output_con, if_exists="replace", index=False)

        # get the baseline subset summary and put it in its own table in the output database
        baseline_subset_summary = compute_baseline_subset_summary(source_con)
        baseline_subset_summary.to_sql("baseline_subset_summary", output_con, if_exists="replace", index=False)

        # gui can now read from the output database and display the results of the analysis

    finally:
        # clean up the database connections
        source_con.close()
        output_con.close()

    return


if __name__ == "__main__":
    main()
