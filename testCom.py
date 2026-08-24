# -*- coding: utf-8 -*-
"""
Created on Tue Jul  7 18:03:23 2026

@author: nicol
"""

#Pour activer le code : cd "C:\Users\nicol\Downloads\STAGE - FMCWforRespiration\CODES"
#fmcw_radar_env\Scripts\activate.bat
#python mon_script.py

import serial
print(serial.__file__)
cmd_port = serial.Serial("COM4", 115200, timeout=0.5)

cmd_port.write(b"sensorStop\n")
print(cmd_port.read(100))

