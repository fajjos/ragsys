import streamlit as st
import pandas as pd
import report as report
import matplotlib.pyplot as plt
 
import requests
import json
import pandas as pd
import streamlit as st
import plotly.express as px

import APIData as api

chat= st.chat_input("say something")
if chat:
    if "table" in chat:
        st.write("Here are the table information")
        data = api.apiCall()
        df = pd.json_normalize(data, "fieldDetails")
        result_df = report.table(df)
        non_leaf_criteria = result_df["Country"].isna()
        leaf = result_df[~non_leaf_criteria]
        leaf
    if "pie" in chat:
        st.write("Here are the PieChart")
        #data = api.apiCall()
        #df = pd.json_normalize(data, "fieldDetails")
        result_df = report.pie()
        st.plotly_chart(result_df, use_container_width=True)
       
    else:
        st.write(chat)






# Criteria to identify non-leaf rows (rows with missing or NaN values in the "Value" column)

# Filter the DataFrame to keep only leaf rows

   

