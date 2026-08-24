# -*- coding: utf-8 -*-
"""
Created on Thu Jul 23 17:35:40 2026

@author: nicol
"""

#Inscruction for myself : cd "C:\Users\nicol\Downloads\STAGE - FMCWforRespiration\CODES"
#fmcw_radar_env\Scripts\activate.bat
#python RangeDopp_Extraction.py

import threading
import serial
import queue
import time
import keyboard   # pip install keyboard
import matplotlib.pyplot as plt
from parser_mmw_demo import parser_one_mmw_demo_output_packet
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

    while not stop_event.is_set():
        try:
            # Read a chunk
            chunk = ser.read(1024)
            if not chunk:
                continue

            buffer.extend(chunk)

            # Scan for the magic word 
            while True:
                idx = buffer.find(MAGIC)
                if idx == -1:
                    break  # No magic word <- Wait

                # If no complete header <- Wait
                if len(buffer) < idx + HEADER_LEN:
                    break

                # Read total packet size (bytes 12–15 of the header)
                total_len = int.from_bytes(buffer[idx+12:idx+16], byteorder='little')

                # If no complete packet <- Wait
                if len(buffer) < idx + total_len:
                    break

                # Extract complete frame
                frame_bytes = buffer[idx:idx+total_len]

                # Pop frame from buffer
                del buffer[:idx+total_len]

                # Timestamp
                timestamp = time.time()

                # TLV Parser
                parsed = parser_one_mmw_demo_output_packet(frame_bytes, len(frame_bytes))

                # Adding timestamp in the result
                parsed_with_time = (timestamp,) + parsed

                # Send in queue
                tlv_queue.put(parsed_with_time)

        except Exception as e:
            print("UART error:", e)
            break


def keyboard_reader():
    last_state = None

    while not stop_event.is_set():
        if keyboard.is_pressed("up"):
            state = -1
        elif keyboard.is_pressed("down"):
            state = 1
        else:
            state = 0

        if state != last_state:
            annot_queue.put((state, time.time()))
            last_state = state

        time.sleep(0.1)  # anti-rebond

        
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

    xs = []
    velocity = []
    resp_state = []

    line_vel, = ax.plot(xs, velocity, '-o', label="Velocity")
    line_resp, = ax.plot(xs, resp_state, '-x', label="Resp State")

    ax.legend()

    current_state = 0

    start_time = time.time()

    while not stop_event.is_set():
        if time.time() - start_time > timer:
            stop_event.set()
            break

        try:
            # Read TLV frame
            frame = tlv_queue.get(timeout=1)
            timestamp = frame[0]
            numDetObj = frame[4]

            # Read available annotations
            while not annot_queue.empty():
                state, t = annot_queue.get()
                current_state = state  # keep last known state

            # Example : chest_obj velocity
            if numDetObj > 0:
                chest_obj_idx = 0
                for i in range(numDetObj):
                    print(i)
                    if (abs(frame[7][chest_obj_idx] - 0.8) > abs(frame[7][i] - 0.8)) and (frame[10][i] != 0):
                        chest_obj_idx = i

                amp = frame[10][chest_obj_idx]  # detectedV_array - if nothing it will be still 0
            else:
                amp = 0

            # Adding points
            xs.append(timestamp)
            velocity.append(amp)
            resp_state.append(current_state*0.1) #lowered for esthetic purposes

            # Graph update
            line_vel.set_xdata(xs)
            line_vel.set_ydata(velocity)

            line_resp.set_xdata(xs)
            line_resp.set_ydata(resp_state)

            ax.relim()
            ax.autoscale_view()

            plt.draw()
            plt.pause(0.01)

        except queue.Empty:
            plt.pause(0.01)
            continue
    plt.close('all')
    plt.ioff()   # Mandatory because We've used plt.ion() in streaming_plot()
    return xs, velocity, resp_state


def send_cfg_to_radar(path, cfg_port="COM4", baud=115200):
    ser = serial.Serial(cfg_port, baud, timeout=0.1)
    ser.write(b"sensorStop\n")
    time.sleep(1)
    with open(path, "r") as f:
        lines = [line.strip() for line in f if line.strip() and not line.startswith("%")]

    for line in lines:
        cmd = (line + "\n").encode()   # Convert in bytes
        ser.write(cmd)
        time.sleep(0.3)               # letting breathing room for the radar
        # Radar response to read
        resp = ser.read(200)
        print("Radar:", resp)

    ser.close()


if __name__ == "__main__":
    nb_fps=1
    send_cfg_to_radar(f"C:/Users/nicol/Downloads/STAGE - FMCWforRespiration/DonnéesRespiration-Test_fps/{nb_fps}fps.cfg")
    
    t1 = threading.Thread(target=tlv_reader, daemon=True)
    t2 = threading.Thread(target=keyboard_reader, daemon=True)

    t1.start()
    t2.start()

    xs, velocity, resp_state=streaming_plot(timer=30) #Overall Timer (in sec)

    print("Threads launched 30s. CTRL+C to quit.")

    t1.join()
    t2.join()
    
    #A mieux modif ultérieurement
    ser = serial.Serial("COM4", 115200, timeout=0.1)
    ser.write(b"sensorStop\n")
    time.sleep(0.1) 
    ser.write(b"flushCfg\n")
    ser.close() #closing communication
    
    print("Radar stopped")
    
    
    # The following loops are for displaying Accuracy
    
    # Counting the number of times resp_state has changed 
    nb_states = 0
    i = 0
    while i < len(resp_state):
        current = resp_state[i]
        while i < len(resp_state)-1 and resp_state[i+1] == current:
            i += 1
        if current != 0:
            nb_states += 1
        i += 1
        
    #Case if doesn't finish by 0
    if resp_state[:-1][0] != 0 :
        nb_states += 1
        
        
    # Counting the number of times resp_state has changed 
    resp_state_respected = 0
    i = 0
    while i < len(resp_state) - 1:
        current = resp_state[i]
        error = False
    
        # Avancer dans le segment
        while i < len(resp_state) - 1 and resp_state[i+1] == current:  
            val = current * velocity[i]
            #Monitor presence of tracking error
            if val < 0:
                error = True
            
            i += 1
    
        if current != 0 and error == False and velocity[i]*current > 0: #velocity[i]*current for checking the last val of the resp_state
            resp_state_respected += 1
    
        i += 1

    
    accuracy = resp_state_respected / nb_states if nb_states > 0 else 0     # to avoid 0 division
    print(nb_states)
    print(resp_state_respected)
    
    plt.plot(xs,velocity,'-o',label="velocity")
    plt.plot(xs,resp_state,'-x',label="resp_state")
    plt.xlabel("time")
    plt.ylabel("Acquired velocity/State")
    plt.title(f"Strong breathing with {nb_fps}fps - Accuracy of {accuracy} ")
    plt.legend()
    plt.show()



