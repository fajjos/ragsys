import requests
import json
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import plotly.figure_factory as ff

#dataFrame = pd.DataFrame({
 #  "Car": ['BMW', 'Lexus', 'Tesla', 'Mustang', 'Mercedes', 'Jaguar'],"Reg_Price": [7000, 1500, 5000, 8000, 9000, 6000]
#})

# plot a Pie Chart for Registration Price column with label Car column
#plt.pie(dataFrame["Reg_Price"], labels = dataFrame["Car"])
#return pl
def pie():
    x1 = np.random.randn(200) - 2
    x2 = np.random.randn(200)
    x3 = np.random.randn(200) + 2

# Group data together
    hist_data = [x1, x2, x3]

    group_labels = ['Group 1', 'Group 2', 'Group 3']

# Create distplot with custom bin_size
    fig = ff.create_distplot(
        hist_data, group_labels, bin_size=[.1, .25, .5])
    return fig

def pieChart():
    labels = 'Frogs', 'Hogs', 'Dogs', 'Logs'
    sizes = [15, 30, 45, 10]
    explode = (0, 0.1, 0, 0)  # only "explode" the 2nd slice (i.e. 'Hogs')

    ax1 = plt.subplots()
    ax1.pie(sizes, explode=explode, labels=labels, autopct='%1.1f%%',
        shadow=True, startangle=90)
    ax1.axis('equal')
    ax1.savefig('piechart.png', bbox_inches='tight')
    return ax1
def table(df):
    full_name_df = df[df["name"] == "Full Name"][["value"]]
    country_df = df[df["name"] == "Country"][["value"]]
    university_df = df[df["name"] == "University"][["value"]]
    phd_df = df[df["name"] == "PhD Year"][["value"]]
    ranking_df= df[df["name"]== "Ranking"][["value"]]
    institute_df= df[df["name"]== "Institution granting PhD"][["value"]]
    tag_df= df[df["name"]== "Tag"][["value"]]
    comment_df= df[df["name"]== "Comments"][["value"]]
    dueDAte_df= df[df["name"]== "Due Date"][["value"]]
    attachment_df= df[df["name"]== "Attachment"][["value"]]
    submission_df= df[df["name"]== "Submission Date"][["value"]]
    assignee_df= df[df["name"]== "Assignee"][["value"]]
    appStatus_df= df[df["name"]== "Application Status"][["value"]]
    publication_df= df[df["name"]== "Publications"][["value"]]
    currentAff_df= df[df["name"]== "Current Affiliation"][["value"]]
    reference_df= df[df["name"]== "References"][["value"]]
    phdTitle_df= df[df["name"]== "PhD Title"][["value"]]
    yearIndex_df= df[df["name"]== "Last5yearsh-index"][["value"]]
    yearCitation_df= df[df["name"]== "Last5yearsCitations"][["value"]]
    rating_df= df[df["name"]== "Rating"][["value"]]
    linkedin_df= df[df["name"]== "LinkedIn"][["value"]]
    index10_df= df[df["name"]== "i10-index"][["value"]]
    citation_df= df[df["name"]== "Citations"][["value"]]
    indexh_df= df[df["name"]== "h-index"][["value"]]
    subject_df= df[df["name"]== "Subject Area of PhD"][["value"]]
    graduate_df= df[df["name"]== "PhD(Graduated) Supervised"][["value"]]
    ongoing_df= df[df["name"]== "PhD(Ongoing) Supervised"][["value"]]
    expertise_df= df[df["name"]== "Primary Area of Expertise"][["value"]]
    index5i10_df= df[df["name"]== "Last5yearsi10-index"][["value"]]
    image_df= df[df["name"]== "Image"][["value"]]

    # Rename the columns for clarity
    full_name_df.columns = ["Full Name"]
    country_df.columns = ["Country"]
    university_df.columns =["University"]
    phd_df.columns =["PhD Year"]
    ranking_df.columns =["Ranking"]
    institute_df.columns =["Institution granting PhD"]
    tag_df.columns =["Tag"]
    comment_df.columns =["Comments"]
    dueDAte_df.columns =["Due Date"]
    attachment_df.columns =["Attachment"]
    submission_df.columns =["Submission Date"]
    assignee_df.columns =["Assignee"]
    appStatus_df.columns =["Application Status"]
    publication_df.columns =["Publications"]
    currentAff_df.columns =["Current Affiliation"]
    reference_df.columns =["References"]
    phdTitle_df.columns =["PhD Title"]
    yearIndex_df.columns =["Last5yearsh-index"]
    yearCitation_df.columns =["Last5yearsCitations"]
    rating_df.columns =["Rating"]
    linkedin_df.columns =["LinkedIn"]
    index10_df.columns =["i10-index"]
    citation_df.columns =["Citations"]
    indexh_df.columns =["h-index"]
    subject_df.columns =["Subject Area of PhD"]
    graduate_df.columns =["PhD(Graduated) Supervised"]
    ongoing_df.columns =["PhD(Ongoing) Supervised"]
    expertise_df.columns =["Primary Area of Expertise"]
    index5i10_df.columns =["Last5yearsi10-index"]
    image_df.columns =["Image"]

# Reset the index for both DataFrames
    full_name_df.reset_index(drop=True, inplace=True)
    country_df.reset_index(drop=True, inplace=True)
    university_df.reset_index(drop=True, inplace=True)
    phd_df.reset_index(drop=True, inplace=True)
    ranking_df.reset_index(drop=True, inplace=True)
    tag_df.reset_index(drop=True, inplace=True)
    institute_df.reset_index(drop=True, inplace=True)
    comment_df.reset_index(drop=True, inplace=True)
    dueDAte_df.reset_index(drop=True, inplace=True)
    attachment_df.reset_index(drop=True, inplace=True)
    submission_df.reset_index(drop=True, inplace=True)
    assignee_df.reset_index(drop=True, inplace=True)
    appStatus_df.reset_index(drop=True, inplace=True)
    publication_df.reset_index(drop=True, inplace=True)
    currentAff_df.reset_index(drop=True, inplace=True)
    reference_df.reset_index(drop=True, inplace=True)
    phdTitle_df.reset_index(drop=True, inplace=True)
    yearCitation_df.reset_index(drop=True, inplace=True)
    rating_df.reset_index(drop=True, inplace=True)
    linkedin_df.reset_index(drop=True, inplace=True)
    index10_df.reset_index(drop=True, inplace=True)
    citation_df.reset_index(drop=True, inplace=True)
    indexh_df.reset_index(drop=True, inplace=True)
    subject_df.reset_index(drop=True, inplace=True)
    graduate_df.reset_index(drop=True, inplace=True)
    ongoing_df.reset_index(drop=True, inplace=True)
    expertise_df.reset_index(drop=True, inplace=True)
    index5i10_df.reset_index(drop=True, inplace=True)
    image_df.reset_index(drop=True, inplace=True)


# Concatenate the two DataFrames horizontally (side by side)
    result_df = pd.concat([full_name_df,
    country_df,university_df,phd_df,ranking_df,
    institute_df,tag_df,comment_df,dueDAte_df,attachment_df,submission_df,
    assignee_df,appStatus_df,publication_df,currentAff_df,reference_df,
    phdTitle_df,yearIndex_df,yearCitation_df,rating_df,linkedin_df,index10_df,
    citation_df,subject_df,graduate_df,ongoing_df,index5i10_df,image_df
    ], axis=1)
    return result_df

#plt.show()





