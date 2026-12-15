import json,sys
d=json.load(open('verify/js.json')); us=json.load(open('verify/urls.json'))
tab=int(sys.argv[1]); idx=[int(x) for x in sys.argv[2:]]
acts=[]
for i in idx:
    acts.append({"name":"navigate","input":{"url":us[i],"tabId":tab}})
    acts.append({"name":"javascript_tool","input":{"action":"javascript_exec","tabId":tab,"text":""+d[us[i]]}})
print(json.dumps(acts,ensure_ascii=False))
