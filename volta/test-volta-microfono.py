#!/usr/bin/env python3
"""Banco di volta_microfono.sorgente: quale ingresso cattura il ponte. Esce 0 se è tutto verde.

  python3 volta/test-volta-microfono.py
"""
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("volta_microfono", QUI / "arturo/mods/arturo/volta_microfono.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

BOSE = {"uid": "bose", "nome": "Bose Revolve+ II SoundLink", "trasporto": "blue"}
AIR = {"uid": "air", "nome": "Microfono MacBook Air", "trasporto": "bltn"}
USB = {"uid": "usb", "nome": "FHD Camera Microphone", "trasporto": "usb "}
BUCO = {"uid": "bh", "nome": "BlackHole 2ch", "trasporto": "virt"}
IPHONE = {"uid": "ip", "nome": "Microfono di iPhone", "trasporto": "ccwd"}

CASI = [
    ("predefinito Bluetooth: prende l'integrato", "bose", [IPHONE, BOSE, USB, AIR, BUCO], "Microfono MacBook Air"),
    ("predefinito Bluetooth senza integrato: prende lo USB", "bose", [BOSE, BUCO, USB], "FHD Camera Microphone"),
    ("predefinito Bluetooth LE", "bose", [dict(BOSE, trasporto="blea"), AIR], "Microfono MacBook Air"),
    ("predefinito Bluetooth e nessun altro vero: resta il predefinito", "bose", [BOSE, BUCO, IPHONE], None),
    ("predefinito integrato: non si tocca", "air", [BOSE, AIR], None),
    ("predefinito USB: non si tocca", "usb", [BOSE, AIR, USB], None),
    ("ingressi senza trasporto (file vecchio): non si tocca", "bose", [{"uid": "bose", "nome": "Bose"}, AIR], None),
    # coperchio chiuso: l'integrato registra silenzio (16/11/2026, MacBook con monitor e Brio 300)
    ("coperchio chiuso, predefinito integrato: prende lo USB", "air", [AIR, IPHONE, USB, BUCO], "FHD Camera Microphone", True),
    ("coperchio chiuso, predefinito Bluetooth: lo USB, non l'integrato", "bose", [BOSE, AIR, USB], "FHD Camera Microphone", True),
    ("coperchio chiuso senza USB: resta il predefinito", "air", [AIR, BUCO, IPHONE], None, True),
    ("coperchio chiuso, predefinito USB: non si tocca", "usb", [AIR, USB], None, True),
    ("coperchio aperto, predefinito integrato: non si tocca", "air", [AIR, USB], None, False),
]

rossi = 0
with tempfile.TemporaryDirectory() as d:
    for nome, pre, ingressi, atteso, *chiuso in CASI:
        f = Path(d) / "audio.json"
        f.write_text(json.dumps({"predefinito": pre, "ingressi": ingressi, "coperchio_chiuso": bool(chiuso and chiuso[0])}),
                     encoding="utf-8")
        avuto = m.sorgente(m.AudioFinto(str(f)))
        if avuto != atteso:
            rossi += 1
            print("ROSSO %s: atteso %r, avuto %r" % (nome, atteso, avuto))
if m.sorgente(None) is not None:
    rossi += 1
    print("ROSSO senza audio leggibile: atteso None")
# la cattura riempie i buchi di avfoundation: senza, l'altra macchina suona silenzio (15/11/2026)
for nome in (None, "Microfono MacBook Air"):
    argv = m.comando_cattura("ffmpeg", nome)
    af = argv[argv.index("-af") + 1] if "-af" in argv else ""
    if "aresample=async" not in af:
        rossi += 1
        print("ROSSO cattura %r: manca aresample=async, avuto %r" % (nome, argv))
    if argv[argv.index("-i") + 1] != ":" + (nome or "default"):
        rossi += 1
        print("ROSSO cattura %r: ingresso sbagliato" % nome)
# un ponte acceso sceglie l'ingresso solo all'avvio: se il coperchio si chiude, accendi lo rifà
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "audio.json"
    os.environ["VOLTA_MIC_AUDIO"] = str(f)
    PONTI = [
        ("ponte su predefinito, coperchio chiuso: da rifare", {"stato": "attivo", "ingresso": "predefinito"}, True, True),
        ("ponte sulla webcam, coperchio chiuso: resta", {"stato": "attivo", "ingresso": "FHD Camera Microphone"}, True, False),
        ("ponte su predefinito, coperchio aperto: resta", {"stato": "attivo", "ingresso": "predefinito"}, False, False),
        ("ponte in avvio: non si tocca", {"stato": "avvio"}, True, False),
    ]
    for nome, stato, chiuso, atteso in PONTI:
        f.write_text(json.dumps({"predefinito": "air", "ingressi": [AIR, USB], "coperchio_chiuso": chiuso}), encoding="utf-8")
        avuto = m.da_cambiare(stato)
        if avuto != atteso:
            rossi += 1
            print("ROSSO %s: atteso %r, avuto %r" % (nome, atteso, avuto))
print("%d casi, %d rossi" % (len(CASI) + 3 + len(PONTI), rossi))
sys.exit(1 if rossi else 0)
