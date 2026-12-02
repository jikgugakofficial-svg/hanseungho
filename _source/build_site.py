#!/usr/bin/env python3
"""Build a standalone static website from the Design-canvas source (Main.dc.html).
Usage: python3 build_site.py <Main.dc.html> <out_dir> [site_url]
The page's own script runs unchanged on top of a ~40-line stand-in for the canvas runtime."""
import re,sys,os,json,shutil,glob,html
SP=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src,out=sys.argv[1],sys.argv[2]
site_url=(sys.argv[3].rstrip('/')+'/') if len(sys.argv)>3 else ''
s=open(src,encoding='utf-8').read()
css=s[s.index('<style>')+7:s.index('</style>')]
body=s[s.index('</helmet>')+9:s.index('</x-dc>')].strip()
scr=s[s.index('<script type="text/x-dc"'):]
scr=scr[scr.index('>')+1:scr.index('</script>')].strip()

# ---- assets
bm=json.load(open(os.path.join(SP,'blob_map.json')))
bm['8583d75992bda193d8125f646f7bd3b7']=os.path.join(SP,'webvid2/39.mp4')
adir=os.path.join(SP,'artifact-files/89058f99-bd54-49ed-a68c-dc4718dfe6ac')
os.makedirs(os.path.join(out,'assets'),exist_ok=True)
names={}
def asset(bid):
    if bid in names: return names[bid]
    p=bm.get(bid)
    if not p or not os.path.exists(p):
        g=glob.glob(os.path.join(adir,bid+'.*'))
        assert g,('missing asset',bid); p=g[0]
    ext=os.path.splitext(p)[1].lower()
    n='assets/'+bid[:12]+ext
    dst=os.path.join(out,n)
    if not os.path.exists(dst) or os.path.getsize(dst)!=os.path.getsize(p): shutil.copy(p,dst)
    names[bid]=n; return n
fix=lambda t:re.sub(r'/_blob/([0-9a-f]{32})',lambda m:asset(m.group(1)),t)
css=fix(css); body=fix(body)

# ---- template -> plain HTML with binding markers
for a,b in (('autoPlay','autoplay'),('playsInline','playsinline'),('loop','loop'),('muted','muted'),('controls','controls')):
    body=re.sub(r'\b%s="\{\{ yes \}\}"'%a,b,body)
body=re.sub(r'\bonClick="\{\{ (\w+) \}\}"',r'data-on-click="\1"',body)
body=re.sub(r'\bref="\{\{ (\w+) \}\}"',r'data-ref="\1"',body)
body=re.sub(r'\b([\w-]+)="\{\{ (\w+) \}\}"',r'\1="" data-ba="\1:\2"',body)
body=re.sub(r'\{\{ (\w+) \}\}',r'<span data-b="\1"></span>',body)
assert '{{' not in body, re.findall(r'.{40}\{\{.{40}',body)[:3]

runtime='''
(function(){
"use strict";
var render=function(){};
class DCLogic{constructor(){this.state={};this.props={};}
setState(p){Object.assign(this.state,typeof p==="function"?p(this.state):p);render();}}
%s
var C=new Component();
var q=function(sel){return Array.prototype.slice.call(document.querySelectorAll(sel));};
var texts=q("[data-b]"),attrs=q("[data-ba]");
render=function(){
var v=C.renderVals();
texts.forEach(function(n){var t=String(v[n.getAttribute("data-b")]);if(n.textContent!==t)n.textContent=t;});
attrs.forEach(function(n){var p=n.getAttribute("data-ba").split(":");var t=String(v[p[1]]);if(n.getAttribute(p[0])!==t)n.setAttribute(p[0],t);});
};
render();
var v0=C.renderVals();
q("[data-ref]").forEach(function(el){var f=v0[el.getAttribute("data-ref")];if(f)f(el);});
q("[data-on-click]").forEach(function(el){var k=el.getAttribute("data-on-click");el.addEventListener("click",function(e){var f=C.renderVals()[k];if(f)f(e);});});
C.componentDidMount();
})();
''' % scr

desc='기획, 촬영, 편집, AI 생성. 영상 한 편의 모든 과정을 혼자 하는 AI 아티스트 한승호의 포트폴리오입니다.'
og=''
if site_url and os.path.exists(os.path.join(out,'og.jpg')):
    og='<meta property="og:image" content="%sog.jpg">\n<meta property="og:url" content="%s">\n<meta name="twitter:card" content="summary_large_image">\n'%(site_url,site_url)
icon="data:image/svg+xml,"+"%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%2322E584'/%3E%3Cpath d='M20 22l10 10-10 10M34 42h12' fill='none' stroke='%230A0A0A' stroke-width='6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E"
page='''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>한승호 포트폴리오 | AI 아티스트</title>
<meta name="description" content="%s">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#000000">
<meta property="og:type" content="website">
<meta property="og:title" content="한승호 포트폴리오 | AI 아티스트">
<meta property="og:description" content="%s">
%s<link rel="icon" href="%s">
<style>
html{background:#000000;color-scheme:dark;-webkit-text-size-adjust:100%%}
%s
</style>
</head>
<body>
%s
<script>%s</script>
</body>
</html>
''' % (desc,desc,og,icon,css,body,runtime)
open(os.path.join(out,'index.html'),'w',encoding='utf-8').write(page)
open(os.path.join(out,'.nojekyll'),'w').write('')
# drop assets no longer referenced
used=set(names.values())
for f in glob.glob(os.path.join(out,'assets/*')):
    if 'assets/'+os.path.basename(f) not in used: os.remove(f)
tot=sum(os.path.getsize(f) for f in glob.glob(os.path.join(out,'assets/*')))
print('built',out,'| assets',len(used),'| %.1f MB'%(tot/1e6),'| index %.0f KB'%(len(page.encode())/1e3),'| biggest %.1f MB'%(max(os.path.getsize(f) for f in glob.glob(os.path.join(out,'assets/*')))/1e6))
