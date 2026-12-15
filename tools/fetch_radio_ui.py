#!/usr/bin/env python3
"""Install published browser engine into site if built; fallback UI remains available."""
import pathlib,sys,urllib.request,tarfile,io,hashlib
out=pathlib.Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
base="https://github.com/VK2Fox/FrankenFox/releases/download/"
try:
 # Match the latest published multimode version from the already verified catalogue.
 import json,re
 cat=json.loads((out.parent/"engine/firmware/releases.json").read_text())
 row=next(r for r in cat["releases"] if r["installable"])
 tag=row["tag"];m=re.fullmatch(r"v0\.0\.(\d+)-alpha",tag)
 if tag in ("v1.2.1","v1.3","v1.4"):url=base+tag+"/dm32-vk-ui-"+tag+".tar.gz"
 elif m and int(m[1])>=7:url=base+tag+"/dm32-vk-ui-v"+m[1]+".tar.gz"
 else:raise ValueError("No matching multimode simulator")
 with urllib.request.urlopen(url,timeout=60) as r:data=r.read(25*1024*1024+1)
 if len(data)>25*1024*1024:raise ValueError("oversized browser package")
 with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as t:
  expected={"radio-ui.mjs","radio-ui.wasm","LICENSE.txt","DONOR-GPL-3.0.txt","release.json","SHA256SUMS.txt"}
  if set(t.getnames())!=expected:raise ValueError("Unexpected archive entries")
  files={}
  for n in expected:
   m=t.getmember(n)
   if not m.isfile() or m.size>25*1024*1024:raise ValueError("Invalid asset")
   files[n]=t.extractfile(m).read()
  sums=dict((name,digest) for digest,name in (l.split() for l in files["SHA256SUMS.txt"].decode().splitlines()))
  for n in expected-{"SHA256SUMS.txt"}:
   if hashlib.sha256(files[n]).hexdigest()!=sums.get(n):raise ValueError("Digest mismatch")
  info=json.loads(files["release.json"])
  if info["version"]!=tag or info["source_commit"]!=row["source_commit"]:raise ValueError("Simulator/firmware mismatch")
  for n,d in files.items():(out/n).write_bytes(d)
 print("Published browser UI installed")
except Exception as e:print("Native UI browser engine not available; no substitute simulator will be shown:",e)
