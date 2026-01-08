import pandas as pd
import numpy as np
import mysql.connector
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

# connect data with MySQL
DB_CONFIG = dict(
    host="localhost",
    port=3307,
    user="appuser",
    password="apppass",
    database="je_audit_destination",
)

conn = mysql.connector.connect(**DB_CONFIG)

# Read data from MySQL and print it
je_data_audit = pd.read_sql("SELECT * FROM je_colum_row", conn)
conn.close()

print("Shape:", je_data_audit.shape)
print(je_data_audit.columns)
print(je_data_audit.head())

# Standarise datetime fields
je_data_audit["posting_date"] = pd.to_datetime(je_data_audit["posting_date"], utc=True, errors="coerce")
je_data_audit["created_at"] = pd.to_datetime(je_data_audit["created_at"], errors="coerce")

print(je_data_audit)

# Identify missing values
missing_summary = je_data_audit.isnull().sum()
print(missing_summary)

# Highlight missing critical fields for not delete information
je_data_audit["missing_core_data"] = (
    je_data_audit["posting_date"].isna() |
    je_data_audit["created_by"].isna() |
    je_data_audit["debit_account_number"].isna() |
    je_data_audit["credit_account_number"].isna() |
    je_data_audit["debit_amount"].isna() |
    je_data_audit["credit_amount"].isna()
).astype(int)

print(je_data_audit)

# Identify duplicates

je_data_audit["is_duplicate"] = je_data_audit.duplicated(
    subset=[
        "je_id",
        "posting_date",
        "debit_account_number",
        "credit_account_number",
        "debit_amount",
        "credit_amount"
    ],
    keep=False
)

# Report duplicates

je_data_audit["is_duplicate"] = je_data_audit["is_duplicate"].astype(int)

print(je_data_audit)

# Ensure all amounts are numeric

je_data_audit["debit_amount"] = pd.to_numeric(je_data_audit["debit_amount"], errors="coerce")
je_data_audit["credit_amount"] = pd.to_numeric(je_data_audit["credit_amount"], errors="coerce")

print(je_data_audit)

# Identify amounts with 0

je_data_audit["zero_amount_flag"] = (
    (je_data_audit["debit_amount"] == 0) |
    (je_data_audit["credit_amount"] == 0)
).astype(int)

print(je_data_audit)

# Identify negative amounts

je_data_audit["negative_amount_flag"] = (
    (je_data_audit["debit_amount"] < 0) |
    (je_data_audit["credit_amount"] < 0)
).astype(int)

print(je_data_audit)

je_data_audit.to_csv(
"je_data_audit_preprocessedML.csv",
index=False
)

# Completeness check

je_data_audit["dc_difference"] = (je_data_audit["debit_amount"] - je_data_audit["credit_amount"]).abs()

je_data_audit["incomplete_flag"] = (
    (je_data_audit["line_count"] != 2) |
    (je_data_audit["dc_difference"] > 0)
).astype(int)

print(je_data_audit)

# Create a colum with weekdays, weekends and hours for posting date

je_data_audit["day_of_week"] = je_data_audit["posting_date"].dt.weekday
je_data_audit["hour"] = je_data_audit["posting_date"].dt.hour
je_data_audit["weekend_flag"] = (je_data_audit["day_of_week"] >= 5).astype(int)

print(je_data_audit)

# Create a colum with weekdays, weekends and hours for created at

je_data_audit["created_day_of_week"] = je_data_audit["created_at"].dt.weekday
je_data_audit["created_hour"] = je_data_audit["created_at"].dt.hour
je_data_audit["created_weekend_flag"] = (je_data_audit["created_day_of_week"] >= 5).astype(int)

print(je_data_audit)

# Identify how active user are

user_counts = je_data_audit["created_by"].value_counts()
je_data_audit["user_active"] = je_data_audit["created_by"].map(user_counts)

je_data_audit["not_allowed_user_flag"] = (~je_data_audit["created_by"].isin(["angie.diaz","j.smith", "m.rodriguez", "s.williams"])).astype(int)

print(user_counts)
print(je_data_audit)

#  Transactions between £80.000 and £100.000

je_data_audit["high_value_flag"] = (
    je_data_audit["debit_amount"].between(80000, 100000) |
    je_data_audit["credit_amount"].between(80000, 100000)
).astype(int)

print(je_data_audit)
print(je_data_audit["high_value_flag"].value_counts())

# Records out of time
je_data_audit["posting_date"] = pd.to_datetime(
    je_data_audit["posting_date"], errors="coerce"
)

je_data_audit["hour"] = je_data_audit["posting_date"].dt.hour

je_data_audit["out_of_hours_flag"] = (
    (je_data_audit["hour"] >= 20) | (je_data_audit["hour"] <= 6)
).astype(int)


je_data_audit["created_out_of_hours_flag"] = (
    (je_data_audit["created_hour"] >= 20) |
    (je_data_audit["created_hour"] <= 6)
).astype(int)

print(je_data_audit["out_of_hours_flag"].value_counts())
print(je_data_audit["created_out_of_hours_flag"].value_counts())
print(je_data_audit)


# je_data_audit.to_csv(
#     "je_data_audit_preprocessed.csv",
#     index=False
# )

je_data_audit.to_csv(
"/Users/angiediaz/Desktop/Python_projects/Dissertation/Pre-processing/je_data_audit_preprocessed.csv",
index=False
)





# Machine Learning Isolation Forest

# Define anomalies / build a reason map

