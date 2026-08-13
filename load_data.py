##
# @file      load_data.py
# @author    Leo Plute
# @brief     Create the database schema for Loblaw Bio, and populate the database with the data from the given CSV
##

import os
import sqlite3
import csv

CSV_FILE_NAME       = "cell-count.csv"
DATABASE_FILE_NAME  = "cell-database.db"

##
# @brief         Create the database schema for Loblaw Bio, splitting the csv into 3 separate tables
# 
# @param cursor  SQLite cursor object
##
def create_schema(cursor):

    # table 1, to track just the subjects and their personal information
    cursor.execute(
        '''CREATE TABLE subjects(
                subject     text PRIMARY KEY,
                project     text NOT NULL,
                condition   text,
                age         integer,
                sex         text,
                treatment   text,
                response    text
            );'''
        )

    # table 2, to track the samples and their metadata, with a reference to the subjects table
    cursor.execute(
        '''CREATE TABLE samples(
                sample                      text PRIMARY KEY,
                subject                     text NOT NULL,
                sample_type                 text,
                time_from_treatment_start   integer,
                FOREIGN KEY (subject) REFERENCES subjects (subject)
            );'''
        )

    # table 3, to track the cell counts for each sample, with a reference to the samples table
    cursor.execute(
        '''CREATE TABLE cell_counts(
                sample      text PRIMARY KEY,
                b_cell      integer NOT NULL,
                cd8_t_cell  integer NOT NULL,
                cd4_t_cell  integer NOT NULL,
                nk_cell     integer NOT NULL,
                monocyte    integer NOT NULL,
                FOREIGN KEY (sample) REFERENCES samples (sample)
            );'''
        )

    # index to speed up part 3 analysis
    cursor.execute("CREATE INDEX idx_samples_subject ON samples (subject);")

    # indexes to speed up part 4 analysis
    cursor.execute("CREATE INDEX idx_subjects_condition_treatment ON subjects (condition, treatment);")
    cursor.execute("CREATE INDEX idx_samples_type_time ON samples (sample_type, time_from_treatment_start);")

    return


def populate_database(cursor, csv_file):

    with open(csv_file, newline="", encoding="utf-8") as opened_csv_file:
        reader = csv.DictReader(opened_csv_file)  # DictReader to read columns easily
        seen_subjects = set()    # set for O(1) retrieval when checking for subjects already processed

        for row in reader:

            # subject used multiple times, put in a var to avoid multiple row queries
            subject = row["subject"]

            # each subject appears on 3 rows, dont try to insert each time
            if subject not in seen_subjects:
                cursor.execute(
                    # ? syntax to get rid of SQL injection possibility
                    '''INSERT INTO subjects (subject, project, condition, age, sex, treatment, response)
                       VALUES (?, ?, ?, ?, ?, ?, ?);''',
                    (subject, row["project"], row["condition"], row["age"], row["sex"], row["treatment"], row["response"]))
                seen_subjects.add(subject)

            cursor.execute(
                '''INSERT INTO samples (sample, subject, sample_type, time_from_treatment_start)
                   VALUES (?, ?, ?, ?);''',
                (row["sample"], subject, row["sample_type"], row["time_from_treatment_start"]))

            cursor.execute(
                '''INSERT INTO cell_counts (sample, b_cell, cd8_t_cell, cd4_t_cell, nk_cell, monocyte)
                   VALUES (?, ?, ?, ?, ?, ?);''',
                (row["sample"], row["b_cell"], row["cd8_t_cell"], row["cd4_t_cell"], row["nk_cell"], row["monocyte"]))

    return


def main():

    if os.path.exists(DATABASE_FILE_NAME):
        # If it already exists, remove it so it can recreate it on every run
        os.remove(DATABASE_FILE_NAME)

    # Create connection to the db file, pass it to the functions to use
    con = sqlite3.connect(DATABASE_FILE_NAME)
    cur = con.cursor()
    try:
        create_schema(cur)
        populate_database(cur, CSV_FILE_NAME)

    finally:
        # Always commit and close the connection 
        con.commit()
        con.close()

    return


if __name__ == "__main__":
    main()