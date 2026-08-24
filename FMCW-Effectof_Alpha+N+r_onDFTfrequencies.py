# -*- coding: utf-8 -*-
"""
Created on Wed Jul 29 21:58:12 2026

@author: nicol
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

# -----------------------------
# Paramètres
# -----------------------------
N = 256          # taille FFT
r = 40           # bin "central"
k_vals = np.arange(0, 128)     # axe k
alpha_vals = np.linspace(86+0.01, 86+0.99, 100)
#np.concatenate([np.linspace(i+0.01, i+0.99, 100) for i in range(30)])  # axe alpha

# -----------------------------
# Fonction F(r, alpha, k)
# -----------------------------
def F(r, alpha, k, N):
    num1 = 1 - np.exp(+2j*np.pi*(r+alpha-k))
    den1 = 1 - np.exp(+2j*np.pi*(r+alpha-k)/N)

    num2 = 1 - np.exp(-2j*np.pi*(r+alpha+k))
    den2 = 1 - np.exp(-2j*np.pi*(r+alpha+k)/N)

    # éviter les divisions instables
    eps = 1e-9
    den1 = np.where(np.abs(den1) < eps, np.nan, den1)
    den2 = np.where(np.abs(den2) < eps, np.nan, den2)

    return num1/den1 - num2/den2

# -----------------------------
# Calcul de la phase pour chaque (k, alpha)
# -----------------------------
phase_map = np.zeros((len(alpha_vals), len(k_vals)))

for i, alpha in enumerate(alpha_vals):
    F_vals = F(r, alpha, k_vals, N)
    phase_map[i, :] = np.angle(F_vals)   # phase = arg(F)

# -----------------------------
# Plot 3D
# -----------------------------
K, A = np.meshgrid(k_vals, alpha_vals)

fig = plt.figure(figsize=(12, 7))
ax = fig.add_subplot(111, projection='3d')

surf = ax.plot_surface(K, A, phase_map, cmap='viridis', edgecolor='none')
# -----------------------------
# Camera
# -----------------------------
ax.view_init(elev=45, azim=-45)

ax.set_title("Phase evolution of F(r, α, k) with r=40 and N=256")
ax.set_xlabel("k")
ax.set_ylabel("alpha")
ax.set_zlabel("Phase (rad)")

fig.colorbar(surf, shrink=0.5, aspect=10)
plt.show()