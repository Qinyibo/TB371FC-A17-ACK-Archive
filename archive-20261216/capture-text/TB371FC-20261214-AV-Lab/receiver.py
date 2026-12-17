"""TB371FC lab. Receives numeric telemetry only. No camera commands."""
import argparse
import csv
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import hmac
from ipaddress import ip_address, ip_network
import math
from pathlib import Path
import re
import secrets
import socket
import threading
import time

PORT=37861
FIELDS="tick ms samples left right dark_pct white_pct change edge rms_dbfs peak_dbfs clip_pct tone900_db tone1400_db".split()
RANGES=[(0,2**31-1),(0,7201000),(1,20),(0,255),(0,255),(0,100),(0,100),
        (0,255),(0,255),(-160,0),(-160,0),(0,100),(-90,120),(-90,120)]
STAGES="idle boot wake black white colors motion gesture audio900 audio1400 rotate music".split()
PRIVATE=tuple(map(ip_network,["<LAN-IP>/8","<LAN-IP>/12","<LAN-IP>/16"]))

def private(s):
    addr=ip_address(s)
    return any(addr in net for net in PRIVATE)

def validate(body, now=None):
    stamp,nonce,payload=body.decode("ascii").split("|")
    if not re.fullmatch(r"\d{13}",stamp) or not re.fullmatch("[a-f0-9]{24}",nonce):
        raise ValueError("header")
    drift=abs(int(stamp)-(time.time()*1000 if now is None else now))
    if drift>90000:
        raise ValueError("clock")
    if payload=="CHECK":
        return nonce,None
    vals=payload.split(",")
    if len(vals)!=len(FIELDS):
        raise ValueError("fields")
    for i,(v,(lo,hi)) in enumerate(zip(vals,RANGES)):
        if v=="" and i>=3: continue
        if not re.fullmatch(r"-?\d{1,10}(?:\.\d{1,2})?",v) or not lo<=float(v)<=hi:
            raise ValueError("range")
    if any(not vals[i].isdigit() for i in (0,1,2)):
        raise ValueError("integer")
    if not (vals[3] or vals[9]):raise ValueError("no signal")
    if bool(vals[3])!=bool(vals[4]) or (not vals[3] and any(vals[4:9])):
        raise ValueError("frame")
    if not vals[9] and any(vals[10:]):raise ValueError("audio")
    return nonce, vals

class LabServer(HTTPServer):
    def __init__(self,bind,token,writer,minutes):
        self.token=token
        self.writer=writer
        self.stage="idle"
        self.expires=time.monotonic()+minutes*60
        self.peer=None
        self.entries={}
        self.count=0
        self.first=0
        self.total=0
        super().__init__(bind,Reading)
    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(2)
        return sock,addr
    def verify_request(self,request,client_address):
        return private(client_address[0]) or client_address[0]=="127.0.0.1"
    def handle_error(self,request,client_address):
        print("Connection interrupted on receiver.",flush=True)

class Reading(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args):
        # Never log request paths or pairing material.
        return
    def answer(self,status,body=b""):
        self.send_response(status)
        self.send_header("Content-Type","text/plain")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        if body:self.wfile.write(body)
    def do_POST(self):
        s=self.server
        if self.path!="/sample" or self.headers.get_content_type()!="text/plain":
            return self.answer(404)
        if time.monotonic()>=s.expires:return self.answer(410)
        n=self.headers.get("Content-Length","")
        if not n.isdigit() or not 1<=int(n)<=320:return self.answer(400)
        data=self.rfile.read(int(n))
        mac=hmac.digest(s.token,data,"sha256").hex()
        if not hmac.compare_digest(mac,self.headers.get("X-Lab-Mac","")):
            return self.answer(403)
        try:nonce,vals=validate(data)
        except ValueError as e:return self.answer(400,b"CLOCK" if str(e)=="clock" else b"FIELDS")
        peer=self.client_address[0]
        if s.peer is not None and peer!=s.peer:return self.answer(403)
        now=time.monotonic()
        if nonce in s.entries:return self.answer(409)
        if now-s.first>1:s.total=0;s.first=now
        if s.total>=5:return self.answer(429)
        s.total+=1
        s.entries={k:v for k,v in s.entries.items() if now-v<181}
        s.entries[nonce]=now
        s.peer=peer
        if vals is not None:
            s.count+=1
            stage=s.stage
            s.writer.writerow([datetime.now(timezone.utc).isoformat(timespec="milliseconds"),stage,*vals])
            if s.count%10==1:
                print(f"#{s.count} {stage}  L {vals[3] or '-'} R {vals[4] or '-'}  RMS {vals[9] or '-'}",flush=True)
        else:print("Notebook connection verified. No sensors required for this check.",flush=True)
        self.answer(200,hmac.digest(s.token,("ack|"+nonce).encode(),"sha256").hex().encode())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bind",help="This PC's private IPv4 address")
    p.add_argument("--minutes",type=int,choices=[5,15,30,60,120],default=60)
    args=p.parse_args()
    host=args.bind
    if not host:
        pool=sorted({x[4][0] for x in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET)
                     if private(x[4][0])})
        if len(pool)==1:host=pool[0]
        else:
            print("Local candidates:",", ".join(pool))
            host=input("Enter this PC's LAN IPv4 address: ").strip()
    if not private(host):p.error("Only a private LAN address on this PC is allowed.")
    now=datetime.now().strftime("%Y%m%d-%H%M%S")
    folder=Path(__file__).resolve().parent/"measurements"
    folder.mkdir(exist_ok=True)
    dest=folder/f"tb371fc-{now}.csv"
    key=secrets.token_hex(8)
    with dest.open("x",newline="",encoding="utf-8-sig",buffering=1) as stream:
        writer=csv.writer(stream)
        writer.writerow(["utc","stage",*FIELDS])
        with LabServer((host,PORT),bytes.fromhex(key),writer,args.minutes) as s:
            print(f"Receiver {host}:{PORT}     Expires in {args.minutes} minutes")
            print("Pair code for notebook only:","-".join(key[i:i+4] for i in range(0,16,4)))
            print("CSV:",dest)
            print("Type a stage to label incoming data locally:",", ".join(STAGES))
            print("Type quit to end. No firewall changes are made.")
            end=threading.Event()
            def console():
                while not end.is_set():
                    try: label=input().strip().lower()
                    except EOFError:break
                    if label=="quit":end.set();break
                    if label in STAGES:
                        s.stage=label
                        print("Stage:",s.stage)
                    else:print("Unknown stage")
            threading.Thread(target=console,daemon=True).start()
            s.timeout=.5
            try:
                while time.monotonic()<s.expires and not end.is_set():s.handle_request()
            except KeyboardInterrupt: end.set()
            print("Stopped. Rows:",s.count)

if __name__=="__main__":main()
