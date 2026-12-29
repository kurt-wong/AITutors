import json, time, urllib.request, websocket, sys
ROOT='http://127.0.0.1:9223'
# create page target
req=urllib.request.Request(ROOT+'/json/new?http://192.168.0.88:8668/login', method='PUT')
page=json.load(urllib.request.urlopen(req))
ws=websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20)
seq=0
def send(method, params=None):
    global seq
    seq+=1
    ws.send(json.dumps({'id':seq,'method':method,'params':params or {}}))
    while True:
        msg=json.loads(ws.recv())
        if msg.get('id')==seq:
            return msg
for m in ('Page.enable','Runtime.enable','Log.enable','Network.enable'):
    send(m)
# wait initial load
time.sleep(2)
# login via fetch in page context
expr="""fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:'Jojo',password:'JojoLocal2026!'})}).then(async r=>({status:r.status,text:await r.text()}))"""
res=send('Runtime.evaluate',{'expression':expr,'awaitPromise':True,'returnByValue':True})
print('LOGIN', res.get('result',{}).get('result',{}).get('value'))
# navigate chat
send('Page.navigate',{'url':'http://192.168.0.88:8668/chat'})
end=time.time()+20
events=[]
while time.time()<end:
    try:
        msg=json.loads(ws.recv())
    except Exception:
        break
    method=msg.get('method','')
    if method in ('Runtime.consoleAPICalled','Runtime.exceptionThrown','Log.entryAdded','Network.loadingFailed','Network.responseReceived'):
        events.append(msg)
    if method=='Page.loadEventFired':
        pass
# dump important events
for e in events:
    m=e.get('method'); p=e.get('params',{})
    if m=='Runtime.consoleAPICalled':
        args=[a.get('value') or a.get('description') for a in p.get('args',[])]
        print('CONSOLE',p.get('type'),args)
    elif m=='Runtime.exceptionThrown':
        print('EXCEPTION',json.dumps(p.get('exceptionDetails',{}),ensure_ascii=False)[:2000])
    elif m=='Log.entryAdded':
        print('LOG',p.get('entry',{}).get('level'),p.get('entry',{}).get('text'))
    elif m=='Network.loadingFailed':
        print('FAILED',p.get('errorText'),p.get('type'),p.get('blockedReason'))
    elif m=='Network.responseReceived':
        r=p.get('response',{}); status=r.get('status',0)
        if status>=400: print('HTTP',status,r.get('url'))
print('URL',send('Runtime.evaluate',{'expression':'location.href','returnByValue':True}).get('result',{}).get('result',{}).get('value'))
print('BODY',send('Runtime.evaluate',{'expression':'document.body.innerText.slice(0,1000)','returnByValue':True}).get('result',{}).get('result',{}).get('value'))
ws.close()
