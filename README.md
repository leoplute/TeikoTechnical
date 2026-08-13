# Teiko Technical

---
## Running the project
Run the following, in order:
 1. make setup - creates a venv and installs dependencies
 2. make pipeline - loads cell-count.csv into cell-database.db
 3. make analysis - runs the analysis and writes the results to analysis-output.db
 4. make dashboard - starts the Streamlit server

Once 'make dashboard' is running, either use the "Open in Browser" popup Codespaces shows for port 8501, or open the Ports tab in VS Code and click the forwarded URL for port 8501.

---
## Schema Explanation

For the database schema, I chose to break the data from the CSV into 3 different tables. 
The first one being 'subjects'. This table tracks the information for each individual test subject, and nothing about the sample or cell counts for that subject. The primary key was chosen to be the 'subject' column because each subject has a unique ID representing just them. Then all the other data is just personal metadata, like age, sex, and more, which all have nothing to do with the cell count or samples.
I also created a 'samples' table. This table's primary key is the ID for each individual sample, which is always unique for each sample. Along with the identifying ID, the table includes the type of sample it is, the time since the treatment was started, and a foreign key to the subject ID so you can join with the 'subjects' table to get more info on the patient for that specific sample. This design abstracts the sample details away from subjects, as each subject can have multiple samples, and including them together would result in a lot of duplicated data.
The last table is the 'cell_counts' table. This table's primary key is a foreign key to the sample ID that these cell counts represent. Then along with the foreign key, there are the 5 actual cell counts.

The design of this database would scale well. It separates the parts that need to be kept separate from each other. For example, if a new subject is added to the database, but has yet to have a sample, they can be added without needing to add a bunch of null values for the samples that don't exist yet. Once they eventually get a sample, the sample can be added separately from the subject, just with a reference back to that subject's unique ID. The cell counts are also kept separate from the samples, due to not always needing cell counts, and being able to query for samples without the need to explicitly remove cell counts from the query. An example of that being part 4 of the data analysis, where we want to check for subjects with melanoma, with miraclib treatment, a PBMC sample type, and 0 days since treatment. Keeping the cell counts separate for everything else also helps with doing analysis. You can easily just grab the cell counts to do analytics with, separate from all the other data. If you find a set of cell counts that is statistically significant, you can then join that row to the other tables to get more info on those specific cell counts. The usage of foreign keys also enforces referential integrity, acting as a guard against inputting data into those tables without a corresponding value in the other.

---
## Code Structure

The project is broken into 3 files:
 - load_data.py
 - data_analysis.py
 - gui.py

I chose this structure to keep each part of the pipeline separate from each other and easy to know where certain functionalities are. For this particular project, there aren't too many different functions to have to search for, but in the future if the project were to scale up, you would have a better idea of where to find certain parts of the program. The data going into the database is wrong? Go to load_data.py to find the actual database creation and how we are populating it. You want to add more analysis? Add it to the data_analysis.py file. You need to see why a certain GUI element isn't loading correctly? Go to gui.py. The developer spends less time searching through the project for where things are, and more time being productive. As the project grew, you could even break it out more. You could have more files for data analysis, maybe a file for each type of test you are running. If the database schema was more complicated and required many more tables being created, you could break each of those into their own function and have a file specifically for creating the database, then another file for the process of populating that database. Although it could grow further, for this projects specifications, this structure seemed like enough.

For the output from the data analysis, I chose to put all the results into a new .db file in the project. I chose this to stay consistent with how the rest of the project works. The load_data.py file uses the sqlite3 Python library to create a database, so I figured I'd keep with that theme for the output. Then when the GUI loads up, it can just access the tables in there to see what data to display.