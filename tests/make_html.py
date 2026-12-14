"""Turns tests/darts1_sample.txt into HTML shaped like the darts1.de page (header, round link, table)."""
import datetime as dt, sys
DAYS=["Montag","Dienstag","Mittwoch","Donnerstag","Freitag","Samstag","Sonntag"]
MON={1:"Januar",12:"Dezember"}
out=["<html><body><h1>Darts-WM 2027 Startzeiten</h1><p>intro 11. Dezember 2026 bis 3. Januar 2027</p>"]
rows=[];hdr=None
def flush():
    if hdr is None: return
    out.append(hdr)
    out.append("<table><thead><tr><th>"+rows[0][0]+"</th><th>"+rows[0][1]+"</th><th>"+rows[0][2]+"</th></tr></thead><tbody>")
    first=True
    for r in rows:
        if first: first=False; out.append("<tr><td></td><td></td><td></td></tr>"); continue
        out.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>"%tuple(r))
        out.append("<tr><td></td><td></td><td></td></tr>")
    out.append("</tbody></table>")
for line in open("tests/darts1_sample.txt",encoding="utf-8"):
    line=line.rstrip("\n")
    if line.startswith("## "):
        flush(); rows=[]
        meta,rnd=line[3:].split(" | ")
        d,t=meta.split(); dd=dt.date.fromisoformat(d); h,m=t.split(":")
        tt=f"{int(h)} Uhr" if m=="00" else f"{int(h)}:{m} Uhr"
        hdr=f'<p><strong>{DAYS[dd.weekday()]}, {dd.day}. {MON[dd.month]} {dd.year}, {tt}</strong><br><a href="#r">{rnd}</a></p>'
    else:
        a,b,c=line.split("|")
        if ":" in b and len(b.split(":")[1])==2 and int(b.split(":")[0])>7 or (":" in b and len(b.split(":")[1])==2):
            b=b+"<br>Uhr"
        rows.append([a,b,c])
flush()
# distractor tables after the final, like the real page (prize money, TV times, 9-darters)
out.append("<h2>Preisgeld</h2><table><tr><td>Sieger</td><td>1.000.000 £</td></tr></table>")
out.append("<h2>TV</h2><table><tr><td>FR</td><td>11.12.2026</td><td>20:00-24:00</td><td>1. Runde</td></tr></table>")
out.append("<h2>9-Darter</h2><table><tr><td>2009</td><td>R.v.Barneveld v J.Klaasen</td><td>Viertelfinale</td></tr></table></body></html>")
open("tests/darts1_sample.html","w",encoding="utf-8").write("\n".join(out))
print("html written")
