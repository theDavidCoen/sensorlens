import re,json,subprocess,os
SRC={ # brand: (file, mode, source, licence)
 "Fujifilm":("Fujifilm_logo.svg","mono-keepred"),
 "Hasselblad":("Hasselblad_logo.svg","mono"),
 "OM System":("OMDS.svg","mono"),
 "Olympus":("Olympus_Corporation_logo.svg","mono"),
 "Panasonic":("Panasonic_logo_Blue_.svg","mono"),
 "Lumix":("Lumix_logo.svg","mono"),
 "Sony":("Sony_logo.svg","mono"),
 "Canon":("Canon_wordmark.svg","color"),
 "Nikon":("Nikon_Logo.svg","color"),
 "Sigma":("Sigma_Logo.svg","mono"),
 "Tamron":("Tamron_Logo_2019.svg","mono"),
 "Leica":("Leica_Camera.svg","color"),
 "Zeiss":("Zeiss_logo.svg","color"),
 "Pentax":("Pentax_Logo.svg","color"),
 "Tokina":("Tokina_Logo.svg","mono"),
 "Laowa":("Laowa_logo.svg","mono"),
 "Ricoh":("Ricoh_logo_2012.svg","mono"),
 "Mamiya":("Mamiya_logo.svg","color"),
 "Voigtländer":("voigt.svg","mono"),
 "Samyang":("samyang_traced.svg","mono"),
 "Viltrox":("viltrox_traced.svg","mono"),
 "7Artisans":("7artisans_traced.svg","mono"),
 "M43":("Micro_FourThirds_logo_2018.svg","mono"),
}
os.makedirs("min",exist_ok=True)
out={}
WHITE=r"(?:#fff(?:fff)?|white|rgb\(255,\s*255,\s*255\))"
for b,(f,mode) in SRC.items():
    subprocess.run(["/tmp/venv/bin/scour","-i",f,"-o","min/"+f,"--enable-viewboxing","--enable-id-stripping","--shorten-ids","--remove-metadata","--remove-descriptive-elements","--strip-xml-prolog","--no-line-breaks","--set-precision=4","--create-groups","--strip-xml-space","--quiet"],check=True)
    s=open("min/"+f).read()
    s=re.sub(r'<\?xml[^>]*>|<!--.*?-->|<!DOCTYPE[^>]*>','',s,flags=re.S)
    m=re.search(r'<svg\b[^>]*>',s); root=re.sub(r'\s(width|height)="[^"]*"','',m.group(0)); s=s[:m.start()]+root+s[m.end():]
    s=re.sub(r'<svg\b',"<svg",s,1)
    if mode.startswith("mono"):
        def rep(m):
            c=m.group(2)
            if re.fullmatch(r"none|transparent",c,re.I): return m.group(0)
            if re.fullmatch(WHITE,c,re.I): return m.group(1)+"var(--logo-knock)"
            if mode=="mono-keepred" and re.match(r"#ed1a3a",c,re.I): return m.group(0)
            return m.group(1)+"currentColor"
        s=re.sub(r'((?:fill|stroke)\s*[:=]\s*"?)\s*(#[0-9a-fA-F]{3,8}|rgb\([^)]*\)|[a-zA-Z]+)',rep,s)
        m=re.search(r'<svg\b[^>]*>',s); root=re.sub(r'\sfill="[^"]*"','',m.group(0)).replace('<svg','<svg fill="currentColor"',1); s=s[:m.start()]+root+s[m.end():]
    pre=re.sub(r"[^a-z0-9]","",b.lower())[:6]
    s=re.sub(r'\bid="([^"]+)"',lambda m:'id="'+pre+'-'+m.group(1)+'"',s)
    s=re.sub(r'url\(#([^)]+)\)',lambda m:'url(#'+pre+'-'+m.group(1)+')',s)
    s=re.sub(r'(xlink:)?href="#([^"]+)"',lambda m:(m.group(1) or '')+'href="#'+pre+'-'+m.group(2)+'"',s)
    s=s.replace('<svg ','<svg aria-hidden="true" ',1)
    out[b]={"svg":s,"mode":mode}
    print(b,mode,len(s))
json.dump(out,open("logos.json","w"),ensure_ascii=False)
html='<html><body style="margin:0;display:grid;grid-template-columns:1fr 1fr">'
for bg,fg in [("#fff","#0b0b0f"),("#16161c","#f4f4f6")]:
    html+=f'<div style="background:{bg};color:{fg};padding:10px;--logo-knock:{bg}">'+"".join(f'<div style="display:flex;align-items:center;gap:10px;height:34px;font:12px sans-serif"><span style="width:80px">{b}</span><span style="height:22px;display:inline-flex">{v["svg"].replace("<svg","<svg style=\'height:22px;width:auto;max-width:140px\'",1)}</span></div>' for b,v in out.items())+'</div>'
open("sheet.html","w").write(html+"</body></html>")
