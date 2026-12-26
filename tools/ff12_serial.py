#!/usr/bin/env python3
"""FF12 bench utility: probe, explicit initialization, append and readback. Requires pyserial."""
import argparse,json,struct,zlib
def main():
 p=argparse.ArgumentParser();p.add_argument("port");p.add_argument("--initialize",action="store_true");p.add_argument("--import-bank");p.add_argument("--backup");p.add_argument("--acknowledge-risk",action="store_true");a=p.parse_args()
 if (a.initialize or a.import_bank) and not a.acknowledge_risk:p.error("Back up radio first; writes require --acknowledge-risk")
 rows=[]
 if a.import_bank:
  with open(a.import_bank,encoding="utf-8") as f:d=json.load(f)
  if d.get("format")!="vk2fox-expanded-contacts/1":raise ValueError("Expected exported separate talkgroup bank")
  for c in d["contacts"]:
   slot=int(c["number"]);mode={"dmr":1,"nxdn":2,"p25":3}[c["mode"]];id=int(c["id"]);name=c["name"].encode("ascii","replace")
   if not 1<=slot<=10000 or not 1<=id<=(16777214 if mode==1 else 65535) or not 1<=len(name)<=16 or any(x<32 or x>126 for x in name):raise ValueError("Invalid record")
   rows.append((slot,name.ljust(16,b"\0")+struct.pack("<IBB6x",id,mode,0)))
  if len({s for s,_ in rows})!=len(rows):raise ValueError("Duplicate slots")
 import serial
 with serial.Serial(a.port,115200,timeout=60) as port:
  def cmd(op,data=b""):
   prefix=b"D\xf4"+bytes([op]);port.write(prefix+data);port.flush();r=port.read(40)
   if len(r)!=40 or r[:3]!=prefix:raise RuntimeError("No FF12 reply")
   return r
  r=cmd(0)
  if r[3]!=1 or r[4]!=2 or r[6:8]!=b"\x27\x10":raise RuntimeError("Safe FF12/2 protocol required")
  print("FF12 detected; initialized:",bool(r[5]))
  if a.initialize or rows:
   port.write(b"C\x00");port.flush()
   if port.read(1)!=b"-":raise RuntimeError("Programming session not confirmed")
   try:
    if a.initialize and not r[5] and cmd(1,b"FF12")[3]!=1:raise RuntimeError("Native area not blank or initialization failed")
    if not cmd(0)[5]:raise RuntimeError("Bank not initialized")
    pending=[]
    for slot,raw in rows:
     addr=struct.pack(">BH",1,slot);old=cmd(4,addr)
     if old[4:7]!=addr:raise RuntimeError("Wrong slot response")
     if old[3]==1:
      if old[8:36]!=raw or struct.unpack("<I",old[36:40])[0]!=zlib.crc32(raw):raise RuntimeError("Occupied or invalid slot "+str(slot))
     elif old[3]==2:pending.append((slot,addr,raw))
     else:raise RuntimeError("Corrupt or unreadable slot "+str(slot)+"; no records written")
    for slot,addr,raw in pending:
     if cmd(3,addr+raw+b"FF12")[3]!=1:raise RuntimeError("Write refused at "+str(slot))
     check=cmd(4,addr)
     if check[3]!=1 or check[4:7]!=addr or check[8:36]!=raw or struct.unpack("<I",check[36:40])[0]!=zlib.crc32(raw):raise RuntimeError("Readback mismatch")
    print("Verified",len(rows),"talkgroups")
   finally:port.write(b"C\x05");port.flush()
  if a.backup:
   if not cmd(0)[5]:raise RuntimeError("Bank not initialized")
   out=[]
   for bank in range(2):
    for slot in range(1,10001):
     addr=struct.pack(">BH",bank,slot);r=cmd(4,addr)
     if r[4:7]!=addr:raise RuntimeError("Wrong slot response")
     if r[3]==1:
      if struct.unpack("<I",r[36:40])[0]!=zlib.crc32(r[8:36]):raise RuntimeError("Bad record CRC")
      out.append({"bank":bank,"slot":slot,"raw":r[8:].hex()})
     elif r[3]!=2:raise RuntimeError("Backup refused: unreadable or corrupt bank/slot "+str((bank,slot)))
   with open(a.backup,"x",encoding="utf-8") as f:json.dump({"format":"ff12-raw-backup/1","records":out},f)
if __name__=="__main__":main()
