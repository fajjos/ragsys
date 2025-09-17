import requests
import json

def apiCall():
    token= 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJwbHV0b0B0ZXN0LmNvbSIsImlzcyI6Imh0dHA6Ly9sb2NhbGhvc3Q6ODA4MC9hcGkvdjEvdGFza21hbmFnZW1lbnQvZGF0YS91c2VyL2F1dGhlbnRpY2F0ZSIsImV4cCI6NDAyNzY2Mzk1NCwiaWF0IjoxNjk0ODYzOTU0fQ.oheqAdaA_pjb5trplodJ32yaQ14FmyMERoZdLe7ug30'
    token = "Bearer " + str(token)
    headers = {"Authorization": token, "Accept": "application/json"}
    data = {}
    data['gid'] = '45678'
    data['projectType'] = 'dashboard'
    data['stageId'] = 1
    URL = "http://devtask-env.eba-fh65mbxh.us-east-1.elasticbeanstalk.com/api/v1/taskmanagement/data/project/details"
    resp = requests.post(URL, headers = headers, json=data)
    data = resp.json()
    return data