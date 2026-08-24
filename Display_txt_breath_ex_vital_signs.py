# -*- coding: utf-8 -*-
"""
Created on Sun Aug 23 21:13:54 2026

@author: nicol
"""
import matplotlib.pyplot as plt

lignes=[]
with open('breath_ex_vital_signs.txt', 'r', encoding='utf-8') as fichier:
    for ligne in fichier:    
        lignes.append(ligne)
time,amplitude = lignes[0],lignes[1]
print("TIME CONTENT:", time)

time=time.split(",")
amplitude=amplitude.split(",")
#First values are garbage
time = [float(time[i].strip("[").strip("]").strip(' ').strip("]\n"))-float(time[0].strip("[").strip("]").strip(' ')) for i in range(20,len(time))] 
amplitude = [float(amplitude[i].strip(' ').strip('np.float64(').strip(')').strip(')]')) for i in range(20,len(time)+20)]
cycle = 1
threshold = [6.56,9.84,13.86,16.87,21.17,24.35,27.29,1000] 
#for the last one value any number larger than the exp duration is enough
cycles_sum =[]
j=0
for i in range(len(time)):
    if time[i] > threshold[j] :
        cycle += 1
        j += 1
    cycles_sum.append(cycle/20)

plt.title("Breathing Waveform capture with the Vital Signs Lab firmware")
plt.plot(time,amplitude,'-o',label="breath")
plt.plot(time,cycles_sum,'-x',label="respiratory cycle or held breath")
plt.xlabel("Time (s)")
plt.ylabel("Amplitude")
plt.legend()

plt.show()