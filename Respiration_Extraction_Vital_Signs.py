# -*- coding: utf-8 -*-
"""
Created on Sun Aug 23 16:22:18 2026

@author: nicol
"""

#Instruction for myself : cd "C:\Users\nicol\Downloads\STAGE - FMCWforRespiration\CODES"
#fmcw_radar_env\Scripts\activate.bat
#python Respiration_Extraction_Vital_Signs.py

import threading
import serial
import queue
import time
import matplotlib.pyplot as plt
from parser_mmw_Vital_Signs_With_People_Tracking import parseStandardFrame
import sys
sys.path.append("C:/Users/nicol/Downloads/STAGE - FMCWforRespiration/CODES")
"""
# definations for parser pass/fail
TC_PASS   =  0
TC_FAIL   =  1
"""

###SECOND PART
MAGIC = b'\x02\x01\x04\x03\x06\x05\x08\x07'
HEADER_LEN = 40
tlv_queue = queue.Queue()
annot_queue = queue.Queue()

stop_event = threading.Event() #For stoppping correctly the threads

  
def tlv_reader(port="COM3", baud=921600):
    ser = serial.Serial(port, baud, timeout=0.1)
    buffer = bytearray()

    last_timestamp = None

    while not stop_event.is_set():
        try:
            chunk = ser.read(1024)
            if not chunk:
                continue

            buffer.extend(chunk)

            while True:
                idx = buffer.find(MAGIC)
                if idx == -1:
                    break

                if len(buffer) < idx + HEADER_LEN:
                    break

                total_len = int.from_bytes(buffer[idx+12:idx+16], byteorder='little')

                if len(buffer) < idx + total_len:
                    break

                frame_bytes = buffer[idx:idx+total_len]
                del buffer[:idx+total_len]

                timestamp = time.time()

                # TLV Parser
                outputDict = parseStandardFrame(frame_bytes)
                print(outputDict.keys())
                if "vitals" not in outputDict:
                    continue
                parsed_breathWaveform = outputDict['vitals']['breathWaveform']
                parsed_heartWaveform = outputDict['vitals']['heartWaveform']

                # Reconstruction temporelle
                if last_timestamp is None:
                    last_timestamp = timestamp

                delta_t = timestamp - last_timestamp
                last_timestamp = timestamp

                # Breath timestamps
                nb_breath = len(parsed_breathWaveform)
                if nb_breath > 0:
                    dt_breath = delta_t / nb_breath
                    breath_times = [timestamp - delta_t + i * dt_breath for i in range(nb_breath)]
                else:
                    breath_times = []

                # Heart timestamps
                nb_heart = len(parsed_heartWaveform)
                if nb_heart > 0:
                    dt_heart = delta_t / nb_heart
                    heart_times = [timestamp - delta_t + i * dt_heart for i in range(nb_heart)]
                else:
                    heart_times = []

                packet = {
                    "timestamp": timestamp,
                    "breath": parsed_breathWaveform,
                    "breath_t": breath_times,
                    "heart": parsed_heartWaveform,
                    "heart_t": heart_times
                }

                tlv_queue.put(packet)

        except Exception as e:
            print("UART error:", e)
            break
#To recall : outputDict['vitals'] = parseVitalSignsTLV(frameData[:tlvLength], tlvLength)
"""
    vitalsOutput = {}
    vitalsOutput ['id'] = 999
    vitalsOutput ['rangeBin'] = 0
    vitalsOutput ['breathDeviation'] = 0
    vitalsOutput ['heartRate'] = 0
    vitalsOutput ['breathRate'] = 0
    vitalsOutput ['heartWaveform'] = []   #Unused
    vitalsOutput ['breathWaveform'] = []  #Unused
"""


        
"""
def processor():
    while True:
        try:
            frame = tlv_queue.get(timeout=1)
        except queue.Empty:
            continue

        # Récupérer les annotations disponibles
        annots = []
        while not annot_queue.empty():
            annots.append(annot_queue.get())

        # Synchronisation simple : associer les annotations proches
        for a_type, a_time in annots:
            if abs(a_time - frame["timestamp"]) < 0.5:
                frame["resp"] = a_type

        # Affichage / traitement
        print(f"Frame @ {frame['timestamp']}, annot = {frame.get('resp')}")
"""
def streaming_plot(timer):
    plt.ion()
    fig, ax = plt.subplots()

    breath_wave = []
    breath_time = []
    heart_wave = []
    heart_time = []

    line_breath, = ax.plot([], [], '-', label="Breath Waveform")
    line_heart, = ax.plot([], [], '-', label="Heart Waveform")

    ax.legend()

    start_time = time.time()

    while not stop_event.is_set():
        if time.time() - start_time > timer:
            stop_event.set()
            break

        try:
            frame = tlv_queue.get(timeout=1)

            # Append batch samples
            breath_wave.extend(frame["breath"])
            breath_time.extend(frame["breath_t"])

            heart_wave.extend(frame["heart"])
            heart_time.extend(frame["heart_t"])

            # Update curves
            line_breath.set_xdata(breath_time)
            line_breath.set_ydata(breath_wave)

            line_heart.set_xdata(heart_time)
            line_heart.set_ydata(heart_wave)

            ax.relim()
            ax.autoscale_view()

            plt.draw()
            plt.pause(0.01)

        except queue.Empty:
            plt.pause(0.01)
            continue

    plt.close('all')
    plt.ioff()
    return breath_time, breath_wave, heart_time, heart_wave #No respiratory state



def send_cfg_to_radar(path, cfg_port="COM4", baud=115200):
    ser = serial.Serial(cfg_port, baud, timeout=0.1)
    ser.write(b"sensorStop\n")
    time.sleep(1)
    with open(path, "r") as f:
        lines = [line.strip() for line in f if line.strip() and not line.startswith("%")]

    for line in lines:
        cmd = (line + "\n").encode()   # Convert in bytes
        ser.write(cmd)
        time.sleep(0.1)               # letting breathing room for the radar
        # Radar response to read
        resp = ser.read(200)
        print("Radar:", resp)

    ser.close()


if __name__ == "__main__":
    send_cfg_to_radar("C:/Users/nicol/Downloads/STAGE - FMCWforRespiration/chirp_configs/vital_signs_ISK_2m.cfg")
    
    t1 = threading.Thread(target=tlv_reader, daemon=True)
    t1.start()

    breath_time, breath_wave, heart_time, heart_wave = streaming_plot(timer=30) #Overall Timer (in sec)

    print("Threads launched 30s. CTRL+C to quit.")

    t1.join()
    
    #A mieux modif ultérieurement
    ser = serial.Serial("COM4", 115200, timeout=0.1)
    ser.write(b"sensorStop\n")
    time.sleep(0.1) 
    ser.write(b"flushCfg\n")
    ser.close() #closing communication
    
    print("Radar stopped")


    plt.plot(breath_time,breath_wave,'-o',label="breath")
    #plt.plot(heart_time,heart_wave,'-x',label="heart")
    print(breath_time)
    print(breath_wave)
    plt.xlabel("time")
    plt.ylabel("Amplitude")
    plt.title("Erratic breathing")
    plt.legend()
    plt.show()
