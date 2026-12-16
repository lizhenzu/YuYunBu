import re,html,json,time,urllib.request,urllib.parse,http.cookiejar
BASE="https://bit2001-001-site3.atempurl.com"
cj=http.cookiejar.CookieJar()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
def _get(url):
    r=op.open(url,timeout=40); return r.read().decode('utf-8','replace')
def edit_form(md):
    s=_get(f"{BASE}/Prayer365/Edit?md={md}")
    i=s.index('<form method="post"'); f=s[i:s.index('</form>',i)]
    tok=re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"',f).group(1)
    g=lambda n:(lambda m:html.unescape(m.group(1)) if m else '')(re.search(r'name="%s"[^>]*value="([^"]*)"'%n,f))
    t=lambda n:(lambda m:html.unescape(m.group(1)) if m else '')(re.search(r'<textarea[^>]*name="%s"[^>]*>(.*?)</textarea>'%n,f,re.S))
    chk=re.search(r'<input[^>]*name="isReviewed"[^>]*>',f)
    reviewed=bool(chk and 'checked' in chk.group(0))
    return dict(md=md,title=g('title'),verseRef=g('verseRef'),verseText=t('verseText'),body=t('body'),isReviewed=reviewed,token=tok,hasForm=True)
def save(md,title,verseRef,verseText,body,isReviewed):
    cur=edit_form(md)   # fresh token + cookie
    data={'__RequestVerificationToken':cur['token'],'md':md,'title':title,'verseRef':verseRef,'verseText':verseText,'body':body}
    if isReviewed: data['isReviewed']='true'
    # ASP.NET checkbox helper sends hidden false too; plain value is enough
    req=urllib.request.Request(f"{BASE}/Prayer365/Edit",data=urllib.parse.urlencode(data).encode(),method='POST')
    try:
        r=op.open(req,timeout=40); return r.status,r.geturl()
    except urllib.error.HTTPError as e: return e.code,str(e)
