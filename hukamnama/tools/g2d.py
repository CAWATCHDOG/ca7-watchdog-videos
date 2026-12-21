def gur2dev(s):
    out=[]; addak=False
    for ch in s:
        o=ord(ch)
        if ch=='ੱ': addak=True; continue
        if ch=='ੰ': out.append('ं'); continue
        if 0x0A00<=o<=0x0A7F:
            d=chr(o-0x100)
            if addak and 0x0A15<=o<=0x0A5E:
                u={'ख':'क','घ':'ग','छ':'च','झ':'ज','ठ':'ट','ढ':'ड','थ':'त','ध':'द','फ':'प','भ':'ब'}.get(d,d)
                out.append(u+'्'); addak=False
            out.append(d)
        else: out.append(ch)
    r=''.join(out)
    for a,b in [('स़','श'),('ज़','\u095B'),('ख़','\u0959'),('ग़','\u095A'),('फ़','\u095E'),('ल़','ळ')]:
        r=r.replace(a,b)
    return r.replace('—',',').replace('।','.')