reason_map = {
    "missing_values": "missing_core_data",
    "duplicates": "is_duplicate",
    "zero_amount": "zero_amount_flag",
    "negative_amount": "negative_amount_flag",
    "completeness_JE": "incomplete_flag",
    "weekend_record": "weekend_flag",
    "out_of_hours_records": "out_of_hours_flag",
    "weekend_record_created_by": "created_weekend_flag",
    "out_of_hours_records_created_by": "created_out_of_hours_flag",
    "High_value_80k_100K": "high_value_flag",
    "not_allowed_user": "not_allowed_user_flag",
}

# create a new column in the dataset
je_data_audit["anomaly_reason"] = ""

# Loop create each anomaly identified and add text reason if the flag is tiggered, and create and multi-reason field
for label, col in reason_map.items():
    je_data_audit["anomaly_reason"] = np.where(
        je_data_audit[col] == 1,
        je_data_audit["anomaly_reason"] + label + "; ",
        je_data_audit["anomaly_reason"]
    )

# removes empty spaces and add ; for the end of the text
je_data_audit["anomaly_reason"] = (
    je_data_audit["anomaly_reason"]
    .str.strip()
    .str.rstrip(";")
)

je_data_audit.to_csv(
    "/Users/angiediaz/Desktop/Python_projects/Dissertation/Pre-processing/je_data_audit_anomalies.csv",
    index=False
)


# je_data_audit.to_csv(
# "je_data_audit_anomalies.csv",
# index=False
# )

# read CSV
je_anomalies = pd.read_csv("je_data_audit_anomalies.csv")

# Choose ML features (input variables), This list contains the columns the model will use to learn patterns.
features = [
    "debit_amount",
    "credit_amount",
    "dc_difference",
    "line_count",
    "hour",
    "weekend_flag",
    "out_of_hours_flag",
    "created_hour",
    "created_weekend_flag",
    "created_out_of_hours_flag",
    "user_tx_count"
]

# Build X (feature matrix), X is the input data for ML, rows = journal entries, columns = features
X = je_anomalies[features]

# StandardScaler converts each feature to roughly: mean = 0, std = 1
# This prevents large magnitude features (like amounts) dominating small ones (like hour).
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Create the Isolation Forest model, n_estimators=300: number of trees (more trees = more stable), contamination=0.07:
# expected % anomalies (7%), random_state=42: reproducible results
iso = IsolationForest(
    n_estimators=300,
    contamination=0.07,
    random_state=42
)

# Train the model, The model learns the structure of “normal” behaviour from your input feature space.
iso.fit(X_scaled)

# Create a risk score / score_samples returns higher values for normal points, lower for anomalies, add a minus sign so:
# higher ml_score = more anomalous (easier to interpret)
je_anomalies["ml_score"] = -iso.score_samples(X_scaled)

# Evaluate the model, Select top 5% most suspicious transactions
top_5pct = je_anomalies.sort_values("ml_score", ascending=False).head(
    int(0.05 * len(je_anomalies))
)

# Compute coverage and baseline, base_rate = anomaly percentage in the whole dataset,
# base_rate = anomaly percentage in the whole dataset, If coverage is much higher than base_rate, ML is effective.
coverage = top_5pct["known_anomaly"].mean()
base_rate = je_anomalies["known_anomaly"].mean()

# Print results
print("Base anomaly rate:", base_rate)
print("Top 5% anomaly rate:", coverage)





# convert reason text into a final binary flag, if anomaly_reason is not empty means there is an anomaly which is 1
# je_data_audit["known_anomaly"] = (
#     je_data_audit["anomaly_reason"] != ""
# ).astype(int)
#
# print(
#     je_data_audit[je_data_audit["known_anomaly"] == 1]
#     .head()
# )


# thresholds = [0.01, 0.03, 0.05, 0.10]
# results = []
#
# for pct in thresholds:
#     top = je_anomalies.sort_values("ml_score", ascending=False).head(
#         int(pct * len(je_anomalies))
#     )
#     results.append({
#         "Review Threshold (%)": int(pct * 100),
#         "Number of Transactions Reviewed": len(top),
#         "Anomaly Rate in Reviewed Set": round(top["known_anomaly"].mean(), 2)
#     })
#
# robustness_df = pd.DataFrame(results)
# print(robustness_df)
#
# # robustness_df.to_csv(
# # "je_robustness_df.csv",
# # index=False
# # )
#
# robustness_df.to_csv(
# "/Users/angiediaz/Desktop/Python_projects/Dissertation/Pre-processing/je_robustness_df.csv",
# index=False
# )
#
# # Data for plotting
# labels = robustness_df["Review Threshold (%)"].astype(str) + "%"
# values = robustness_df["Anomaly Rate in Reviewed Set"]
#
# baseline = base_rate  # from earlier calculation
#
# # Create bar chart
# plt.figure(figsize=(8, 5))
# plt.bar(labels, values)
# plt.axhline(
#     y=baseline,
#     linestyle="--",
#     linewidth=2,
#     label="Baseline Anomaly Rate"
# )
#
# # Formatting
# plt.title("Anomaly Concentration Across Review Thresholds")
# plt.xlabel("Review Threshold")
# plt.ylabel("Anomaly Rate")
# plt.ylim(0, 1.05)
# plt.legend()
# plt.grid(axis="y", alpha=0.3)
#
# for i, v in enumerate(values):
#     plt.text(i, v + 0.02, f"{v:.2f}", ha="center")
#
# plt.tight_layout()
# plt.show()


