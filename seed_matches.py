"""Writes the initial matches.json (R1 draw from alexandrapalace.com, results as of 13 Dec 2026)."""
import json

# (date, session, [(p1, p2, score or None, seed1, seed2)])
R1 = [
 ("2026-12-11","E",[("Joe Cullen","Tommy Morris","3:1",32,None),("Max Hopp","Greg Ritchie","3:2",None,None),("Luke Littler","Christian Kist","3:0",1,None),("Jeffrey de Graaf","David Fidler","3:0",None,None)]),
 ("2026-12-12","A",[("Scott Williams","Jeffrey de Zwaan","3:0",None,None),("Cameron Menzies","Jack Drayton","0:3",25,None),("Callan Rydz","Kaya Baysal","3:0",None,None),("Wessel Nijman","Jamai van den Herik","3:2",11,None)]),
 ("2026-12-12","E",[("Maik Kuivenhoven","Adam Sevada","2:3",None,None),("Niels Zonneveld","Gary Mawson","3:0",26,None),("James Wade","Beau Greaves","0:3",8,None),("Gabriel Clemens","Mal Cuming","3:2",None,None)]),
 ("2026-12-13","A",[("Ian White","Kam Cheng","3:0",None,None),("Connor Scutt","Carl Wilson","3:1",None,None),("Andrew Gilding","Lok Yin Lee","3:0",28,None),("Chris Dobey","Cor Dekker","2:3",16,None)]),
 ("2026-12-13","E",[("Madars Razma","Paolo Nebrida","1:3",None,None),("Lukas Wenig","Vicky Pruim","3:0",None,None),("Gian van Veen","Fred Krueger","3:0",2,None),("Gary Anderson","Jurjen van der Velde","3:0",18,None)]),
 ("2026-12-14","E",[("Kim Huybrechts","Haruki Muramatsu",None,None,None),("Rob Cross","Derek Coulson",None,24,None),("Ross Smith","Rusty-Jake Rodriguez",None,7,None),("Michael Smith","Brody Klinge",None,None,None)]),
 ("2026-12-15","A",[("Justin Hood","Daniel Larsson",None,None,None),("Daryl Gurney","Andras Borbely",None,31,None),("Alan Soutar","Alexander Merkx",None,None,None),("Ryan Searle","Tom Sykes",None,14,None)]),
 ("2026-12-15","E",[("Cristo Reyes","Archie Self",None,None,None),("James Hurrell","Charlie Manby",None,None,None),("Jonny Clayton","Joe Hunt",None,5,None),("Damon Heta","Anton Ostlund",None,22,None)]),
 ("2026-12-16","A",[("Sebastian Bialecki","Christian Perez",None,None,None),("Rob Owen","David Cameron",None,None,None),("Kevin Doets","Dawid Herberg",None,17,None),("Josh Rock","Adam Gawlas",None,13,None)]),
 ("2026-12-16","E",[("Karel Sedlacek","David Munyua",None,None,None),("Raymond van Barneveld","Gemma Hayter",None,None,None),("Luke Humphries","Owen Bates",None,4,None),("Niko Springer","Tom Bissell",None,30,None)]),
 ("2026-12-17","A",[("Mensur Suljovic","Stef Kosters",None,None,None),("Ritchie Edhouse","Darius Labanauskas",None,None,None),("Dirk van Duijvenbode","Rudie van Staden",None,23,None),("Stephen Bunting","Motomu Sakai",None,10,None)]),
 ("2026-12-17","E",[("Bradley Brooks","Paul Krohne",None,None,None),("Jermaine Wattimena","Jesus Salate",None,20,None),("Gerwyn Price","Raymond Smith",None,3,None),("Ricky Evans","Darryl Pilgrim",None,None,None)]),
 ("2026-12-18","A",[("Brendan Dolan","Ryuta Arihara",None,None,None),("Ryan Joyce","Leon Weber",None,27,None),("Peter Wright","Henry Coates",None,None,None),("Martin Schindler","Mario Vandenbogaerde",None,12,None)]),
 ("2026-12-18","E",[("Mickey Mansell","Cam Crabtree",None,None,None),("Keane Barry","Fallon Sherrock",None,None,None),("Michael van Gerwen","Jose Marques",None,6,None),("William O'Connor","Lihao Wen",None,29,None)]),
 ("2026-12-19","A",[("Richard Veenstra","Man Lok Leung",None,None,None),("Dave Chisnall","Lisa Ashton",None,None,None),("Krzysztof Ratajski","Jim Long",None,21,None),("Danny Noppert","Brayden Hall",None,15,None)]),
 ("2026-12-19","E",[("Mike De Decker","Nitin Kumar",None,None,None),("Ricardo Pietreczko","Daniel Klose",None,None,None),("Nathan Aspinall","Jimmy van Schie",None,9,None),("Luke Woodhouse","Ben Robb",None,19,None)]),
]

out = []
for date, sess, ms in R1:
    for i, (p1, p2, sc, s1, s2) in enumerate(ms):
        out.append({"round": "R1", "date": date, "sess": sess, "order": i,
                    "p1": p1, "p2": p2, "score": sc, "seed1": s1, "seed2": s2})
assert len(out) == 64
json.dump({"updated": "2026-12-13", "matches": out}, open("matches.json", "w"), indent=1, ensure_ascii=False)
print(len(out), "matches written")
