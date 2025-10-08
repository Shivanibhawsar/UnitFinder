import ast
import os
import pandas as pd
from config_map import key_mapping
from constants import DATA_REPO
from controllers.PlanDBController import PlanDBController
from entities.PlanRepository import PlanRepository

def insert_data_into_DB(start_plan_id, end_plan_id, vector_data_path: str):
    merged_data = []

    for plan_id in range(start_plan_id, end_plan_id + 1):
        folder_name = f"Plan{plan_id}"
        file_path = os.path.join(DATA_REPO, folder_name, "Data.xlsx")

        if os.path.exists(file_path):
            try:
                df = pd.read_excel(file_path)
                merged_data.append(df)
            except Exception as e:
                print(f"❌ Error reading {file_path}: {e}")
        else:
            print(f"⚠️ File not found: {file_path}")

    # Combine all DataFrames
    if merged_data:
        result_df = pd.concat(merged_data, ignore_index=True)
        # Step 2: Read CSV and convert strings to actual lists of tuples
        df_vectors = pd.read_csv(vector_data_path)
        for col in ['OUTLINE', 'ENCLOSURE', 'DOOR']:
            df_vectors[col] = df_vectors[col].apply(ast.literal_eval)
        # Step 3: Merge on 'id'
        merged_df = pd.merge(result_df, df_vectors, on='PLAN ID', how='inner')
        merged_df.to_csv(DATA_REPO + 'data_new.csv', index=False)
        inserted_count = 0
        for _, row in merged_df.iterrows():
                row_dict = row.to_dict()
                if isinstance(row_dict["TAGS"], str):
                    row_dict["TAGS"] = ast.literal_eval(row_dict["TAGS"])

                plan_id = row_dict["PLAN ID"]
                row_dict = {key_mapping.get(k, k): v for k, v in row_dict.items()}
                planData = PlanRepository(**row_dict)

                planDbController = PlanDBController(db_name='UnitFinder', collection_name='PlanRepository')
                planDbController.update_model(planData, plan_id)
                inserted_count += 1

        print(f"✅ Successfully inserted {inserted_count} plans into MongoDB.")



def insert_data_with_Data_Vector(data_path: str, vector_data_path: str):
        df_data = pd.read_csv(data_path)
        df_vectors = pd.read_csv(vector_data_path)
        for col in ['OUTLINE', 'ENCLOSURE', 'DOOR']:
            df_vectors[col] = df_vectors[col].apply(ast.literal_eval)
        # Step 3: Merge on 'PLAN ID'
        merged_df = pd.merge(df_data, df_vectors, on='PLAN ID', how='inner')
        inserted_count = 0
        for _, row in merged_df.iterrows():
                row_dict = row.to_dict()
                if isinstance(row_dict["TAGS"], str):
                    row_dict["TAGS"] = ast.literal_eval(row_dict["TAGS"])

                plan_id = row_dict["PLAN ID"]
                row_dict = {key_mapping.get(k, k): v for k, v in row_dict.items()}
                planData = PlanRepository(**row_dict)

                planDbController = PlanDBController(db_name='UnitFinder', collection_name='PlanRepository')
                planDbController.update_model(planData, plan_id)
                inserted_count += 1

        print(f"✅ Successfully inserted {inserted_count} plans into MongoDB")

#insert_data_into_DB(1, 1409, "\\\\ny-data02\\Apps\\Computational Design\\10_HA_CMPT_ML\\01_UNIT FINDER\\Vector Data Repository.csv")
#insert_data_with_Data_Vector("\\\\ny-data02\\Apps\\Computational Design\\10_HA_CMPT_ML\\01_UNIT FINDER\\data_new.csv", "\\\\ny-data02\\Apps\\Computational Design\\10_HA_CMPT_ML\\01_UNIT FINDER\\Vector Data Repository.csv")
'''
import os
import shutil

# Define the base source and destination directories
source_base = 'P://Computational Design//10_HA_CMPT_ML//01_UNIT FINDER//01_MASTER LIBRARY_v2'  # Replace with the path where PLAN1351 to PLAN1409 are
destination = 'P://Computational Design//10_HA_CMPT_ML//01_UNIT FINDER//TEST1673'  # Replace with your desired destination path

# Make sure destination exists
os.makedirs(destination, exist_ok=True)

# Loop through folder names PLAN1351 to PLAN1409
for i in range(1351, 1410):
    folder_name = f'PLAN{i}'
    source_path = os.path.join(source_base, folder_name, 'PLAN.png')
    dest_filename = f'{folder_name}.png'
    dest_path = os.path.join(destination, dest_filename)

    # Check if the source PLAN.png exists
    if os.path.exists(source_path):
        shutil.copy(source_path, dest_path)
        print(f'Copied {source_path} to {dest_path}')
    else:
        print(f'File not found: {source_path}')
'''
