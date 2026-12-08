# Quick accuracy check for the ChatUap engine. Run from the backend folder:  python evaluate.py
import random, json, collections
import numpy as np
from chat.engine import Engine, normalize

random.seed(7)
e = Engine()
ents = e.entries
# all valid answers per normalized question text (a question can appear with 2 answers in the sheet)
valid = collections.defaultdict(set)
for x in ents:
    for l in ("en","bn","bl"):
        if x[l]: valid[normalize(x[l])].add(x["answer"])

def typo(s):
    s = list(s)
    for _ in range(max(1, len(s)//15)):
        i = random.randrange(len(s)); op = random.choice("dst")
        if op=="d" and len(s)>3: s.pop(i)
        elif op=="s" and i<len(s)-1: s[i],s[i+1]=s[i+1],s[i]
        else: s.insert(i, random.choice("aeiou"))
    return "".join(s)
def dropwords(s):
    w = s.split()
    if len(w) > 4:
        w.pop(random.randrange(len(w)))
    return " ".join(w)

sample = random.sample(ents, 600)
tests = []
for x in sample:
    for l in ("en","bl","bn"):
        if not x[l]: continue
        q = x[l]
        tests.append(("exact", l, q, valid[normalize(q)]))
        tests.append(("typo", l, typo(q), valid[normalize(q)]))
        tests.append(("dropword", l, dropwords(q), valid[normalize(q)]))

# unrelated questions -> must be "not found"
ood = """who is the prime minister of Japan
what is the weather today in Dhaka
tell me a joke
how do I cook biryani
what is the capital of France
who won the world cup 2022
write a python function to reverse a string
what is the price of bitcoin
how to lose weight fast
translate hello to spanish
kal ki khela ase
amar jonno ekta gan gao
what is quantum computing
best smartphone to buy in 2026
Dhaka theke Cox's Bazar koto dur
আজকের আবহাওয়া কেমন
বাংলাদেশের রাজধানী কোথায়
who is the CEO of Google
how tall is Mount Everest
what is 25 times 17
hello
hi how are you
what is your name
CSE999 e pass mark koto
what are the prerequisites for XYZ123
how do I fix a flat tyre
recommend a good movie
who invented the telephone
what is the speed of light
how to apply for a US visa""".split("\n")

res = collections.defaultdict(list)
for kind, l, q, gold in tests:
    r = e.ask(q)
    res[kind].append((r["found"], r["score"], r["found"] and r["answer"] in gold))
print("tests:", {k: len(v) for k,v in res.items()})
for k,v in res.items():
    f = np.mean([a for a,_,_ in v]); c = np.mean([c for _,_,c in v])
    print(f"{k:9s} answered={f:.3f}  correct(of all)={c:.3f}  correct(of answered)={c/f if f else 0:.3f}")
oo = [(q, e.ask(q)) for q in ood]
print("\nOOD wrongly answered:")
bad=0
for q,r in oo:
    if r["found"]: bad+=1; print("  ", r["score"], q, "=>", r["answer"][:60])
print(f"OOD correctly 'not found': {len(oo)-bad}/{len(oo)}")
print("OOD score max:", max(r['score'] for _,r in oo), " top3:", sorted([(r['score'],q) for q,r in oo], reverse=True)[:5])
allv = np.array([s for k in ("typo","dropword") for _,s,_ in res[k]])
print("typo/dropword score pctl 1,5,10,25:", np.percentile(allv,[1,5,10,25]).round(3))
